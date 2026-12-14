# Original Cartoon Studio — Claude Code Skill

A detailed Claude Code skill and production blueprint for creating original, cinematic, stylized-realistic 3D cartoon YouTube Shorts.

## Locked decisions

- Format: YouTube Shorts, vertical 9:16.
- Default duration: 45–60 seconds; adapt only when the user requests it or the story genuinely needs a different length.
- Frame rate: 30 FPS.
- Default resolution: 1080 × 1920.
- Character style: round, simple stickman-inspired heads; realistic human-proportioned 3D bodies, limbs, hands, shoes and detailed clothing. Every character always has a visible mouth and actively animated facial expressions.
- Character consistency: one master design language, reusable base mesh/rig where practical; vary skin tone, hairstyle, clothing and accessories.
- Environment style: believable, detailed, high-quality 3D with a clear cartoon aesthetic. Realistic materials, polished depth and cinematic lighting, while retaining designed/stylized shapes.
- Audio: narration only by default. The user generates voiceover in ElevenLabs and supplies the MP3. No music or sound effects unless explicitly requested.
- Subtitles: simple, readable subtitles by default.
- Rendering: balance visual quality and render speed; use preview/final profiles and never silently compromise final quality.
- Engine: Blender is the primary modelling, rigging, animation and rendering foundation. Three.js is optional for future real-time previews/tools, not the primary production renderer.
- Story focus: true stories first, with accurate research and a very strong opening hook.

## Install

Copy this folder into your Claude Code skills directory, for example:

```text
.claude/
  skills/
    original-cartoon-studio/
      SKILL.md
      references/
      templates/
      scripts/
```

If your Claude Code installation uses another skills directory, use that configured location.

## Start

1. Ask Claude Code to inspect the current project and machine.
2. Ask it to run `scripts/preflight.py`.
3. Let it scaffold the studio framework without overwriting existing work.
4. Build and approve a short visual prototype before a full production.
5. For each Short, Claude researches and writes the narration script first.
6. Copy the clean narration into ElevenLabs, generate the voiceover and upload the MP3.
7. Claude inspects the actual MP3 timing, then creates, renders, edits and verifies the Short.

This package contains the skill instructions, technical architecture, story system, visual bible, implementation plan, QA checklist and starter templates. It is not a prebuilt 3D asset library and does not guarantee Blender or FFmpeg is installed.
