# v002 — recreation guide (ClipFact, Blender)

How ClipFact can achieve this **kind** of visual storytelling with **original** stories, characters, sets and text.
Nothing here is a shot-for-shot copy: patterns are named by function ("object portal", "signal journey"), and every
example uses invented ClipFact content. Labels: **[OBS]** from v002, **[INT]** interpretation, **[REC]** recreation.

ClipFact code referenced (all in
`/home/claude/mromidev/claude-animated-shorts/.claude/skills/clipfact-animation-producer/scripts/blender/`):
`build_shot.py` (shot spec → scene; camera presets `shot`/`move`/`amount`/`hold_start`/`move_end`/`side`/`third`,
explicit `camera.keys`, `follow`, `ease: "burst"`, `kicks`, `dof`), `cfb_core.py` (`sky()`/`light_rig()` presets
`day|golden|night|interior`, `bake_camera()`, `point_light()`, `mat_emit()`, `mat_glass()`, ink outlines),
`cfb_env.py` (`KITS = town_street|interior`, `prop()` kinds incl. barrel, crate, bench, sign, fence, cart, table,
frame), `cfb_char.py` (`Character` card rig that faces the camera, `Timeline.walk/gesture/expression/lipsync`).

## 0. Global look rules taken from v002

- [OBS] One character construction for everyone (white circle head, ink stick limbs); identity = hat + one torso
  garment + one face accessory (v002_f00680 (22.67 s)). [REC] Build ClipFact's cast in `char_draw.py` from one base,
  vary 3 slots only; keep head ≈ 1/4-1/3 of standing height so faces read at 360 px.
- [OBS] Sets are richer than the characters (textures, god-rays, bunting, crowds — v002_f00700 (23.33 s)). [REC]
  Spend detail on `cfb_env` kits and `mat_paint(grime=…)`, not on character cards.
- [OBS] Average shot 1.94 s, median 1.70 s, but 12/33 transitions are continuous camera moves. [REC] Plan "camera
  journeys" of 3-5 beats in one Blender shot (multi-key `camera.keys`) instead of many 1 s cuts.
