<!-- @author: sander -->
<!-- @author: vibe -->
<!-- @date: 2026-12-05 -->

# AGENTS.md — conventions for AI assistants in this repo

## File headers: @author and @date

When an AI assistant **creates or edits any file** in this project, it must add
or update a header block at the **very top of the file** (above docstrings,
imports, and everything else), using the file's comment syntax:

- Python, shell, `requirements.txt`, etc.: `# @author: <name>` and `# @date: YYYY-MM-DD`
- Markdown: `<!-- @author: <name> -->` and `<!-- @date: YYYY-MM-DD -->`

Rules:

1. The **original author stays first**. When a new author edits the file,
   append their `@author` line **after** the existing ones — never remove,
   reorder, or rename existing authors.
2. There is a **single `@date` line**, and it always shows the date of the
   **most recent edit**, no matter who made it.
3. Example — a file originally written by `sander`, later edited by the AI `vibe`:

   ```python
   # @author: sander
   # @author: vibe
   # @date: 2026-12-05
   ```

## Bots use object-oriented design

All Snake-playing bots must be classes that subclass `bots/base.py:Bot` and
implement `act(obs) -> int` (0=up, 1=right, 2=down, 3=left). A `Bot` instance
is callable, so it can be passed straight to `env.play_episode(env, bot)`.
Adding a new bot = adding a new `Bot` subclass, not a loose function.

## General

- Every experiment variation is a `SnakeConfig` option, never a code fork.
- Keep runs reproducible: fixed seeds by default.
- `results/` and `models/` are generated and gitignored — never commit them.
- Run the tests after changing the environment or bots: `python -m tests.test_env` / `python -m tests.test_bots`.
- **Keep the cheat sheet complete:** whenever you add a new runnable command —
  a CLI flag, a script, a `python -m ...` entry point — also add it to
  `CHEATSHEET.md` (what it does, an example invocation, and the flag's default).
