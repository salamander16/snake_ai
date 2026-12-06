<!-- @author: Sander Schepers (with Vibe) -->
<!-- @date: 2026-12-06 -->

# Benchmarks — spec

Compare bots (hardcoded bot now, RL models later) on identical games.
Outputs: per-benchmark graphs + top-10 lists, plus a suite giving each bot a
general score and an adaptability score. Bot-facing rules (API usage,
submission rules, allowed tuning) live in `bots/AGENTS.md`, not here.

## 1. Runner requirements (base benchmarks)

- **R1 — Episodes**: 50 per bot for ranked runs, 20 for dev runs
  (`--episodes`). Base condition: 15x15 all-playable board, `speed=1`,
  1 apple, `max_steps=10000`.
- **R2 — Seeding**: one master seed (`--seed`, default 0) expanded via
  `env.episode_seeds(master, N)` into N per-episode seeds. Every bot gets
  the same seed list (identical episodes). Run is fully reproducible from
  the master seed.
- **R3 — Seasons**: dev master seeds 0-9 are public and free to tune on.
  One shared private ranking seed covers the base benchmarks and the
  suite (the season's random boards are derived from it); it is rotated
  per season.
- **R4 — Per-move timeout**: 1.0 s, enforced by the runner. A timeout ends
  the episode as a death; repeated timeouts disqualify the bot. No
  calibration logic unless timing abuse appears.
- **R5 — Sandboxing (enforcement side)**: bots receive only an observation
  (own body, apple positions, board dimensions/mask) and return one
  action. The runner must not expose the env object, RNG state, apple
  spawn sequence, filesystem, or network to bots. Bots that want
  randomness use a per-episode RNG instance provided by the runner.
- **R6 — Determinism**: no wall-clock randomness anywhere in benchmark
  code; `seed=None` is forbidden in benchmark paths.

## 2. Metrics and outputs

| # | Benchmark | Metric per episode | Better is | Graph | Top-10 file |
| --- | --- | --- | --- | --- | --- |
| 1 | Steps per apple | `steps / max(apples_eaten, 1)` | lower | `plots/steps_per_apple.png` | `steps_per_apple.md` |
| 2 | Apples before death | `apples_eaten` at episode end | higher | `plots/apples_before_death.png` | `apples_before_death.md` |
| 3 | Survival | `steps_lived` | higher | `plots/survival_steps.png` | `survival_steps.md` |

- **Zero-apple rule**: `max(apples_eaten, 1)` in the denominator; a
  0-apple episode scores its full length (worst) in benchmark 1. No
  episode is ever excluded or NaN.
- **Aggregation**: report mean, standard deviation, episode count. Rank by
  mean. Ties: means within one pooled standard error are listed as ties.
  Benchmark 2 additionally reports the median (heavy tails).
- **Top-10 tables**: columns = bot, raw mean, std, episodes, ratio score vs
  the Hamiltonian reference. Ranked by raw mean.
- **Graphs**: one PNG per benchmark, one line per bot, x = episode number
  (1..N), y = that episode's metric.

## 3. Environment variation suite

One factor changed at a time from the base condition, so a score drop
identifies the responsible factor.

| Dimension | Cells |
| --- | --- |
| Apples | 2, 3, 5 apples |
| Board shape (random) | 5 random boards per season (see section 4) |
| Growth per apple | 2, 3, 5 |
| Combined stress | 30x30 board + 5 apples + growth 3 |

- 13 cells total (base + 12), 20 episodes per cell = 260 episodes per bot.
- **Reference bot**: the Hamiltonian cycle bot. It is frozen once
  adopted (improvements ship as `hamiltonian_v2`; the anchor never
  changes). It must run every cell; where no Hamiltonian cycle exists
  (odd area, holes) it uses its documented fallback (skip-one-cell cycle
  or cycle-free pathing). No cell may be added that the reference cannot
  run.
- **Normalized scores per cell** (vs reference, >1 = better):
  - efficiency = `ref_steps_per_apple / bot_steps_per_apple`
  - apples = `bot_apples / ref_apples`
  - survival = `bot_steps_lived / ref_steps_lived`
- **Cell score** = geometric mean of the three normalized scores.
- **General score** = weighted mean of all 13 cell scores; base cell
  weight 2, all other cells weight 1.
- **Adaptability score** = minimum cell score (the floor).
- **Per-dimension retention** = `mean(cell scores of that dimension) /
  base cell score`, reported per bot per dimension (apples, shape,
  growth, stress).
- **Outputs**: `suite_scores.md` (per-bot table: general, adaptability,
  retention per dimension) and `plots/suite_heatmap.png` (bots x cells,
  colored by cell score).

## 4. Random board generator

Board input format: matrix of matrices, 1 = playable, 0 = wall.
5 boards per season, derived deterministically from the season's master
seed, frozen for the season in `season_boards.json`, treated as private
like the ranking seed.

Per board, rejection sampling until a candidate passes all checks:

1. Sample outer dimensions `w, h` each in [5, 40], wall density in
   [0.0, 0.3]. Density 0 (plain rectangle) is a valid candidate.
2. Build candidate mask: full rectangle, carve walls at sampled density.
3. Validity checks (all required):
   - connected: all playable cells form one component (BFS)
   - no dead ends: every playable cell has >= 2 playable neighbors
   - no bridges: playable-cell graph is 2-edge-connected (Tarjan bridge
     DFS); no corridor is enterable but only exitable by backtracking
   - >= 100 playable cells
   - a straight 3-cell snake spawn exists; at least one free cell for an
     apple
4. On failure, retry with the next derived sub-seed.

## 5. Layout

```
benchmarks/
├── description.md            # this file
├── steps_per_apple.md        # top-10, benchmark 1
├── apples_before_death.md    # top-10, benchmark 2
├── survival_steps.md         # top-10, benchmark 3
├── suite_scores.md           # general + adaptability + retention
├── season_boards.json        # frozen per-season random boards
├── run.py                    # runner: seeds, timeout, sandbox, scoring
└── plots/                    # gitignored, generated
    ├── steps_per_apple.png
    ├── apples_before_death.png
    ├── survival_steps.png
    └── suite_heatmap.png
```

matplotlib goes in `requirements-dev.txt` (dev-only). `plots/` and all
generated results are gitignored like `results/`.

## 6. Out of scope for this file

Bot-facing rules — API contract from the bot's side, submission rules,
allowed tuning on dev seeds, disqualification policy — live in
`bots/AGENTS.md`.

## 7. Decisions

- **Stress cell**: stays the fixed 30x30 full board (identical every
  season, no inter-season noise from random shapes).
- **Ranking seed**: one shared private seed for base benchmarks and suite;
  season boards are derived from it.
- **Death causes**: not recorded.
- **Cell list freeze**: the 13 cells above are provisional until the first
  successful runner test; freeze the list immediately after that run and
  treat it as fixed from then on (per season, like the seed).