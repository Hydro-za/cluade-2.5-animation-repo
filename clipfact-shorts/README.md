# ClipFact Shorts

A Claude Code skill (`.claude/skills/clipfact-shorts/`) plus everything it needs: the reference analyses
(`reference/`, no video pixels), example characters (`assets/characters/`) and a test shot (`productions/test-street/`).

Open this repo in Claude Code (local or a claude.ai/code cloud session) and ask for a ClipFact Short. In a cloud
session the SessionStart hook installs Blender 5.3.1 and the Python deps on first start (needs network access to
download.blender.org). See `.claude/skills/clipfact-shorts/SKILL.md` for the pipeline and `HANDOFF.md` for open work.
