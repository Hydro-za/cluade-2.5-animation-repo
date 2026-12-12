# Next time: more detailed animation (user request, 2026-12-12)

The user wants the next video more detailed. Weak spots seen in this one's stills:

- **Backgrounds are sparse.** New kits (`lake`, `island`, `countryside`, `sailing`, `airport`, `sky`, `classroom`,
  `japan_town`, `paper` in `docu/env.py`) are flat ridges + a few shapes. Add texture/detail layers: windows, roof
  tiles, rocks, reeds, foreground foliage, crowds of extras, more parallax depths, light shafts.
- **Characters can only stand or walk.** No sit, lie down, run, fall, climb or carry poses, so "coma", "slept on a
  bench" and "fainting" were faked standing. Add poses to `POSES` in `docu/character.py` (relock all characters).
- **Few hand props.** `docu/props.py` has 11. Missing: suitcase, diary, bucket/soap pot, chisel, telescope, tray.
- **Little secondary motion.** Add hair/cloth sway, water reflections and splashes, smoke, rain, falling leaves.
- **Newspaper pictures are empty boxes** (`paper` kit, picture "none"); give every insert a drawn picture.
- **Repeated framings.** QA warned on look-alike shots (maps, title cards). Vary the map kit per place.
- **Short shots** (down to 1.2 s) after the faster voiceover: plan 2-6 s shots against the real voice timing.

Check each change on the kit/character sheets before rendering (`tools/sheets.py`).
