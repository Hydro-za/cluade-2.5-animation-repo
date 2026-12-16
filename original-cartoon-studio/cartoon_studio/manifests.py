"""Shot manifest: load, validate, query. The manifest is the source of truth for a production.

Frame ranges are half-open: a shot covers start_frame .. end_frame-1, so shot N+1 starts at
shot N's end_frame and the timeline has no gaps or overlaps. Performance/speech frames are
relative to the shot's start.
"""
import json
import re
from pathlib import Path

from . import config
from .assets import registry

ID = re.compile(r"^[a-z0-9_]+$")
REQUIRED_SHOT = ("id", "start_frame", "end_frame", "location", "characters", "action",
                 "emotion", "camera", "lighting")


class ManifestError(ValueError):
    def __init__(self, errors):
        super().__init__("invalid manifest:\n  - " + "\n  - ".join(errors))
        self.errors = errors


def load(path):
    path = Path(path)
    m = json.loads(path.read_text())
    m["_path"] = str(path.resolve())
    errors = resolve_word_cues(m, path.parent) + validate(m, base=path.parent)
    if errors:
        raise ManifestError(errors)
    return m


def _norm(w):
    return re.sub(r"[^a-z0-9%$]", "", w.lower())


def resolve_word_cues(m, base):
    """Beats may say {'word': 'fifteen'} (or 'fifteen#2' for its 2nd use inside the shot, and
    'offset': frames) instead of 'frame': the beat lands on that word of the narration, read from
    audio.timing_source, so acting stays locked to the voiceover. Returns errors."""
    src = (m.get("audio") or {}).get("timing_source")
    cued = [(s, b) for s in m.get("shots", []) for b in s.get("performance", []) if "word" in b]
    if not cued:
        return []
    if not src or not (Path(base) / src).is_file():
        return ["performance beats use 'word' cues but audio.timing_source is missing"]
    words = json.loads((Path(base) / src).read_text())["words"]
    e = []
    for s, b in cued:
        w, _, nth = str(b["word"]).partition("#")
        hits = [x for x in words if _norm(x["w"]) == _norm(w)
                and s["start_frame"] <= round(x["s"] * config.FPS) < s["end_frame"]]
        k = int(nth or 1)
        if len(hits) < k:
            e.append(f"shot {s['id']}: word cue {b['word']!r} is not spoken during this shot")
            continue
        b["frame"] = max(0, min(s["end_frame"] - s["start_frame"] - 1,
                                round(hits[k - 1]["s"] * config.FPS) - s["start_frame"] + b.get("offset", 0)))
    return e


def shot(m, shot_id):
    for s in m["shots"]:
        if s["id"] == shot_id:
            return s
    raise KeyError(f"no shot {shot_id!r} in {m.get('project')}")


def prop_entries(s):
    """Props as dicts: 'box' -> {'id': 'box'}."""
    return [p if isinstance(p, dict) else {"id": p} for p in s.get("props", [])]


