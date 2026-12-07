# Snake AI — Cheat Sheet

All commands run from the **repo root** (`snake-ai/`), on branch
`bot/hamiltonaincycle`. Board legend: `@` head, `o` body,
`*` apple, `#` wall, `.` empty.

## 1. Setup (once)

```bash
git checkout main                              # switch to the work branch
python3 -m venv .venv                          # create virtualenv
source .venv/bin/activate                      # activate it (Windows: .venv\Scripts\activate)
pip install -r requirements.txt                # installs numpy (the only dependency)
```

## 2. Tests

```bash
python -m tests.test_env                       # 30 tests: env mechanics + BoardShape (death, growth, seeding, shapes, matrix, ...)
python -m tests.test_bots                      # 14 tests: Bot framework + Hamiltonian bot (subclass, callable, play_episode, cycle, safety)
python -m tests.test_benchmarks                # benchmark metrics + outputs (zero-apple rule, aggregation, top-10, plots, runner)
python -m unittest discover -s tests -t .     # all tests in one go
```

### Coverage (dev tool, not in requirements.txt)

```bash
pip install coverage                                              # once, dev-only
python -m coverage run --source=env,bots,tests -m unittest discover -s tests -t .
python -m coverage run --append --source=bots -m bots.hardcoded --episodes 3 --seed 0  # also cover the CLI
python -m coverage report -m          # terminal table, Missing column (default: no extra flags needed)
python -m coverage html               # browsable report -> htmlcov/index.html
```

`--source` defaults to measuring everything imported; passing it limits the report to project code. `.coverage` and `htmlcov/` are gitignored.

## 3. Run a bot

Every bot module in `bots/` has the same CLI and the same flags, so
`python -m bots.<name>` works for all of them:

```bash
python -m bots.hardcoded                       # 1 episode, headless (fast)
python -m bots.hamiltonian --episodes 5 --seed 1   # 5 episodes, prints mean score
python -m bots.hardcoded --help                # list all flags
```

### Watch it play live (visual mode)

```bash
python -m bots.hardcoded --visual --delay 0.08 # animate in terminal, 0.08s per frame
python -m bots.hamiltonian --visual --delay 0  # visual, as fast as possible
```
## 4. Environment variations (combine flags freely; work for every bot)

```bash
python -m bots.hardcoded --visual --apples 3           # 3 apples on the field at once
python -m bots.hamiltonian --visual --shape circle     # circular board (corners are walls)
python -m bots.hardcoded --visual --shape rectangle --width 20 --height 10
python -m bots.hamiltonian --episodes 10 --seed 7      # headless batch run
```

| Flag | Default | What it does |
| --- | --- | --- |
| `--visual` | off | animate the game in the terminal |
| `--delay` | 0.05 | seconds between frames (only with `--visual`) |
| `--episodes` | 1 | how many episodes to run |
| `--seed` | 0 | random seed (reproducible apple placement) |
| `--width` / `--height` | 15 / 15 | board size in cells |
| `--shape` | `square` | `square`, `rectangle`, or `circle` |
| `--apples` | 1 | simultaneous apples on the field |
| `--max-steps` | 10000 | episode truncation cap (only immortal snakes hit it; filling the board still wins earlier) |

## 5. Use the env (Python API)

Low-level API:

```python
obs = env.reset()                       # start an episode
obs = env.reset(seed=42)                # reseed: reproducible per-episode game
obs, reward, done, info = env.step(1)   # one env step = one game tick
frame_str = env.render()                # ASCII frame as a string
grid = env.grid_observation()           # (3, H, W) numpy array: body / head / apples (for RL)

# anti-cheat benchmark seeding: one master seed -> N different episode seeds
# (reproducible, but every episode is a different game; give every bot the
# same list so all bots play identical games):
seeds = episode_seeds(master_seed=0, count=20)
result = play_episode(env, bot, seed=seeds[0])
```

### Board shapes (`env.board_shape.BoardShape`)

Premade shapes need only the dimensions; a custom matrix (1 = playable,
0 = wall) defines the shape and the board size:

```python
from env import BoardShape, SnakeConfig, SnakeEnv

BoardShape.square(15)                   # 15x15, all playable
BoardShape.rectangle(20, 10)            # 20 wide x 10 high
BoardShape.circle(15)                   # corners are walls
BoardShape.from_matrix([[1,1,1],        # custom shape from a matrix
                        [1,0,1],
                        [1,1,1]])

# use a custom matrix in the env (width/height come from the matrix):
env = SnakeEnv(SnakeConfig(board_shape_matrix=[[1,1,1],[1,0,1],[1,1,1]], seed=0))
# premade shapes via config string, as before:
env = SnakeEnv(SnakeConfig(board_shape="circle", board_width=15, seed=0))
```

## 6. Benchmarks (base condition, metrics + outputs)

Runs every bot over identical reproducible episodes (one master seed expanded
via `env.episode_seeds`) and writes the section-2 outputs of
`benchmarks/description.md`: top-10 lists `benchmarks/steps_per_apple.md` +
`benchmarks/apples_before_death.md` and per-episode graphs
`benchmarks/plots/steps_per_apple.png` + `benchmarks/plots/apples_before_death.png`
(one line per bot, x = episode 1..N, y = episode metric). Plots need the
dev-only matplotlib: `pip install -r requirements-dev.txt`.

Bots are auto-discovered: every concrete `Bot` subclass in `bots/`
(`bots.discover_bots()`) is benchmarked automatically. Adding a bot = adding
a `Bot` subclass file in `bots/` — no benchmark changes needed.

```bash
python -m benchmarks.run                        # dev run: 20 episodes per bot, master seed 0
python -m benchmarks.run --episodes 50          # ranked run: 50 episodes per bot
python -m benchmarks.run --seed 3 --bots hardcoded hamiltonian
```

| Flag | Default | What it does |
| --- | --- | --- |
| `--episodes` | 20 | episodes per bot (dev 20, ranked 50); base condition is 15x15, 1 apple, max_steps=10000 |
| `--seed` | 0 | master seed; expanded into per-episode seeds, identical for every bot |
| `--bots` | all discovered | which bots to run by name (default: every `Bot` subclass found in `bots/`) |
| `--outdir` | `benchmarks/` | where to write the `.md` top-10 files and `plots/*.png` |

## 7. Git workflow

```bash
git branch                                # see branches (* = current)
git checkout bot/hamiltonaincycle
git checkout main                         # back to the original state
git status --short                        # what changed
git log --oneline -3                      # recent commits
```
