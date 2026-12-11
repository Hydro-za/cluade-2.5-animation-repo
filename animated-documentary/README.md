# animated-documentary

A Claude Code skill for long-form (10-20 min) 2D animated documentaries in a flat bean-head cartoon style. It is drawn
entirely in code (Skia), with locked character and location identities, word-timed storyboards, narration plus an
optional music bed (no SFX), and automated QA that fixes what it can.

- **The skill file**: [.claude/skills/animated-documentary/SKILL.md](.claude/skills/animated-documentary/SKILL.md)
- Worked example: [examples/victor-lustig](examples/victor-lustig) (78 s opening of "The Man Who Sold the Eiffel Tower")
- Docs: [design](docs/DESIGN.md) · [style](docs/STYLE_GUIDE.md) · [characters](docs/CHARACTERS.md) ·
  [environments](docs/ENVIRONMENTS.md) · [animation](docs/ANIMATION.md) · [pipeline](docs/PIPELINE.md) ·
  [audio](docs/AUDIO.md) · [QA](docs/QA.md) · [install](docs/INSTALL.md)
- Agents: [.claude/agents/](.claude/agents) (all named `docu-*`: researcher, fact-checker, writer, reference-analyst, character-designer,
  environment-designer, storyboarder, animator, renderer, qa-reviewer)
- Setup (Linux / cloud): `bash setup.sh`. Tests: `python tests/run_tests.py`

Font: Lilita One (SIL Open Font License, `assets/fonts/OFL-LilitaOne.txt`).

## Separate from the shorts skill
Everything for this skill is inside this folder, including its own `.claude/` (skill, agents and a cloud setup hook).
It shares no files with `clipfact-shorts/`. To use it in a Claude Code cloud session, either open the session on this
folder, or just ask for a documentary: Claude finds the skill at `animated-documentary/.claude/skills/` and runs
`bash animated-documentary/setup.sh` first, as the skill tells it to.
