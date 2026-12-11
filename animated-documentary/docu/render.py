"""Render a storyboard.

  python -m docu.render SB.json stills  [--at mid|"f1,f2,.."] [--out DIR] [--scale 0.5]   # stills + contact sheet
  python -m docu.render SB.json previews [--scenes s01,s02] [--scale 0.5]                 # one low-res MP4 per scene
  python -m docu.render SB.json video [--frames A-B] [--out out/picture.mp4] [-j N]        # silent picture, near-lossless

Frames are pure functions of f, so a process pool renders them out of order and the parent streams them in order
to ffmpeg's stdin (raw RGBA; no intermediate PNGs). The video intermediate is x264 CRF 10; finish.py does the
single delivery encode (CRF 17) when it adds the audio.
"""
import argparse, json, os, subprocess, sys, time
from multiprocessing import get_context
from pathlib import Path
import numpy as np
import skia
from PIL import Image

from .frame import Renderer

_R = None


def _init(sb, scale):
    global _R
    _R = Renderer(sb, scale)


def _frame(f):
    return f, _R.render(f).tobytes()


def contact_sheet(paths, labels, out, cols=4, w=480):
    ims = [Image.open(p).convert("RGB") for p in paths]
    h = int(ims[0].height * w / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 26)), (20, 14, 18))
    from PIL import ImageDraw
    d = ImageDraw.Draw(sheet)
    for i, (im, lb) in enumerate(zip(ims, labels)):
        x, y = (i % cols) * w, (i // cols) * (h + 26)
        sheet.paste(im.resize((w, h)), (x, y + 26))
        d.text((x + 6, y + 6), lb, fill=(240, 230, 210))
    sheet.save(out, quality=88)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("storyboard"); ap.add_argument("mode", choices=["stills", "previews", "video"])
    ap.add_argument("--at", default="mid"); ap.add_argument("--out"); ap.add_argument("--scale", type=float)
    ap.add_argument("--scenes"); ap.add_argument("--frames"); ap.add_argument("-j", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--crf", type=int, default=10)
    a = ap.parse_args()
    root = Path(a.storyboard).parent
    R = Renderer(a.storyboard, a.scale or (0.5 if a.mode != "video" else 1.0))
    sb = R.sb
    if a.mode == "stills":
        out = Path(a.out or root / "out" / "stills"); out.mkdir(parents=True, exist_ok=True)
        if a.at == "mid":
            fl = []
            for i in range(len(sb.scenes)):
                f0, f1 = sb.scene_frames(i)
                fl += [(f0 + 2, f"{sb.scenes[i]['id']} in"), ((f0 + f1) // 2, f"{sb.scenes[i]['id']} mid"), (max(f0, f1 - 3), f"{sb.scenes[i]['id']} end")]
        else:
            fl = [(int(x), f"f{x}") for x in a.at.split(",")]
        paths = []
        for f, lb in fl:
            p = out / f"f{f:05d}.png"
            Image.fromarray(R.render(f)[..., :3]).save(p)
            paths.append(p)
        sheet = contact_sheet(paths, [f"{lb}  f{f} {f / sb.fps:.2f}s" for f, lb in fl], out / "contact_sheet.jpg", cols=6 if a.at == "mid" else 4)
        print(f"{len(paths)} stills -> {sheet}")
        return
    if a.mode == "previews":
        out = Path(a.out or root / "out" / "previews"); out.mkdir(parents=True, exist_ok=True)
        want = set(a.scenes.split(",")) if a.scenes else None
        for i, s in enumerate(sb.scenes):
            if want and s["id"] not in want:
                continue
            f0, f1 = sb.scene_frames(i)
            run(a.storyboard, R.scale, range(f0, f1), out / f"{s['id']}.mp4", sb.fps, R.W, R.H, a.j, 20)
        return
    frames = range(sb.frames)
    if a.frames:
        x, y = a.frames.split("-"); frames = range(int(x), int(y) + 1)
    out = Path(a.out or root / "out" / "picture.mp4"); out.parent.mkdir(parents=True, exist_ok=True)
    run(a.storyboard, R.scale, frames, out, sb.fps, R.W, R.H, a.j, a.crf)
    (out.parent / "manifest.json").write_text(json.dumps(R.manifest(), indent=1))


def run(sbpath, scale, frames, out, fps, W, H, jobs, crf):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast" if crf <= 12 else "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", str(out)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time(); n = len(frames)
    ctx = get_context("spawn")
    with ctx.Pool(jobs, initializer=_init, initargs=(sbpath, scale)) as pool:
        for k, (f, buf) in enumerate(pool.imap(_frame, frames, chunksize=4)):
            ff.stdin.write(buf)
            if k % 150 == 0 or k == n - 1:
                el = time.time() - t0
                print(f"  {out.name}: frame {k + 1}/{n}  {el:.0f}s elapsed, eta {el / (k + 1) * (n - k - 1):.0f}s", flush=True)
    ff.stdin.close(); ff.wait()
    if ff.returncode:
        sys.exit(f"ffmpeg failed ({ff.returncode})")
    print(f"wrote {out} ({n} frames, {time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
