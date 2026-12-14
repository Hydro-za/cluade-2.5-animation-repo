# Implementation Plan

Build in small, tested phases. Do not generate a giant codebase in one pass.

## Phase 0 — Preflight and scaffold
- Inspect existing repo and machine.
- Detect OS, CPU, RAM, GPU, disk, Blender and FFmpeg.
- Verify Blender background launch and tiny test render.
- Create project structure without overwriting existing work.
- Record versions and paths.

Acceptance: a truthful preflight report and a successful tiny render, or a precise blocker report.

## Phase 1 — Vertical render foundation
- 9:16 camera template.
- 1080 × 1920, 30 FPS.
- Stylized test environment.
- Render short image sequence.
- Assemble MP4.
- Verify metadata and playback.

Acceptance: verified 3–5 second vertical test video.

## Phase 2 — Environment and visual identity
- Build one exterior street corner and one interior.
- Create material palette and node groups.
- Test realistic-looking stylized surfaces and bevels.
- Develop key/fill/rim/practical lighting presets.
- Compare outline methods.
- Approve representative frames.

Acceptance: polished environment frame with clear cartoon identity, dimensionality and coherent lighting.

## Phase 3 — Universal character
- Model master round-headed character with realistic human body proportions.
- Create consistent facial design with visible mouth.
- Rig body and face.
- Create skin/hair/clothing variants.
- Create basic expressions and actions.
- Test acting and contact.

Acceptance: character reads consistently from multiple angles, mouth animates, expressions are clear, body mechanics are convincing.

## Phase 4 — Story and audio timing
- Create story/hook workflow and research log.
- Create copy-ready ElevenLabs script output.
- Inspect uploaded MP3.
- Generate beat and shot timing.
- Create subtitle timing.

Acceptance: MP3 duration and shot timeline are aligned and reviewable.

## Phase 5 — Shot manifest and scene builder
- Define and validate shot JSON.
- Build asset registry.
- Assemble characters, props, environments, lights and cameras from manifests.
- Produce a sample three-shot sequence.

Acceptance: valid manifest builds shots and invalid references fail clearly.

## Phase 6 — Animation and camera library
- Pose blocking and action reuse.
- Walk, run, point, react, turn, reach and prop interaction.
- Camera rigs: locked, push-in, pan, follow, reveal and tracking.
- Vertical safe-area guides.
- Facial acting and mouth animation.

Acceptance: varied, purposeful three-shot sequence with no dead/static acting.

## Phase 7 — Render queue and edit
- Independent shot rendering.
- Logs and render manifests.
- Resume failed jobs.
- Assemble shots in correct order.
- Add narration and simple subtitles.
- Export MP4.

Acceptance: verified 20–30 second test Short.

## Phase 8 — QA and repair loop
- Automated metadata, missing-frame, black-frame, audio and file checks.
- Visual review for story, hook, acting, composition, continuity, intersections and dead air.
- Fix source scenes and rerender affected shots.

Acceptance: QA report blocks final delivery when critical checks fail.

## Phase 9 — Production hardening
- Versioned asset library.
- Project templates and backups.
- Regression test scenes.
- Render time estimates from measured hardware performance.
- Clear installation and troubleshooting docs.

Acceptance: a new Short can reuse existing assets and systems reliably.

## First creative milestone

Create a 10–15 second test:
1. Establish a detailed stylized-realistic street.
2. Introduce the approved round-headed character with realistic body/clothing.
3. Show a short action with visible facial expression and animated mouth.
4. Use deliberate camera framing and cinematic lighting.
5. Render and inspect before scaling up.
