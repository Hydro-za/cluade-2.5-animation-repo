# Style reference

## What was analysed
`geese_vertical/` is the analysis of a local copy of "The Geese That Saved Rome" (`geese_that_saved_rome.mp4`,
1080x1920, 30 fps, 48.35 s, vertical). It was made with `python tools/analyze_reference.py <mp4> reference/geese_vertical`.
The video itself is **not** in this repo (it is someone else's work). Only the measurements and a small contact sheet are kept, for style study. The full-size
per-shot frames (`frames/`) are regenerated locally by the analyser and are git-ignored.

**Unconfirmed:** the brief points to a 16:9 YouTube upload (id `T5F3PhsWMAo`) as the intended reference. That
video was not downloaded, so it is unconfirmed that it's the same piece. The vertical file shares the same art style. If the
16:9 version differs (pacing, captions, framing), run the analyser on it and update `docs/STYLE_GUIDE.md`.

## Measurements (vertical cut)
- 19 shots: mean 2.54 s, median 2.37 s, range 0.67-7.43 s.
- Transitions: 12 cuts, 4 flash (a run of 1-3 frame cuts), 1 white flash, 1 dissolve.
- Camera: almost every shot slowly pushes in (×1.06-1.18) and/or pans or tilts; only 2 of 19 shots are holds.
- Outline: median ≈ 9 px at 1080 px wide, a dark plum rather than black.
- Near-still frames: 6 of 1450, so something is always moving.

## Style notes (by eye)
Round bean heads with small dot eyes, pink blush and dark-red open mouths with pink tongues; tube limbs, mitten hands, oval
shoes; soft contact shadows; flat-colour backgrounds with the same ink; a paper-grain texture and vignette; strong time-of-day
palettes (warm ochre days, deep navy nights); a white-flash transition that fades in over ~8 frames.

How these map to the engine: `docs/STYLE_GUIDE.md`.
