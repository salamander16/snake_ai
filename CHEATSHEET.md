<!-- @author: Sander Schepers (with Vibe) -->
<!-- @date: 2026-12-05 -->

# Snake AI — Cheat Sheet

All commands run from the **repo root** (`snake-ai/`), on branch
`feature/env-and-hardcoded-bot`. Board legend: `@` head, `o` body,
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
python -m tests.test_bots                      # 5 tests: Bot framework (subclass, callable, play_episode, reset hook)
python -m unittest discover -s tests -t .     # all 35 tests in one go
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

## 3. Run the hardcoded bot

```bash
python -m bots.hardcoded                       # 1 episode, headless (fast)
python -m bots.hardcoded --episodes 5 --seed 1 # 5 episodes, prints mean score
python -m bots.hardcoded --help                # list all flags
```

### Watch it play live (visual mode)

```bash
python -m bots.hardcoded --visual --delay 0.08 # animate in terminal, 0.08s per frame
python -m bots.hardcoded --visual --delay 0    # visual, as fast as possible
```

## 4. Environment variations (combine flags freely)

```bash
python -m bots.hardcoded --visual --apples 3           # 3 apples on the field at once
python -m bots.hardcoded --visual --shape circle       # circular board (corners are walls)
python -m bots.hardcoded --visual --shape rectangle --width 20 --height 10
python -m bots.hardcoded --episodes 10 --seed 7        # headless batch run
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

## 5. Use the env / write your own bot (Python API)

```python
from env import SnakeConfig, SnakeEnv, play_episode
from bots.base import Bot

class MyBot(Bot):                 # every bot subclasses Bot (see AGENTS.md)
    name = "my-bot"
    def act(self, obs: dict) -> int:
        return 1                     # 0=up, 1=right, 2=down, 3=left

env = SnakeEnv(SnakeConfig(board_shape="circle", num_apples=3, seed=0))
result = play_episode(env, MyBot(), visual=True, delay=0.05)
print(result)                    # score, apples_eaten, steps, death_cause, ...
```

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

## 6. Git workflow

```bash
git branch                                # see branches (* = current)
git checkout feature/env-and-hardcoded-bot
git checkout main                         # back to the original state
git status --short                        # what changed
git log --oneline -3                      # recent commits
```

## Project layout

```
snake-ai/
├── AGENTS.md          # repo rules: @author/@date file headers, OO bots
├── CHEATSHEET.md      # this file
├── env/               # SnakeConfig, SnakeEnv, play_episode (visual renderer)
├── bots/              # base.Bot (abstract), hardcoded.HardcodedBot
├── tests/             # test_env.py, test_bots.py
├── docs/PLAN.md       # project plan & research questions
├── benchmarks/        # benchmark descriptions, top-10 results, plots (branch feature/benchmark-controllers)
├── results/           # generated, gitignored
└── models/            # trained weights, gitignored
```
