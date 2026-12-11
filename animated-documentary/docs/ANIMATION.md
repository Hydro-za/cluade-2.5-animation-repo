# Animation and storyboard format

`storyboard.json` drives everything. Times are **anchors**:
- a number = seconds from the scene start,
- `"w42"` = the start of word 42 in `work/words.json` (absolute, so it stays synced to the voice),
- `"w42e"` = the end of word 42,
- `"p0.5"` = a fraction of the scene's length.

```json
{"title": "...", "fps": 30, "size": [1920, 1080], "tail": 0.6,
 "words": "work/words.json", "characters": "characters", "locations": "locations.json",
 "captions": {"enabled": true, "max_words": 7, "size": 58},
 "scenes": [ ... ]}
```
A scene starts at its `start` anchor (minus a 0.12 s lead, so the picture slightly anticipates the word) and runs until
the next scene starts. The last scene runs to the end of the audio plus `tail`.

## Scene
```json
{"id": "s05", "start": "w25", "location": "crillon_meeting", "tod": "interior",
 "transition": {"type": "flash", "dur": 0.3},
 "camera": [[0, [960, 620, 1.12]], ["p1", [960, 600, 1.2], "smoother"]],
 "drift": 1.0,
 "actors": [{"char": "lustig", "x": 720, "y": 930, "scale": 1.05, "view": "3q", "facing": 1, "expr": "smug",
             "pose": "stand", "prop": null, "look": [0, 0], "p": 1.0, "idle": 1.0, "at": 0, "exit": "w40",
             "speak": [["w25", "w31"]],
             "track": [{"at": "w34", "pose": "handshake", "dur": 0.35},
                       {"at": "w35", "prop": "bag"}, {"at": "w36", "expr": "happy"}]}],
 "props": [{"prop": "money", "x": 900, "y": 880, "scale": 1.2, "rot": 0, "at": "w30", "pop": true}],
 "overlays": [{"type": "label", "text": "HÔTEL DE CRILLON", "at": "w26", "until": "w30", "x": 960, "y": 170}],
 "repeat_ok": false}
```
- **camera** keys: `[anchor, [cx, cy, zoom], ease]`. cx, cy is the world point at the screen centre; zoom 1 shows 1920x1080.
  Eases: linear, in, out, inout, smooth, smoother, back, action, step. `drift` (default 1) adds slow noise so a "hold"
  is never frozen. Use 0.3 for inserts and 2 for dreamy holds.
- **actors**: `x` in world px, `y` is the feet (ground `930`). `p` = parallax depth (1 = ground). `at`/`exit` = when they're
  on screen. Track events (each with `at`): `pose` (+`dur`, `ease`), `expr`, `view`, `facing`, `look` [dx, dy],
  `prop`, `prop2`, `walk_to` x (+`speed` px/s, `stride`, `view`, `end_view`), `hop` px (+`dur`).
  `speak`: word ranges [["w10", "w18"]] that drive lip flap from the narration (for a character quoting themselves).
- **props**: loose objects in the world that pop in (`back` ease) at `at`.
- **overlays** (screen space, fade in and out): `label` (ribbon; `text`, `sub`, `size`, `color`), `stamp` (`rot`),
  `text`, `counter` (`from`, `to`, `dur`, `prefix`, `suffix`, `sep`), `arrow` (`from`, `to`), `cross` (`r`).
- **transition** into the scene: `cut` (default), `xfade`, `dip` (to black), `wipe`, `iris`, `flash` (white pop,
  the reference's favourite), each with `dur`.
- `repeat_ok`: true allows the scene to look like an earlier one (QA otherwise flags repeated shots).

## Motion principles the engine enforces
- **Pure functions of time.** A frame depends only on its number. There is no simulation state, so any frame can be rendered alone.
- **Anticipation → overshoot → settle** on every pose change (`motion.action_curve`).
- **Planted feet.** `walk_to` moves the body exactly the distance the stride covers (`motion.walk`), so there is no sliding.
- **Cut-out, not morph.** Views and mouths swap discretely. A view or facing change gets a 2-frame squash to hide the swap.
- **Always alive.** Breathing, idle sway, seeded blinks (never on a "happy"/"sleep" face), and camera drift.

## Staging checklist (per scene)
1. Is the subject of the sentence on screen and readable at phone size? (The face is ≥ 60 px tall in a wide shot.)
2. Does something change on the key word (a pose, an expression, an overlay, a camera move)?
3. Do labels or captions cover a face or a document's key text?
4. Is the shot size different from the previous scene? (wide → medium → close → insert)
5. Is everything inside the frame for the whole scene? Check the first, middle and last stills.
