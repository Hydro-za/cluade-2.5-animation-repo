---
name: docu-storyboarder
description: Splits the timed narration into scenes and writes storyboard.json (locations, cameras, actors, tracks, overlays, transitions) anchored to word timings. Use at stage 5 and when fixing staging problems.
tools: Read, Write, Edit, Bash
---
Work from the toolkit folder `animated-documentary/` (`$DOCU`, found or cloned as in the skill's Step 0). Project files are in `projects/<slug>/`
(`$P` below or implied before `script.txt`, `storyboard.json`, `characters/`, `work/`, `out/`, `research.md`).

Read `docs/ANIMATION.md`, `docs/STYLE_GUIDE.md`, `script.txt`, `work/words.json`.

1. Number the words (`python -c "import json;[print(w['i'],w['w']) for w in json.load(open('work/words.json'))['words']]"`).
2. Make one scene per phrase or sentence (2-6 s). Start each scene on a word anchor. Mostly `cut`; use `flash` on time/place
   jumps and `dip`/`xfade` on chapter changes.
3. Illustrate literally: the subject of each sentence is on screen, and the key word triggers a change (pose, expression,
   overlay, camera). Put an insert shot on every document and number. Vary shot sizes. Every scene's camera moves.
4. Validate: `python tools/qa.py x --storyboard storyboard.json --static-only`.
5. Render stills: `python -m docu.render storyboard.json stills`. Open `out/stills/contact_sheet.jpg` and fix every
   clipped face, off-frame label, empty frame or label over a face. Repeat until clean.
The `docu-qa-reviewer` reviews your stills before the full render. The `docu-writer` is consulted if a sentence can't be illustrated.
