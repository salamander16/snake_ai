"""Benchmark runner — base condition + section 2 metrics and outputs.

Runs every selected bot over the SAME reproducible episode seeds (one master
seed expanded via `env.episode_seeds`, so all bots play identical games),
computes the section-2 metrics per episode, and writes next to this file:

  steps_per_apple.md / apples_before_death.md   top-10 bot lists
  plots/steps_per_apple.png / plots/apples_before_death.png   per-episode lines

Base condition (R1): 15x15 all-playable board, speed 1 (the env always steps
one tick per action), 1 apple, max_steps=10000.

Bots are NOT listed here: every concrete `Bot` subclass in the `bots/` package
is auto-discovered via `bots.discover_bots()`, so adding a bot never requires
changing this runner. The runner only relies on the `Bot` interface: a class
with a unique `name`, constructed as `BotClass(env)`, whose instance is
callable (`act(obs) -> action`).

Usage:
    python -m benchmarks.run                     # dev run: 20 episodes, seed 0, all bots
    python -m benchmarks.run --episodes 50       # ranked run: 50 episodes
    python -m benchmarks.run --seed 3 --bots hardcoded
"""

from __future__ import annotations

import argparse
from pathlib import Path

from bots import Bot, discover_bots
from env import SnakeConfig, SnakeEnv, episode_seeds, play_episode

from .metrics import BENCHMARKS, episode_series, rank_bots
from .outputs import plot_benchmark, write_top10

BENCHMARKS_DIR = Path(__file__).resolve().parent


def base_config(seed: int) -> SnakeConfig:
    """Base condition (R1): 15x15 all-playable, 1 apple, max_steps=10000."""
    return SnakeConfig(
        board_width=15,
        board_height=15,
        board_shape="square",
        num_apples=1,
        max_steps=10_000,
        seed=seed,
    )


def run_bot(bot_cls: type[Bot], config: SnakeConfig, seeds: list[int]) -> list[dict]:
    """Play one bot over the given per-episode seeds; returns play_episode results."""
    env = SnakeEnv(config)
    bot = bot_cls(env)
    return [play_episode(env, bot, seed=seed) for seed in seeds]


def run_benchmarks(
    bots: dict[str, type[Bot]],
    config: SnakeConfig,
    seeds: list[int],
    outdir: Path,
) -> dict[str, dict[str, list[float]]]:
    """Run all bots over `seeds`, write all section-2 outputs into `outdir`.

    Returns {benchmark_key: {bot_name: [per-episode metric values]}}.
    """
    series_by_benchmark: dict[str, dict[str, list[float]]] = {b.key: {} for b in BENCHMARKS}
    for name, bot_cls in bots.items():
        results = run_bot(bot_cls, config, seeds)
        for bench in BENCHMARKS:
            series_by_benchmark[bench.key][name] = episode_series(bench, results)
        print(f"{name}: played {len(results)} episodes")

    for bench in BENCHMARKS:
        series = series_by_benchmark[bench.key]
        ranked = rank_bots(bench, series)
        write_top10(outdir / bench.top10_file, bench, ranked)
        plot_benchmark(outdir / bench.plot_file, bench, series)
        for rank, (name, agg) in enumerate(ranked, start=1):
            print(
                f"  {bench.key} #{rank} {name}: mean={agg.mean:.2f} "
                f"std={agg.std:.2f} episodes={agg.count}"
            )
        print(f"  wrote {bench.top10_file} + {bench.plot_file}")
    return series_by_benchmark


def main() -> None:
    available = discover_bots()  # every Bot subclass in bots/, by name
    p = argparse.ArgumentParser(
        description="Run the base benchmarks and write section-2 metrics/outputs."
    )
    p.add_argument(
        "--episodes", type=int, default=20, help="episodes per bot (dev 20, ranked 50)"
    )
    p.add_argument(
        "--seed", type=int, default=0, help="master seed, expanded via env.episode_seeds"
    )
    p.add_argument(
        "--bots",
        nargs="+",
        choices=sorted(available),
        default=sorted(available),
        help="bots to run (default: all discovered Bot subclasses in bots/)",
    )
    p.add_argument(
        "--outdir", type=Path, default=BENCHMARKS_DIR, help="where to write the outputs"
    )
    args = p.parse_args()

    seeds = episode_seeds(args.seed, args.episodes)  # identical for every bot
    run_benchmarks(
        bots={name: available[name] for name in args.bots},
        config=base_config(args.seed),
        seeds=seeds,
        outdir=args.outdir,
    )


if __name__ == "__main__":
    main()
