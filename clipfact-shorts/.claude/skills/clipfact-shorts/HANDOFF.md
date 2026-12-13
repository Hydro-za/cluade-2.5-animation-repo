# HANDOFF: continue in local Claude Code

**2026-12: characters are full 3D now** (`cfb_char.py`, built from character.yaml). The 2D card drawer
(`char_draw.py`) is gone; notes below about cards, ink limbs and turnaround.png are history.


## Goal
ClipFact Shorts (1080x1920, 30fps) must look like the 5 reference Shorts (Rick Clips style): near-white round-headed ink-stroke 2D characters in richly textured, lit, DOF'd 3D sets. The first test render did NOT match; fix that first.

## Layout
- `skill/` (this folder): production skill (cfcommon, cfb_core/env/char, char_draw, build_shot, production-config.yaml). Only Cycles CPU verified; EEVEE untested. Test shot: productions/test-street/shots/t01.json
- `reference-repo/`: analyses of v001-v005 (agent-reports/*, video-analyses/*, tools/ingest.py, sources/). Pixels are git-ignored: put the 5 MP4s in reference-repo/media/original-videos/ and run `python tools/ingest.py` to rebuild frames/contact sheets.

## Status 2026-12-11 (local session, Windows, RTX 2050, Blender 5.3.1)
Done: char_draw redesign; lighting presets + tinted card emission; Khronos PBR Neutral view (AgX greyed white heads);
post_grade (grade, word-by-word captions with yellow keywords); hold timing, no squash, 6 % bob, 2-3 f blinks;
expression presets; walk `build` (bounce grows each step); owner art override (`art:` in character YAML);
world ink via Freestyle (hull ink never rendered; kept as experimental); EEVEE fixes (road z-fight, glass);
voice.py (ElevenLabs timestamps / --estimate), make_short.py (render, grade, dissolves, captions, mix -14 LUFS
-2 dBTP, encode), qc.py (owner checklist), check_env.py, cloud SessionStart hook + setup_linux.sh.
Not done: side-by-side vs reference frames (MP4s not in this repo), cloud setup never run in a real container,
SFX, more kits (castle, bridge), a real ~45 s Short with a real voice.

## Do first (priority order)
1. Redesign char_draw.py per agent-reports/character-artist/report.md (thin ink limbs 0.055W, dot hands, no ears, solid ink-oval eyes 0.28W apart, bean torso, variable ink, near-white head).
2. Lighting: lifted violet blacks (p2 0.09-0.14, darkest ~#2a1829), shadows shift to violet/magenta, vignette 0.28 (corner/centre 0.7-0.8), tight bloom r=1.5% width thr 0.90, lift [0.05,0.03,0.045]. Day fill 1.5/world 1.0 sky #3e7df1 -> #eee6df; golden backlit az 25 el 7, fill #5b4fb0 0.5. Cards need emission floor ~0.35*albedo and tinted by scene light.
3. Write scripts/rendering/post_grade.py (does not exist; config references it), caption overlay (white 66px at 1920h, centre y=0.703, ~3px black stroke, <=3 words, hard swaps).
4. Animation: ones, 3-7f move then 8-30f hold, no squash/stretch, walk bob ~6%, blink 2-3f, lip-sync holds 1-4f.
5. Re-render t01, compare side by side with reference frames, iterate. Ink on world is OFF by default (hull bug fixed, not re-verified).
6. Finish: references/ docs, agents, MASTER_* guides in reference repo, ref_search.py, tests.

## Not saved from subagents (re-run locally if wanted)
animator, technical-director, lighting report.md files; cinematographer; v002/v003 shot breakdowns. Key lighting numbers are above.
Hand-backs also confirmed: v004 26 shots (13 dissolves, 12 moves), v005 29 beat-shots, v001 22 shots.

## Rules
No API keys in git. No third-party pixels in git. Don't claim tests passed unless run. Hardware of the user PC not yet detected.