def validate(m, base=None):
    """Every problem found, as human-readable strings (empty list = valid)."""
    e = []
    for k, want in (("width", config.WIDTH), ("height", config.HEIGHT), ("fps", config.FPS)):
        if m.get(k) != want:
            e.append(f"{k} must be {want} (locked format), got {m.get(k)!r}")
    if not ID.match(str(m.get("project", ""))):
        e.append("project must be a lowercase id (a-z, 0-9, _)")
    audio = m.get("audio") or {}
    if audio.get("source") and base is not None and not (Path(base) / audio["source"]).is_file():
        e.append(f"audio.source not found: {audio['source']}")

    known_chars = registry.characters()
    cast = m.get("cast", {})
    for role, variant in cast.items():
        if variant not in known_chars:
            e.append(f"cast.{role}: unknown character variant {variant!r} "
                     f"(have: {', '.join(known_chars) or 'none'})")

    shots = m.get("shots") or []
    if not shots:
        e.append("no shots")
    seen, expect_start = set(), 0
    for i, s in enumerate(shots):
        where = f"shots[{i}]"
        missing = [k for k in REQUIRED_SHOT if k not in s]
        if missing:
            e.append(f"{where}: missing {', '.join(missing)}")
            continue
        sid = s["id"]
        where = f"shot {sid}"
        if not ID.match(str(sid)):
            e.append(f"{where}: id must be a lowercase id")
        if sid in seen:
            e.append(f"{where}: duplicate id")
        seen.add(sid)
        a, b = s["start_frame"], s["end_frame"]
        if not (isinstance(a, int) and isinstance(b, int)) or b <= a:
            e.append(f"{where}: needs integer start_frame < end_frame, got {a!r}..{b!r}")
            continue
        if a != expect_start:
            e.append(f"{where}: starts at frame {a}, expected {expect_start} (gap or overlap)")
        expect_start = b
        n = b - a

        if s["location"] not in registry.LOCATIONS:
            e.append(f"{where}: unknown location {s['location']!r}")
        if s["lighting"] not in registry.LIGHTING:
            e.append(f"{where}: unknown lighting {s['lighting']!r}")
        chars = s["characters"]
        for c in chars:
            if c not in cast:
                e.append(f"{where}: character {c!r} is not in cast")
        prop_ids = []
        for p in prop_entries(s):
            if p.get("id") not in registry.PROPS:
                e.append(f"{where}: unknown prop {p.get('id')!r}")
            sl = p.get("slide")
            if sl is not None and not (len(sl.get("by", [])) == 3 and 0 <= sl.get("from", -1) < sl.get("to", -1)):
                e.append(f"{where}: prop {p.get('id')!r} slide needs by [x, y, z] and 0 <= from < to")
            prop_ids.append(p.get("id"))
        cam = s["camera"]
        if cam.get("size") not in registry.SHOT_SIZES:
            e.append(f"{where}: camera.size {cam.get('size')!r} not in {list(registry.SHOT_SIZES)}")
        if cam.get("angle") not in registry.ANGLES:
            e.append(f"{where}: camera.angle {cam.get('angle')!r} not in {list(registry.ANGLES)}")
        if cam.get("movement") not in registry.MOVEMENTS:
            e.append(f"{where}: camera.movement {cam.get('movement')!r} not supported")
        subj = cam.get("subject")
        if "target" in cam and len(cam["target"]) != 3:
            e.append(f"{where}: camera.target needs [x, y, z]")
        if "target" not in cam and subj is None and not chars:
            e.append(f"{where}: a shot with no characters needs camera.target")
        if subj is not None and subj not in chars and subj not in prop_ids:
            e.append(f"{where}: camera.subject {subj!r} is not a character or prop in this shot")
        for c, blk in (s.get("blocking") or {}).items():
            if c not in chars:
                e.append(f"{where}: blocking for {c!r}, who is not in the shot")
            if len(blk.get("position", [])) != 2:
                e.append(f"{where}: blocking.{c}.position needs [x, y]")

        targets = set(chars) | set(prop_ids) | {"camera"} | {f"extra{j}" for j in range(len(s.get("extras", [])))}
        for j, beat in enumerate(s.get("performance", [])):
            bw = f"{where} performance[{j}]"
            if beat.get("character") not in chars:
                e.append(f"{bw}: character {beat.get('character')!r} not in shot")
            if not (isinstance(beat.get("frame"), int) and 0 <= beat["frame"] < n):
                e.append(f"{bw}: frame must be an int in 0..{n - 1} (shot-relative)")
            if "action" in beat and beat["action"] not in registry.ACTIONS:
                e.append(f"{bw}: unknown action {beat['action']!r}")
            if "expression" in beat and beat["expression"] not in registry.EXPRESSIONS:
                e.append(f"{bw}: unknown expression {beat['expression']!r}")
            la = beat.get("look_at")
            if la is not None and not ((isinstance(la, list) and len(la) == 3) or (isinstance(la, str) and la in targets)):
                e.append(f"{bw}: look_at {la!r} is not a character, prop, 'camera' or [x,y,z]")
            pa = beat.get("point_at")
            if pa is not None and not ((isinstance(pa, list) and len(pa) == 3) or (isinstance(pa, str) and pa in targets)):
                e.append(f"{bw}: point_at {pa!r} is not a character, prop, 'camera' or [x,y,z]")
            wt = beat.get("walk_to")
            if wt is not None and not (isinstance(wt, list) and len(wt) == 2):
                e.append(f"{bw}: walk_to needs [x, y] (world metres)")
        for j, h in enumerate(s.get("holds", [])):
            hw = f"{where} holds[{j}]"
            if h.get("character") not in chars:
                e.append(f"{hw}: character {h.get('character')!r} not in shot")
            if h.get("prop") not in prop_ids:
                e.append(f"{hw}: prop {h.get('prop')!r} is not placed in this shot")
            if h.get("hand", "R") not in ("L", "R"):
                e.append(f"{hw}: hand must be 'L' or 'R'")
            if not (0 <= h.get("from", 0) < h.get("to", n) <= n):
                e.append(f"{hw}: needs 0 <= from < to <= {n}")
        if s.get("transition_in", "cut") not in TRANSITIONS:
            e.append(f"{where}: transition_in {s.get('transition_in')!r} not in {list(TRANSITIONS)}")
        for j, ex in enumerate(s.get("extras", [])):
            if ex.get("variant") not in known_chars:
                e.append(f"{where} extras[{j}]: unknown character variant {ex.get('variant')!r}")
            if not (len(ex.get("from", [])) == 2 and len(ex.get("to", [])) == 2):
                e.append(f"{where} extras[{j}]: needs from [x, y] and to [x, y]")
        fg = cam.get("foreground")
        if fg is not None and fg not in FOREGROUNDS:
            e.append(f"{where}: camera.foreground {fg!r} not in {list(FOREGROUNDS)}")
        if not isinstance(s.get("dressing", {}), dict):
            e.append(f"{where}: dressing must be an object")
        for j, sp in enumerate(s.get("speech", [])):
            if sp.get("character") not in chars:
                e.append(f"{where} speech[{j}]: character {sp.get('character')!r} not in shot")
            if not (0 <= sp.get("start", -1) < sp.get("end", -1) <= n):
                e.append(f"{where} speech[{j}]: needs 0 <= start < end <= {n}")
    return e


