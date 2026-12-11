"""Ingest reference videos: metadata, full 30 fps frame archive, per-frame measurements, cut detection, contact sheets.

Usage:  python tools/ingest.py [--only v001,v002] [--videos-dir media/original-videos]
Reads:  sources/sources.yaml  (id -> original filename)
Writes (committed, text only):
        sources/source-metadata/<id>.json    ffprobe facts, sha256, loudness
        metadata/frames/<id>.csv             one row per frame: t, luma stats, saturation, hue, motion, cut score
        metadata/shots/<id>.json             detected shots (hard cuts, flashes, dissolves)
        metadata/video-index.json
Writes (git-ignored pixels, rebuilt on any machine from the originals):
        media/frames/<id>/<id>_f00000.jpg    EVERY frame, 0-based: frame n is at t = n / fps
        media/contact-sheets/<id>/<id>_sheet_<a>-<b>.jpg     60 frames (2 s) per sheet, frame numbers burned in
        media/contact-sheets/<id>/shots/<id>_<shot>.jpg      12 evenly spaced frames per shot
Idempotent: existing frames/sheets are kept unless --force.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "media"
TW, TH = 90, 160                    # analysis thumbnail (9:16)


def sh(*a, **kw):
    return subprocess.run([str(x) for x in a], capture_output=True, check=True, **kw)


def font(size):
    for f in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def probe(path: Path) -> dict:
    j = json.loads(sh("ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", path, text=True).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video" and s.get("disposition", {}).get("attached_pic", 0) == 0)
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    num, den = map(int, v["r_frame_rate"].split("/"))
    h = hashlib.sha256(path.read_bytes()).hexdigest()
    loud = sh("ffmpeg", "-hide_banner", "-i", path, "-map", "0:a:0", "-af", "ebur128", "-f", "null", "-", text=True).stderr if a else ""
    tail = loud[loud.rfind("Summary:"):]
    lufs = next((float(l.split()[1]) for l in tail.splitlines() if l.strip().startswith("I:")), None)
    return {"duration_s": float(j["format"]["duration"]), "width": v["width"], "height": v["height"],
            "fps": num / den, "nb_frames": int(v.get("nb_frames", 0)), "video_codec": v["codec_name"],
            "audio": {"codec": a["codec_name"], "sample_rate": int(a["sample_rate"]), "channels": a["channels"],
                      "integrated_lufs": lufs} if a else None,
            "size_bytes": int(j["format"]["size"]), "sha256": h}


def extract_frames(path: Path, out: Path, vid: str, force=False):
    out.mkdir(parents=True, exist_ok=True)
    if not force and any(out.glob(f"{vid}_f*.jpg")):
        return
    # -start_number 0 -> file index == frame index; vsync passthrough keeps every decoded frame exactly once
    sh("ffmpeg", "-v", "error", "-y", "-i", path, "-map", "0:v:0", "-fps_mode", "passthrough", "-q:v", "3",
       "-start_number", "0", out / f"{vid}_f%05d.jpg")


def measure(path: Path):
    raw = sh("ffmpeg", "-v", "error", "-i", path, "-map", "0:v:0", "-fps_mode", "passthrough",
             "-vf", f"scale={TW}:{TH}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-").stdout
    F = np.frombuffer(raw, np.uint8).reshape(-1, TH, TW, 3)
    f = F.astype(np.float32) / 255
    luma = f @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    mx, mn = f.max(-1), f.min(-1)
    sat = np.where(mx > 0.06, (mx - mn) / np.maximum(mx, 1e-6), 0)
    n = len(F)
    L = luma.reshape(n, -1)
    # hue histogram distance between consecutive frames (robust cut signal) + mean abs pixel difference (motion)
    import colorsys  # noqa: F401  (documented: hue computed below with numpy)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    hue = (np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)) + 360) % 360
    hb = np.stack([np.histogram(hue[i][sat[i] > 0.15], bins=18, range=(0, 360))[0] for i in range(n)]).astype(np.float32)
    hb /= np.maximum(hb.sum(1, keepdims=True), 1)
    lb = np.stack([np.histogram(L[i], bins=16, range=(0, 1))[0] for i in range(n)]).astype(np.float32) / L.shape[1]
    hist_d = np.r_[0, 0.5 * np.abs(np.diff(hb, axis=0)).sum(1) + 0.5 * np.abs(np.diff(lb, axis=0)).sum(1)]
    motion = np.r_[0, np.abs(np.diff(F.astype(np.int16), axis=0)).mean(axis=(1, 2, 3))]
    dom_hue = [float(np.argmax(hb[i]) * 20 + 10) if hb[i].sum() else -1 for i in range(n)]
    rows = [{"frame": i, "mean_luma": round(float(L[i].mean()), 4), "std_luma": round(float(L[i].std()), 4),
             "p2": round(float(np.percentile(L[i], 2)), 4), "p98": round(float(np.percentile(L[i], 98)), 4),
             "sat": round(float(sat[i].mean()), 4), "dom_hue": dom_hue[i], "motion": round(float(motion[i]), 3),
             "hist_delta": round(float(hist_d[i]), 4)} for i in range(n)]
    return rows


def detect_shots(rows, fps):
    """Hard cut: histogram jump that does not return within 6 f. Flash: luma spike >0.85 that returns.
    Dissolve: 4-12 f run of moderate deltas. Returns shot list + event list."""
    n = len(rows)
    hd = np.array([r["hist_delta"] for r in rows])
    lm = np.array([r["mean_luma"] for r in rows])
    mo = np.array([r["motion"] for r in rows])
    med = np.array([np.median(hd[max(0, i - 15):i + 16]) for i in range(n)])
    events, cuts = [], []
    i = 1
    while i < n:
        if lm[i] > 0.85 and lm[i] - lm[i - 1] > 0.25:                       # white flash
            j = i
            while j < n - 1 and lm[j] > 0.6:
                j += 1
            events.append({"type": "flash", "a": i, "b": j})
            cuts.append(j)
            i = j + 1
            continue
        if hd[i] > max(0.35, 4 * med[i]) and mo[i] > 12:
            cuts.append(i)
            events.append({"type": "cut", "a": i, "b": i})
            i += 6
            continue
        i += 1
    # dissolves: sustained medium deltas
    run = 0
    for i in range(1, n):
        if 0.08 < hd[i] < 0.35 and mo[i] > 4:
            run += 1
        else:
            if 4 <= run <= 14:
                events.append({"type": "dissolve_or_whip", "a": i - run, "b": i - 1})
                cuts.append(i - run // 2)
            run = 0
    cuts = sorted(set([0] + cuts + [n]))
    cuts = [c for k, c in enumerate(cuts) if k == 0 or c - cuts[k - 1] >= 8 or c == n]
    shots = []
    for k in range(len(cuts) - 1):
        a, b = cuts[k], cuts[k + 1] - 1
        if b < a:
            continue
        seg = mo[a + 1:b + 1] if b > a else np.array([0])
        shots.append({"shot": f"s{len(shots) + 1:02d}", "a": int(a), "b": int(b), "t0": round(a / fps, 3),
                      "t1": round((b + 1) / fps, 3), "frames": int(b - a + 1),
                      "held_pct": round(float((seg < 0.6).mean() * 100), 1),
                      "mean_motion": round(float(seg.mean()), 2), "mean_luma": round(float(lm[a:b + 1].mean()), 3)})
    return shots, sorted(events, key=lambda e: e["a"])


def sheet(paths, labels, out: Path, cols=10, tw=108, th=192):
    rows = (len(paths) + cols - 1) // cols
    S = Image.new("RGB", (cols * tw, rows * (th + 18)), (20, 20, 24))
    d = ImageDraw.Draw(S)
    ft = font(12)
    for k, (p, lab) in enumerate(zip(paths, labels)):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.BILINEAR)
        x, y = (k % cols) * tw, (k // cols) * (th + 18)
        S.paste(im, (x, y))
        d.text((x + 3, y + th + 2), lab, fill=(255, 230, 120), font=ft)
    out.parent.mkdir(parents=True, exist_ok=True)
    S.save(out, quality=85)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--videos-dir", default=str(MEDIA / "original-videos"))
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    src = yaml.safe_load((ROOT / "sources" / "sources.yaml").read_text(encoding="utf-8"))["videos"]
    only = set(a.only.split(",")) if a.only else None
    index = []
    for v in src:
        vid = v["id"]
        path = Path(a.videos_dir) / v["original_filename"]
        if only and vid not in only:
            continue
        if not path.exists():
            print(f"[skip] {vid}: {path} not found (originals are git-ignored; copy them into {a.videos_dir})")
            continue
        meta = {**v, **probe(path)}
        (ROOT / "sources" / "source-metadata").mkdir(parents=True, exist_ok=True)
        (ROOT / "sources" / "source-metadata" / f"{vid}.json").write_text(json.dumps(meta, indent=2))
        fdir = MEDIA / "frames" / vid
        extract_frames(path, fdir, vid, a.force)
        frames = sorted(fdir.glob(f"{vid}_f*.jpg"))
        rows = measure(path)
        if len(rows) != len(frames):
            print(f"[warn] {vid}: {len(rows)} measured vs {len(frames)} extracted frames")
        fps = meta["fps"]
        for r in rows:
            r["t"] = round(r["frame"] / fps, 4)
        (ROOT / "metadata" / "frames").mkdir(parents=True, exist_ok=True)
        with open(ROOT / "metadata" / "frames" / f"{vid}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["frame", "t", "mean_luma", "std_luma", "p2", "p98", "sat", "dom_hue", "motion", "hist_delta"])
            w.writeheader(); w.writerows(rows)
        shots, events = detect_shots(rows, fps)
        (ROOT / "metadata" / "shots").mkdir(parents=True, exist_ok=True)
        (ROOT / "metadata" / "shots" / f"{vid}.json").write_text(json.dumps({"video": vid, "fps": fps, "shots": shots, "events": events}, indent=2))
        cs = MEDIA / "contact-sheets" / vid
        for s0 in range(0, len(frames), 60):
            out = cs / f"{vid}_sheet_{s0:05d}-{min(s0 + 59, len(frames) - 1):05d}.jpg"
            if out.exists() and not a.force:
                continue
            idx = range(s0, min(s0 + 60, len(frames)))
            sheet([frames[i] for i in idx], [f"{i} {i / fps:.2f}s" for i in idx], out)
        for s in shots:
            out = cs / "shots" / f"{vid}_{s['shot']}_{s['a']:05d}-{s['b']:05d}.jpg"
            if out.exists() and not a.force:
                continue
            k = 12 if s["frames"] >= 12 else s["frames"]
            idx = sorted(set(int(round(x)) for x in np.linspace(s["a"], s["b"], k)))
            sheet([frames[i] for i in idx], [f"{i} {i / fps:.2f}s" for i in idx], out, cols=6, tw=180, th=320)
        index.append({"id": vid, "title": v["title"], "duration_s": round(meta["duration_s"], 3), "fps": fps,
                      "width": meta["width"], "height": meta["height"], "frames": len(frames), "shots": len(shots),
                      "integrated_lufs": (meta["audio"] or {}).get("integrated_lufs"),
                      "frame_path": f"media/frames/{vid}/{vid}_f{{frame:05d}}.jpg"})
        print(f"[ok] {vid}: {len(frames)} frames, {len(shots)} shots, {len(events)} events")
    if not only:
        (ROOT / "metadata" / "video-index.json").write_text(json.dumps(index, indent=2))


if __name__ == "__main__":
    sys.exit(main())
