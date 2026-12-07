"""Tests for the benchmark metrics and outputs. Run: python -m tests.test_benchmarks"""

import importlib.util
import inspect
import sys
import tempfile
import unittest
from pathlib import Path

from benchmarks.metrics import (
    BENCHMARKS,
    aggregate,
    apples_before_death,
    episode_series,
    rank_bots,
    steps_per_apple,
)
from benchmarks.outputs import plot_benchmark, top10_markdown, write_top10
from benchmarks.run import base_config, run_benchmarks, run_bot
from bots import Bot, discover_bots
from env import RIGHT, SnakeConfig, episode_seeds

HAS_MATPLOTLIB = importlib.util.find_spec("matplotlib") is not None


class AlwaysRightBot(Bot):
    """Stub bot for tests: always moves right, dies on the wall quickly."""

    name = "always_right"

    def __init__(self, env):
        self.env = env

    def act(self, obs):
        return RIGHT


class TestMetrics(unittest.TestCase):
    def test_steps_per_apple_normal(self):
        self.assertEqual(steps_per_apple({"steps": 100, "apples_eaten": 4}), 25.0)

    def test_steps_per_apple_zero_apple_rule(self):
        # 0 apples -> denominator max(0, 1) = 1 -> full episode length (worst)
        self.assertEqual(steps_per_apple({"steps": 500, "apples_eaten": 0}), 500.0)

    def test_apples_before_death(self):
        self.assertEqual(apples_before_death({"apples_eaten": 7}), 7.0)
        self.assertEqual(apples_before_death({"apples_eaten": 0}), 0.0)

    def test_aggregate_mean_std_count(self):
        agg = aggregate([2.0, 4.0, 4.0, 4.0, 6.0])
        self.assertEqual(agg.count, 5)
        self.assertAlmostEqual(agg.mean, 4.0)
        self.assertAlmostEqual(agg.std, 1.6**0.5)  # population std of [2,4,4,4,6]

    def test_aggregate_constant_series_has_zero_std(self):
        agg = aggregate([3.0, 3.0, 3.0])
        self.assertEqual(agg.std, 0.0)
        self.assertEqual(agg.count, 3)

    def test_aggregate_empty_raises(self):
        with self.assertRaises(ValueError):
            aggregate([])

    def test_episode_series_in_episode_order(self):
        bench = BENCHMARKS[0]  # steps_per_apple
        results = [
            {"steps": 10, "apples_eaten": 2},
            {"steps": 9, "apples_eaten": 0},
        ]
        self.assertEqual(episode_series(bench, results), [5.0, 9.0])

    def test_rank_bots_lower_is_better(self):
        bench = BENCHMARKS[0]  # steps_per_apple: lower is better
        ranked = rank_bots(bench, {"slow": [100.0], "fast": [10.0]})
        self.assertEqual([name for name, _ in ranked], ["fast", "slow"])

    def test_rank_bots_higher_is_better(self):
        bench = BENCHMARKS[1]  # apples_before_death: higher is better
        ranked = rank_bots(bench, {"weak": [1.0], "strong": [9.0]})
        self.assertEqual([name for name, _ in ranked], ["strong", "weak"])

    def test_benchmarks_point_at_spec_files(self):
        self.assertEqual(
            [(b.plot_file, b.top10_file) for b in BENCHMARKS],
            [
                ("plots/steps_per_apple.png", "steps_per_apple.md"),
                ("plots/apples_before_death.png", "apples_before_death.md"),
            ],
        )


