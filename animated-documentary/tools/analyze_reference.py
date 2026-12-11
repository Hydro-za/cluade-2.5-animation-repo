"""Analyse a reference video: cuts, shot lengths, transitions, palettes, outline width,
camera moves and motion energy. Writes <out>/analysis.json, <out>/ANALYSIS.md,
<out>/frames/shotNN.jpg (mid frame of every shot) and <out>/contact.jpg.

usage: python tools/analyze_reference.py video.mp4 reference/
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

SMALL_W = 192  # analysis width; height follows aspect


def probe(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(path)])
    j = json.loads(out)
    s = j["streams"][0]
    num, den = map(int, s["r_frame_rate"].split("/"))
    return s["width"], s["height"], num / den, float(j["format"]["duration"])


def read_frames(path, w, h):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def full_frame(path, t, w, h):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(path), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.uint8).reshape(h, w, 3)


def hist(f):
    q = (f // 32).astype(np.int32)
    idx = q[..., 0] * 64 + q[..., 1] * 8 + q[..., 2]
    hgm = np.bincount(idx.ravel(), minlength=512).astype(np.float32)
    return hgm / hgm.sum()


def detect_cuts(frames):
    """Hard cut: big histogram jump in one frame. Dissolve: moderate jumps over 3-20 frames
    whose start/end histograms differ a lot. Returns list of (start_frame, kind, length)."""
    H = np.array([hist(f) for f in frames])
    d = np.abs(np.diff(H, axis=0)).sum(1)  # 0..2
    luma = frames.mean(axis=(1, 2, 3))
    cuts = []
    i = 0
    n = len(d)
    while i < n:
        if d[i] > 0.5:
            cuts.append((i + 1, "cut", 1)); i += 2; continue
        if d[i] > 0.06:  # possible gradual transition
            j = i
            while j < n and d[j] > 0.03 and j - i < 40:
                j += 1
            span = j - i
            total = np.abs(H[min(j, n)] - H[i]).sum()
            if span >= 3 and total > 0.6:
                dip = luma[i:j + 1].min() < 0.35 * min(luma[i], luma[min(j, n)])
                cuts.append(((i + j) // 2 + 1, "dip" if dip else "dissolve", span))
                i = j + 1; continue
        i += 1
    # A run of cuts <=3 frames apart is one flash transition (cut to white/black, fade in), not tiny shots.
    merged = []
    for c in cuts:
        if merged and c[0] - merged[-1][0] <= 3:
            s = merged[-1][0]
            bright = luma[s:c[0] + 1].max() > 1.25 * luma[max(0, s - 2)]
            merged[-1] = (c[0], "flash-white" if bright else "flash", c[0] - s + 1)
        else:
            merged.append(c)
    return merged, d


def kmeans_palette(img, k=6, iters=12, seed=0):
    px = img.reshape(-1, 3).astype(np.float32)
    rng = np.random.default_rng(seed)
    px = px[rng.choice(len(px), min(len(px), 20000), replace=False)]
    c = px[rng.choice(len(px), k, replace=False)]
    for _ in range(iters):
        lab = ((px[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        c = np.array([px[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(k)])
    counts = np.bincount(lab, minlength=k) / len(lab)
    order = counts.argsort()[::-1]
    return [{"hex": "#%02x%02x%02x" % tuple(int(v) for v in c[o]), "share": round(float(counts[o]), 3)} for o in order]


def outline_width(img):
    """Mode of short dark run lengths (horizontal+vertical) = typical ink stroke width in px."""
    luma = img.astype(np.float32) @ [0.299, 0.587, 0.114]
    dark = luma < 70
    runs = []
    for m in (dark, dark.T):
        for row in m[::3]:
            r = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
            s, e = np.where(r == 1)[0], np.where(r == -1)[0]
            L = e - s
            runs.extend(L[(L >= 2) & (L <= 20)].tolist())
    if not runs:
        return None
    b = np.bincount(runs)
    return int(b.argmax())


def phase_shift(a, b):
    A = np.fft.fft2(a); B = np.fft.fft2(b)
    R = A * np.conj(B); R /= np.abs(R) + 1e-9
    r = np.abs(np.fft.ifft2(R))
    y, x = np.unravel_index(r.argmax(), r.shape)
    h, w = a.shape
    if y > h // 2: y -= h
    if x > w // 2: x -= w
    return x, y


def zoom_between(a, b):
    """Best scale s so that b ~= a scaled by s about the centre (coarse search)."""
    h, w = a.shape
    best, bs = 1e18, 1.0
    for s in np.linspace(0.85, 1.18, 34):
        im = Image.fromarray(a.astype(np.uint8)).resize((max(1, int(w * s)), max(1, int(h * s))), Image.BILINEAR)
        arr = np.asarray(im, np.float32)
        H2, W2 = arr.shape
        if s >= 1:
            y0, x0 = (H2 - h) // 2, (W2 - w) // 2
            crop, ref = arr[y0:y0 + h, x0:x0 + w], b
        else:
            y0, x0 = (h - H2) // 2, (w - W2) // 2
            crop, ref = arr, b[y0:y0 + H2, x0:x0 + W2]
        e = np.abs(crop - ref).mean()
        if e < best:
            best, bs = e, s
    return float(bs)


def main(video, out):
    out = Path(out); (out / "frames").mkdir(parents=True, exist_ok=True)
    W, Hh, fps, dur = probe(video)
    sw = SMALL_W; sh = int(round(Hh * sw / W / 2) * 2)
    frames = read_frames(video, sw, sh)
    n = len(frames)
    cuts, d = detect_cuts(frames)
    bounds = [0] + [c[0] for c in cuts] + [n]
    gray = frames.astype(np.float32).mean(-1)
    motion = np.concatenate([[0], np.abs(np.diff(gray, axis=0)).mean((1, 2))])
    shots = []
    for i in range(len(bounds) - 1):
        a, b = bounds[i], bounds[i + 1]
        if b - a < 2:
            continue
        mid = (a + b) // 2
        img = full_frame(video, mid / fps, W, Hh)
        Image.fromarray(img).save(out / "frames" / f"shot{len(shots):02d}.jpg", quality=88)
        g0, g1 = gray[a + 1], gray[b - 2] if b - 2 > a + 1 else gray[a + 1]
        dx, dy = phase_shift(g1, g0)
        z = zoom_between(g0, g1) if b - a > 6 else 1.0
        m = motion[a + 1:b]
        still = int((m < 0.15).sum())
        shots.append({
            "index": len(shots), "start_frame": int(a), "end_frame": int(b), "start_s": round(a / fps, 2),
            "length_s": round((b - a) / fps, 2),
            "transition_in": "start" if i == 0 else cuts[i - 1][1],
            "camera": {"pan_px_full": [round(dx * W / sw), round(dy * W / sw)], "zoom": round(z, 3),
                       "move": classify_move(dx * W / sw, dy * W / sw, z)},
            "motion_energy_mean": round(float(m.mean()), 3), "near_still_frames": still,
            "palette": kmeans_palette(img[::4, ::4]), "outline_px": outline_width(img),
        })
    lengths = [s["length_s"] for s in shots]
    tr = {}
    for c in cuts:
        tr[c[1]] = tr.get(c[1], 0) + 1
    summary = {
        "video": str(video), "width": W, "height": Hh, "fps": fps, "duration_s": round(dur, 2), "frames": n,
        "shots": len(shots), "shot_len_mean_s": round(float(np.mean(lengths)), 2),
        "shot_len_median_s": round(float(np.median(lengths)), 2),
        "shot_len_min_s": min(lengths), "shot_len_max_s": max(lengths), "transitions": tr,
        "outline_px_median": float(np.median([s["outline_px"] for s in shots if s["outline_px"]])),
        "frozen_frames_total": int((motion[1:] < 0.15).sum()),
    }
    json.dump({"summary": summary, "shots": shots}, open(out / "analysis.json", "w"), indent=1)
    write_md(out, summary, shots)
    contact(out, len(shots))
    print(json.dumps(summary, indent=1))


def classify_move(dx, dy, z):
    parts = []
    if z > 1.02: parts.append(f"push-in x{z:.2f}")
    elif z < 0.98: parts.append(f"pull-out x{z:.2f}")
    if abs(dx) > 20: parts.append(f"pan {'right' if dx < 0 else 'left'} {abs(dx):.0f}px")
    if abs(dy) > 20: parts.append(f"tilt {'down' if dy < 0 else 'up'} {abs(dy):.0f}px")
    return ", ".join(parts) or "hold"


def write_md(out, s, shots):
    L = [f"# Reference analysis: `{Path(s['video']).name}`", "",
         f"{s['width']}x{s['height']} @ {s['fps']:.0f} fps, {s['duration_s']} s, {s['shots']} shots.",
         f"Shot length mean {s['shot_len_mean_s']} s, median {s['shot_len_median_s']} s, range {s['shot_len_min_s']}-{s['shot_len_max_s']} s.",
         f"Transitions: {s['transitions']}. Median outline width {s['outline_px_median']} px at this resolution.",
         f"Near-still frames (mean abs diff < 0.15): {s['frozen_frames_total']} of {s['frames']}.", "",
         "| # | start s | len s | in | camera | motion | outline px | palette |", "|---|---|---|---|---|---|---|---|"]
    for sh in shots:
        pal = " ".join(p["hex"] for p in sh["palette"][:5])
        L.append(f"| {sh['index']} | {sh['start_s']} | {sh['length_s']} | {sh['transition_in']} | {sh['camera']['move']} | "
                 f"{sh['motion_energy_mean']} | {sh['outline_px']} | {pal} |")
    (out / "ANALYSIS.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def contact(out, n, cols=8):
    ims = [Image.open(out / "frames" / f"shot{i:02d}.jpg") for i in range(n)]
    w = 240; h = int(ims[0].height * w / ims[0].width)
    rows = (n + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), "black")
    for i, im in enumerate(ims):
        sheet.paste(im.resize((w, h)), ((i % cols) * w, (i // cols) * h))
    sheet.save(out / "contact.jpg", quality=85)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