- [OBS] Grade = clock: day blue sky (#9ad2f7, v002_f00520 (17.33 s)) → sunset violet/pink (#44238b/#f56675,
  v002_f01595 (53.17 s)) → dusk interior (#1a1b2f, v002_f01880 (62.67 s)). [REC] Reuse a set under `day`, then
  `golden`, then `night`/`interior` presets for the payoff act; add a `sunset` entry to `cfb_core.LIGHTS`
  (sky_top ≈ #44238b, sky_hor ≈ #f56675) because `golden` is orange, not violet.

## 1. Prop-destruction hook (pattern of s01-s02)

[OBS] Held anticipation 27 f, 1-frame strike, crack decal on contact, 7 f burst, then the camera leaves the hero to
reveal the consequence (v002_f00027 → v002_f00028 → v002_f00045 → v002_f00080).

[REC] Original example: a lighthouse keeper cracks open a sealed time-capsule jar; camera slides off him to the
storm outside.
- Prop: one 3D mesh with a pre-fractured copy (Blender *Cell Fracture* add-on or manual pieces), swapped on the
  contact frame; pieces get rigid-body or a keyed burst with `ease_out`.
- Character: `Timeline.gesture` hold → strike pose keyed on consecutive frames (no in-between), expression unchanged.
- Camera: `{"shot":"MS","move":"track","amount":2.0,"hold_start":36,"ease":"smoother"}` then a second shot (or extra
  `keys`) pushing onto the reveal. Keep impact `kicks` optional — v002 uses none.

## 2. Group-reaction wide → whip-zoom to the isolated hero (s03-s05)

[OBS] Deep wide with 6+ characters laughing (v002_f00130 (4.33 s)); whip-zoom 14 f at 25-30 px/f into the hero's
bench (v002_f00158 (5.27 s)); slow push to MCU while he introduces the mystery prop (v002_f00305 (10.17 s)).

[REC] `interior` kit, crowd = 5-7 `Character` cards on `marks`, each `idle` energy 1.2 + `gesture:"talk"` for laughs.
Camera keys: wide (f0) → whip target (f+14, `ease:"burst"`) → slow `creep` 0.003. Turn on motion blur in the render
profile (`motion_blur: true`; shutter is already 0.35 in `set_render`).

## 3. Truck-to-reveal the doubter (s06, s15)

[OBS] A lateral truck of ~1/3 frame width over 14 f reveals the second character, then the two-shot holds
(v002_f00320 (10.67 s)). [REC] `{"shot":"MS","move":"track","amount":-1.0,"move_end":14}` with both characters on
adjacent `marks`; question line lip-synced on the doubter only.

## 4. Object-portal fly-through (s07→s08, s27→s28)

[OBS] 25 f acceleration toward a small round prop (motion peak 47 px/f), the prop's glass already shows the next
location, ring scales past the frame edges while the inside image cross-fades (8 f), ease-out on the far side
(v002_f00376 → v002_f00388 → v002_f00396). Rhymed later with a telescope lens (v002_f01624 (54.13 s)).

[REC] Original example: camera dives into a snow-globe / porthole / pocket-watch glass.
- Blender: model the prop with a glass disc whose material is an **image texture of the next shot's first frame**
  (render that still first with `build_shot.py --stills 0`), or a render-to-texture of a second camera.
- Camera: explicit `keys` — f0 two-shot, f14 prop at 40% width, f22 prop at 120% width (`ease:"burst"` reversed:
  accelerate in). Cut to the next shot on the frame where the glass fills the frame; add an 8 f `xfade=fade` in the
  edit to hide the seam.
- Gap: ClipFact has no transition stage; do portal seams, dissolves and irises in the ffmpeg assembly step
  (`xfade=transition=fade|circleopen|circleclose|zoomin`).

## 5. Geography establisher (s08, s17, s24)

[OBS] One high wide explains distance ("over the hill from town"), slow linear push ~8%/64 f (v002_f00420 (14.00 s)).
[REC] `town_street` kit with `length` 90-120 m and a hill backdrop card at the vanishing point;
`{"shot":"EWS","angle":"high","move":"push_in","amount":0.4}`. For "far behind" gags (s17) use one move that yaws
from the near subject to the far one and narrows the lens (keys with `lens` 28 → 85).

## 6. POV iris ABAB (s09-s13)

[OBS] Circle mask grows from the prop's screen position in 3 f, black surround, insert 17-24 f, iris back out;
repeated twice for rhythm, then resolved with a physical action (covering the prop) (v002_f00547, v002_f00555,
v002_f00630).

[REC] Render the POV insert as a normal shot; apply the circle in assembly: ffmpeg `geq`/`overlay` with an animated
circular alpha centred on the prop's 2D position (read it from Blender with `world_to_camera_view`), or `xfade`
`circleopen`/`circleclose` with a 3-frame duration. Keep ≥ 2 repetitions before breaking the pattern.

## 7. Signal / glint (s18, s23)

[OBS] Off-screen light source enters the room as a flare: bloom, star streak, faces tinted for ~20 f
(v002_f01075 (35.83 s)); a smaller sparkle on the judges' booth (v002_f01438 (47.93 s)).
[REC] `point_light()` + `mat_emit("Glint", "#fff6d8", strength=40)` on a small card at the far set, animate strength
0→40→0 over 20 f; EEVEE bloom / compositor Glare node (Streaks, 4 streaks) for the star; key the characters'
expression to squint on the peak frame.

## 8. Follow-arc walk to the next character (s19)

[OBS] Camera circles ~90° around the walking hero for 22 f (18-28 px/f) and arrives in an over-shoulder at the
counter (v002_f01105 → v002_f01112 → v002_f01125).
[REC] `Timeline.walk` from window mark to counter mark; camera `{"subject":"hero","follow":true,"move":"orbit",
"amount":6.0}` (orbit preset = 14° × amount) or explicit `keys` every 8 f. Because character cards use a
`LOCKED_TRACK` to the camera, the arc never shows their paper edge — a property of the ClipFact rig worth keeping.

## 9. Expression-per-phrase MCU (s20)

[OBS] 4.3 s on one MCU, held alive by a new expression every 0.5-1 s plus FX decals (sweat drop, tears)
(v002_f01170, v002_f01200, v002_f01260). [REC] `expressions:[{f,eyes,mouth,hold}]` keyed on word starts from
`audio/words.json`; FX as small emissive cards parented to the head bone.

## 10. Match-dissolve on a shared prop (s20→s21)

[OBS] Bottle on a counter → crate with bottle on a road, 10 f dissolve, both props at ~the same screen position
(v002_f01296 (43.20 s)). [REC] In the second shot, place the matching prop so `world_to_camera_view` lands within
5% of the first; render both; `xfade=fade:duration=0.33`.

## 11. "How it worked" journey (s22-s26)

[OBS] Static wide → crash-zoom (peak 67 px/f, 12 f, hard ease-out) → glint → dissolve → wire fly → cut-on-motion
→ window fly-through → pan to a mechanism insert → pan to a character (v002_f01415 … v002_f01538).
[REC] Treat the explanation as a route the information travels. Build 3 Blender shots (exterior, wire, interior),
each with multi-key cameras, and join them with one dissolve and one cut **on motion** (both sides moving the same
direction at similar px/f). Interior kit needs a desk + device prop (add a `kind:"device"` to `cfb_env.prop`).

## 12. Payoff run + information reveal + cash cascade (s27-s33)

[OBS] Relit location, long push (EWS→MCU in 34 f), lens fly-through, anticipation rear-up with scribble speed marks
then burst (v002_f01650 (55.00 s)), whip-linked chase and side-tracking overtake with foreground rail streaks
(v002_f01700 (56.67 s)); then a static group wide where the result appears letter by letter in the set and a vertical
particle cascade of cash buries the hero (v002_f01857 → v002_f01895).

[REC]
- Speed: foreground fence `prop("fence")` 1-2 m from camera, `track` move at 2-3× subject speed; drawn speed marks as
  hand-painted cards flipped every 2 frames.
- Reveal-in-set: board text as separate text objects whose visibility is keyed per letter on the narration words.
- Cascade: Blender particle system (emitter plane above frame, instanced bundle mesh, ~120 particles over 40 f,
  rigid-body or collision with bench) — not yet in ClipFact; add a `cascade` helper to `cfb_core`.

## Gaps in the current ClipFact toolkit (to build)

1. Transition stage in assembly (dissolve, iris, whip blur, portal seam) — none exists.
2. `sunset` light preset; per-shot grade override (dusk purple interior).
3. Fracture/shatter helper and particle cascade helper.
4. Render-to-texture "portal" prop (glass showing next shot).
5. Extra `prop` kinds: easel/large framed mirror-like hero prop, telescope on tripod, desk device, odds-style board.

## Open questions / low-confidence findings

- [INT] v002's fly-through seams may be true continuous 3D moves or comp tricks; at 360 px both read the same, so the
  cheaper assembly-dissolve approach is recommended.
- [INT] Horses look more volumetric than people; ClipFact could keep animals as 3D meshes with ink edges rather than
  cards — needs a test render.
