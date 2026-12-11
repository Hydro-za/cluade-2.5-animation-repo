# v005: recreation guide for ClipFact (craft only, original content)

This guide covers how ClipFact can get the same **kind** of visual storytelling as v005 with its own stories,
characters, sets and signage. It does not cover how to copy v005. It is organised by sequence type, not by shot. Do
not reuse the tree / road / sheriff / tow-truck premise, the "DAYS SINCE" or "DON'T HIT" signs, the eye fly-through
on a cop, or any composition shot-for-shot.

Code referenced: `/home/claude/mromidev/claude-animated-shorts/.claude/skills/clipfact-animation-producer/scripts/blender/`
(`build_shot.py`, `cfb_core.py`, `cfb_env.py`, `cfb_char.py`, `char_draw.py`). Evidence for each craft point is in
`shot-breakdown.md`. Labels: [OBS] / [INT] / [REC].

## 0. Gaps in the current ClipFact Blender code that this style exposes

| Need (seen in v005) | Current code | [REC] Gap to close |
|---|---|---|
| Open-country road set (vanishing-point road, fields, lone landmark) — v005_f00060, v005_f00200 | `cfb_env.KITS` = `town_street`, `interior` only | add an `open_road` kit: long straight road plane with painted centre/edge lines, field strips with 2-3 painted colours, fence posts, one "hero landmark" mark |
| Vehicles as actors (crash, flip, stand on nose) — v005_f01232-01253 | no vehicle prop in `cfb_env.prop` | add a low-poly inked `car` prop with a simple root + body pivot for keyed tilt/flip; crash = keyed transform + dust card burst |
| Dusk / storm / foggy-night states of one set — v005_f00449, v005_f00950, v005_f01400 | `LIGHTS`: day, golden, night, interior | add `dusk` and `storm` presets; allow keyframed interpolation between two presets inside one shot (in-shot relight) |
| Long multi-move takes (9.4 s: pull-back, crane, descend) — v005_f00000-00282 | `bake_camera` accepts any `keys` list (spec `camera.keys`) | already possible: author 5-7 keys; use `ease:"burst"` on the fast segments only (would need per-segment ease) |
| Emissive warning prop with chasing bulbs — v005_f00389 | `mat_emit` exists | add a bulb-strip helper (instanced spheres, emission driven by `(frame + i) % n`) |
| Particles: dust, debris, banknotes, rain, Z's | none | 2D card sprites spawned by a small seeded particle helper (billboards, like `cfb_char` cards) |
| Iris-matte / pupil fly-through, wiper wipe | none in Blender; compositing step | do in the compositor or the edit stage: animated circular mask over the next shot; a wiper = a dark rotating card in front of camera that masks a state swap |

## 1. Hook take: literal gag, then a pull-back reveal (v005 s01–s05)

- **[OBS]** The first verb happens as an absurd, literal image within 0.5 s (v005_f00008-00024). The camera then pulls
  back in ~22 f, ease-out, to reveal the geography the premise depends on (v005_f00036-00050). The proof event plays
  in that wide shot (v005_f00104).
- **[REC]** Build it as one `build_shot.py` spec with explicit `camera.keys`:
  `[{f:0, MS on character}, {f:28, same (hold)}, {f:50, WS/EWS back+up}, {f:100, creep}, {f:110, low push-in}]`.
  Use `ease:"burst"` for the reveal, because `smoother` is too gentle for a 22-frame move. Keep the hero character in
  the frame as a scale reference (~3% height in the wide).
- **[REC]** Use an original absurd literal for ClipFact's own topic, such as a prop that arrives too big, too fast or
  from the sky. Land it with a squash keyed on the prop's scale and dust cards on contact (frames 26–33 of the take).
- **[REC]** For an aerial "nothing else here" proof, add a 16-frame crane to a high wide and hold 2+ s while the narration
  states the fact (v005_f00154-00239).

## 2. Escalation montage on one set (v005 s06–s12)

- **[OBS]** Each escalation is a state change on the same set (counter, new sign, relight, new character business),
  with 2–5 frame dissolves between beats (v005_f00284, v005_f00362-00366, v005_f00516-00519).
- **[REC]** Keep one set `.blend` per production and save states as variants (prop visibility + light preset). Render
  each beat from that set, so geography stays constant and only the variable changes.
- **[REC]** Pop-in props on the noun's word: key scale 0 → 1.15 → 1.0 over 3 + 3 frames on the caption's first frame.
  Put the prop on the frame axis that points at the subject. v005's arrow composition forms a frame-sized pointer
  (v005_f00406).
- **[REC]** In-shot relight to show that "the fix made it worse": interpolate `LIGHTS` values (sun_str, sky colours,
  fog) from day to dusk over 6 frames while the emissive prop holds its strength, so it becomes the key light
  (v005_f00444-00449, luma 0.51 → 0.26).
- **[REC]** For "a character profits from the problem", use costume + prop + particles (sunglasses, chair, falling
  money cards) and keep the pose simple with `Timeline.idle` plus one `gesture` (v005_f00622-00657).

## 3. Character introduction and comic contrast (v005 s13–s16)

