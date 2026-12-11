# Style guide

The style comes from measuring the reference (`reference/geese_vertical/ANALYSIS.md`, made by
`tools/analyze_reference.py`) and from looking at its frames. Match the *style family*. Never copy shots or characters.

## Measured from the reference
| Property | Reference | Our default |
|---|---|---|
| Shot length | mean 2.54 s, median 2.37 s (0.67-7.43 s) | 2-6 s. Documentary explanation can hold longer, but something must move |
| Transitions | cut 12, flash 4, white flash 1, dissolve 1 | mostly `cut`, `flash` on time/place jumps, `xfade`/`dip` between chapters |
| Camera | nearly every shot pushes in (×1.06-1.18) or pans/tilts; 2 holds of 19 | every scene has camera keys + noise drift |
| Outline | median 9 px at 1080 px wide, plum-black | ink `#3b2230`, width scales with the character (≈9 px at scale 1) |
| Stillness | 6 near-still frames of 1450 | QA fails any freeze ≥ 0.5 s |

## Characters
- A round "bean" head (a superellipse, squareness 2.2-3.0) roughly as wide as the shoulders. The head is about 1/3 of the height.
- Small black dot eyes with one white highlight. Brows are simple bars that carry the expression.
- Pink blush ovals. A dark-red open mouth with a pink tongue when talking or shouting.
- Tube limbs (the ink stroke under the fill stroke, so joints are seamless), mitten hands, oval shoes.
- Soft plum contact shadow under the feet. Characters never float.
- Read each character by silhouette first: hat, height, build. Then by palette. Then by face details.

## Backgrounds
- Flat colour shapes, one ink colour, minimal detail at distance. The detail and saturation of the foreground are higher.
- 3-5 parallax layers (sky 0, far 0.2-0.4, mid 0.6-0.8, ground 1, foreground 1.2-1.4).
- Time of day is a palette + grade: day (blue sky, warm light), golden (orange), dusk (purple/pink), night (navy, lit
  windows and lamps glowing), interior (warm).
- A paper grain + vignette overlay on every frame. Documents and signs use diegetic language (French in Paris).

## Text on screen
- Captions: Lilita One, white with a dark edge and drop shadow, ≤ 7 words, bottom centre, synced to word groups.
- Labels: a red ribbon banner with cream text (place names, dates). Stamps: a rotated red outline word that slams in.
  Counters: big numbers that count up. Arrows and crosses in ink + yellow/red.

## Do / don't
- Do: exaggerated poses with anticipation and overshoot, expressions changed on the beat of a word, an insert shot
  for every document and number.
- Don't: gradients on characters, pure black, thin outlines, photoreal textures, logos, real photos, SFX.
