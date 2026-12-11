# ClipFact style spec — measured from the 5 reference Shorts

Merged from frame-by-frame analyses of v001–v005 (2 fps sweeps plus 30 fps bursts). The full per-video reports and
frames stay outside git, in `work/analysis/` and `work/frames/`. Source videos are 360x640, so every px figure below
was measured at 360 wide and multiplied by 3 for 1080 (about ±3 px).
Copy the **craft** only. Never copy their characters, stories or shots.

## 1. Camera: it never stops
- The camera moves in 46–72 % of frames. A true hold is never longer than about 0.6 s.
- Every shot gets a slow drift or push (2–4 %/s). On top of that, make one fast eased reframe every ~1.5 s:
  - 8–17 frames long
  - cubic ease, about 8 frames in and 10 frames out
  - optional 3–5 frame overshoot
- Optional handheld wobble: about 0.3–0.6° of noise on rotation, period 60–90 frames.
- Moves to use: push-in, pull-back and rise, crane, orbit, track or follow, whip, and crash-zoom (MS→ECU in about 27 frames).
- The camera sits low (0.3–1.0 m) with a wide lens: 24–35 mm on sets, 20–24 mm for wide and fly-through shots, 50–85 mm only for prop inserts.

## 2. Edit
- Average shot length is 2–3 s, with a new framing every ~1.5 s. That is 4–5 picture changes per 10 s.
- Hard cuts are the minority. Use these instead:
  - 6–8 frame dissolves that overlap moving cameras, and 2–3 frame dissolves inside a continuous flight
  - cuts at the peak of a motion-blurred whip
  - zoom-throughs: into a window, mirror, scope or train window
  - foreground wipes: a character crosses the lens
  - motivated whiteouts: dust cloud, explosion, muzzle flash
- 30–40 % of shots are **prop inserts** with no character: a calendar, coin, newspaper, scratchcard, fuse or gun barrel. Shoot them as ECUs, often top-down, at f/1–1.4.

## 3. Characters (2D cards in the 3D world)
- **Proportions:** head : torso : legs ≈ 1 : 0.95 : 1.3, so 3.2–3.6 heads tall. The head is about 1.1× wider than tall.
- **Head width as % of frame width:**

  | Shot | Head width |
  |---|---|
  | WS | 10–22 % |
  | MS | 20–28 % |
  | MCU | 35–46 % |
  | CU | 45–55 % |

  The default is a full-body MS, with the figure about 40 % of frame height.
- **Ink:**
  - Colour is warm near-black, #221b2a to #36181f, never pure black.
  - The head ring is thick-thin: about 2 % of head width on the lit side and 5–7 % on the shadow side, brush-like.
  - Limbs are single rubber-hose strokes, 4.5–6 % of head width, curving with no elbows; legs can show a sharp knee.
  - Ball hands, oval feet.
  - Face lines are 2.5–3 % of head width.
- **Light:**
  - The head is off-white, #f3f0ef to #fdead8, never pure #fff.
  - The card takes scene light. Mix the card's material about 60 % diffuse and 40 % emission by day; at night the scene colour dominates.
  - Add a faint cool shade crescent on the side away from the key, #d5d6ee.
- **Grounding:** always a soft contact blob under the feet (alpha 0.35–0.5). Real cast shadows only under hard exterior sun.
- **Costume detail:** vests and coats over shirts, buttons, lapels, pockets, suspenders, bow ties, neckerchiefs, hats. Hair shows as side tufts under the hat.
- **Groups:** 2–6 characters plus background extras (crowd cards).

## 4. Animation timing (30 fps)
- **Body:** transforms tween on 1s with eases. A pose move takes 4–5 frames, then holds for 10–20 frames.
- **Face:** expressions swap the whole drawing instantly, often with a small head bounce.
- **Mouth:** while talking, swap the mouth every 2–4 frames.
- **Blink:** 2 closed frames plus 1 half-closed frame.
- **Turns:** use separate front, 3/4, profile and back drawings, not rotation. A cheap version slides the face features across the head circle.
- **Walk:** 12–14 frames per step (24–28 per cycle) with a 2–3 % bob. A stop reaches a dead hold within 2–3 frames.
- **Exits:** a character can run out through the lens in 3 frames.
- **VFX appear in most beats:** dust puffs, steam, sparks, sweat drops, speed lines, debris, glow, rain, plus anger face-fill colour.

## 5. Sets, materials, lighting
- **Dense, crowded sets:**
  - 6–15 props per frame
  - floors covered in scatter: hundreds of rocks, tickets, litter
  - signage, bunting, crowds
  - foliage that fills the frame in exteriors
- **Hand-painted textures:**
  - brush mottling: noise, posterised to 3–4 tones, multiplied over the base colour at 0.25–0.4
  - drawn cracks, plank and plaster lines inside the textures
  - roughness 0.8–1.0, specular 0.1–0.2
- **Ink on the world** is mixed across the refs:
  - Line Art on props only, 2–4 px at 1080, about ¼–⅓ of the character line weight
  - or no ink at all, with the lines painted into the textures instead
- **Each location gets its own light and grade:**
  - noon: warm sun at 25–35° elevation, saturated blue sky fill
  - golden hour, storm, night: warm practical lights (2700–3200 K) against a teal or navy fill
  - interiors: lantern and candle pools, window shafts through volume haze
- **Shadows are saturated and hue-shifted, never grey.** Warm brown in amber interiors (#562b15), violet or cool (#252232) under daylight sun.
- **Atmosphere:** aerial haze, volumetric light shafts, floating dust, and bloom on lamps, sparks and glowing metal.
- **Depth of field everywhere:**

  | Shot | f-stop |
  |---|---|
  | Prop ECU | f/1–1.4 |
  | MCU | f/1.4–2.8 |
  | MS | f/2.8–4 |
  | WS | f/5.6–8, with a blurred foreground element |

## 6. Captions
- **Font:** Montserrat ExtraBold or Black class, white.
- **Size:** cap height 45–54 px at 1080 (font size about 72 px).
- **Outline:** 6 px black stroke plus a hard drop shadow 6–9 px straight down.
- **Position:** centred at 70.2–71.6 % of frame height, fixed.
- **Text:**
  - 1–3 words per card, about 70 % single words
  - sentence case with punctuation kept
  - a new card on each word onset
- **No highlight colour in any reference.** Our yellow keyword highlight came from the owner's brief and is a config switch.

## 7. Grade
- Saturation and brightness differ per location: warm amber interiors, bright saturated exteriors.
- Lifted warm blacks (about 13/255), mild vignette (corners 0.85×).
- At night the vignette gets deep (corners 0.25–0.35×) with strong bloom.
- Overall brightness is higher than our render: mean about 163/255 against our 142.

## 8. Gaps in our render, ranked by how many analyses named them
1. Static camera and plain cuts (5/5).
2. Sets bare and clean CG: no painted texture, clutter or foreground layer (5/5).
3. One flat daylight: no practicals, haze, volumetrics or bloom; shadows grey (5/5).
4. No prop inserts or VFX (4/5).
5. Characters too big in frame or unlit pure white; even ink ring instead of thick-thin (4/5).
6. Captions too small and thin, with no drop shadow (5/5).
7. Too little drawing-swap acting: few mouths, no turn drawings (3/5).
