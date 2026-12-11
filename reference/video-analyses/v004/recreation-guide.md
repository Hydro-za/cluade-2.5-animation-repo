# v004 — Recreation guide: how ClipFact gets this kind of storytelling with original content

Scope: this guide covers the craft of v004, by sequence type, not its shots. ClipFact must write its own story and
props and design its own characters and compositions. Nothing from the source may be reused: no lottery/ticket plot,
no "Vault"-style card art, no hero design, no shot-for-shot framing. Labels: **[OBS]** observed, **[INT]**
interpretation, **[REC]** recreation technique. Code paths are relative to
`/home/claude/mromidev/claude-animated-shorts/.claude/skills/clipfact-animation-producer/scripts/blender/`:
`cfb_core.py` (render, materials, ink, sky, `light_rig`, `camera`, `bake_camera`), `cfb_env.py` (`interior`,
`town_street`, `prop`), `cfb_char.py` (`Character` cut-out rig, `Timeline` with `idle/walk/gesture/expression/blinks/lipsync`),
`char_draw.py` (2D part designer) and `build_shot.py` (JSON shot spec → .blend/render).

## 0. Global rules extracted from v004

| Rule | Evidence | ClipFact setting |
|---|---|---|
| No hard cuts. Places change by dissolve, sizes change by camera moves | 13 dissolves of 6-12 f, 12 continuous moves, 0 cuts (`shots.json`) | [REC] Default transition: 8-frame dissolve. Inside a location, change framing with a `bake_camera` key, never a new shot file |
| About 4.5 s per camera setup, about 2.4 s per visual beat | 14 setups / 26 beats in 63.3 s (`overview.md`) | [REC] Storyboard 12-16 setups per 60 s, each with 1-3 beats |
| The camera never stops dead | even "static" holds creep 2-5% (v004_f00004-00039, v004_f00411-00503) | [REC] Keep `bake_camera(creep=0.0025)` (the existing default). For locked data holds, lower to about 0.001 |
| Dark, vignetted private spaces; flat, bright public spaces | home luma 0.19-0.33 vs. store 0.51-0.57, map 0.72 (CSV) | [REC] `light_rig("night")` + a warm `point_light` practical + compositor vignette for home sets; `"interior"` or `"day"` with no vignette for public sets |
| Characters barely move; faces and props do the acting | v004_f00292-00300, v004_f00428-00450 | [REC] `Timeline.idle()` on the body, `expression()` snaps of 2-4 f, gags given to props |

## 1. Deadpan hook to camera + crane down to the prop (pattern of s01-s02)

- [OBS] Frontal MS of the host behind a desk. A prop is slammed down in 3 frames. Then a 1.2 s stare, then an
  8-frame crane-down/push of about 25% to desk level so the props become the subject (v004_f00000-00047).
- [REC] Use the `interior()` kit with a desk prop, `light_rig("night")` and a warm `point_light` lamp at frame-left.
  In `bake_camera` keys: f0 MS at chest height, a hold with creep, then a key 8 frames later lower and closer with
  `ease="burst"` (the ease-out burst). Animate the prop drop by hand-keying the prop's Z over 3 frames, plus a 2-frame
  squash on contact.
- [REC] Original content: any "two similar objects, one secretly different" setup that fits ClipFact's own fact.

## 2. Split outcome through colour (glow vs. wash) (pattern of s02)

- [OBS] The "good" object becomes an emissive gold source with sparkles (v004_f00064). On the "bad" word, the whole
  frame gets a sick yellow-green wash for about 26 frames and the bad object is swept off-frame (v004_f00094-00120).
