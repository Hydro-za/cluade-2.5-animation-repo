# Visual critic report: what "reference quality" means for ClipFact

Scope: v001-v005 (all shot sheets sampled, 2 s sheets for motion, full-frame and 2x crops for detail). Frames are
360x640, so fine texture/line claims are bounded by that resolution (see Open questions).
Labels: [OBS] observed, [INT] interpretation, [REC] recreation technique.

## Summary
The style works because it is a **contrast system**: very simple, high-contrast 2D characters (near-white round head,
near-black outline, stick limbs) sit inside **dense, lit, textured 3D sets** that the camera never stops moving
through. On a phone the character reads instantly as a silhouette while the set supplies "production value". What
separates the references from a cheap imitation is not character complexity but **integration**: characters take on
the scene's light tint, cast shadows on the floor, touch props, and share the frame with abundant set dressing and
in-world particles. Pacing is fast (median shot 48 f = 1.6 s across 142 shots) with soft dissolves, and captions are a
single fixed style at a fixed height in all five videos.

## What makes it work (ranked)
1. **Readable character on a busy set.** [OBS] White head (#fdf8f5-#fff6f7 neutral, v003_f01377 45.90 s; v005_f00580
   19.33 s) with a 3-5 px (at 360 w) near-black outline (#17101b-#351e1d, not #000; v002_f00298 9.93 s, v003_f01377)
   is the brightest, highest-contrast element in nearly every frame. [INT] This is the phone-legibility engine.
2. **Characters are lit by the scene, not pasted on.** [OBS] Head fill shifts to #fee9b2 under the gold glow
   (v004_f00125 4.17 s), #ffeee0 under lamp light (v001_f00226 7.53 s); a soft grey shade side appears on heads
   (v002_f01243 41.43 s, v004_f01714 57.13 s). Characters cast directional floor shadows (v001_f01149 38.30 s,
   v003_f00992 33.07 s, v001_f01306 43.53 s).
3. **Constant camera motion.** [OBS] Median per-shot "held" percentage is 0 % in every video (metadata/shots); the
   camera trucks/pushes during dialogue (v001_f00360-00419, v004_f01578-01600 pull-back/reframe ~22 f).
4. **Dense, specific set dressing.** [OBS] Lanterns, kettle, candle crates (v001_f00226); bets board, ticket-littered
   floor (v002_f01757-01921); lottery machines, check, plant (v004_f00723); signage, tow truck, chain-link (v005_f00593).
   No empty floor plane is ever shown behind a character.
5. **Physical payoffs.** [OBS] Piggy bank shatters into dozens of shards by f38 (v002_f00028-00047); lottery tickets
   explode and settle on the floor (v004_f00806-00834); money falls and piles (v002_f01872-01905); car flips onto a
   stump (v005_f01224-01251).
6. **Hook in motion from frame 0.** [OBS] All openings start mid-action with the camera already moving:
   v001_f00000-00024 (spotlight, push-in to CU by f24), v002_f00000-00047 (hammer smash), v003_f00000-00058
   (push-in, train behind), v004_f00000-00004 (cards slammed down), v005_f00000-00059 (tree grows, crane-out reveal).
7. **Expressive faces with tiny features.** [OBS] Expression carried by eyebrows/eyelids/mouth on a big blank head:
   smug half-lids (v002_f00298), angry purple head with steam puffs (v003_f00551 18.37 s), crying/sweat drop
   (v002_f01200 40.00 s), squint grin (v004_f01714).

## Constant quality standards (present in every video)
| # | Standard | Citations (>=3 videos) |
|---|---|---|
| S1 | Head = flat near-white disc/oval, near-black hand-drawn outline, dot/line eyes, no nose | v001_f01149 38.30 s, v002_f01243 41.43 s, v003_f01377 45.90 s, v004_f01714 57.13 s, v005_f00580 19.33 s [OBS] |
| S2 | Stick limbs: single dark strokes, small round/mitten hands, tiny curled feet; torso is a coloured bean/capsule "garment" with 2D details (buttons, pockets, badge, tie) | v001_f01149, v004_f01714, v005_f00593 19.77 s, v003_f01058 35.27 s [OBS] |
| S3 | Characters receive scene light colour and a shade side | v001_f00226, v004_f00125, v002_f01243 [OBS] |
| S4 | Character cast shadows on ground; feet meet the floor | v001_f01149, v003_f00992, v001_f01306, v003_f01058 [OBS] |
| S5 | Fully dressed 3D environment with textured materials (rock, wood planks, ballast, asphalt, grass) and depth (DOF / haze) | v001_f00226, v002_f00843 28.10 s, v003_f00186 6.20 s, v004_f00723 24.10 s, v005_f00266 8.87 s [OBS] |
| S6 | Motivated lighting: practicals, beams, glow, sky; warm/cool contrast | v001_f00000 (spot beam), v004_f00066 2.20 s (gold glow), v005_f01638 54.60 s (night headlights + neon), v003_f00409 13.63 s (sun flare) [OBS] |
| S7 | Camera never fully static; median held 0 % per video; longest near-static run 7-10 f | metadata v001-v005; v001_f00360-00419, v004_f01578-01600, v005_f00000-00059 [OBS] |
| S8 | Fast cutting, soft transitions: 142 shots in ~313 s, median 48 f; detector logs 108 dissolve/whip vs 49 hard cuts; dissolves ~10-15 f | v001 events f18-31, f44-54; visible blends v002_f00461, v002_f00822, v003_f00409, v004_f00956 [OBS/INT, automatic detection] |
| S9 | One caption style: 1-3 words, white #fdfafa-#fffcfb bold rounded sans, dark outline/shadow, centred, top edge at y = 446/640 (0.70 H) in every video, text cap height ~12-16 px (~2-2.5 % H) | v001_f00226, v002_f00298, v003_f00551, v004_f01714, v005_f00580 (measured) [OBS] |
| S10 | Large in-world readable text props (signs, newspapers, scoreboards) as story beats | v001_f00438 14.60 s, v002_f00906 30.20 s, v003_f00992, v004_f01086 36.20 s, v005_f00529 17.63 s [OBS] |
| S11 | Particles/secondary FX: dust, steam, sparkles, debris | v001_f00094 3.13 s (motes/glints), v002_f00038, v003_f00551 (steam puffs), v004_f00066 (sparkles), v005_f00024-00033 (dust) [OBS] |

Note the variance that is *allowed*: environment rendering ranges from painterly-toon (v002_f00843, v004_f01714:
flat-ish colour, stylised clouds) to near-realistic foliage/asphalt (v005_f00266; v005 mean saturation 0.279 vs
v001 0.538). [INT] Fidelity level is not the standard; density, lighting and integration are.

## Essential / nice-to-have / irrelevant
**Essential** (missing any one is noticeable within 1-2 s):
- S1/S2 character construction with consistent line weight and near-black (not pure black) outline.
- Scene-tinted characters + ground shadows (S3, S4).
- A dressed set behind every character shot; foreground or midground props for depth.
- Continuous camera drift/push on every shot; median shot length 1-2 s; no shot >~10 s without internal action
  (longest observed v003_s22 1109-1437 = 11 s contains 4+ reframes, see v003_s22 sheet).
- Motivated key light + atmosphere (haze, DOF, beams).
- Fixed caption style/position (S9).
- At least one physical payoff (break, spill, fall, pile) per video.

**Nice-to-have**: per-character accessories (rose, ID badge, hat badge: v001_f01149, v004_f01714); emotive symbols
(steam puffs, sweat drops: v003_f00551, v002_f01200); crowds of background extras (v002_f00843, v003_f01058);
POV shots (v005_f01638-01753); colour-coded heads for emotion (purple anger, v003_f00523 17.43 s; green sick,
v004_f00115 3.83 s); hero text props.

**Irrelevant** (do not spend budget): photoreal fidelity of the environment (v002/v004 are toon-shaded and still
read as premium); exact character anatomy/realistic hands; lip-sync accuracy beyond open/closed mouth shapes
(mouths mostly read as shapes: v001_f00209 vs f00226); fine texture detail below ~1/100 frame width (lost on phone).

## Rejection criteria (hard fails that block a final render)
R1 **Flat unlit card**: character fill is identical pure #ffffff in every shot regardless of light, no shade side.
R2 **Floating/sliding feet**: feet not touching ground or no cast/contact shadow in any full-body shot.
R3 **Static hold**: any run of >15 consecutive near-static frames (0.5 s). References: longest run with frame
   motion <0.5 (metadata/frames) is 7-10 f per video (v005_f00211-00220, v001_f01823-01831, v002_f01037-01045).
R4 **Empty set**: a character shot where >40 % of the frame is untextured floor/sky/wall with no props.
R5 **Inconsistent outlines**: line weight jumps >2x between shots at similar framing, pure #000 lines, or outline
   missing on some parts (limbs vs head).
R6 **Plastic/CG materials**: uniform glossy specular on wood/rock/fabric, no texture variation, default grey.
R7 **AI-generation tells**: character design drifting between shots (hat/clothes/colour change), melting or
   extra limbs, garbled pseudo-text on signs, warping background between frames, characters rendered as 3D
   shaded spheres instead of flat 2D with outline.
R8 **Caption drift**: caption position/size/style changes, more than ~3 words on screen, or caption covering the face.
R9 **No hook**: frame 0 shows a static establishing shot with no action.
R10 **Unmotivated physics**: objects pass through each other, debris never lands, props pop in/out without a
   cut or FX.

## Scoring rubric (1-10). 9-10 = indistinguishable in craft; 6 = acceptable to publish.
Compare candidate frames against the benchmark frames at the **same shot type** (CU vs CU, wide vs wide).

**1. Character design** - bench: v001_f01149, v002_f01243, v004_f01714, v003_f00551
- 1-3: generic emoji/3D sphere heads, pure black lines, no garment details.
- 4-5: correct construction but line weight uneven, generic torso, no accessories.
- 6-7: S1/S2 met; each character has 1-2 identity props (hat, badge); outline near-black.
- 8-10: distinctive silhouettes readable at 1/4 frame width; garment details (buttons, pockets) at reference density.

**2. Character consistency** - bench: v001_f00226 vs v001_f01228; v004_f00125 vs v004_f01714; v003_f00000 vs v003_f01377
- 1-3: identity props/colours change between shots. 4-5: same design, line weight drifts. 6-7: identical design,
  minor scale/line drift. 8-10: identical across all shots and lighting, only light tint changes.

**3. Character animation** - bench: v001_f00360-00419, v004_f01560-01619, v005_f00000-00033, v004_f00000-00045
- 1-3: sliding cut-outs, no pose change. 4-5: limb swings only, no anticipation, faces static.
- 6-7: expression changes per phrase, gestures with holds of 6-15 f. 8-10: anticipation/overshoot, secondary
  motion (hats, props), expression swaps timed to caption words (v002_f01179-01285).

**4. Environment quality** - bench: v001_f00226, v003_f01058, v005_f00593, v002_f00843
- 1-3: flat colour or single backdrop plane. 4-5: 3D set with few props, visible tiling.
- 6-7: dressed set with fore/mid/background layers. 8-10: specific, story-tied dressing in every shot, crowds/
  signage, depth cues (DOF, haze).

**5. Material quality** - bench: v001_f00094 (rock), v003_f00186 (ballast/rock), v002_f00298 (wood), v005_f00266 (asphalt/grass)
- 1-3: untextured or plastic. 4-5: textures present but uniform roughness. 6-7: believable stylised wood/rock/
  metal with variation. 8-10: wear, edge variation, materials respond correctly to light colour.

**6. Lighting** - bench: v001_f00000, v004_f00066, v005_f01638, v003_f00409
- 1-3: flat ambient, no shadows. 4-5: single sun, characters unlit. 6-7: motivated key + shadows, characters
  tinted. 8-10: practicals, volumetric beams, glow/bloom, warm-cool contrast, light used as story beat
  (golden winning card v004_f00066).

**7. Camera composition** - bench: v002_f00298, v003_f01377, v004_f01714, v005_f00266
- 1-3: locked camera, subject off-centre/cropped awkwardly, caption over face. 4-5: centred but static.
- 6-7: subject head in upper 25-55 % band, caption clear, continuous drift. 8-10: low-angle heroic/close
  foreground framing, push-ins on beats, layered foreground (v002_f00379 12.63 s).

**8. Object interaction** - bench: v002_f00000-00047, v001_f00438, v004_f01695 56.50 s, v005_f00580
- 1-3: props float near hands. 4-5: props attached but no weight. 6-7: hands meet props; props held/placed
  with contact. 8-10: props have weight and reaction (slam, toss, catch: v004_f01560-01575).

**9. Physics** - bench: v002_f00028-00047, v004_f00806-00834, v005_f01224-01251, v002_f01872-01905
- 1-3: no physical events or interpenetration. 4-5: canned fall without settling. 6-7: debris falls, lands, settles.
  8-10: many-body simulation (shards, tickets, cash) with bounce and piling, dust on impact.

**10. Overall scene quality** - bench: v001_f01149, v003_f00992, v005_f00593, v004_f00723
- 1-3: any R1-R7 hard fail. 4-5: one essential missing. 6-7: all essentials met. 8-10: frame could be swapped
  into a reference video without standing out.

**11. Editing / pacing** - bench: v001 shot list (31 shots/61 s), v003 (31/65 s), v002_f00461 dissolve, v005_f00000-00059
- 1-3: median shot >5 s or random hard cuts. 4-5: median 3-5 s. 6-7: median 1.3-2.5 s, mostly soft transitions,
  hook in first 1 s. 8-10: cuts land on caption words, payoffs on beat, ending visual button
  (v005_f01754-01782, v002_f01905).

**12. Captions** - bench: v001_f00226, v003_f00551, v004_f01714, v005_f00580
- 1-3: subtitles in block lines or default font. 4-5: word captions but wrong position/size. 6-7: S9 matched.
  8-10: word-synced to audio within ~2 f, 1-3 words, never overlaps a face.

## Open questions / low-confidence findings
- Frames are 360x640 JPEG; outline width (3-5 px) and hex values are approximate, and texture detail claims are bounded.
- Whether character shade comes from 3D lighting on a card or from hand-painted shading is not determinable [INT].
- Dissolve vs whip: the detector merges them; I visually confirmed dissolves only at the cited frames.
- Caption font family not identified; the "~2 f word sync" in the 8-10 band is an inferred target, not measured.
- Mouth shapes during speech were sampled only on a few sheets; lip-sync standards need an animation specialist.
