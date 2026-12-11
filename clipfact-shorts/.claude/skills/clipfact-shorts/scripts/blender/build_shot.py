"""Build (and optionally render) one ClipFact shot in Blender from a shot spec JSON.

    blender -b --factory-startup --python-exit-code 1 -P build_shot.py -- --spec shots/s03.json --production P [opts]
    python build_shot.py --spec ... (when the bpy module is installed instead of Blender)

Options
  --profile preview|final|final_lowmem   render profile from production.yaml (default preview)
  --engine auto|CYCLES|BLENDER_EEVEE     auto: EEVEE when hardware.json reports a usable GPU, else Cycles
  --render                               render the frame range to renders/<profile>/<shot>/####.png (resumable)
  --stills 0,48,95                       render only these shot-local frames to renders/<profile>/<shot>/still_####.png
  --no-save                              do not write blend/<shot>.blend

Spec (see templates/shot-template.md for every field):
  {"id","frames":[0,N-1],"environment":{"kit","seed","light"},"characters":[{"id","asset","mark"|"at","face",
   "performance":[...],"expressions":[...],"lipsync":bool}],"props":[...],"camera":{...},"kicks":[[f,s]],"dof":{...}}
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "lib"))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import cfb_core as C  # noqa: E402
import cfb_env as E  # noqa: E402
import cfb_char as K  # noqa: E402
import cfcommon as cf  # noqa: E402

SIZES = {  # visible height at the subject (m) and default lens (mm, vertical 36 mm sensor)
    # reference look (v003): wide lens close to the subject, so the set wraps around a small character
    "ECU": (0.55, 35), "CU": (1.10, 28), "MCU": (1.90, 24), "MS": (3.0, 21), "MLS": (4.0, 19),
    "WS": (6.5, 17), "EWS": (14.0, 16),
}
HEIGHTS = {"eye": 0.62, "low": 0.30, "ground": 0.08, "high": 1.6, "overhead": 4.0}   # x subject height; eye = chest-high like the refs


def argv():
    a = sys.argv
    return a[a.index("--") + 1:] if "--" in a else a[1:]


def resolve_engine(req, prod: Path, profile: dict):
    if req not in (None, "auto"):
        return req
    hw = prod / "hardware.json"
    if not hw.exists():
        hw = cf.project_dir() / "hardware.json"
    if hw.exists():
        h = json.loads(hw.read_text())
        rec = h.get("recommendation", {})
        profile["_cycles_device"] = rec.get("cycles_device", "CPU")
        return rec.get("blender_engine", "CYCLES")
    return "CYCLES"


def preset_camera(cam_spec, subject_pos, subject_h, n_frames):
    """Cinematographer presets: shot size + angle + side + move -> camera keys (shot-local frames)."""
    size = cam_spec.get("shot", "MS")
    vis_h, lens = SIZES[size]
    lens = cam_spec.get("lens", lens)
    d = vis_h * lens / 36.0                                     # distance that frames vis_h on a vertical 36 mm fit
    az = math.radians(cam_spec.get("side", 50.0))             # yaw around the subject; default 50: the street recedes (refs never shoot flat-on)
    h_rel = cam_spec.get("height", HEIGHTS.get(cam_spec.get("angle", "eye"), 0.92))
    sx, sy, sz = subject_pos
    # framing centre: CU on the eyes, MS on the chest, wides a little above the middle
    look_z = sz + subject_h * {"ECU": 0.86, "CU": 0.84, "MCU": 0.78, "MS": 0.68, "MLS": 0.55, "WS": 0.55, "EWS": 0.5}[size]
    cam_z = sz + subject_h * h_rel
    if size in ("WS", "EWS"):
        cam_z = max(cam_z, sz + 1.2)
    third = cam_spec.get("third", 0.0)                          # -1 subject on left third, +1 right third
    right = Vector((math.cos(az), math.sin(az), 0))
    look = Vector((sx, sy, look_z)) - right * third * vis_h * 0.5625 / 3
    pos = Vector((sx + math.sin(az) * d, sy - math.cos(az) * d, cam_z))
    roll = cam_spec.get("roll", 0.0)
    a = {"f": 0, "pos": tuple(pos), "look": tuple(look), "lens": lens, "roll": roll}
    b = dict(a, f=n_frames - 1)
    mv = cam_spec.get("move", "creep")
    amt = cam_spec.get("amount", 1.0)
    fwd = (look - pos).normalized()
    if mv == "push_in":
        b["pos"] = tuple(pos + fwd * d * 0.22 * amt)
    elif mv == "pull_out":
        a["pos"] = tuple(pos + fwd * d * 0.22 * amt)
    elif mv == "track":
        b["pos"] = tuple(pos + right * d * 0.35 * amt); b["look"] = tuple(look + right * d * 0.35 * amt)
    elif mv == "orbit":
        ang = math.radians(14 * amt)
        rel = pos - look
        rot = Vector((rel.x * math.cos(ang) - rel.y * math.sin(ang), rel.x * math.sin(ang) + rel.y * math.cos(ang), rel.z))
        b["pos"] = tuple(look + rot)
    elif mv == "crane_up":
        b["pos"] = tuple(pos + Vector((0, 0, subject_h * 0.8 * amt)))
    elif mv == "crane_down":
        a["pos"] = tuple(pos + Vector((0, 0, subject_h * 0.8 * amt)))
    elif mv == "reveal":                                         # start tight, pull back to the full picture
        a["pos"] = tuple(pos + fwd * d * 0.55 * amt); a["lens"] = lens * 1.15
    elif mv == "tilt_up":
        a["look"] = tuple(look - Vector((0, 0, subject_h * 0.6)))
    keys = [a, b]
    if cam_spec.get("hold_start"):                               # hold (creep) before moving: move starts late
        keys = [a, dict(a, f=int(cam_spec["hold_start"])), b]
    if cam_spec.get("move_end"):
        keys[-1]["f"] = int(cam_spec["move_end"])
        keys.append(dict(keys[-1], f=n_frames - 1))
    return keys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--production", required=True)
    ap.add_argument("--profile", default="preview")
    ap.add_argument("--engine", default="auto")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--stills")
    ap.add_argument("--no-save", action="store_true")
    ap.add_argument("--t0", type=float, help="shot start in the voice track (s); overrides spec t0 (make_short passes it)")
    a = ap.parse_args(argv())
    t0 = time.time()
    prod = Path(a.production).resolve()
    cfg = cf.load_config(prod)
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    fps = cfg["output"]["fps"]
    f0, f1 = spec.get("frames", [0, 95])
    n = f1 - f0 + 1
    profile = dict(cfg["profiles"][a.profile])
    sc = C.reset_scene()
    engine = resolve_engine(a.engine, prod, profile)
    C.set_render(sc, cfg["output"], profile, engine, (0, n - 1), fps)
    env = spec.get("environment", {})
    light = env.get("light", "day")
    C.INK["mode"] = env.get("ink", profile.get("ink", "none"))
    if C.INK["mode"] in ("freestyle", "both") and not sc.render.use_freestyle:
        C.enable_freestyle(sc, cfg["output"]["height"] * profile.get("scale", 1.0))
    C.sky(light)
    kit = E.KITS[env.get("kit", "town_street")](seed=env.get("seed", 1), light=light)
    marks = kit["marks"]
    for p in spec.get("props", []):
        E.prop(p["kind"], tuple(p["at"]), rot_z=math.radians(p.get("rot", 0)), scale=p.get("scale", 1.0), night=light == "night")
    cam = C.camera(lens=35)
    assets = cf.project_dir() / cfg["paths"]["assets"] / "characters"
    chars, tls = {}, {}
    words = []
    wfile = prod / "audio" / "words.json"
    if wfile.exists():
        words = json.loads(wfile.read_text(encoding="utf-8")).get("words", [])
    shot_t0 = a.t0 if a.t0 is not None else spec.get("t0", 0.0)
    for cs in spec.get("characters", []):
        at = cs.get("at") or marks[cs.get("mark", next(iter(marks)))]
        ch = K.Character(assets / cs.get("asset", cs["id"]), cs["id"], loc=tuple(at), face=cs.get("face", "right"), camera=cam,
                         scale=cs.get("scale", 1.0))
        tl = K.Timeline(ch, 0, n - 1, fps)
        tl.idle(0, n - 1, cs.get("energy", 1.0))
        for p in cs.get("performance", []):
            if p["do"] == "walk" or p["do"] == "run":
                tl.walk(p["from"], p["to"], tuple(p.get("start", at)), tuple(p["end"]), run=p["do"] == "run",
                        build=p.get("build", 1.0))
            else:
                tl.gesture(p["from"], p["to"], p["do"])
        for e in cs.get("expressions", []):
            tl.expression(e["f"], e.get("eyes"), e.get("mouth"), e.get("hold"), e.get("preset"))
        tl.holds(seed=zlib.crc32(cs["id"].encode()))
        tl.blinks(seed=zlib.crc32(cs["id"].encode()) % 1000)     # crc32, not hash(): stable across runs
        if cs.get("lipsync") and words:
            sw = [dict(w, start=w["start"] - shot_t0, end=w["end"] - shot_t0) for w in words
                  if shot_t0 <= w["start"] < shot_t0 + n / fps]
            cues = None
            mc = prod / "audio" / "mouth.json"
            if mc.exists():
                cues = [dict(c, start=c["start"] - shot_t0, end=c["end"] - shot_t0)
                        for c in json.loads(mc.read_text()).get("mouthCues", [])]
            tl.lipsync(sw, fps, cues)
        tl.bake()
        chars[cs["id"]], tls[cs["id"]] = ch, tl
    cam_spec = spec.get("camera", {"shot": "MS"})
    if cam_spec.get("keys"):
        keys = cam_spec["keys"]
    else:
        subj = cam_spec.get("subject")
        follow = False
        if subj and subj in chars:
            pos0 = tls[subj].loc[0]
            sh = chars[subj].rig_info["height_m"]
            follow = bool(cam_spec.get("follow"))
        else:
            pos0 = tuple(cam_spec.get("target", marks.get(cam_spec.get("mark", ""), (0, 3.6, 0.14))))
            sh = 1.6
        keys = preset_camera(cam_spec, pos0, sh, n)
        if follow:                                     # glide with the subject: one key per 12 f on its baked path
            base = preset_camera(dict(cam_spec, move="creep"), pos0, sh, n)[0]
            keys = []
            for f in list(range(0, n, 12)) + [n - 1]:
                d = Vector(tls[subj].loc[f]) - Vector(pos0)
                keys.append(dict(base, f=f, pos=tuple(Vector(base["pos"]) + d), look=tuple(Vector(base["look"]) + d)))
    yaw = math.degrees(math.atan2(keys[0]["look"][0] - keys[0]["pos"][0], keys[0]["look"][1] - keys[0]["pos"][1]))
    C.light_rig(light, yaw)
    dof = spec.get("dof", {"fstop": {"ECU": 1.2, "CU": 1.2, "MCU": 1.4, "MS": 1.4, "MLS": 1.8, "WS": 2.8}.get(cam_spec.get("shot", "MS"), 0)})
    if dof and dof.get("fstop", 0) <= 0:
        dof = None
    C.bake_camera(cam, keys, (0, n - 1), creep=cam_spec.get("creep", 0.0018), kicks=spec.get("kicks", []), dof=dof,
                  ease=cam_spec.get("ease", "smoother"))
    sc.frame_set(0)
    paths = cf.production_paths(prod)
    if not a.no_save:
        paths["blend"].mkdir(parents=True, exist_ok=True)
        C.save_blend(paths["blend"] / f"{spec['id']}.blend")
    out_dir = paths[a.profile if a.profile in ("preview", "final") else "final"] / spec["id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    rendered = []
    if a.stills:
        for f in [int(x) for x in a.stills.split(",")]:
            sc.frame_set(f)
            sc.render.filepath = str(out_dir / f"still_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
            rendered.append(sc.render.filepath)
    if a.render:
        sc.render.filepath = str(out_dir / "####")
        bpy.ops.render.render(animation=True)
        rendered.append(str(out_dir))
    report = {"shot": spec["id"], "engine": engine, "profile": a.profile, "frames": n, "warnings": C.WARN,
              "seconds": round(time.time() - t0, 1), "rendered": rendered}
    print("CF_RESULT " + json.dumps(report))


if __name__ == "__main__":
    main()
