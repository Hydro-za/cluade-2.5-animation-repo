# Characters

A character is a JSON spec in `characters/<id>.json`, merged over `DEFAULT_SPEC` in `docu/character.py`.
The canonical merged JSON is hashed (sha256, 12 hex digits). That hash is the character's identity.

## Spec (all keys optional except `id`)
```json
{"id": "lustig", "name": "Victor Lustig", "skin": "fair", "height": 1.06, "build": 0.92,
 "head": {"w": 0.96, "h": 1.02, "squareness": 2.5},
 "eyes": {"style": "dot", "size": 0.95, "spacing": 0.95}, "brows": {"color": "#241a1f", "weight": 1.0},
 "nose": false, "blush": true,
 "hair": {"style": "slick", "color": "#241a1f"},          // slick | short | long | bald | side_tufts
 "mustache": "thin", "beard": null,                      // mustache: thin | handlebar | ginger | walrus | brush; beard: goatee
 "glasses": "monocle",                                   // monocle | round | null
 "hat": {"type": "fedora", "color": "#3c3a44", "band": "#1f1b22"},  // fedora | bowler | top | kepi | beret | cap
 "outfit": {"type": "suit", "top": "#45475a", "pants": "#3a3b4c", "shoes": "#1f1a1e", "shirt": "#f7f3ea",
            "tie": "#c99a2e", "vest": "#7a2834", "pattern": "stripe", "pattern_color": "#7d8096",
            "pocket_square": "#ffffff", "buttons": "#d9b45a", "belt": null}}   // suit | coat | uniform | shirt; pattern: stripe | plaid
```
Check `examples/victor-lustig/characters/` for 7 working specs (a con man, an official, three scrap dealers, a gendarme, a newsboy).

## Locking
```
python tools/sheets.py characters characters/*.json            # writes <id>_sheet.png + <id>.lock
python tools/sheets.py characters characters/lustig.json --relock   # after a deliberate change
```
The sheet shows a turnaround (front, 3/4, side, back, plus mirrored), 10 expressions, 8 visemes, poses and 4 walk frames. Inspect it.
- The renderer refuses to load a spec whose hash differs from its lock. This stops silent design drift between shots.
- The lock also stores a hash of the rig code. If the drawing code changes, loading prints a warning: re-render the
  sheets, check them, and relock.
- Without `--relock`, `sheets.py` warns about a changed spec and keeps the old lock.

## Rig vocabulary (what storyboards can use)
- **Views**: `front`, `3q`, `side`, `back`. **facing**: 1 (right) or -1 (mirrored).
- **Poses** (`POSES`): stand, hips, point, point_up, present, present2, shrug, arms_up, wave, think, hold, hold_r, read,
  cross, lean_in, bow, shocked, count, handshake, shh, sneak. Transitions between poses use the `action` ease
  (anticipation → overshoot → settle) over `dur` (default 0.35 s).
- **Expressions**: neutral, happy, angry, sad, surprised, smug, worried, talk, sleep, scheming.
- **Visemes** (lip flap from the words in `speak`): REST, MBP, AI, E, O, U, FV, L.
- **Props** (`docu/props.py`): cane, newspaper, letter, money, briefcase, telegram, pen, glass, contract, bag, key.
  `prop` is held in the right hand, `prop2` in the left.
- Automatic: breathing, idle sway, head bob, procedural blinks (seeded per character), eye `look` offsets.

## Adding a feature (a new hat, hair, prop or pose)
Add it to `docu/character.py` / `docu/props.py` in the same flat + ink style. Render a sheet. Relock every character
(the rig hash changed). Run `python tests/run_tests.py`.

## Rules
- No living real people. Historical figures who have died get original designs, not photo caricatures.
- Distinguish characters by silhouette. Two characters with the same hat and build are a mistake.
- One spec per person for the whole film. Show ageing or a disguise as a separate spec id (`lustig_old`).
