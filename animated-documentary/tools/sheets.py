"""Reference sheets + locks.

  python tools/sheets.py characters <spec.json ...> [--relock]
      -> <spec>_sheet.png (views, expressions, visemes, poses) and <spec>.lock (identity hash)
  python tools/sheets.py locations <locations.json> [--relock]
      -> <dir>/sheets/<loc>_sheet.png (every time of day + parallax layers) and locations.lock

Look at every sheet before locking it into a production: the lock means "approved, never drift".
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import skia
from docu import draw as D
from docu.character import (Character, DEFAULT_SPEC, deep_merge, spec_hash, write_lock, pose, POSES,
                            EXPRESSIONS, VISEMES)
from docu.motion import walk


def surface(w, h, bg="#f3e6cc"):
    s = skia.Surface(w, h); cv = s.getCanvas(); cv.clear(D.C(bg)); return s, cv


def save(s, path):
    s.makeImageSnapshot().save(str(path), skia.kPNG)


def label(cv, s, x, y, size=26):
    D.text(cv, s, x, y, size, "#3b2230")


def character_sheet(spec_path, relock=False):
    spec_path = Path(spec_path)
    spec = deep_merge(DEFAULT_SPEC, json.loads(spec_path.read_text(encoding="utf-8")))
    ch = Character(spec)
    Wd, Hd = 2400, 2050
    s, cv = surface(Wd, Hd)
    D.text(cv, f"{spec['name'] or spec['id']}  ·  id {spec['id']}  ·  hash {ch.hash}", 40, 60, 40, "#3b2230", align="left")
    # row 1: turnaround
    label(cv, "TURNAROUND", 120, 120, 24)
    views = [("front", 1), ("3q", 1), ("side", 1), ("back", 1), ("3q", -1), ("side", -1)]
    for i, (v, f) in enumerate(views):
        x = 200 + i * 360
        cv.drawPath(D.ellipse(x, 560, 70, 10), D.fill("#3b2230", 40))
        ch.draw(cv, x, 560, 1.0, {"view": v, "facing": f, "expr": "neutral"})
        label(cv, f"{v}{'' if f > 0 else ' (L)'}", x, 610)
    # row 2: expressions (heads larger)
    label(cv, "EXPRESSIONS", 140, 680, 24)
    exprs = list(EXPRESSIONS)
    for i, e in enumerate(exprs):
        x = 140 + i * 232
        cv.save(); cv.clipRect(skia.Rect.MakeXYWH(x - 115, 690, 230, 330))
        ch.draw(cv, x, 1260, 1.35, {"view": "front", "expr": e})
        cv.restore()
        label(cv, e, x, 1050, 24)
    # row 3: visemes
    label(cv, "VISEMES (mouth shapes for speech)", 270, 1100, 24)
    for i, v in enumerate(VISEMES):
        x = 160 + i * 290
        cv.save(); cv.clipRect(skia.Rect.MakeXYWH(x - 120, 1110, 240, 260))
        ch.draw(cv, x, 1640, 1.6, {"view": "3q", "expr": "talk", "mouth": v})
        cv.restore()
        label(cv, v, x, 1400, 24)
    # row 4: poses + walk
    label(cv, "POSES", 90, 1440, 24)
    poses = ["stand", "point", "present", "shrug", "think", "arms_up", "hold", "cross", "bow"]
    for i, pn in enumerate(poses):
        x = 120 + i * 190
        st = {"view": "front" if pn not in ("bow",) else "side", "pose": pose(pn), "expr": "neutral",
              "prop": "contract" if pn == "hold" else None}
        ch.draw(cv, x, 1960, 0.78, st)
        label(cv, pn, x, 2010, 22)
    for i in range(4):
        x = 1880 + i * 140
        w = walk(i * 0.12, 140, 70)
        p = pose("stand"); p.update({k: w[k] for k in ("legL", "legR", "armL", "armR")})
        ch.draw(cv, x, 1960, 0.78, {"view": "side", "pose": p, "bob": w["bob"] / 4.4})
    label(cv, "walk (side)", 2090, 2010, 22)
    out = spec_path.with_name(spec_path.stem + "_sheet.png")
    save(s, out)
    lock = spec_path.with_suffix(".lock")
    if lock.exists() and not relock:
        old = json.loads(lock.read_text())["hash"]
        if old != ch.hash:
            print(f"WARNING {spec_path.name}: spec changed ({old} -> {ch.hash}); lock NOT updated (use --relock).")
            return out
    write_lock(spec_path, spec, out)
    print(f"{spec_path.name}: sheet {out.name}, locked hash {ch.hash}")
    return out


def location_sheet(loc_file, relock=False):
    from docu.env import load_locations, render_location_still, TOD
    loc_file = Path(loc_file)
    locs = load_locations(loc_file, require_lock=False)
    outdir = loc_file.parent / "sheets"; outdir.mkdir(exist_ok=True)
    hashes = {}
    for name, loc in locs.items():
        tods = loc.get("tods", list(TOD))
        cols = 2
        rows = (len(tods) + 1 + cols - 1) // cols
        tw, th = 960, 540
        s, cv = surface(cols * tw, rows * th + 70, "#1d1620")
        D.text(cv, f"{name}  ·  kit {loc['kit']}  ·  seed {loc['seed']}  ·  hash {loc['hash']}", 20, 50, 34, "#f3e6cc", align="left")
        for i, tod in enumerate(tods):
            img = render_location_still(loc, tod, scale=0.5)
            cv.drawImage(img, (i % cols) * tw, 70 + (i // cols) * th)
            D.text(cv, tod, (i % cols) * tw + 20, 70 + (i // cols) * th + 40, 30, "#ffffff", align="left", shadow=3)
        i = len(tods)
        img = render_location_still(loc, tods[0], scale=0.5, layer_debug=True)
        cv.drawImage(img, (i % cols) * tw, 70 + (i // cols) * th)
        D.text(cv, "parallax layers (tinted by depth)", (i % cols) * tw + 20, 70 + (i // cols) * th + 40, 30, "#ffffff", align="left", shadow=3)
        save(s, outdir / f"{name}_sheet.png")
        hashes[name] = loc["hash"]
        print(f"{name}: {outdir / (name + '_sheet.png')}  hash {loc['hash']}")
    lock = loc_file.with_suffix(".lock")
    if lock.exists() and not relock:
        old = json.loads(lock.read_text())
        changed = [k for k in hashes if old.get(k) not in (None, hashes[k])]
        if changed:
            print(f"WARNING: locations changed since lock: {changed}; lock NOT updated (use --relock).")
            return
        hashes = {**old, **hashes}
    lock.write_text(json.dumps(hashes, indent=1))


if __name__ == "__main__":
    kind, *args = sys.argv[1:]
    relock = "--relock" in args
    args = [a for a in args if a != "--relock"]
    if kind == "characters":
        for a in args:
            character_sheet(a, relock)
    elif kind == "locations":
        for a in args:
            location_sheet(a, relock)
    else:
        sys.exit(__doc__)
