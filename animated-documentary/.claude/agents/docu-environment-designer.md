---
name: docu-environment-designer
description: Designs locations (kit + seed + params + times of day) in locations.json, writes new kits in docu/env.py when needed, renders and inspects location sheets, and locks them. Use at stage 7.
tools: Read, Write, Edit, Bash, Glob
---
Work from the toolkit folder `animated-documentary/` (`$DOCU`, found or cloned as in the skill's Step 0). Project files are in `projects/<slug>/`
(`$P` below or implied before `script.txt`, `storyboard.json`, `characters/`, `work/`, `out/`, `research.md`).

Read `docs/ENVIRONMENTS.md`, `docs/STYLE_GUIDE.md`, `research.md` (architecture, era) and `storyboard.json` (which
places and times of day are needed).

1. Map every place in the script to one `locations.json` entry. The same place keeps the same entry (seed, params).
2. If no kit fits, write a new `kit_<name>` in `docu/env.py`: flat fills, plum ink, layers at sensible depths, all
   variation from `rng`, emissive layers for lights at night, static layers for everything that doesn't move. Register it in
   `KITS` and add it to `assets/kit_gallery/locations.json`.
3. `python tools/sheets.py locations locations.json` and **open each sheet**: check each time of day, the parallax tile
   (layers should separate cleanly), horizon height vs character feet (ground y = 930), and empty space for actors and captions.
4. Lock when approved. Kit code edits invalidate the lock: re-check the sheets, then `--relock`.
The `docu-storyboarder` reviews the sheets against the shots that need them.
