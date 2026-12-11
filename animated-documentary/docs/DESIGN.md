# Design and implementation plan

This file records why the engine is built the way it is and the order it was built in.

## 1. Rendering technology: what was compared

| Option | Headless on Win/Linux | Speed (1080p frame) | Scriptable rig | Determinism | Verdict |
|---|---|---|---|---|---|
| Blender Grease Pencil | needs Blender install (not on either test box) | 0.3-2 s (EEVEE) | Python, but GP rigs are hand-authored, clunky to generate from parameters | good | Rejected: heavy dependency, slow iteration, poor fit for parametric characters |
| OpenToonz | GUI-first; batch render of authored scenes only | n/a | no usable API for building rigs from data | good | Rejected: not automatable |
| Krita | GUI app, Python plugin API, animation is raster frame-by-frame | slow | no | fair | Rejected: frame-by-frame painting, not a rig |
| SVG/Canvas in headless Chromium (Playwright) | yes | 30-80 ms + 20-40 ms PNG/JPEG encode + IPC | yes (JS) | good | Workable (the shorts skill uses it), but every frame crosses a browser IPC boundary and gets re-encoded; parallelism means N browsers |
| **skia-python (native Skia)** | yes, `pip install skia-python`, wheels for Win/Linux/macOS | measured **70-190 ms** per 1920x1080 frame on one core (≈33 fps with 11 workers), raw RGBA straight to ffmpeg | yes (Python, same language as tools) | exact | **Chosen** |
| pycairo | yes | similar | yes | exact | Close second; Skia wins on anti-aliasing quality, path ops, blur/image filters and text shaping |

Skia is the same rasteriser Chrome uses, so we get browser-quality vector anti-aliasing without the browser. Frames are pure functions of the frame number, so rendering is embarrassingly parallel: a `multiprocessing` pool renders frames out of order and the parent writes them in order to `ffmpeg -f rawvideo` stdin. No intermediate PNGs, no browser.

Linux note: skia-python's wheel needs `libegl1` (`apt install libegl1`), which was missing on the cloud box. We only use the CPU raster backend.

## 2. Architecture

```
storyboard.json ──► docu.storyboard (resolve word anchors → seconds, caption groups)
characters/*.json ─► docu.character (spec, lock hash, FK cut-out rig, poses, expressions, visemes) + docu.props
locations.json     ─► docu.env (seeded kits, parallax layers, time-of-day grade, cached Pictures)
                     docu.motion (easing, keys, anticipation/overshoot, idle, blink, walk)
                     docu.frame.Renderer.render(f): camera, actors, overlays, transitions, grain, captions ─► RGBA
docu.render (spawn pool → ffmpeg stdin) ─► out/picture.mp4 + manifest.json
work/voice.wav ─► tools/timing.py ─► words.json        tools/mix.py ─► tools/finish.py ─► final.mp4 ─► tools/qa.py --fix
```

Rules baked into the engine:
- **Pure frame → state.** `render_frame(f)` depends only on `f` and locked inputs. Any frame can be rendered alone (stills, previews, resume).
- **Locked identity.** A character spec is canonical JSON; its SHA-256 prefix is its identity. `sheets.py` writes `characters/<id>.lock`; the renderer refuses a spec whose hash differs from its lock (no silent drift between shots). Locations are seeded functions; their lock is the hash of (kit name, seed, params, kit version, kit source code). Character locks also record a hash of the rig code and warn when it changes.
- **Cut-out, never morph.** Parts are rigid shapes on pivots; poses change angles, not outlines. Mouth/eye shapes swap discretely (visemes, blinks) the way cut-out animation does.
- **One ink.** Every shape is filled and stroked with the same plum ink at a width proportional to character scale, matching the reference (~9 px at 1080 px wide, i.e. ~0.0055 of frame height for a full-figure character).

## 3. Implementation plan (build order; each stage tested before the next)

1. Reference analysis tool, run on the reference, results in `reference/`. ✔
2. `docu.draw` (ink primitives, paper grain, vignette, text) + `docu.motion` with an assert self-test.
3. `docu.character`: spec schema, hashing/locks, FK skeleton, 4 views, 10 expressions, 8 visemes, 21 poses (stand, walk, point, present, shrug, arms-up, think, hold). Test: `tools/sheets.py` renders the turnaround/expression/viseme/pose sheet; inspect by eye.
4. `docu.env`: kits (Paris street, Eiffel skyline, hotel salon, office, night street, newspaper insert, title wall) with sky/far/mid/ground/foreground layers and day/golden/dusk/night grades. Test: location sheets.
5. Camera + transitions (in `docu.frame`) + `docu.storyboard` + `docu.frame` + `docu.render`: stills, per-scene previews, full render. Test: stills contact sheet.
6. Audio: `tools/tts.py` (Kokoro fallback), `tools/timing.py` (faster-whisper word timestamps aligned to the script), `tools/music_bed.py` (optional, synthesized, no SFX), `tools/mix.py` (level lock), `tools/finish.py` (one linear gain to −14 LUFS, −1 dBFS limiter, H.264 CRF 17).
7. `tools/qa.py`: video, consistency, audio, sync checks with auto-fixes where a fix is mechanical.
8. Worked example: Victor Lustig opening (research → script → TTS → timing → storyboard → sheets → stills → render → finish → QA).
9. `.claude/skills/animated-documentary/SKILL.md`, docs, agent files. ✔ (stages 2-8 also ✔; tests in `tests/run_tests.py`)

## 4. Skia fast-path rules (measured)
skia-python's CPU raster backend is fast for solid-colour path fills and blits of native-format images
(BGRA, premultiplied). Shaders (gradients), colour filters, blend modes and RGBA/unpremul images fall onto a
generic pipeline at ~100 ns/pixel: one full-frame gradient or filtered layer costs 200-400 ms. The first engine
draft took 2.2 s per frame. What fixed it (now 70-190 ms):
- The time-of-day grade is baked into colours (`draw.graded()` + an lru cache keyed by grade), not applied as a filter.
- Gradients (sky) and glows are rendered once to cached premultiplied BGRA images (`draw.np_image`) and blitted.
- Paper grain + vignette is a black image with per-pixel alpha (same result as a multiply darken).
- Static scenery layers are recorded once per (location, time of day) as `skia.Picture` and replayed.
- Frames are read back with `surface.readPixels` into a numpy buffer (3 ms, versus 128 ms for `toarray`).

## 5. Known limits
- Camera estimates in `analyze_reference.py` come from phase correlation and a coarse zoom search; with characters moving they are approximate (a "move" label, not a measurement).
- Characters are 2D cut-outs: 3/4 and side views are separate part layouts, not a 3D turn. In-between turns are hidden by a cut or a 2-frame squash.