- **[OBS]** A new character is introduced in an idle state that the narration interrupts (asleep → wakes,
  v005_f00658-00686). Comic contrast is staged in a single frame: a walker overtakes the car (v005_f00740-00762). Then
  a push-in where a foreground head wipes the frame on the way to the CU (v005_f00764-00770).
- **[REC]** In `cfb_char.Timeline`, use `expression(f, eyes="blink")` held for the sleep, then `eyes="wide"` on the
  narration word. Put a secondary character in the camera's path so the push-in passes behind its head. That gives a
  natural foreground wipe without an edit.
- **[REC]** Crash staging: a flat lateral WS (camera height 0.5 m, longer lens ~50 mm) so speed and contact read
  instantly (v005_f00815-00835). Reuse the **same** lateral framing for every repeat of the event: rule of three
  (v005_f00830, v005_f01240, v005_f01770).

## 4. Rage / spectacle sequence (v005 s17–s19)

- **[OBS]** Emotion is externalised: the sky greys, debris lifts, lightning hits on each action beat, and a smoke-ring
  vortex opens the clouds (v005_f00885-00985). The character animation stays stiff and simple.
- **[REC]** Walk-at-camera: character `walk` toward the camera while the camera keys move backward at ~70% of walk
  speed, so the subject grows from MS to MCU over ~2 s. Add `kicks=[[f,1.0]]` on each impact or lightning frame.
- **[REC]** Lightning = 2–3 frame emissive bolt card + white world-strength spike (key `world_str` ×3 for 2 f). The
  sky-hole is a compositing plate (ring of smoke cards scaling out with a bright sky behind). Keep it under 1 s
  (v005_f00965-00985 is 20 f).
- **[REC]** Pair spectacle with a deadpan reaction from a secondary character (v005_f01047-01060: chair tips back).
  This is a `Timeline` root rotation of -80° over 10 f with an ease-out.

## 5. Time skip by state swap (v005 s20)

- **[OBS]** The damaged object snaps to repaired in one frame, while the character holds still (v005_f01103 → f01104).
- **[REC]** Two prop variants and visibility keyed on one frame, with a 2-frame `kick`. This is cheaper than a dissolve
  and reads as a comic "done".

## 6. Concept pivot: fly into the character's perception (v005 s22–s24)

- **[OBS]** An accelerating push-in to the face ends inside a pupil, which works as an iris matte containing the POV
  shot (v005_f01290-01306). The concept's name then appears as diegetic signage in the POV (v005_f01306-01368).
- **[REC]** Shot A: camera keys push to ECU on one eye with `ease:"burst"` reversed (ease-in), over ~20 f.
  Compositing: an animated circular mask (pupil position tracked from the character card) that scales from 20% to
  140% of frame width over 6 f and reveals shot B. Use it once per video, only at the "why" pivot. ClipFact's
  version must use an original motivating image (a magnifier, a camera lens, a window).
- **[REC]** Name the concept inside the world (a sign, a label, a screen) rather than as an overlay title. It keeps
  the 3D-set look intact.

## 7. Explanation in POV + mood lighting (v005 s25–s29)

- **[OBS]** The explanation half is cool, dark and foggy, with the target as the only warm emissive object
  (v005_f01473-01753, luma ~0.2–0.29). A simile is made literal: a lighthouse beam from the target
  (v005_f01424-01440). Wiper passes hide state changes (v005_f01586, v005_f01746). The camera itself drifts toward the
  target to demonstrate the mechanism (v005_f01640-01720).
- **[REC]** Use the `night` preset with denser fog via `set_atmosphere` (fog_start ~8 m, fog_end ~80 m) and `mat_emit`
  at strength 6–10 on the target. Check that it is the only warm hue in the frame (sample hex, target > 3× scene mean
  luma).
- **[REC]** POV rig: camera parented inside a simple cabin card set (wheel and dash silhouettes in the lower 45% of
  frame). Animate a small yaw toward the target over 3 s (smoother), then a fast push for the button.
- **[REC]** Motivated wipe: a dark card (wiper, passing pole, foreground character) crosses frame in 6–8 f. Swap
  expression/eyes or a prop on the frame where it covers the subject. This is cheaper and more organic than a cut.
- **[REC]** End on the repeated framing from Section 3 with the new lighting state, so the last frame calls back to
  the first act.

## 8. Global settings to match this KIND of video

| Parameter | v005 measurement | [REC] ClipFact target |
|---|---|---|
| Beat length | mean 2.05 s, median 2.10 s (29 beats) | 1.5–2.5 s per beat; one setup take may run 6–10 s if the camera keeps moving |
| Editorial transitions | 13 cuts, 4 dissolves of 2–5 f, 1 fly-through | mostly cuts; dissolves ≤ 5 f only between escalation states; one signature transition at the pivot |
| Character scale range | ~3% → ~90% of frame height | plan at least one tiny-in-landscape wide and one ECU per act |
| Luma before vs after the pivot (f0-1305 / f1306-1782) | 0.50 vs 0.25 | plan a deliberate lighting arc that matches the script's tonal turn |
| Caption | single word, centred ~42% height | keep the subject's face out of the 38–48% band in CUs, or offset the caption |
