"""Download the photo-scanned PBR texture sets into assets/textures/ (not in git: third-party pixels; Poly Haven, CC0).

    python fetch_textures.py            # all
    python fetch_textures.py red_brick_03

Per set: colour (diff), roughness and height (disp) maps, box-projected in Blender by cfb_core.mat_paint(tex=...).
Ground sets come at 2k (seen up close), the rest at 1k (memory: a 2k map is 16 MB in RAM).
Writes assets/textures/manifest.json: {id: {"size_m": real-world width of one tile, "maps": {kind: file}}}.
Without these files the procedural paint is used, so a render never fails for lack of them.
"""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

TEXTURES = {   # id -> resolution; picked for the stylised town / dry-lake sets
    "white_stucco_02": "1k", "red_brick_03": "1k", "stone_wall_04": "1k", "clay_roof_tiles_02": "1k",
    "wood_planks_grey": "1k", "weathered_planks": "1k", "concrete_floor_02": "1k", "bark_brown_02": "1k",
    "concrete_pavers_02": "2k", "asphalt_02": "2k", "cobblestone_floor_04": "2k", "mud_cracked_dry_03": "2k",
    "grass_path_2": "1k",
}
MAPS = {"diff": "Diffuse", "rough": "Rough", "disp": "Displacement"}
API = "https://api.polyhaven.com/"
OUT = Path(__file__).resolve().parents[5] / "assets" / "textures"


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "clipfact-shorts"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main(ids):
    OUT.mkdir(parents=True, exist_ok=True)
    man_p = OUT / "manifest.json"
    man = json.loads(man_p.read_text()) if man_p.exists() else {}
    for tid in ids or TEXTURES:
        res = TEXTURES.get(tid, "1k")
        info, files = get_json(API + "info/" + tid), get_json(API + "files/" + tid)
        entry = {"size_m": round(info["dimensions"][0] / 1000.0, 3), "maps": {}}
        for kind, key in MAPS.items():
            fmt = files[key][res]
            f = fmt.get("jpg") or fmt["png"]
            dst = OUT / tid / Path(f["url"]).name
            entry["maps"][kind] = f"{tid}/{dst.name}"
            if dst.exists() and hashlib.md5(dst.read_bytes()).hexdigest() == f["md5"]:
                continue
            dst.parent.mkdir(exist_ok=True)
            print(f"{tid}: {dst.name} ...", flush=True)
            req = urllib.request.Request(f["url"], headers={"User-Agent": "clipfact-shorts"})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            if hashlib.md5(data).hexdigest() != f["md5"]:
                raise SystemExit(f"{tid}: checksum mismatch on {dst.name}")
            dst.write_bytes(data)
        man[tid] = entry
        man_p.write_text(json.dumps(man, indent=1))
    print(f"ok: {len(man)} texture sets in {OUT}")


if __name__ == "__main__":
    main(sys.argv[1:])
