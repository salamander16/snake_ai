<!-- @author: sander schepers (with Mistral Large 4) -->
<!-- @date: 2026-12-05 -->

# Snake AI 🐍🤖

Comparing how different AI methods learn to play Snake, and how well each one survives when the rules of the game change.

## What is this?

This project builds several Snake-playing bots and compares them on two axes:

- **Performance** — how well does the bot play the baseline game? (how many appels before it dies, in what time)
- **Robustness** — how does the bot behave when the environment changes (speed, apples, terrain, board shape)?

The baseline game is deliberately simple, and every variation used in the experiments is a configuration option, not a code change.

## The environment (baseline)

| Setting | Value |
| --- | --- |
| Board | 15×15 square grid |
| Apples | 1 on the field at a time |
| Eating an apple | Snake grows by 1 segment |
| Death | Hitting a wall or the snake's own body |
| Speed | 1 step per cycle (constant) |

Configurable options for experiments:

- Number of simultaneous apples
- Apple growth per apple (segments grown; also the points scored per apple)
- Terrain (walls, obstacles)
- Board shape (square, rectangle, circle, ...)

## Bots

1. **Hardcoded bot** — hand-coded policy (pathfinding to the apple with safety checks). This is the benchmark the learning methods are measured against.
2. **RL bot** — reinforcement learning agent (e.g. Q-learning or DQN) trained on the baseline environment.
3. Possibly more (evolutionary algorithms, imitation learning) for diversity.

## Research questions

1. **Diversity** — do the different methods converge on one strategy, or does each find its own?
2. **Multiple apples** — how does each bot handle several apples at once?
3. **Apple growth** — how do bots respond to apples that grow (and score) more?
4. **Terrain changes** — how do bots cope with obstacles and altered fields?
5. **Board shape** — what if the field is a rectangle, circle, or another shape?
6. **Robustness** — how can models be made more resilient to environments they were not trained for (randomized training, curriculum learning, generalization measures)?

## Project structure

```
snake-ai/
├── env/          # Snake environment with configurable variations
├── bots/         # Hardcoded, RL, and other controllers
├── experiments/  # Experiment configs and evaluation scripts
├── results/      # Metrics and plots (generated, gitignored)
└── models/       # Trained weights (generated, gitignored)
```

## Installation

```bash
git clone <repo-url>
cd snake-ai
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

Run the hardcoded bot on the baseline environment:

```bash
python -m bots.hardcoded
```

Train the RL bot:

```bash
python -m bots.rl --train
```

Evaluate all bots across the experiment variations:

```bash
python -m experiments.run_all
```

All results are reproducible: training scripts use fixed random seeds.

## Results

_(To be filled in: comparison tables and plots for each research question.)_

## License

MIT — see [LICENSE](LICENSE).
