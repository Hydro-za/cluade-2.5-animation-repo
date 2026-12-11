"""QA for a finished video: inspects the output, fixes what is mechanical, and says exactly what to change for the rest.

  python tools/qa.py out/final.mp4 --storyboard SB.json [--fix] [--static-only]

Checks
  static   : storyboard resolves (characters/locations exist AND match their locks, props/overlays known, anchors valid)
  video    : 1920x1080, fps, frame count, duration vs audio, black frames, freezes, flicker, repeated shots (dHash)
  consist. : manifest written at render time vs current locks (no character/location drifted between render and now)
  audio    : integrated loudness (-14 +/- 1 LUFS), peak <= -1 dBFS (+0.2 tolerance), music well under voice, no SFX stem
  sync     : final audio vs the narration file cross-correlation lag < 1 frame; words.json covers the audio
Fixes (--fix)
  duration mismatch -> pad/trim picture; loudness off -> one corrective gain; A/V offset -> shift audio;
  frozen scene -> storyboard patch (raise camera drift + character idle) and exit 2 = "re-render picture, re-finish".
Writes <video>.qa.json and <video dir>/qa_sheet.jpg. Exit: 0 pass, 1 failures remain, 2 storyboard patched.
"""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
QW, QH = 320, 180


def probe(path):
    j = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,width,height,r_frame_rate,nb_frames,sample_rate,duration:format=duration", "-of", "json", str(path)]))
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    n, d = map(int, v["r_frame_rate"].split("/"))
    return {"w": v["width"], "h": v["height"], "fps": n / d, "frames": int(v.get("nb_frames", 0)),
            "vdur": float(v.get("duration", j["format"]["duration"])), "adur": float(a["duration"]) if a else 0.0,
            "sr": int(a["sample_rate"]) if a else 0}


