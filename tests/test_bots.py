# @author: Sander Schepers (with Vibe)
# @date: 2026-12-05
"""Tests for the bot framework (OO design). Run: python -m tests.test_bots"""

import unittest

import numpy as np

from bots.base import Bot
from bots.hamiltonian import HamiltonianBot, hamiltonian_cycle
from bots.hardcoded import HardcodedBot
from env import SnakeConfig, SnakeEnv, play_episode


class TestBots(unittest.TestCase):
    def test_hardcoded_is_bot_subclass(self):
        env = SnakeEnv(SnakeConfig(seed=0))
        bot = HardcodedBot(env)
        self.assertIsInstance(bot, Bot)
        self.assertEqual(bot.name, "hardcoded")

    def test_bot_is_callable_policy(self):
        env = SnakeEnv(SnakeConfig(seed=0))
        bot = HardcodedBot(env)
        obs = env.reset()
        action = bot(obs)  # __call__ delegates to act
        self.assertIn(action, (0, 1, 2, 3))

    def test_play_episode_accepts_bot_instance(self):
        env = SnakeEnv(SnakeConfig(max_steps=50, seed=0))
        bot = HardcodedBot(env)
        result = play_episode(env, bot)  # not bot.act -- the Bot itself
        self.assertGreaterEqual(result["steps"], 1)
        self.assertIn(result["death_cause"], ("max_steps", "wall", "self", None))

    def test_bot_reset_hook_called(self):
        class CountingBot(Bot):
            name = "counting"

            def __init__(self):
                self.resets = 0

            def reset(self):
                self.resets += 1

            def act(self, obs):
                return 1  # always right

        env = SnakeEnv(SnakeConfig(board_width=5, max_steps=10, seed=0))
        bot = CountingBot()
        play_episode(env, bot)
        play_episode(env, bot)
        self.assertEqual(bot.resets, 2)

    def test_cannot_instantiate_abstract_bot(self):
        with self.assertRaises(TypeError):
            Bot()


class TestHamiltonianBot(unittest.TestCase):
    def test_cycle_found_on_even_board(self):
        cycle = hamiltonian_cycle(np.ones((6, 6), dtype=bool))
        self.assertIsNotNone(cycle)
        self.assertEqual(len(cycle), 36)
        self.assertEqual(len(set(cycle)), 36)  # visits every cell exactly once
        for i in range(len(cycle)):
            a, b = cycle[i], cycle[(i + 1) % len(cycle)]
            self.assertEqual(abs(a[0] - b[0]) + abs(a[1] - b[1]), 1)  # adjacent, incl. wrap

    def test_no_cycle_on_odd_board_by_parity(self):
        # 3x3 grid graph is bipartite with unequal color counts -> no cycle
        self.assertIsNone(hamiltonian_cycle(np.ones((3, 3), dtype=bool)))

    def test_constructive_cycle_on_large_rectangle(self):
        # 20x10 full rectangle: cycle exists (even area) and must be valid
        valid = np.ones((10, 20), dtype=bool)
        cycle = hamiltonian_cycle(valid)
        self.assertIsNotNone(cycle)
        self.assertEqual(len(cycle), 200)
        self.assertEqual(len(set(cycle)), 200)
        for i in range(len(cycle)):
            a, b = cycle[i], cycle[(i + 1) % len(cycle)]
            self.assertEqual(abs(a[0] - b[0]) + abs(a[1] - b[1]), 1)
        # transposed case: 25x10 (height even)
        cycle2 = hamiltonian_cycle(np.ones((10, 25), dtype=bool))
        self.assertIsNotNone(cycle2)
        self.assertEqual(len(cycle2), 250)

    def test_no_cycle_when_search_budget_exceeded_or_mask_odd(self):
        # plus-shaped 5x5 mask has unequal bipartition -> no Hamiltonian cycle
        m = np.array([[0, 0, 1, 0, 0],
                      [0, 0, 1, 0, 0],
                      [1, 1, 1, 1, 1],
                      [0, 0, 1, 0, 0],
                      [0, 0, 1, 0, 0]], dtype=bool)
        self.assertIsNone(hamiltonian_cycle(m))

    def test_bot_survives_on_board_with_cycle(self):
        env = SnakeEnv(SnakeConfig(board_width=6, board_height=6,
                                   board_shape="rectangle", max_steps=500, seed=0))
        bot = HamiltonianBot(env)
        self.assertEqual(len(bot._cycles), 1)  # single full cycle
        self.assertEqual(len(bot._cycles[0]), 36)
        result = play_episode(env, bot)
        self.assertNotIn(result["death_cause"], ("wall", "self"))
        self.assertGreater(result["apples_eaten"], 0)

    def test_bot_works_on_custom_matrix_board(self):
        m = [[1, 1, 1, 1],
             [1, 1, 1, 1],
             [1, 1, 1, 1],
             [1, 1, 1, 1]]
        env = SnakeEnv(SnakeConfig(board_shape_matrix=m, max_steps=300, seed=0))
        bot = HamiltonianBot(env)
        result = play_episode(env, bot)
        self.assertNotIn(result["death_cause"], ("wall", "self"))

    def test_cover_skips_one_square_on_odd_board(self):
        # 5x5 full board: odd x odd -> no full cycle (parity), but the cover
        # is ONE cycle skipping exactly 1 square
        from bots.hamiltonian import cycle_cover
        cover = cycle_cover(np.ones((5, 5), dtype=bool))
        self.assertEqual(len(cover), 1)
        self.assertEqual(len(cover[0]), 24)
        env = SnakeEnv(SnakeConfig(board_width=5, max_steps=300, seed=0))
        bot = HamiltonianBot(env)
        result = play_episode(env, bot)
        self.assertGreaterEqual(result["steps"], 1)  # plays without crashing

    def test_bot_safe_on_default_board(self):
        # 15x15 default board: odd x odd -> cover = one cycle skipping 1 square
        from bots.hamiltonian import cycle_cover
        cover = cycle_cover(np.ones((15, 15), dtype=bool))
        self.assertEqual(len(cover), 1)
        self.assertEqual(len(cover[0]), 224)
        env = SnakeEnv(SnakeConfig(max_steps=3000, seed=0))
        bot = HamiltonianBot(env)
        result = play_episode(env, bot)
        self.assertNotIn(result["death_cause"], ("wall", "self"))

    def test_hamiltonian_is_bot_subclass_and_callable(self):
        env = SnakeEnv(SnakeConfig(board_width=6, board_height=6,
                                   board_shape="rectangle", seed=0))
        bot = HamiltonianBot(env)
        self.assertIsInstance(bot, Bot)
        self.assertEqual(bot.name, "hamiltonian")
        self.assertIn(bot(env.reset()), (0, 1, 2, 3))


if __name__ == "__main__":
    unittest.main(verbosity=2)