class TestOutputs(unittest.TestCase):
    def _ranked(self, n):
        return [(f"bot{i}", aggregate([float(i), float(i)])) for i in range(n)]

    def test_top10_markdown_table(self):
        bench = BENCHMARKS[0]
        md = top10_markdown(bench, self._ranked(3))
        self.assertIn("# Top 10 — Steps per apple", md)
        self.assertIn("lower is better", md)
        self.assertIn("| Rank | Bot | Mean | Std dev | Episodes |", md)
        self.assertIn("| 1 | bot0 | 0.00 | 0.00 | 2 |", md)
        self.assertIn("| 3 | bot2 |", md)

    def test_top10_markdown_caps_at_10_rows(self):
        md = top10_markdown(BENCHMARKS[1], self._ranked(12))
        self.assertNotIn("bot10", md)
        self.assertIn("bot9", md)

    def test_write_top10_creates_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_top10(Path(tmp) / "steps_per_apple.md", BENCHMARKS[0], self._ranked(2))
            self.assertTrue(path.exists())
            self.assertIn("bot0", path.read_text(encoding="utf-8"))

    @unittest.skipUnless(HAS_MATPLOTLIB, "matplotlib is a dev-only dependency")
    def test_plot_benchmark_writes_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = plot_benchmark(
                Path(tmp) / "plots" / "steps_per_apple.png",
                BENCHMARKS[0],
                {"a": [5.0, 4.0, 3.0], "b": [9.0, 8.0, 7.0]},
            )
            self.assertTrue(path.exists())
            self.assertEqual(path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")


class TestDiscovery(unittest.TestCase):
    """The benchmark must find bots through the Bot interface, not a hardcoded list."""

    def test_discovers_bots_from_package(self):
        found = discover_bots()
        self.assertIn("hardcoded", found)
        self.assertIn("hamiltonian", found)
        for name, cls in found.items():
            self.assertTrue(issubclass(cls, Bot))
            self.assertFalse(inspect.isabstract(cls))
            self.assertEqual(cls.name, name)

    def test_new_bot_file_is_discovered_without_benchmark_changes(self):
        import bots

        probe = Path(bots.__path__[0]) / "_tmp_probe_bot.py"
        probe.write_text(
            "from .base import Bot\n"
            "class TmpProbeBot(Bot):\n"
            "    name = 'tmp_probe'\n"
            "    def __init__(self, env):\n"
            "        self.env = env\n"
            "    def act(self, obs):\n"
            "        return 1\n",
            encoding="utf-8",
        )
        sys.modules.pop("bots._tmp_probe_bot", None)
        try:
            found = discover_bots()
            self.assertIn("tmp_probe", found)
            self.assertTrue(issubclass(found["tmp_probe"], Bot))
        finally:
            probe.unlink()
            sys.modules.pop("bots._tmp_probe_bot", None)
        self.assertNotIn("tmp_probe", discover_bots())

    def test_runner_has_no_hardcoded_bot_list(self):
        import benchmarks.run as run_module

        src = inspect.getsource(run_module)
        self.assertNotIn("HardcodedBot", src)
        self.assertNotIn("HamiltonianBot", src)
        self.assertIn("discover_bots", src)


class TestRunner(unittest.TestCase):
    def test_run_bot_is_reproducible_from_seed_list(self):
        config = SnakeConfig(board_width=5, max_steps=30, seed=0)
        seeds = episode_seeds(0, 3)
        r1 = run_bot(AlwaysRightBot, config, seeds)
        r2 = run_bot(AlwaysRightBot, config, seeds)
        self.assertEqual(
            [(r["steps"], r["apples_eaten"]) for r in r1],
            [(r["steps"], r["apples_eaten"]) for r in r2],
        )

    def test_base_config_matches_r1(self):
        cfg = base_config(0)
        self.assertEqual((cfg.board_width, cfg.board_height), (15, 15))
        self.assertEqual(cfg.num_apples, 1)
        self.assertEqual(cfg.max_steps, 10_000)
        self.assertEqual(cfg.seed, 0)

    def test_run_benchmarks_writes_all_outputs(self):
        config = SnakeConfig(board_width=5, max_steps=30, seed=0)
        seeds = episode_seeds(0, 3)
        with tempfile.TemporaryDirectory() as tmp:
            outdir = Path(tmp)
            series = run_benchmarks({"stub": AlwaysRightBot}, config, seeds, outdir)
            for bench in BENCHMARKS:
                self.assertTrue((outdir / bench.top10_file).exists())
                self.assertTrue((outdir / bench.plot_file).exists())
                self.assertEqual(len(series[bench.key]["stub"]), 3)
            md = (outdir / "steps_per_apple.md").read_text(encoding="utf-8")
            self.assertIn("stub", md)
            self.assertIn("Episodes |", md)

    def test_run_benchmarks_zero_apple_episode_not_excluded(self):
        # AlwaysRightBot on a 5x5 board heading right from the center may never
        # eat an apple: its steps_per_apple must equal its full steps (no NaN).
        config = SnakeConfig(board_width=5, max_steps=30, seed=0)
        seeds = episode_seeds(0, 2)
        with tempfile.TemporaryDirectory() as tmp:
            series = run_benchmarks({"stub": AlwaysRightBot}, config, seeds, Path(tmp))
        for value in series["steps_per_apple"]["stub"]:
            self.assertFalse(value != value)  # not NaN
            self.assertGreater(value, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