TRANSITIONS = ("cut", "dissolve", "whip", "fade_black", "flash")  # editing/ffmpeg.py
FOREGROUNDS = ("auto", "tall_plant", "street_lamp", "tree", "hydrant", "bench")  # scene_builder.py
MAX_STILL = 60  # frames a character may go without a new beat (the life layer only fills in)


def warnings(m):
    """Direction notes (not errors): repeated camera setups or poses between neighbouring shots,
    and characters left without a story beat for too long."""
    w, prev = [], None
    for s in m.get("shots", []):
        c = s["camera"]
        setup = (s["location"], c.get("size"), c.get("angle"), c.get("movement"))
        if prev:
            pc = prev["camera"]
            if setup == (prev["location"], pc.get("size"), pc.get("angle"), pc.get("movement")):
                w.append(f"shot {s['id']}: same location, size, angle and move as {prev['id']}: vary the setup")
            elif (c.get("size"), c.get("angle")) == (pc.get("size"), pc.get("angle")) and \
                    abs(c.get("azimuth", 25) - pc.get("azimuth", 25)) < 12 and s["location"] == prev["location"]:
                w.append(f"shot {s['id']}: camera angle nearly repeats {prev['id']}")
            for ch in set(s["characters"]) & set(prev["characters"]):
                acts = lambda sh: [b.get("action") for b in sh.get("performance", [])  # noqa: E731
                                   if b.get("character") == ch and "action" in b]
                if acts(s) and acts(s) == acts(prev):
                    w.append(f"shot {s['id']}: {ch} repeats the same actions as in {prev['id']}")
        n = s["end_frame"] - s["start_frame"]
        for ch in s["characters"]:
            fr = sorted({0, n} | {b["frame"] for b in s.get("performance", []) if b.get("character") == ch
                                  and isinstance(b.get("frame"), int)})
            gap = max(b - a for a, b in zip(fr, fr[1:]))
            if gap > MAX_STILL:
                w.append(f"shot {s['id']}: {ch} has no new beat for {gap / config.FPS:.1f} s: add an action, "
                         f"look or accent on the narration")
        prev = s
    return w


def duration_frames(m):
    return m["shots"][-1]["end_frame"] if m.get("shots") else 0