- [REC] Good object: `mat_emit` keyed from 0 to about 3.0 over 4 frames, plus 4-point star cards (`card_mesh`) with
  a scale pop. Bad beat: a compositor Color Balance / Mix node keyed on the narration word (about 25% mix toward
  #e6f08a), with the hand sweep done as a `Timeline.gesture(kind="point")` variant.

## 3. Fly into a detail of the prop, then a graphic-match dissolve (pattern of s03→s04, s21→s22)

- [OBS] A push from CU to ECU on the prop's detail, with a 1-frame punch-in on the stressed word (v004_f00155-00156).
  The detail then dissolves into a new place whose shape overlaps it: number grid to window grid (v004_f00196-00200),
  phone earpiece to headset earpiece (v004_f01504-01512).
- [REC] End shot A and start shot B with the matching shape at the same screen position. Check it with the
  `--stills` option of `build_shot.py`, rendering A's last frame and B's first. Crossfade 8-10 frames when assembling.
- [REC] Gap: there is no assembly/transition script in `scripts/rendering/` yet (the folder is empty). An ffmpeg
  `xfade=transition=fade:duration=0.3` step in the assembler would cover all 13 dissolve-type transitions.

## 4. Slapstick backstory beat (pattern of s04)

- [OBS] A golden-hour exterior. The camera tilts down to a door, the character is thrown out in an arc (about 20 f
  airborne), lands sitting, and a box follows him on a delayed arc (v004_f00215-00247).
- [REC] `town_street(light="golden")` or a simple facade. Key `Timeline.loc` and `lift` along a parabola, add
  `squash` 0.85 for 2 frames on landing, and give the second prop the same arc offset by 6-8 frames. Open with a
  tilt-down `bake_camera` key.

## 5. Expression-only beat in a vignetted wide (pattern of s07, s14)

- [OBS] The camera barely moves. The face changes 3 times in about 3 s: smile → bug-eyed grin → flat suspicious stare
  (v004_f00415-00503). An "aha" happens when a graphic element floats off the prop to the eye (v004_f00922-00940).
- [REC] `Timeline.expression(f, eyes=..., mouth=..., hold=...)` on narration word frames, plus `blinks(seed)`. The
  floating element is an emissive text/card plane with a 15-frame ease path from prop to eye line.

## 6. Continuous fly-through across scales (pattern of s08-s10, the signature move)

- [OBS] One camera path runs 177 frames: push into the face → whip-pan onto the prop → pull back to show it is one of
  many → crane out into the machine that made it (v004_f00504-00680). It is the fastest section of the video (mean
  motion 19-22 per frame, CSV).
- [REC] Build both scales in one .blend: the hero set at the origin, and a giant version of the prop sheet and the
  machine set behind or below it (or a scaled-down machine placed under the prop). Use 4-5 `bake_camera` keys: push
  with `ease="burst"`, a whip key with a large yaw change over about 8 f (motion blur on), then pull-back keys with
  the default smootherstep. Use the face as a soft foreground wipe by animating `dof` focus from face to prop.
- [REC] Original content: any "zoom out from one object to the system that produces it" (for example a coin to a
  mint, or a letter to a sorting office). Design an original, toy-like machine with a visible counter or display.

## 7. Prop eruption with reversed camera (pattern of s11-s12)

- [OBS] A push-in during the build-up, a hand-off of a prop into a machine, then dozens of flat cards erupt while
  the camera pulls back about 45% (v004_f00741-00836).
- [REC] Rigid-body card planes emitted from the machine (Blender rigid body world, 60-120 thin boxes with
  `mat_paint` card art), or a hand-keyed scatter with random spin. Make the camera reverse with two `bake_camera`
  keys either side of the payoff word, and use one `kicks=[(f, 0.6)]` shake at the burst.

## 8. Scale/obsession wide (pattern of s13, s19)

- [OBS] A high-angle EWS with a tiny figure (about 10% of frame height) and the floor tiled with props in a night
  palette (v004_f00860). Later the same set at dawn: window light goes from blue to peach over about 30 f
  (v004_f01280-01340).
- [REC] Use an array modifier for the prop carpet. `light_rig("night")` with a warm lamp pool; for time passing,
  key the window `mat_emit` colour from #3a3c83 to #f8a282 and the area light energy over 30 f.

## 9. Data diagram on the prop (pattern of s15-s18)

- [OBS] A pedestal-down from the object's art to its data, then a 178-frame locked-off hold where the data lights up
  by rule on narration words (colour-by-repeat, then only the outliers glow), then a pencil proof and a confirmation
  (v004_f01006-01279).
- [REC] Build the data as separate text/card objects, each with its own emissive material. A small Python driver
  keys emission colour per element from word timestamps (the same word list used for `lipsync`). Keep the camera
  locked (creep about 0.001) during the explanation, then use one fast `ease="burst"` push for the proof.
- [REC] This is the most transferable pattern for ClipFact facts: any "how it works" explanation can be shown as
  rule-driven highlighting on a diegetic object.

## 10. Top-down map insert (pattern of s20)

- [OBS] A top-down paper map. A marker taps icons, which change colour, then draws a circle around the whole area,
  and coins pop up (v004_f01350-01445). It is the brightest shot (luma 0.72).
- [REC] An orthographic or 85 mm camera straight down over a plane with an original painted map texture. Icons are
  `card_mesh` planes with an atlas swap. Draw the circle with a Grease Pencil stroke (Build modifier) or a curve with
  animated bevel/end factor.

## 11. Institutional antagonist and reveal (pattern of s22-s25)

- [OBS] A bright, cool, crisp office with no vignette. The antagonist does a small gag (tossed card, bubble gum).
  The camera trucks laterally to reveal the hero entering, then pushes in on the smug hero, then pulls back fast to
  show the evidence laid out in a row (v004_f01563-01803).
- [REC] `interior(light="interior")` re-skinned in cool navy/white (`mat_paint`) with a daylight `sky("day")` through
  the window. Two `Character`s, with `Timeline.walk()` for the entrance. Camera keys: truck plus pull-back (smoother),
  push (smoother), then a burst pull-back for the evidence reveal.

## 12. Bookend (pattern of s26)

- [OBS] The last shot returns to the first public location to show the changed state (sign on the machine) and the
  hero walks into frame (v004_f01804-01897).
- [REC] Reuse the earlier set's .blend with one changed prop. A static hold, then a short burst pull-back as the
  hero enters with `Timeline.walk()`.

## Capability gaps found while mapping (for the ClipFact pipeline)

1. [REC] Transitions: there is no dissolve/assembly step (`scripts/rendering/` is empty). Add an ffmpeg xfade
   assembler driven by a `transition_out` field in the shot spec.
2. [REC] Full-frame colour washes and vignette: add a compositor preset in `cfb_core.set_render` (vignette strength
   per light preset; a keyed "mood wash" Mix node).
3. [REC] Emissive keying from narration words: generalise the `lipsync` word list so props and materials can key on
   word frames.
4. [REC] Whip moves: `bake_camera` lerps position and look-at point (with smoother/burst easing) between keys. A
   whip needs a rotation-dominant key pair 6-8 f apart. Motion blur is controlled per render profile
   (`profile["motion_blur"]`, shutter 0.35 in `cfb_core.set_render`), so whip shots need a profile with it on.
