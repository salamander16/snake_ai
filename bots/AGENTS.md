# AGENTS.md — bots/

Conventions for AI assistants adding or changing bots in this folder. The
repo-wide rules in the root `AGENTS.md` still apply (commands, code style,
never-list); this file adds the bot-specific ones. On conflict, this file
wins for everything under `bots/`.

## Interface (what a bot is)

- Every bot subclasses `bots/base.py:Bot` and implements `act(obs) -> int` (0=up, 1=right, 2=down, 3=left).
- The constructor receives the env: `def __init__(self, env)`. Use it only for static board info (`env.valid` mask, `env.config` dimensions/shape). Per move, decide from `obs` alone — the dict from `SnakeEnv.observe()` (`snake`, `direction`, `apples`, `score`, `steps`, `done`).
- A `Bot` instance is callable: pass it directly to `env.play_episode(env, bot)`. Optionally override `reset()` for per-episode state; `play_episode` calls it at the start of every episode.
- Give the class a unique `name` (class attribute). It is the bot's key in benchmark discovery, in `--bots` CLI choices, and in the generated output files.
- Add a new bot by adding a new module in `bots/` that defines a `Bot` subclass — never a loose function. No registration needed: `bots.discover_bots()` returns every concrete `Bot` subclass in this package as `{name: class}`, and `python -m benchmarks.run` picks the new bot up automatically.
- Every bot module gets the same CLI: a `main()` built from `add_run_args` / `add_env_args` / `run_bot` in `bots/cli.py`, so `python -m bots.<name> --episodes 5 --seed 1 [--visual --delay 0.08]` works like every other bot. Document the new entry point in `CHEATSHEET.md` (required by the root AGENTS.md).
- Submission: a bot is just its module in `bots/`. It must run with only `requirements.txt` installed; if it needs a new dependency, add it to `requirements.txt` (dev-only tooling goes to `requirements-dev.txt`).

## Benchmark rules (bot-facing side of `benchmarks/description.md`)

- Never train, tune, or hardcode against the benchmark games. The runner expands one master seed (`--seed`) via `env.episode_seeds` and every bot plays those identical episodes — do not memorize them or try to recover the private ranking seed.
- Dev master seeds 0–9 are public and free to tune on. The private ranking seed (rotated per season) is never given to bots.
- Any randomness a bot needs (exploration, a stochastic policy) must come from the bot's OWN seeded RNG (e.g. `random.Random(own_seed)`) — never from the env's apple-placement RNG, never from wall-clock time. Runs must stay reproducible.
- Per-move timeout is 1.0 s, enforced by the runner: a timeout ends the episode as a death, and repeated timeouts disqualify the bot. Do expensive work once in `__init__`/`reset()` (e.g. precompute a Hamiltonian cycle); keep `act()` cheap.
- Sandbox: bots get the observation plus the env handle for static board info at construction. Never read the env's RNG state, the apple spawn sequence, the filesystem, or the network from inside a bot.

## Tests

- Run `python -m tests.test_bots` after changing anything in this folder (and `python -m tests.test_env` too if you touched shared code — see root AGENTS.md).
