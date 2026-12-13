"""Download the artist character rigs into assets/rigs/ (not in git: third-party, CC-BY Blender Foundation).

    python fetch_rigs.py            # all
    python fetch_rigs.py ellie rex  # some

Credit line for video descriptions: "Characters: Ellie, Rex, Phil, Jay (Sprite Fright), Rain - (CC-BY) Blender
Foundation, studio.blender.org".
"""
import sys
import urllib.request
from pathlib import Path

BASE = "https://studio.blender.org/download-source/files/"
RIGS = {
    "ellie": "01/01a02cb0fed8e700b38bdaf7b4ef75df/01a02cb0fed8e700b38bdaf7b4ef75df.blend",
    "rex": "cb/cb8d453b64a548d03bcee7671f83e599/cb8d453b64a548d03bcee7671f83e599.blend",
    "phil": "c1/c1a19179f6136a2f8c7b802d1201ea3b/c1a19179f6136a2f8c7b802d1201ea3b.blend",
    "jay": "5f/5fe2b56638e96ce325e47b916524ded5/5fe2b56638e96ce325e47b916524ded5.blend",
    "rain": "ec/a3/eca33a5611bd4ac174e6e03c4e5f4c7d-4.blend",
}
OUT = Path(__file__).resolve().parents[5] / "assets" / "rigs"


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    for n in names or RIGS:
        dst = OUT / f"{n}.blend"
        if dst.exists():
            print(f"{n}: have it")
            continue
        print(f"{n}: downloading ...", flush=True)
        tmp = dst.with_suffix(".part")
        urllib.request.urlretrieve(BASE + RIGS[n], tmp)
        head = tmp.read_bytes()[:7]
        if head != b"BLENDER" and head[:4] != b"\x28\xb5\x2f\xfd":     # plain or zstd-compressed .blend
            tmp.unlink()
            raise SystemExit(f"{n}: not a .blend (site changed? got {head!r})")
        tmp.rename(dst)
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1:])
