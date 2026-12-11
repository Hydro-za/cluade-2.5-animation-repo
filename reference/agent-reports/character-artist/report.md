# Character design: analysis of v001–v005

Role: Character Design Specialist (agent report, saved by the Production Director because the harness blocks
sub-agents from writing report files). Method: per-shot overview of all 142 auto-detected shots (one middle frame
each), per-shot and 2 s sheets for character shots, 7 characters measured on gridded 2x crops of the 360x640 frames,
luma run-lengths across outlines/limbs, colours = median of a 9x9–13x13 patch (Python/PIL). Precision ±3 px on
strokes, ±5 px on body lengths. **W** = head width incl. outline, **HH** = head height. Crowns under hats are
estimated (±8 % on any HH taken under a hat). Hypotheses from the earlier 20-Short study
(`claude-animated-shorts/references/reports/characters.md`) are marked *confirmed*, *corrected* or *new*.

## Summary
1. **[OBS]** One kit in all 5 videos: large near-white round head, coloured capsule ("bean") torso, single dark-ink
   strokes for arms and legs, small ink-blob hands and feet. No neck, ears or nose (front view).
   v001_f01214 (40.47 s), v003_f01686 (56.20 s), v004_f00022 (0.73 s).
2. **[OBS]** Head is round, H/W ≈ 0.93–1.03, and wide: 0.26–0.49 of frame width in medium shots. v004_f00757 (25.23 s): W 175 px.
3. **[OBS]** Adult build ≈ 3.6–3.7 HH (v001_f01214, v002_f00504 16.80 s); stocky variant ≈ 2.3 HH (v003_f01686). *Confirmed* (earlier median 3.5 HH) plus a short-legged variant.
4. **[OBS]** Limb strokes 0.045–0.06 W in the outline's plum-brown ink (#2b1722–#492432). Head outline 0.035–0.075 W, thicker on the shadow/bottom side. *Confirmed.*
5. **[OBS]** Heads are near-white on every character (#f7ebeb–#fbf7f4, luma 239–250); characters are told apart by hats, hair, torso colour and props, not skin. *New relative to ClipFact's skin tones.*
6. **[OBS]** Default eyes: solid ink ovals, no sclera, no catchlight, 0.28–0.30 W apart. White ring eyes (0.22 W) only for shock or glasses. v003_f01686, v002_f01147 (38.23 s).
7. **[OBS]** Expressions = brows (thick tapered ink) + eye-shape swaps + a few mouth types (dash, smirk arc, teeth-grid box, dark O). Strong emotions add FX: purple face + steam, glowing red eyes, veined spiral iris, sweat drop.
8. **[OBS]** Characters are lit by the scene: colour cast (green-yellow v004_f00100, amber v005_f01613) and real ground shadows (v001_f01214, v002_f00504). Soft painted shading: face edge ×0.86–0.90, torso gradient to ≈×0.65, light rim on the lit edge.
9. **[OBS]** Role = one hat + one or two props/badges (top hat & rose, sheriff hat with sunglasses, green visor, lanyard ID, newsboy cap); ≤ ~5 clothing marks per torso.
10. **[INT]** ClipFact's `char_draw.py` has roughly the right head ratio and height. What makes it read "clip-art": limbs ≈3× too thick (filled tubes with seams), skin mitten hands 2× too big, large shoes, ears, white-sclera eyes 0.38 W apart, brows in hair colour, thin uniform ink (0.033 W), flat-bottomed torso, hard-edged shadow shape.

## Proportions (360x640 frames)
| Character (frame) | W px | H/W | Torso h / HH | Torso w / W | Legs / HH | Total HH | Limb stroke / W | Head outline / W |
|---|---|---|---|---|---|---|---|---|
| Top-hat man v001_f01214 | 120 | ~0.9 (crown under hat) | 0.97 | 0.62 | 1.5 | ~3.6 | 0.06 (7 px) | 0.05–0.06 sides, 0.075 chin (9 px) |
| Miner v001_f01214 (right) | ≥100 (cropped) | — | ~1.0 | ~0.9 (stout) | ~1.6 | — | 0.06 | — |
| Farmer v002_f00504 | 95 | ~0.93 (est.) | 1.36 (bib overalls) | 0.58 | 1.4 | ~3.7 | 0.07 | — |
| Engineer v003_f01686 | 160 | ~0.93 (cap) | 0.75 | 0.70 | 0.52 | ~2.3 (stocky) | 0.06 (10 px) | 0.03 thin / 0.07 thick |
| Clerk v004_f00022 | 150 | 1.00 incl. hair | — (desk) | 0.60 | — | — | arms 0.053 | 0.04–0.05 |
| Clerk v004_f00757 (25.23 s) | 175 | 1.03 incl. hair | 0.90 | 0.63 | >1.0 (cropped) | — | 0.045 | 0.035 left / 0.075 right (shadow side) |
| **Reference range** | | **0.93–1.03** | **0.75–1.0** | **0.58–0.70 (stout 0.9)** | **0.5–1.5** | **2.3–3.7** | **0.045–0.07** | **0.035–0.075, mean ≈0.055** |

[OBS] Hands: ink ovals 0.07–0.10 W (v001_f01214 ≈10 px on W 120). Feet: short ink ovals/strokes ≈0.12–0.16 W long
(v001_f01214, v003_f01686). No visible knee or elbow, only a smooth bend (v003_f00029 0.97 s, crouch). Arms start inside
the torso's side edge ≈0.2–0.3 HH below the chin; akimbo to dot hands at the hips (v004_f00022) or clasped in front (v001_f01214).

## Head & face
- [OBS] **Shape:** near-circle, slightly wider than tall, fuller jaw. Outline thicker toward chin and shadow side: 9 px chin vs 6–7 px sides (v001_f01214). Thick:thin ≈ **1.5–2:1**, not the 3.5:1 of the earlier study. *Corrected.*
- [OBS] **Features low and close.** v003_f01686: eye centres at head-centre height, 0.27 W apart (43 px), mouth at +0.19 W. v004_f00022: eyes 0.30 W apart, brows −0.10 W, mouth +0.28 W. *Confirmed* (≈0.26 spacing earlier).
- [OBS] **Default eye:** solid ink vertical oval ≈0.09 × 0.13 W (v004_f00757) or a smaller dot (v002_f01237, 41.23 s). No catchlights in 30+ faces. Under a hat brim a lidded half-oval gives "smug" (v002_f00311, 10.37 s).
- [OBS] **Brows:** thick ink strokes 0.15–0.20 W long, ≈0.04 W thick, tapered, always ink-coloured even with brown hair (v004_f00022, v004_f01493 49.77 s).
- [OBS] **Hair:** flat cap shape over the top 30–40 % of the head with one or two ink part lines and a side bang (v004_f00022, v003_f00029). No highlight stroke.
- [OBS] **Moustaches:** solid dark-brown shapes (#483037, v005_f00789 26.30 s) or curly handlebars (v001_f01461 48.70 s), ≈0.35–0.45 W wide, where the mouth would be.
- [OBS] **No blush, no nose, no ears** in any front view. *Confirmed.*

## Expressions catalogue
| Expression | Construction | Frame |
|---|---|---|
| Neutral | ink dot eyes, small flat mouth | v002_f01237 (41.23 s) |
| Smug / unimpressed | lidded half-oval eyes, flat brows, small smirk | v002_f00311 (10.37 s), v004_f00515 (17.17 s) |
| Content / pleased | ∩ closed-arc eyes, small smile | v004_f01714 (57.13 s), v001_f01214 |
| Wink | one eye an arc, other a dot, smile arc | v001_f00053 (1.77 s) |
| Monocle wink | monocle ring eye, other closed, raised brow | v001_f01626 (54.20 s) |
| Determined / angry | thick V brows on lidded ink ovals, tiny mouth | v004_f00022, v004_f01493 |
| Gritted teeth / strain | white rounded-rect mouth ≈0.25–0.3 W with a 4–5 cell ink grid | v001_f01214 (miner), v004_f00100 (3.33 s) |
| Shock | white ring eyes ≈0.22 W with small pupils, dark open O | v002_f01147 (38.23 s), v003_f01947 (64.90 s) |
| Worried / nervous | ring eyes (glasses) + temple sweat drop, flat mouth | v003_f01011 (33.70 s) |
| Uneasy | dash eyes, wavy mouth | v001_f00689 (22.97 s) |
| Talking | open dark mouth, half-lidded eyes | v004_f01539 (51.30 s) |
| Rage, escalating | white face (f494) → purple face #9f4ac7 with teeth (f523) → steam (f551) | v003_f00494–00551 (16.47–18.37 s) |
| Fury | red glowing eyes under V brows, bared-teeth moustache | v005_f00897 (29.90 s) |
| Terror / fixation | ring eyes with red veined spiral irises, amber light | v005_f01613 (53.77 s) |

[INT] Expression is a *swap* system (eye shape + brow angle + mouth type) with colour/FX overlays at the top of the
scale. Expressions hold for a shot and read as poses.

## Outline & shading
- [OBS] **Ink colour** (median of luma<70 pixels around heads): #2d1920 (v001_f01214), #251c2c (v002_f00311), #433038 (v003_f01686), #3c2d2f (v004_f00022), #3d3237 (v005_f00789). Warm plum-brown, never pure black. Limbs same ink (#2f1419–#492432).
- [OBS] **Line quality:** hand-drawn; leg strokes wobble ±1–2 px along their length (v001_f01214).
- [OBS] **Face shading:** soft gradient, not a cel edge: luma ≈248 falling to 213–225 (×0.86–0.90) over the outer 15–20 % on the shadow side (v002_f00311, v001_f01214). *Confirmed.*
- [OBS] **Torso shading:** stronger. v004_f00757: #dbba55 lit edge → #c98a16 → #905a22 shadow (×0.65). v003_f01686 teal vest #8fe4d0 → #3db3a0 → #24897b. Light rim just inside the lit edge.
- [OBS] **Scene light:** face #f0efa4 under green-yellow (v004_f00100), #f9d3a2 under amber night light (v005_f01613); real cast shadows on 3D ground (v001_f01214, v002_f00504).

## Clothing & role signalling
- [OBS] One hat per role, sitting low (covers 25–40 % of the head), tilting with it: top hat (v001_f01214, brim ≈1.1 W), cowboy/sheriff (v001_f00053, v005_f00789, brim ≈1.5 W), beanie, straw hat, bowler, newsboy cap, green visor (v002_f01147).
- [OBS] One or two props/badges: rose and buttons (v001_f01214), lanyard ID and tie (v004_f00022), sunglasses on hat (v005_f00789), pens in pocket (v002_f01237), polka bow tie (v002_f00311), suspenders (v003_f01686).
- [OBS] Clothing = flat colour clipped to the bean, thin inner lines and dot buttons, no fabric folds.

## Colour
| Element | Hex samples |
|---|---|
| Faces | #f8eeef, #efeffa, #f7ebeb, #fbf7f4 (lit); shadow ≈×0.88 |
| Torsos | teal #68dfc9 / #58cab7 / #4d9e83 / #25a88f, mustard #fbbd29 / #ca8c13, blue overalls #3d71c4, khaki #b8a479 |
| Hats & hair | beanie #db9f29, hair #ae5e3d, sheriff hat #976c45, cap #5465a4 |
| Ink | #251c2c–#433038 |
| Moustache | #483037 |

[INT] Saturated mid-value torsos + near-white faces: the face is always the brightest shape in the frame.

## Consistency
- [OBS] Recurring characters keep hat, torso colour and props in every shot: v004 clerk (brown hair, mustard bean, red lanyard, blue tie) v004_f00022/f00757/f01646/f01714; v003 railroad boss (bowler, mustard coat) v003_f00409–00637; v002 bettor (small hat, teal bean, red polka bow tie) v002_f00162–00352.
- [OBS] Drawn proportions shift slightly with framing: v003 engineer reads 2.3 HH in close-up (v003_f01686), taller in wides (v003_f01759). [INT] Partly camera angle on a flat card.

## How ClipFact should build its OWN characters to this standard
[REC] Keep the cut-out card approach (part PNGs on planes, scene-lit material so cards tint and cast shadows).
Changes to `clipfact-animation-producer/scripts/blender/char_draw.py` (ratios ÷ head width W):

| Item | ClipFact now | Target from references | Change |
|---|---|---|---|
| Head H/W, total HH | 0.93, head_ratio 3.4 | 0.93–1.03, 3.4–3.7 (stocky 2.3–2.8) | keep; add `build: stocky` preset (legs 0.6 HH) |
| Head ink width | ≈0.033 W uniform | 0.04 W thin → 0.075 W thick (shadow/chin) | variable-width ring, ×1.7 mean |
| Ink colour | #2a1a2e | #2d1920–#433038 | #33222a |
| Legs | filled tubes ≈0.16 W with knee seams | single ink stroke 0.055 W | one bent ink stroke, no seam |
| Arms | tubes 0.13–0.145 W, sleeves, skin forearms | ink stroke 0.05 W | same as legs; drop sleeve/skin |
| Hands | skin mitten ⌀≈0.15 W + thumb | ink oval 0.08–0.10 W | ink dot r = 0.045 W, no thumb |
| Feet | shoe ovals ≥0.25 W | ink ovals 0.12–0.16 × 0.05–0.07 W | shrink ≈45 %, ink |
| Torso | trapezoid, flat bottom | capsule 0.58–0.70 W (stout 0.9), widest at 55–70 % height, round bottom | new bean path, height 0.75–1.0 HH |
| Arm attachment | in front of torso from shoulder_x 0.30 hw | emerges inside torso edge 0.2–0.3 HH below chin | draw arm root behind the bean edge |
| Ears | r 0.075 hh | none | delete |
| Default eye | white ovals with pupil | solid ink oval 0.08–0.09 × 0.11–0.13 W | new `open`; sclera only for shock |
| Eye spacing / height | 0.38 W at 0.56 hh | 0.27–0.30 W at 0.50 hh | ex 0.19 hw → 0.145 hw; y 0.56 → 0.50 |
| Brows | hair colour | ink, tapered 0.045 → 0.02 W, 0.18 W long | ink, taper |
| Mouth | atlas incl. tongue | dash, smirk, dark O, teeth-grid box 0.28 W, wavy | add `teeth`, `wavy` |
| Face shading | hard crescent | soft gradient to ×0.88 over outer 15–20 % | blurred gradient |
| Torso shading | hard band ×0.78 | gradient ×1.0 → ×0.65 + lit-edge rim | gradient + rim |
| Hair | highlight stroke | flat with 1–2 ink part lines | remove highlight |
| Hats | sit on top | cover top 25–40 %, brim 1.1–1.6 W | lower seat to 0.62–0.75 hh |
| Line quality | perfect Béziers | ±1–1.5 % W wobble | seeded stroke noise |
| Skin | #f1c7a1 (luma ≈207) | near-white, luma 240–250 | see Open questions |

[REC] Extend atlases with `lidded`, `wink`, `ring_shock`, `ring_glasses`, `glow_red`, `spiral_veined`; overlay FX
(face tint toward purple, steam puffs, sweat drop). Keep designs original: ClipFact's own hats and props.

## Rejection criteria for characters
1. Any limb a filled tube wider than 0.08 W, or with visible joint seams.
2. Hands wider than 0.12 W, skin-coloured, or with fingers/thumbs (unless a prop shot needs them).
3. Head outline mean below 0.04 W, or pure black (#000–#111).
4. Default eyes with white sclera or catchlight, or spacing above 0.34 W.
5. Ears, blush or nose in front view.
6. Torso with a flat bottom or square silhouette.
7. Character not tinted by scene light, or no ground contact shadow.
8. Recurring character changes hat, torso colour or prop between shots (check against turnaround.png).
9. More than ~5 clothing marks per torso, or fabric fold detail.
10. Face not the brightest shape on the character (face luma < torso luma + 40).

## Open questions / low-confidence findings
- **Near-white heads** are a strong signature of the original creator. ClipFact may prefer pale but varied skin (luma ≥ 225) to keep the brightness logic while staying distinct. Owner decision.
- Total-HH values carry ±8 % (crowns hidden by hats; bare-head full-body frames are rare).
- Thick/thin 1.5–2:1 here vs 3:1 earlier: re-measure at 1080p.
- Painted vs lit torso rim/gradient cannot be separated from stills ([INT]: both).
- Walk timing left to the animation specialist.
- v004 close-up H/W 1.03 includes hair; bare skull ≈0.95.
