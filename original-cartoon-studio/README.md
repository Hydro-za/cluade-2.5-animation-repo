# Original Cartoon Studio

A Blender-based production framework for original vertical (9:16, 1080x1920, 30 fps) 3D cartoon
Shorts, built from the `original-cartoon-studio` skill in `.claude/skills/original-cartoon-studio/`.
It is separate from `clipfact-shorts/` and shares no code with it.

## Layout

| Path | What |
|---|---|
| `.claude/skills/original-cartoon-studio/` | The skill (SKILL.md, references, templates, `scripts/preflight.py`) |
| `studio.py` | Command line: preflight, validate, stills, render, assemble, qa |
| `cartoon_studio/` | Framework. Pure-Python parts run anywhere; Blender parts run via `blender_entry.py` |
| `cartoon_studio/characters/` | Master body and rig (`base_model`, `rigging`), face (`expressions`), wardrobe and cast (`customization`) |
| `cartoon_studio/environments/` | Materials, lighting presets, modular facade kit, set dressing, locations |
| `cartoon_studio/camera/vertical.py` | 9:16 framing by shot size and angle, moves, focus, safe-area checks |
| `cartoon_studio/animation/performance.py` | Layered procedural acting, baked to keys |
| `cartoon_studio/scene_builder.py` | Builds one manifest shot |
| `cartoon_studio/rendering/` | Profiles; per-shot runner with logs, resume and rerender-only-changed |
| `cartoon_studio/editing/ffmpeg.py`, `cartoon_studio/qa/checks.py` | Assembly and delivery QA |
| `assets/characters/*.json` | Cast variants (body type, height, head/limb colour, hair, top, bottom, shoes, accessories) |
| `productions/<id>/` | `manifest.json` (source of truth), PROJECT.md, WORLD_BIBLE.md; `renders/` and `out/` are git-ignored |
| `tests/` | `test_manifests.py` (unit tests); `tests/blender/*.py` (look-dev lineup, pose sheet, set stills) |

## Use

```bash
export BLENDER_PATH=/opt/blender/blender        # or put blender on PATH
python3 studio.py preflight --render-test
python3 studio.py validate productions/prototype_001/manifest.json
python3 studio.py stills   productions/prototype_001/manifest.json --shot shot_001 --frames 0,60 --profile lookdev
python3 studio.py render   productions/prototype_001/manifest.json --profile preview
python3 studio.py assemble productions/prototype_001/manifest.json --profile preview
python3 studio.py qa       productions/prototype_001/manifest.json --profile preview
python3 -m unittest discover -s tests
```

`render` renders each shot in its own Blender process with a log. A shot whose spec, cast looks
and profile are unchanged (hash in `render.json`) and whose frames are all on disk is skipped.
A shot that changed is cleared and rendered again. An interrupted render resumes from the frames
already written. After a code change, use `--force`.

## Render profiles (measured on the cloud dev box: 4-core Xeon, no GPU)

| Profile | Output | Cycles samples | Use |
|---|---|---|---|
| preview | 540x960 (upscaled in assembly, and QA flags it) | 16 + OIDN | animation review, about 18 s/frame |
| lookdev | 1080x1920 | 64 + OIDN | look approval stills |
| final | 1080x1920 | 96 + OIDN, motion blur | delivery |
| final_cpu | 1080x1920 | 6 + OIDN, fewer bounces, no motion blur | delivery on the CPU box, about 1.1 min/frame |

Cycles CPU beat EEVEE on software OpenGL here (27 s vs 35 s per 1080x1920 test frame), so every
profile uses Cycles. On a GPU machine, set `engine` per profile.

## Status

See `STUDIO_AUDIT.md` for systems and gaps. Phases 0-1 are done. Phases 2, 3, 5, 6 and 7 have working first
versions. Phase 4 (story and audio timing) and Phase 8 (subtitles, repair loop) come next.
