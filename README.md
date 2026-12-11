# Animation repo

| Folder | What |
|---|---|
| `clipfact-shorts/` | ClipFact Shorts: Claude Code skill (`clipfact-shorts/.claude/skills/clipfact-shorts/`), reference analyses, example characters and test shot. See `clipfact-shorts/README.md`. |
| `animated-documentary/` | Long-form (10-20 min) 16:9 2D animated documentaries: Claude Code skill (`animated-documentary/.claude/skills/animated-documentary/`), its own `docu-*` agents and `setup.sh`. Fully separate from ClipFact. See `animated-documentary/README.md`. |

The root `.claude/settings.json` runs the ClipFact setup hook in Claude cloud sessions (installs Blender + deps once).
