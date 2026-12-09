"""Benchmark outputs — section 2 of benchmarks/description.md.

Two kinds of output per benchmark: a top-10 markdown file ranking the bots
(mean, standard deviation, episode count), and one PNG graph with one line
per bot (x = episode number 1..N, y = that episode's metric).

matplotlib is imported lazily inside `plot_benchmark`, so everything except
the PNG writing works without the dev-only matplotlib install.
"""

from __future__ import annotations

from pathlib import Path

from .metrics import Aggregate, Benchmark


def top10_markdown(
    benchmark: Benchmark, ranked: list[tuple[str, Aggregate]], top: int = 10
) -> str:
    """Markdown top-`top` table for one benchmark, best bot first."""
    direction = "lower is better" if benchmark.lower_is_better else "higher is better"
    lines = [
        f"# Top {top} — {benchmark.title}",
        "",
        f"Metric per episode: `{benchmark.formula}` ({direction}).",
        "Aggregation: mean, standard deviation, episode count.",
        "",
        "| Rank | Bot | Mean | Std dev | Episodes |",
        "| --- | --- | --- | --- | --- |",
    ]
    for rank, (name, agg) in enumerate(ranked[:top], start=1):
        lines.append(f"| {rank} | {name} | {agg.mean:.2f} | {agg.std:.2f} | {agg.count} |")
    return "\n".join(lines) + "\n"


def write_top10(
    path: Path, benchmark: Benchmark, ranked: list[tuple[str, Aggregate]]
) -> Path:
    """Write the top-10 markdown file for one benchmark."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(top10_markdown(benchmark, ranked), encoding="utf-8")
    return path


def plot_benchmark(
    path: Path, benchmark: Benchmark, series_by_bot: dict[str, list[float]]
) -> Path:
    """Write one PNG per benchmark: one line per bot, x = episode (1..N), y = metric."""
    import matplotlib

    matplotlib.use("Agg")  # headless: write the PNG, never open a window
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 5))
    for name, values in series_by_bot.items():
        ax.plot(range(1, len(values) + 1), values, marker="o", markersize=3, label=name)
    ax.set_xlabel("Episode")
    ax.set_ylabel(benchmark.title)
    ax.set_title(f"{benchmark.title} — `{benchmark.formula}`")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path