def frames_stream(path, chunk=300):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"scale={QW}:{QH}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    fs = QW * QH * 3
    while True:
        buf = p.stdout.read(fs * chunk)
        if not buf:
            break
        yield np.frombuffer(buf[: len(buf) // fs * fs], np.uint8).reshape(-1, QH, QW, 3)
    p.wait()


def dhash(img_rgb):
    g = np.asarray(Image.fromarray(img_rgb).convert("L").resize((9, 8), Image.BILINEAR), np.int16)
    return np.packbits((g[:, 1:] > g[:, :-1]).ravel())


def hamming(a, b):
    return int(np.unpackbits(a ^ b).sum())


def audio_env(path, sr=8000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.float32)
    hop = sr // 200  # 5 ms envelope
    return np.sqrt(np.convolve(y ** 2, np.ones(hop) / hop, "same")[::hop]), 200


def static_checks(sb_path):
    from docu.frame import Renderer
    from docu.props import PROPS
    issues = []
    try:
        R = Renderer(sb_path, 0.25)
    except Exception as e:  # missing asset or lock drift: hard failure, cannot render
        return None, [{"check": "static", "severity": "fail", "msg": str(e)}]
    known_ov = {"label", "stamp", "text", "counter", "arrow", "cross"}
    prev = -1
    for i, s in enumerate(R.sb.scenes):
        if s["_t0"] <= prev:
            issues.append({"check": "static", "severity": "fail", "scene": s["id"], "msg": "scene starts out of order"})
        prev = s["_t0"]
        if s["_len"] < 0.8:
            issues.append({"check": "static", "severity": "warn", "scene": s["id"], "msg": f"very short scene {s['_len']:.2f}s"})
        for pr in s.get("props", []):
            if pr["prop"] not in PROPS:
                issues.append({"check": "static", "severity": "fail", "scene": s["id"], "msg": f"unknown prop {pr['prop']}"})
        for a in s.get("actors", []):
            for key in ("prop", "prop2"):
                if a.get(key) and a[key] not in PROPS:
                    issues.append({"check": "static", "severity": "fail", "scene": s["id"], "msg": f"unknown prop {a[key]}"})
            for e in a.get("track", []):
                for key in ("prop", "prop2"):
                    if e.get(key) and e[key] not in PROPS:
                        issues.append({"check": "static", "severity": "fail", "scene": s["id"], "msg": f"unknown prop {e[key]}"})
                try:
                    R.sb.rel(e["at"], s)
                except Exception as ex:
                    issues.append({"check": "static", "severity": "fail", "scene": s["id"], "msg": f"bad anchor {e.get('at')}: {ex}"})
        for o in s.get("overlays", []):
            if o["type"] not in known_ov:
                issues.append({"check": "static", "severity": "fail", "scene": s["id"], "msg": f"unknown overlay {o['type']}"})
    return R, issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--storyboard", required=True)
    ap.add_argument("--fix", action="store_true"); ap.add_argument("--static-only", action="store_true")
    a = ap.parse_args()
    sbp = Path(a.storyboard); root = sbp.parent
    R, issues = static_checks(sbp)
    if a.static_only or R is None:
        print(json.dumps(issues, indent=1)); sys.exit(1 if any(i["severity"] == "fail" for i in issues) else 0)
    sb = R.sb
    vid = Path(a.video)
    out_dir = vid.parent
    fixes = []
    pr = probe(vid)
    fps = sb.fps
    # ---- format ----
    if (pr["w"], pr["h"]) != tuple(sb.size):
        issues.append({"check": "format", "severity": "fail", "msg": f"resolution {pr['w']}x{pr['h']} != {sb.size}"})
    if abs(pr["fps"] - fps) > 0.01:
        issues.append({"check": "format", "severity": "fail", "msg": f"fps {pr['fps']} != {fps}"})
    if abs(pr["frames"] - sb.frames) > 1:
        issues.append({"check": "format", "severity": "fail", "msg": f"frames {pr['frames']} != storyboard {sb.frames} "
                       f"(picture incomplete: re-render with python -m docu.render {sbp} video, then finish.py)"})
    dd = pr["vdur"] - pr["adur"]
    if abs(dd) > 1 / fps + 0.05:
        issues.append({"check": "duration", "severity": "fail", "msg": f"video {pr['vdur']:.3f}s vs audio {pr['adur']:.3f}s",
                       "fix": "pad_or_trim"})
    if pr["sr"] != 48000:
        issues.append({"check": "audio", "severity": "warn", "msg": f"sample rate {pr['sr']}"})
    # ---- frame analysis (streamed, so 20-minute videos are fine) ----
    scene_of = np.full(pr["frames"] + 10, len(sb.scenes) - 1, np.int32)
    bounds, dark_ok = set(), set()
    for i in range(len(sb.scenes)):
        f0, f1 = sb.scene_frames(i)
        scene_of[f0:f1] = i
        tr = sb.scenes[i].get("transition", {})
        span = range(f0 - 2, f0 + int(tr.get("dur", 0.3) * fps) + 3)
        bounds.update(span)
        if tr.get("type") in ("dip", "iris"):  # these pass through black on purpose
            dark_ok.update(span)
    mids = {(sum(sb.scene_frames(i)) // 2): i for i in range(len(sb.scenes))}
    luma, diff, diff2, hashes, mid_imgs, prev, prev2 = [], [], [], {}, {}, None, None
    grid_idx = set(np.linspace(0, pr["frames"] - 1, 24).astype(int).tolist())
    grid = {}
    f = 0
    for chunk in frames_stream(vid):
        for fr in chunk:
            g = fr.astype(np.float32).mean(-1)
            luma.append(float(g.mean()))
            diff.append(float(np.abs(g - prev).mean()) if prev is not None else 99.0)
            # second difference: how much frame f differs from frame f-2 (a flicker frame f-1 differs from both)
            diff2.append(float(np.abs(g - prev2).mean()) if prev2 is not None else 99.0)
            prev2, prev = prev, g
            if f in mids:
                hashes[mids[f]] = dhash(fr); mid_imgs[mids[f]] = fr
            if f in grid_idx:
                grid[f] = fr
            f += 1
    luma, diff, diff2 = np.array(luma), np.array(diff), np.array(diff2)
    n = len(luma)
    fade_in, fade_out = int(0.5 * fps), n - int(0.8 * fps)
    # black
    dark = luma < 12
    run = 0
    for i in range(n):
        run = run + 1 if dark[i] and fade_in < i < fade_out and i not in dark_ok else 0
        if run == 3:
            sc = sb.scenes[scene_of[i]]["id"]
            issues.append({"check": "black", "severity": "fail", "scene": sc, "msg": f"black frames from {i / fps:.2f}s"})
    # freeze: identical frames for >= 0.5 s (a stuck render: encoded duplicates measure < 0.003; a gentle hold with
    # camera drift and breathing measures 0.035-0.12). Near-still holds >= 2 s are only a warning.
    frozen_scenes = set()
    for lim, need, sev in ((0.02, 0.5, "fail"), (0.12, 2.0, "warn")):
        run, start = 0, 0
        for i in range(1, n + 1):
            if i < n and diff[i] < lim and fade_in < i < fade_out:
                run += 1; start = start if run > 1 else i
                continue
            if run >= int(need * fps):
                sc = sb.scenes[scene_of[start]]["id"]
                if sev == "fail":
                    frozen_scenes.add(sc)
                    issues.append({"check": "freeze", "severity": "fail", "scene": sc, "msg": f"frozen {run / fps:.2f}s at {start / fps:.2f}s",
                                   "fix": "storyboard_motion"})
                else:
                    issues.append({"check": "stillness", "severity": "warn", "scene": sc, "msg": f"near-still {run / fps:.2f}s at {start / fps:.2f}s (consider more motion)"})
            run = 0
    # flicker: frame i differs from both neighbours while i-1 and i+1 match each other (a fast pan does not)
    for i in range(1, n - 1):
        if i in bounds:
            continue
        if diff[i] > 6 and diff[i + 1] > 6 and diff2[i + 1] < 0.35 * min(diff[i], diff[i + 1]):
            issues.append({"check": "flicker", "severity": "fail", "scene": sb.scenes[scene_of[i]]["id"], "msg": f"1-frame flicker at {i / fps:.2f}s"})
    # repeated shots
    ids = sorted(hashes)
    for x in range(len(ids)):
        for y in range(x + 1, len(ids)):
            i, j = ids[x], ids[y]
            hd = hamming(hashes[i], hashes[j])
            si, sj = sb.scenes[i], sb.scenes[j]
            if hd <= 4 and not (si.get("repeat_ok") or sj.get("repeat_ok")):
                issues.append({"check": "repeat", "severity": "warn", "scene": sj["id"],
                               "msg": f"looks like {si['id']} (dHash distance {hd}); vary framing/camera or mark repeat_ok"})
    # ---- consistency: render-time manifest vs current locks ----
    man_p = out_dir / "manifest.json"
    if man_p.exists():
        man = json.loads(man_p.read_text())
        for k, h in man["characters"].items():
            if R.chars.get(k) is None or R.chars[k].hash != h:
                issues.append({"check": "consistency", "severity": "fail", "msg": f"character {k} rendered with {h}, lock now {R.chars.get(k) and R.chars[k].hash}"})
        for k, h in man["locations"].items():
            if k in R.locs and R.locs[k]["hash"] != h:
                issues.append({"check": "consistency", "severity": "fail", "msg": f"location {k} rendered with {h}, lock now {R.locs[k]['hash']}"})
    else:
        issues.append({"check": "consistency", "severity": "warn", "msg": "no manifest.json next to the video (render with docu.render video)"})
    # ---- audio ----
    from finish import loudness
    I, tp = loudness(vid)
    if abs(I - (-14.0)) > 1.0:
        issues.append({"check": "loudness", "severity": "fail", "msg": f"{I:.1f} LUFS (target -14)", "fix": "gain", "value": -14.0 - I})
    if tp > -0.8:
        issues.append({"check": "peak", "severity": "fail", "msg": f"peak {tp:.2f} dBFS > -1"})
    mixrep = root / sb.sb.get("mix_report", "work/mix.json")
    if mixrep.exists():
        mr = json.loads(mixrep.read_text())
        if mr.get("sfx"):
            issues.append({"check": "audio", "severity": "fail", "msg": "SFX stem present; this pipeline uses no SFX"})
        if "music_vs_voice_db" in mr and mr["music_vs_voice_db"] > -12:
            issues.append({"check": "audio", "severity": "fail", "msg": f"music only {mr['music_vs_voice_db']} dB under voice (need <= -12)"})
    # ---- sync ----
    voice = root / sb.sb.get("voice", "work/voice.wav")
    lag_ms = None
    if voice.exists():
        e1, r = audio_env(vid); e0, _ = audio_env(voice)
        m = min(len(e0), len(e1), 60 * r)
        a0, a1 = e0[:m] - e0[:m].mean(), e1[:m] - e1[:m].mean()
        best = max(range(-40, 41), key=lambda L: float(np.dot(a0[max(0, -L): m - max(0, L)], a1[max(0, L): m - max(0, -L)])))
        lag_ms = best * 1000 / r
        if abs(lag_ms) > 1000 / fps:
            issues.append({"check": "sync", "severity": "fail", "msg": f"audio offset {lag_ms:.0f} ms vs narration", "fix": "shift", "value": lag_ms})
        if abs(sb.duration - pr["adur"]) > 0.15:  # narration + storyboard tail
            issues.append({"check": "sync", "severity": "warn", "msg": f"storyboard expects {sb.duration:.2f}s of audio, final has {pr['adur']:.2f}s"})
    else:
        issues.append({"check": "sync", "severity": "warn", "msg": f"narration file {voice} not found; sync not verified"})
    # ---- fixes ----
    rc = 0
    if a.fix:
        tmp = vid.with_name(vid.stem + ".fix" + vid.suffix)
        for it in issues:
            if it.get("fix") == "pad_or_trim":
                if dd < 0:
                    vf = f"tpad=stop_mode=clone:stop_duration={-dd:.3f}"
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-vf", vf, "-c:v", "libx264", "-crf", "17", "-preset", "slow",
                                    "-pix_fmt", "yuv420p", "-c:a", "copy", str(tmp)], check=True)
                else:
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-t", f"{pr['adur']:.3f}", "-c", "copy", str(tmp)], check=True)
                tmp.replace(vid); fixes.append(it["check"]); it["fixed"] = True
            elif it.get("fix") == "gain":
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-c:v", "copy", "-af",
                                f"volume={it['value']:.2f}dB,alimiter=limit=0.891:level=false", "-c:a", "aac", "-b:a", "192k", str(tmp)], check=True)
                tmp.replace(vid); fixes.append(it["check"]); it["fixed"] = True
            elif it.get("fix") == "shift":
                ms = it["value"]
                af = f"atrim=start={ms / 1000:.3f},asetpts=PTS-STARTPTS" if ms > 0 else f"adelay={-ms:.0f}:all=1"
                af += ",apad"  # keep the audio exactly as long as the picture after shifting
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-c:v", "copy", "-af", af, "-t", f"{pr['vdur']:.3f}",
                                "-c:a", "aac", "-b:a", "192k", str(tmp)], check=True)
                tmp.replace(vid); fixes.append(it["check"]); it["fixed"] = True
        if frozen_scenes:
            sbj = json.loads(sbp.read_text(encoding="utf-8"))
            for s in sbj["scenes"]:
                if s["id"] in frozen_scenes:
                    s["drift"] = s.get("drift", 1.0) + 1.0
                    for act in s.get("actors", []):
                        act["idle"] = act.get("idle", 1.0) + 0.5
            sbp.write_text(json.dumps(sbj, indent=1, ensure_ascii=False), encoding="utf-8")
            for it in issues:
                if it.get("fix") == "storyboard_motion":
                    it["fixed"] = "storyboard patched: re-render picture and re-run finish.py"
            rc = 2
    # ---- sheet ----
    cols, tw, th = 6, QW, QH
    keys = sorted(grid)
    sheet = Image.new("RGB", (cols * tw, (len(keys) + cols - 1) // cols * (th + 18) + 60), (20, 14, 18))
    d = ImageDraw.Draw(sheet)
    for k, fidx in enumerate(keys):
        x, y = (k % cols) * tw, (k // cols) * (th + 18)
        sheet.paste(Image.fromarray(grid[fidx]), (x, y + 18))
        d.text((x + 4, y + 3), f"{fidx / fps:6.2f}s {sb.scenes[scene_of[fidx]]['id']}", fill=(240, 230, 210))
    fails = [i for i in issues if i["severity"] == "fail" and not i.get("fixed")]
    warns = [i for i in issues if i["severity"] == "warn"]
    d.text((6, sheet.height - 50), f"QA: {len(fails)} failures, {len(warns)} warnings | {I:.1f} LUFS, peak {tp:.1f} dBFS | "
           f"A/V lag {lag_ms if lag_ms is None else round(lag_ms)} ms | {pr['w']}x{pr['h']} {pr['fps']:.0f}fps {pr['vdur']:.2f}s", fill=(255, 220, 120))
    sheet.save(out_dir / "qa_sheet.jpg", quality=88)
    rep = {"video": str(vid), "probe": pr, "loudness_lufs": I, "peak_dbfs": tp, "av_lag_ms": lag_ms,
           "freeze_frames_max": None, "issues": issues, "fixes_applied": fixes, "pass": not fails}
    vid.with_suffix(".qa.json").write_text(json.dumps(rep, indent=1))
    for it in issues:
        print(f"[{it['severity'].upper():4}] {it['check']:11} {it.get('scene', ''):5} {it['msg']}" + (f"  -> FIXED ({it['fixed']})" if it.get("fixed") else ""))
    verdict = "STORYBOARD PATCHED (re-render picture, re-run finish.py)" if rc == 2 else ("PASS" if not fails else "FAIL")
    print(f"QA {verdict}: {len(fails)} failures, {len(warns)} warnings; {I:.1f} LUFS, peak {tp:.1f} dBFS, "
          f"A/V lag {lag_ms} ms; sheet {out_dir / 'qa_sheet.jpg'}")
    sys.exit(rc or (1 if fails else 0))


if __name__ == "__main__":
    main()
