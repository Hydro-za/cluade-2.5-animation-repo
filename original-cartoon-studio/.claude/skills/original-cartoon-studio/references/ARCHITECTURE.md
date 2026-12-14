# Technical Architecture

## Decision: Blender first, Three.js optional

Blender is the primary production foundation because the studio requires modelling, character rigging, animation, materials, lighting, cameras, rendering and compositing. Build a reusable production framework around Blender rather than writing a new general-purpose renderer.

Three.js may be added later for browser-based previews, interactive scene inspection or lightweight visualization. It is not required for final renders and must not duplicate Blender's production responsibilities without a clear benefit.

## System layers

```text
Creator request
  -> Story research and hook workshop
  -> ElevenLabs-ready narration
  -> User-generated MP3
  -> Audio timing and shot manifest
  -> Production orchestrator (Python)
       -> Asset registry
       -> Character/rig library
       -> Environment kits
       -> Material and lighting library
       -> Camera and animation tools
       -> Blender scene builder
       -> Render queue
  -> Shot renders
  -> FFmpeg assembly and subtitles
  -> MP4 verification and QA report
```

## Suggested package

```text
cartoon_studio/
  __init__.py
  config.py
  project.py
  manifests.py
  audio/
    inspect.py
    timing.py
    subtitles.py
  stories/
    research_log.py
    script_package.py
  assets/
    registry.py
    validation.py
  characters/
    base_model.py
    rigging.py
    customization.py
    expressions.py
    actions.py
  environments/
    modular_kit.py
    set_dressing.py
    materials.py
    lighting.py
  camera/
    vertical.py
    composition.py
    rigs.py
  animation/
    blocking.py
    timing.py
    validation.py
  rendering/
    profiles.py
    queue.py
    blender_runner.py
    manifest.py
  editing/
    ffmpeg.py
    subtitles.py
  qa/
    checks.py
    report.py
```

## Data contracts

Use JSON manifests as the source of truth for shots and assets. Validate required fields, IDs, frame ranges, paths, asset dependencies and supported camera values before rendering.

## Character library

Create one approved master character design. Build reusable base geometry and rig where practical. Character variants should be data-driven: skin material, hair asset/material, clothing set, shoes and accessories. Keep the same proportions and face design across cast members.

## Environment library

Start with modular kits, not a full procedural city generator:
- Street and sidewalk sections.
- Building facades, roofs, windows and doors.
- Interior wall/floor/ceiling modules.
- Furniture and everyday props.
- Trees, shrubs and street furniture.
- Material and lighting presets.

## Rendering profiles

- Preview: low resolution percentage and samples for quick blocking.
- Lookdev: medium quality for representative frames.
- Final: target 1080 × 1920, 30 FPS, quality settings tested on the available hardware.

Record settings and never silently downgrade final quality.

## Reliability

- Detect missing dependencies before work.
- Preserve logs and source files.
- Validate assets before rendering.
- Render shots independently where practical.
- Resume failed jobs.
- Rerender only changed shots.
- Keep a render manifest and QA report.
