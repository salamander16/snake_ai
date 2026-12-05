<!-- @author: sander schepers (with Mistral Large 4), Sander Schepers (with Vibe) -->
<!-- @date: 2026-12-05 -->

# AGENTS.md

Conventions for AI assistants in this repo (Snake RL environment and bot framework).

## Commands

Run both after changing the environment or bots:

- `python -m tests.test_env`
- `python -m tests.test_bots`

## File headers

Every file you create or edit gets a header at the very top (above docstrings and imports), using the file's comment syntax (`# ...` for Python, shell, `requirements.txt`; `<!-- ... -->` for Markdown):

- `@author: <name>` and `@date: YYYY-MM-DD`
- Append your `@author` line after the existing ones; never remove, reorder, or rename prior authors.
- Keep a single `@date` line, updated to the most recent edit date.

Example: `# @author: sander schepers (with Mistral Large 4), Joe bart (with another model)`

## Bots

- Every bot subclasses `bots/base.py:Bot` and implements `act(obs) -> int` (0=up, 1=right, 2=down, 3=left).
- A `Bot` instance is callable: pass it directly to `env.play_episode(env, bot)`.
- Add a new bot by adding a `Bot` subclass in `bots/`, never a loose function.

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