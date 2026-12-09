"""Benchmark metrics and aggregation — section 2 of benchmarks/description.md.

Pure functions, no I/O, so they stay unit-testable: the runner
(`benchmarks/run.py`) collects episode results, this module turns them into
per-episode metrics and aggregates, and `benchmarks/outputs.py` writes the
graphs and top-10 files.
"""

from __future__ import annotations

import statistics
from collections.abc import Callable
from dataclasses import dataclass


def steps_per_apple(result: dict) -> float:
    """Benchmark 1: `steps / max(apples_eaten, 1)` per episode (lower is better).

    Zero-apple rule: the denominator is max(apples_eaten, 1), so a 0-apple
    episode scores its full length (the worst score). No episode is ever
    excluded or NaN.
    """
    return result["steps"] / max(result["apples_eaten"], 1)


def apples_before_death(result: dict) -> float:
    """Benchmark 2: `apples_eaten` at episode end (higher is better)."""
    return float(result["apples_eaten"])


@dataclass(frozen=True)
class Benchmark:
    """One benchmark: how to score an episode, and where its outputs go."""

    key: str  # metric key used in code
    title: str  # human-readable name for the graph/table
    formula: str  # metric per episode, as written in the spec
    lower_is_better: bool
    plot_file: str  # relative to benchmarks/, e.g. "plots/steps_per_apple.png"
    top10_file: str  # relative to benchmarks/, e.g. "steps_per_apple.md"
    metric: Callable[[dict], float]  # episode result -> metric value


BENCHMARKS: tuple[Benchmark, ...] = (
    Benchmark(
        key="steps_per_apple",
        title="Steps per apple",
        formula="steps / max(apples_eaten, 1)",
        lower_is_better=True,
        plot_file="plots/steps_per_apple.png",
        top10_file="steps_per_apple.md",
        metric=steps_per_apple,
    ),
    Benchmark(
        key="apples_before_death",
        title="Apples before death",
        formula="apples_eaten at episode end",
        lower_is_better=False,
        plot_file="plots/apples_before_death.png",
        top10_file="apples_before_death.md",
        metric=apples_before_death,
    ),
)


@dataclass(frozen=True)
class Aggregate:
    """Aggregated metric over one bot's episodes (section 2: mean, std, count)."""

    mean: float
    std: float  # population standard deviation
    count: int


def aggregate(values: list[float]) -> Aggregate:
    """Mean, standard deviation and episode count of per-episode metric values."""
    if not values:
        raise ValueError("cannot aggregate an empty episode list")
    return Aggregate(
        mean=statistics.fmean(values),
        std=statistics.pstdev(values),
        count=len(values),
    )


def episode_series(benchmark: Benchmark, results: list[dict]) -> list[float]:
    """Per-episode metric values for one bot, in episode order (x = 1..N on graphs)."""
    return [benchmark.metric(r) for r in results]


def rank_bots(
    benchmark: Benchmark, series_by_bot: dict[str, list[float]]
) -> list[tuple[str, Aggregate]]:
    """Rank bots by mean metric, best first (lower mean wins if lower_is_better)."""
    ranked = [(name, aggregate(values)) for name, values in series_by_bot.items()]
    ranked.sort(key=lambda row: row[1].mean, reverse=not benchmark.lower_is_better)
    return ranked
