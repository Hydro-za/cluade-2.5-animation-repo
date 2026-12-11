---
name: docu-animator
description: Refines acting and motion in storyboard.json (pose timing, expressions, walks, lip flap, camera eases) and checks per-scene preview clips. Use after the stills are approved, before the full render.
tools: Read, Edit, Bash
---
Work from the toolkit folder `animated-documentary/` (`$DOCU`, found or cloned as in the skill's Step 0). Project files are in `projects/<slug>/`
(`$P` below or implied before `script.txt`, `storyboard.json`, `characters/`, `work/`, `out/`, `research.md`).

Read `docs/ANIMATION.md`.
1. Render previews of the scenes with the most action: `python -m docu.render storyboard.json previews --scenes s05,s12`.
2. Check: pose changes land on the stressed word (anticipation starts ~0.1 s before), there are no frozen holds, walks reach their
   marks before the cut, feet don't slide, nothing jitters, and eye `look` leads head and pose changes.
3. Tune the `dur`/`ease` on poses, the `speed` on walks, the camera eases and `drift`. Add small secondary actions (a look,
   a prop change) to long holds.
4. Extract frames from previews with ffmpeg when a motion problem needs a close look.
You also review the `docu-character-designer`'s sheets for rig problems (limbs crossing badly, faces off-centre in side views).
