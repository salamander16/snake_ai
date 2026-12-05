# @author: sander schepers (with Mistral Large 4)
# @date: 2026-12-05
"""Tests for the bot framework (OO design). Run: python -m tests.test_bots"""

import unittest

from bots.base import Bot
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
