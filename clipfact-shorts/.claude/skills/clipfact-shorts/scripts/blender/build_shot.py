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
import random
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
import cfb_rig as R  # noqa: E402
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
    vis_h = cam_spec.get("frame_h", vis_h)                      # prop inserts: frame a 0.3 m object, not a person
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


ORDER = ["EWS", "WS", "MLS", "MS", "MCU", "CU", "ECU"]


def reframe_keys(cam_spec, pos0, sh, n, seed):
    """Refs: the camera never parks. Hold a framing ~every/1.5 s, then make a fast eased reframe (dur frames, slight
    overshoot) to a varied framing: orbit 12-25 deg, one size tighter/looser, third shift, height change.
    The shot's own move (push_in, orbit...) is spread over the whole shot as drift on top."""
    every = int(cam_spec.get("reframe_every", 45))
    dur = int(cam_spec.get("reframe_frames", 12))
    base_keys = preset_camera(cam_spec, pos0, sh, n)
    if not cam_spec.get("reframe", True) or n < every + dur:
        return base_keys
    a0, a1 = base_keys[0], base_keys[-1]
    rng = random.Random(seed)
    poses, cur = [dict(cam_spec)], dict(cam_spec)
    for i in range(1, (n - dur) // every + 1):
        v = dict(cur)
        kind = ["side", "size", "third", "side", "height"][(i - 1 + rng.randrange(2)) % 5]
        if kind == "side":
            v["side"] = cur.get("side", 50.0) + rng.choice([-1, 1]) * rng.uniform(12, 25)
        elif kind == "size":
            k = ORDER.index(cur.get("shot", "MS"))
            v["shot"] = ORDER[max(1, min(len(ORDER) - 2, k + rng.choice([-1, 1, 1])))]
            if cam_spec.get("fit_lock"):                   # a group shot only loosens or pushes 10 %, never cuts people out
                v["shot"], v["frame_h"] = cur.get("shot", "MS"), cam_spec["frame_h"] * rng.choice([0.9, 1.12])
        elif kind == "third":
            v["third"] = 0.0 if cam_spec.get("fit_lock") else -cur.get("third", 0.0) or rng.choice([-0.8, 0.8])
        else:
            v["height"] = rng.choice([0.30, 0.45, 0.62, 0.9])
        poses.append(v); cur = v
    keys = []
    for i, v in enumerate(poses):
        k = dict(preset_camera(dict(v, move="creep"), pos0, sh, n)[0])
        start = 0 if i == 0 else i * every
        if i:
            keys.append(dict(k, f=start + dur, ease="back"))
        nxt = (i + 1) * every if i + 1 < len(poses) else n - 1
        keys.append(dict(k, f=nxt))
        if i == 0:
            keys.insert(0, dict(k, f=0))
    # spread the authored move (a0 -> a1) over the shot as drift
    dp, dl = Vector(a1["pos"]) - Vector(a0["pos"]), Vector(a1["look"]) - Vector(a0["look"])
    dlens = a1.get("lens", a0["lens"]) - a0["lens"]
    for k in keys:
        u = k["f"] / max(1, n - 1)
        k["pos"] = tuple(Vector(k["pos"]) + dp * u); k["look"] = tuple(Vector(k["look"]) + dl * u)
        k["lens"] = k["lens"] + dlens * u
    return keys


def keep_clear(spec, marks):
    """Delete kit dressing (cf_kind prop roots) standing where a character stands or walks, where the camera is, or on
    the sight line from camera to character. Story props from the spec are added after this, so they always stay."""
    def seg(a, b, margin, stop=0.0, step=0.3):
        a, b = Vector(a[:2]), Vector(b[:2])
        d = (b - a).length
        k = max(1, int(d / step))
        return [(a + (b - a) * (i / k), margin) for i in range(k + 1) if (b - a).length * (1 - i / k) >= stop]
    pts, spots = [], []
    for cs in spec.get("characters", []):
        at = cs.get("at") or marks[cs.get("mark", next(iter(marks)))]
        spots.append(at)
        pts += seg(at, at, 0.6)
        for p in cs.get("performance", []):
            if p["do"] in ("walk", "run"):
                end = p.get("end") or marks[p["end_mark"]]
                pts += seg(p.get("start", at), end, 0.6); spots.append(end)
    for p in spec.get("props", []):
        at = p.get("at") or [a + b for a, b in zip(marks[p["mark"]], p.get("offset", [0, 0, 0]))]
        pts += seg(at, [a + b for a, b in zip(at, p.get("drive", [0, 0, 0]))], 1.3)
    for k in spec.get("camera", {}).get("keys", []):
        pts += seg(k["pos"], k["pos"], 0.7)
        for sp in spots:
            pts += seg(k["pos"], sp, 0.15, stop=0.6)
    bpy.context.view_layer.update()
    gone = 0
    for root in [o for o in bpy.data.objects if o.get("cf_kind") == "prop" and o.parent is None]:
        parts = [o for o in [root, *root.children_recursive] if o.type == "MESH"]
        corners = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
        low = [c for o in parts for c in [o.matrix_world @ Vector(c) for c in o.bound_box]
               if min((o.matrix_world @ Vector(cc)).z for cc in o.bound_box) < 1.6]   # ground parts only: tree crowns may overhang
        if not corners or not low:
            continue
        x0, x1 = min(c.x for c in low), max(c.x for c in low)
        y0, y1 = min(c.y for c in low), max(c.y for c in low)
        if any(x0 - m <= q.x <= x1 + m and y0 - m <= q.y <= y1 + m for q, m in pts):
            for o in [*root.children_recursive, root]:
                bpy.data.objects.remove(o, do_unlink=True)
            gone += 1
    if gone:
        print(f"[build_shot] keep_clear: removed {gone} dressing props in the action/camera space")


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
    if env.get("kit", "town_street") not in E.KITS:
        raise SystemExit(f"unknown kit {env.get('kit')!r}; kits: {sorted(E.KITS)}")
    kit = E.KITS[env.get("kit", "town_street")](seed=env.get("seed", 1), light=light, **env.get("params", {}))
    marks = kit["marks"]
    keep_clear(spec, marks)
    for p in spec.get("props", []):                      # "at" [x,y,z] or "mark" + optional "offset" [dx,dy,dz]
        at = p.get("at") or [a + b for a, b in zip(marks[p["mark"]], p.get("offset", [0, 0, 0]))]
        objs = E.prop(p["kind"], tuple(at), rot_z=math.radians(p.get("rot", 0)), scale=p.get("scale", 1.0), night=light == "night")
        if p.get("drive"):                               # [dx,dy,dz] metres over the shot, constant speed (per-frame keys)
            for o in [o for o in objs if o.parent is None]:
                start = Vector(o.location)
                for f in range(n):
                    o.location = start + Vector(p["drive"]) * (f / max(1, n - 1))
                    o.keyframe_insert("location", frame=f)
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
        cdir = assets / cs.get("asset", cs["id"])
        M = R if "rig:" in (cdir / "character.yaml").read_text(encoding="utf-8") else K    # artist rig, else procedural
        ch = M.Character(cdir, cs["id"], loc=tuple(at), face=cs.get("face", "right"), camera=cam, scale=cs.get("scale", 1.0))
        tl = M.Timeline(ch, 0, n - 1, fps)
        tl.idle(0, n - 1, cs.get("energy", 1.0))
        for p in cs.get("performance", []):
            if p["do"] == "walk" or p["do"] == "run":
                end = p.get("end") or marks[p["end_mark"]]              # plans give marks, hand specs give coordinates
                tl.walk(p["from"], p["to"], tuple(p.get("start", at)), tuple(end), run=p["do"] == "run",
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
        chars[cs["id"]], tls[cs["id"]] = ch, tl
    cam_spec = spec.get("camera", {"shot": "MS"})
    if cam_spec.get("keys"):
        keys = cam_spec["keys"]
    else:
        subj = cam_spec.get("subject")
        follow = False
        fit = [c for c in cam_spec.get("fit", []) if c in chars]
        if len(fit) > 1:                               # two-shot: frame the group centre, wide enough for all of them
            pts = [Vector(tls[c].loc[0]) for c in fit] + [Vector(tls[c].loc[n - 1]) for c in fit]
            pos0 = tuple(sum(pts, Vector()) / len(pts))
            sh = max(chars[c].rig_info["height_m"] for c in fit)
            spread = max(max(p.x for p in pts) - min(p.x for p in pts), max(p.y for p in pts) - min(p.y for p in pts))
            need = (spread + 1.4) * 16 / 9                             # frame width = height * 9/16, plus a margin
            vis = SIZES[cam_spec.get("shot", "MS")][0]
            cam_spec = dict(cam_spec, frame_h=max(vis, need), third=0.0, fit_lock=True)
        elif subj and subj in chars:
            pos0 = tls[subj].loc[0]
            sh = chars[subj].rig_info["height_m"]
            follow = bool(cam_spec.get("follow"))
        else:
            pos0 = tuple(cam_spec.get("target", marks.get(cam_spec.get("mark", ""), (0, 3.6, 0.14))))
            sh = cam_spec.get("subject_h", 1.6)
        keys = reframe_keys(cam_spec, pos0, sh, n, zlib.crc32(spec["id"].encode()))
        if follow:                                     # glide with the subject on its baked path
            base = preset_camera(dict(cam_spec, move="creep"), pos0, sh, n)[0]
            keys = []
            path = [Vector(tls[subj].loc[f]) for f in range(n)]
            for f in range(n):                         # every frame on a 9-frame average: steady distance, operator-like lag
                win = path[max(0, f - 4):f + 5]
                d = sum(win, Vector()) / len(win) - Vector(pos0)
                keys.append(dict(base, f=f, pos=tuple(Vector(base["pos"]) + d), look=tuple(Vector(base["look"]) + d)))
    if kit.get("cam_x"):                               # rooms: keep the lens inside the side walls
        x0, x1 = kit["cam_x"]
        for k in keys:                                 # slide pos and look together: same angle, nothing swings out of frame
            dx = min(x1, max(x0, k["pos"][0])) - k["pos"][0]
            k["pos"] = (k["pos"][0] + dx,) + tuple(k["pos"][1:]); k["look"] = (k["look"][0] + dx,) + tuple(k["look"][1:])
    for cs in spec.get("characters", []):              # bake after the camera: facing / gaze can use it and each other
        cid = cs["id"]
        others = {k: t.loc for k, t in tls.items() if k != cid}
        look = cs.get("look") or (cs.get("face") if cs.get("face") in others else None)
        tls[cid].bake(cam_pos=keys[0]["pos"], others=others, look=look)
    yaw = math.degrees(math.atan2(keys[0]["look"][0] - keys[0]["pos"][0], keys[0]["look"][1] - keys[0]["pos"][1]))
    C.light_rig(light, yaw)
    # refs: prop ECU f/1-1.4, MCU f/1.4-2.8, MS f/2.8-4, WS f/5.6-8 (our sets are full scale, 36 mm sensor)
    dof = spec.get("dof", {"fstop": {"ECU": 1.2, "CU": 1.8, "MCU": 2.0, "MS": 3.2, "MLS": 4.0, "WS": 6.0}.get(cam_spec.get("shot", "MS"), 0)})
    if dof and dof.get("fstop", 0) <= 0:
        dof = None
    C.bake_camera(cam, keys, (0, n - 1), creep=cam_spec.get("creep", 0.0018), kicks=spec.get("kicks", []), dof=dof,
                  ease=cam_spec.get("ease", "smoother"), wobble=cam_spec.get("wobble", 0.4), seed=zlib.crc32(spec["id"].encode()))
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
