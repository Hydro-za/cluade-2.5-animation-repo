# Studio audit

What the pipeline has today, what the demo milestone (`productions/demo_001`) added, and what
is still missing compared with the reference quality bar.

## Systems that exist and work

| System | Where | Notes |
|---|---|---|
| Manifest (shots, beats, camera, cast, props) + validator | `manifests.py`, `tests/` | Shot specs are data; validation runs before any render. |
| Characters: round-head ink figures, varied bodies, wardrobe | `characters/base_model.py`, `customization.py` | Toon two-tone shading, inverted-hull outlines, cuffs, hems, belts, gloves. |
| Rig: IK hands/feet with poles, face drivers | `characters/rigging.py`, `expressions.py` | Eyes, brows, visemes, blinks. |
| Acting: actions, pose-to-pose gestures, look-at, walks with planted feet | `animation/performance.py` | idle, reach, notice, react_surprise, point, shrug, wave, think, hands_on_hips; `walk_to` beats. |
| Camera: sizes, angles, azimuth, lateral, movements, DOF | `camera/vertical.py` | 9:16 framing check (safe area). |
| Sets: street, interiors, airliner cabin | `environments/` | Cabin has seat rows, bins, windows with shades, galley with curtain and exit sign. |
| Lighting: sun + sky, interior key spot, cove and aisle wash lights, grade | `environments/lighting.py`, `scene_builder.py` | |
| Render runner with profiles, resume, per-shot hash | `rendering/` | `final_cpu` profile for the CPU box. |
| Assembly, transitions, subtitles, audio mix, QA report | `editing/`, `qa/` | |

## Added for the demo milestone

- **Object interaction**: story props can slide (`"slide": {"from","to","by"}`), and a reaching
  hand follows the moving object every frame (`world_of` in `scene_builder.py`). The demo pulls
  a window shade down by its tab.
- **Sight-line QC**: `_sight_line` casts a ray from the lens to the subject at the first, middle
  and last frames. If a wall or set piece blocks it, a full render is refused ("SHOT REJECTED",
  exit 3). This catches cameras placed inside walls, which used to give black frames.
- **Cabin**: front galley and bulkhead, six aisle wash lights, glowing ceiling, seatback screens.
- **Key light** moved overhead and softened, so the head no longer smears a shadow on the wall.
- **Resume fix**: an interrupted render now keeps its frames (the hash is written before rendering).

## Gaps (honest list)

- No FK/IK switching or hand-pose library. Hands are mitten gloves with one curl value.
- Grabbing is a reach to a point plus a prop that moves. There is no parenting of the prop to the
  hand and no contact solver, so a long carry would need new work.
- Sitting down and standing up are not animated transitions. Characters are placed seated or standing.
- Camera placement is manual (azimuth and lateral per shot). There is no automatic search for an
  unblocked angle. The sight-line check only reports.
- Walks are procedural. There are no weight shifts on turns and no anticipation before a start.
- Rendering is CPU Cycles: about 1.3 min per 1080x1920 frame at 10 samples. A GPU would allow the
  96-sample `final` profile with motion blur.
- Compared with the reference short, our cutting is slower (2.8 s average shot there), and there
  are no 2D-style inserts (diagrams with arrows, thought bubbles) except the window diagram.
