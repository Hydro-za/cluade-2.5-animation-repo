"""ClipFact post grade + captions for rendered frames (any engine). numpy + Pillow only: runs on Windows, macOS and a
headless Linux container alike.

    python post_grade.py --frames renders/preview/t01 --out renders/preview/t01_graded --production P [--t0 0.0]
    python post_grade.py --selftest

Grade (production.yaml look.grade): lifted violet blacks, contrast, saturation, warm gain, tight bloom (radius as a
fraction of width, threshold on luma), radial vignette (corner = 1 - vignette). Captions (production.yaml captions):
white bold text with a dark stroke, centred at y_fraction, <= max_words_on_screen words, hard swaps (no fades),
timed from audio/words.json (word times in seconds; frame time = t0 + frame / fps).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import cfcommon as cf  # noqa: E402

FONT_CANDIDATES = [  # first hit wins; Poppins if the project ships it, then common system bold sans
    "assets/fonts/Montserrat-ExtraBold.ttf", "assets/fonts/Montserrat-Black.ttf",   # refs: Montserrat ExtraBold/Black class
    "assets/fonts/Poppins-Bold.ttf", "Poppins-Bold.ttf", "C:/Windows/Fonts/ariblk.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]


def grade(img: Image.Image, g: dict) -> Image.Image:
    a = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    h, w = a.shape[:2]
    # bloom first, from the ungraded highlights
    luma = a @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    thr = g.get("bloom_threshold", 0.90)
    bright = (a * np.clip((luma - thr) / max(1e-3, 1 - thr), 0, 1)[..., None] * 255).astype(np.uint8)
    blur = Image.fromarray(bright).filter(ImageFilter.GaussianBlur(g.get("bloom_radius", 0.015) * w))
    a = a + np.asarray(blur, dtype=np.float32) / 255.0 * g.get("bloom_strength", 0.22)
    # contrast around mid grey, then saturation
    a = (a - 0.5) * g.get("contrast", 1.0) + 0.5
    lum = (a @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32))[..., None]
    a = lum + (a - lum) * g.get("saturation", 1.0)
    # lift (shadows only, violet) and gain (highlights)
    a = np.clip(a, 0, None)
    lift = np.array(g.get("lift", [0, 0, 0]), dtype=np.float32)
    a = a * np.array(g.get("gain", [1, 1, 1]), dtype=np.float32)
    a = lift + a * (1 - lift)
    # radial vignette: centre 1.0, corners 1 - vignette
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r2 = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2
    a = a * (1 - g.get("vignette", 0.0) * (r2 / 2))[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def chunks(words: list, max_words: int) -> list:
    """Group words into caption cards of <= max_words; each card shows until the next starts (hard swap)."""
    out = []
    for i in range(0, len(words), max_words):
        grp = words[i:i + max_words]
        out.append({"text": " ".join(w["word"] for w in grp), "start": grp[0]["start"], "end": grp[-1]["end"],   # case as spoken, like the refs
                    "words": [{"w": w["word"], "t": w["start"], "hl": bool(w.get("hl"))} for w in grp]})
    for a, b in zip(out, out[1:]):
        if b["start"] - a["end"] < 0.6:                       # short gaps: no blank flash between cards
            a["end"] = b["start"]
    return out


def find_font(cfg_font: str | None, prod: Path | None) -> str | None:
    cands = ([cfg_font] if cfg_font and Path(cfg_font).suffix else []) + FONT_CANDIDATES
    for c in cands:
        for base in ([prod, cf.project_dir()] if prod else [cf.project_dir()]) + [Path("/")]:
            p = Path(c) if Path(c).is_absolute() else base / c
            if p.exists():
                return str(p)
    return None


WHITE, HILITE, STROKE = (253, 250, 250), (255, 210, 63), (24, 16, 22)


def draw_caption(img: Image.Image, card, cap: dict, font_path: str | None, t: float | None = None, y: float | None = None):
    """card: a chunks() card (word-by-word: only words already spoken at time t show; hl words in yellow) or plain text.
    The layout is computed for the whole card, so words never shift as they appear. y overrides the height fraction."""
    h = img.height
    size = int(round(cap.get("size_px", 72) * h / 1920))               # refs: cap height ~50 px at 1080x1920
    stroke = max(1, int(round(cap.get("stroke_px", 6) * h / 1920)))
    shadow = int(round(cap.get("shadow_px", 7) * h / 1920))            # refs: hard drop shadow straight down, no blur
    font = ImageFont.truetype(font_path, size) if font_path else ImageFont.load_default(size=size)
    words = card["words"] if isinstance(card, dict) else [{"w": w, "t": -1e9, "hl": False} for w in str(card).split()]
    d = ImageDraw.Draw(img)
    space = d.textlength(" ", font=font)
    widths = [d.textlength(w["w"], font=font) for w in words]
    x = img.width / 2 - (sum(widths) + space * (len(words) - 1)) / 2
    cy = h * (y if y is not None else cap.get("y_fraction", 0.705))
    hl = cap.get("highlight", True)                                    # owner brief; the refs never highlight
    for w, wd in zip(words, widths):
        if t is None or not cap.get("word_by_word", True) or w["t"] <= t + 1e-6:
            if shadow:
                d.text((x, cy + shadow), w["w"], font=font, anchor="lm", fill=STROKE, stroke_width=stroke, stroke_fill=STROKE)
            d.text((x, cy), w["w"], font=font, anchor="lm", fill=HILITE if (w["hl"] and hl) else WHITE,
                   stroke_width=stroke, stroke_fill=STROKE)
        x += wd + space
    return img


def run(frames: Path, out: Path, prod: Path | None, t0: float, captions: bool):
    cfg = cf.load_config(prod)
    g, cap, fps = cfg["look"]["grade"], cfg["captions"], cfg["output"]["fps"]
    cards = []
    if captions and cap.get("enabled") and prod and (prod / "audio" / "words.json").exists():
        words = json.loads((prod / "audio" / "words.json").read_text(encoding="utf-8")).get("words", [])
        cards = chunks(words, int(cap.get("max_words_on_screen", 3)))
    font = find_font(cap.get("font_file"), prod) if cards else None
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in frames.glob("*.png") if p.stem.isdigit() or p.stem.startswith("still_"))
    for p in files:
        im = grade(Image.open(p), g)
        f = int(p.stem.split("_")[-1])
        t = t0 + f / fps
        card = next((c for c in cards if c["start"] <= t < c["end"]), None)
        if card:
            im = draw_caption(im, card, cap, font, t)
        im.save(out / p.name)
    print(json.dumps({"ok": True, "frames": len(files), "out": str(out), "captions": len(cards), "font": font}))


def selftest():
    w = [{"word": x, "start": i * 0.3, "end": i * 0.3 + 0.25} for i, x in enumerate("one two three four five".split())]
    c = chunks(w, 3)
    assert [k["text"] for k in c] == ["one two three", "four five"] and c[0]["end"] == c[1]["start"], c
    g = {"vignette": 0.28, "lift": [0.05, 0.03, 0.045], "bloom_threshold": 0.9, "bloom_strength": 0.0}
    a = np.asarray(grade(Image.new("RGB", (90, 160), (128, 128, 128)), g), dtype=np.float32)
    k = a[0, 0, 0] / a[80, 45, 0]
    assert 0.68 < k < 0.76, k                                   # corner/centre ~0.72 (reference 0.7-0.8)
    black = np.asarray(grade(Image.new("RGB", (8, 8)), g))[4, 4]
    assert tuple(black) == (13, 8, 11), black                   # lifted violet black, never #000
    im = draw_caption(Image.new("RGB", (360, 640)), "HELLO THERE", {"size_px": 72}, find_font(None, None))
    assert np.asarray(im).max() > 200
    w[1]["hl"] = True
    card = chunks(w, 3)[0]
    early = np.asarray(draw_caption(Image.new("RGB", (360, 640)), card, {}, find_font(None, None), t=0.05))
    late = np.asarray(draw_caption(Image.new("RGB", (360, 640)), card, {}, find_font(None, None), t=0.65))
    assert early.sum() < late.sum(), "word-by-word: later time must show more words"
    yellow = (late[..., 0] > 200) & (late[..., 1] > 170) & (late[..., 2] < 120)
    assert yellow.sum() > 20, "highlighted word must be yellow"
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames")
    ap.add_argument("--out")
    ap.add_argument("--production")
    ap.add_argument("--t0", type=float, default=0.0, help="shot start time in the voice track (s)")
    ap.add_argument("--no-captions", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.frames:
        ap.error("--frames is required")
    fr = Path(a.frames)
    run(fr, Path(a.out) if a.out else fr.with_name(fr.name + "_graded"),
        Path(a.production).resolve() if a.production else None, a.t0, not a.no_captions)


if __name__ == "__main__":
    main()
