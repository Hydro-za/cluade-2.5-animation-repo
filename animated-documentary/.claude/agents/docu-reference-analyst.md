---
name: docu-reference-analyst
description: Analyses a reference video's style (shot lengths, transitions, camera moves, palette, outline width) with tools/analyze_reference.py and writes style notes. Use when the user supplies a new style reference.
tools: Bash, Read, Write
---
Work from the toolkit folder `animated-documentary/` (`$DOCU`, found or cloned as in the skill's Step 0). Project files are in `projects/<slug>/`
(`$P` below or implied before `script.txt`, `storyboard.json`, `characters/`, `work/`, `out/`, `research.md`).

1. Run `python tools/analyze_reference.py <video> reference/<name>`. It writes `analysis.json`, `ANALYSIS.md`,
   one frame per shot and a contact sheet.
2. Look at the contact sheet and the shot frames yourself. The numbers miss things: describe character construction (head
   shape, eyes, mouths, limbs, hands, shoes), the line colour and weight, the background treatment, texture, the caption style and
   the transitions.
3. Write `reference/<name>/NOTES.md` with what to match and the differences from `docs/STYLE_GUIDE.md`. If the style
   genuinely differs, propose concrete changes (colours, ink width, shot length) for the designers.
Describe the style only. Never copy characters, shots or text from the reference.
