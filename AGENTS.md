# AGENTS.md

Conventions for AI assistants in this repo (Snake RL environment and bot framework).
Bot-specific conventions live in `bots/AGENTS.md`.

## Commands

Run both after changing the environment or bots:

- `python -m tests.test_env`
- `python -m tests.test_bots`

## Code style

- Use modern Python features where relevant.
- No duplicated code; extract reusable methods.
- Prefer imports over fully qualified class names (unless they collide).
- Avoid unnecessary intermediate variables.
- Keep UI code thin: put logic in non-UI modules so it stays unit-testable.

## Never

- Never fork code for an experiment; make it a `SnakeConfig` option.
- Never rely on unfixed seeds; runs must be reproducible by default.
- Never commit `results/` or `models/` (generated, gitignored).
- Never add a runnable command (CLI flag, script, `python -m` entry point) without documenting it in `CHEATSHEET.md` (what it does, an example invocation, flag defaults).