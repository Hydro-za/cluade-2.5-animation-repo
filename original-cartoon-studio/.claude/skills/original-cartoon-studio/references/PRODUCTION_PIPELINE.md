# Production Pipeline — ElevenLabs to Final MP4

## Overview

1. Claude researches and writes.
2. User copies the clean narration into ElevenLabs.
3. User generates and uploads MP3.
4. Claude analyzes actual audio.
5. Claude creates timed shots and animation.
6. Blender renders.
7. FFmpeg assembles video and simple subtitles.
8. QA verifies the final MP4.

## Stage 1 — Script delivery

Give the user:
- Final hook and narration script in a clean copy-ready block.
- Approximate spoken duration, clearly marked as an estimate.
- Separate suggested voice delivery direction.
- Separate animation beat outline.
- Research sources for factual stories.

Do not put shot instructions into the copy-ready ElevenLabs text.

## Stage 2 — Voiceover handoff

Tell the user to:
1. Copy the narration text.
2. Paste it into ElevenLabs.
3. Generate the voiceover using their chosen voice/settings.
4. Download the MP3.
5. Upload the MP3 to the Claude Code project.

Do not assume Claude can access the user's ElevenLabs account or generate audio there unless an authorized integration is explicitly connected.

## Stage 3 — Audio inspection

After upload:
- Identify exact duration.
- Inspect sample rate, channels, codec and peak/loudness where tools allow.
- Detect silence and pause regions.
- Create phrase/beat timing using audio analysis and careful listening where available.
- If speech-to-text alignment is available, use it as a timing aid and verify against the audio.
- Preserve the supplied voice. Do not time-stretch, denoise, pitch-shift or otherwise alter it without permission.
- If timing cannot be reliably extracted automatically, create a draft timeline and ask for review rather than pretending timestamps are exact.

The MP3 is the timing source. Do not use word-count estimates as final timing.

## Stage 4 — Shot breakdown

Create a shot manifest with:
- Shot ID.
- Start/end frame and time.
- Narration phrase or audio segment.
- Story beat.
- Location.
- Character IDs.
- Props.
- Character action and emotion.
- Facial expression and mouth activity.
- Camera shot size, angle, lens and movement.
- Lighting setup.
- Required assets.
- Subtitle phrase and timing.
- Render priority.

Use 30 FPS. Convert time to frames consistently. Avoid gaps, overlaps and unplanned black frames.

## Stage 5 — Animatic

Before final modelling and animation:
- Create a storyboard or simple 3D blockout.
- Place shot changes against the MP3.
- Check that visual events align with spoken emphasis.
- Confirm the first seconds are compelling.
- Confirm the ending pays off the hook.
- Review total duration and pacing.

## Stage 6 — Production

- Reuse the approved character base and rig.
- Build or reuse location kits.
- Model only what the camera needs, but make all visible details intentional.
- Animate body acting and facial expression.
- Keep mouths visible and animated when characters speak.
- Compose each shot vertically.
- Render previews before final output.

## Stage 7 — Subtitles

Default to simple subtitles:
- Accurate wording.
- Timed to speech.
- High contrast and phone-readable.
- Consistent font, size, placement and styling.
- Positioned away from faces and key props.
- No excessive bouncing, word-by-word effects or clutter unless requested.

## Stage 8 — Audio and edit

Default audio is narration only. No music or sound effects unless explicitly requested. Preserve the supplied narration and synchronize it to the video. Avoid unintended silence at the start/end. Do not add unlicensed audio.

## Stage 9 — Render and export

- Use Blender for scene rendering.
- Use FFmpeg when available for assembly, subtitles and encoding.
- Default output: 1080 × 1920, 30 FPS, MP4/H.264 with AAC audio where appropriate.
- Keep source `.blend` files, scripts, shot renders, logs and manifests.
- Use a preview render profile for iteration and final profile for delivery.
- Resume or rerender failed shots without rebuilding everything.

## Stage 10 — Verification

Use `ffprobe` or equivalent to inspect:
- File exists and is nonzero.
- Video stream present.
- Audio stream present.
- Duration.
- Width and height.
- Frame rate.
- Codec.
- Audio/video sync.
- Expected start/end.
- No missing or black frames where detectable.

Play the output or inspect representative frames. A successful FFmpeg exit code alone is not enough to claim the Short is verified.
