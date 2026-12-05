# @author: sander schepers (with Mistral Large 4), Sander Schepers (with Vibe)
# @date: 2026-12-05
"""Sanity tests for the Snake environment. Run: python -m tests.test_env"""

import unittest

from env import DOWN, LEFT, RIGHT, UP, SnakeConfig, SnakeEnv


class TestSnakeEnv(unittest.TestCase):
    def test_wall_death(self):
        env = SnakeEnv(SnakeConfig(board_width=5, seed=0))
        env.reset()
        done = False
        for _ in range(10):
            _, _, done, _ = env.step(LEFT)
            if done:
                break
        self.assertTrue(done)
        self.assertEqual(env.death_cause, "wall")

    def test_apple_eat_grows_and_scores(self):
        env = SnakeEnv(SnakeConfig(board_width=5, seed=0))
        env.reset()
        env.apples = [(env.snake[0][0] + 1, env.snake[0][1])]
        _, r, _, _ = env.step(RIGHT)
        self.assertEqual(env.apples_eaten, 1)
        self.assertEqual(len(env.snake), 4)
        self.assertEqual(r, 1.0)

    def test_apple_value_and_growth_config(self):
        env = SnakeEnv(SnakeConfig(board_width=6, apple_value=5.0, apple_growth=2, seed=0))
        env.reset()
        env.apples = [(env.snake[0][0] + 1, env.snake[0][1])]
        env.step(RIGHT)
        self.assertEqual(env.score, 5.0)
        self.assertEqual(len(env.snake), 5)

    def test_speed_advances_multiple_ticks(self):
        env = SnakeEnv(SnakeConfig(board_width=15, speed=3, seed=0))
        env.reset()
        x0 = env.snake[0][0]
        env.step(RIGHT)
        self.assertEqual(env.snake[0][0] - x0, 3)

    def test_reverse_action_ignored(self):
        env = SnakeEnv(SnakeConfig(board_width=15, seed=0))
        env.reset()  # moving RIGHT
        env.step(LEFT)
        self.assertEqual(env.direction, RIGHT)

    def test_self_collision(self):
        env = SnakeEnv(SnakeConfig(board_width=6, seed=0))
        env.reset()
        # coil the snake so the cell below the head is its own body
        env.snake = [(2, 2), (2, 3), (3, 3), (3, 2)]
        env.direction = DOWN
        env.apples = [(0, 0)]
        _, _, done, _ = env.step(DOWN)  # head moves into (2,3) = own body
        self.assertTrue(done)
        self.assertEqual(env.death_cause, "self")

    def test_circle_mask_corners_invalid(self):
        env = SnakeEnv(SnakeConfig(board_width=15, board_shape="circle", seed=0))
        self.assertFalse(env.valid[0, 0])
        self.assertTrue(env.valid[7, 7])

    def test_rectangle_shape(self):
        env = SnakeEnv(SnakeConfig(board_width=20, board_height=10, board_shape="rectangle", seed=0))
        self.assertEqual(env.valid.shape, (10, 20))

    def test_obstacles_block_cells(self):
        env = SnakeEnv(SnakeConfig(board_width=5, obstacles=[(2, 2)], seed=0))
        self.assertFalse(env.valid[2, 2])

    def test_multiple_apples(self):
        env = SnakeEnv(SnakeConfig(num_apples=4, seed=0))
        self.assertEqual(len(env.apples), 4)

    def test_grid_observation(self):
        env = SnakeEnv(SnakeConfig(seed=0))
        g = env.grid_observation()
        self.assertEqual(g.shape, (3, 15, 15))
        self.assertEqual(g[1].sum(), 1)  # exactly one head cell
        self.assertEqual(g[2].sum(), 1)  # exactly one apple

    def test_max_steps_truncation(self):
        env = SnakeEnv(SnakeConfig(board_width=15, max_steps=5, seed=0))
        env.reset()
        for _ in range(5):
            _, _, done, _ = env.step(RIGHT)
        self.assertTrue(done)
        self.assertEqual(env.death_cause, "max_steps")

    def test_render_contains_symbols(self):
        env = SnakeEnv(SnakeConfig(seed=0))
        frame = env.render()
        self.assertIn("@", frame)
        self.assertIn("*", frame)
        self.assertEqual(len(frame.splitlines()), 15 + 1)  # header + 15 rows (no footer while alive)

    def test_default_seed_makes_runs_reproducible(self):
        a = SnakeEnv(SnakeConfig())
        b = SnakeEnv(SnakeConfig())
        self.assertEqual(a.config.seed, 0)
        self.assertEqual(a.observe(), b.observe())


if __name__ == "__main__":
    unittest.main(verbosity=2)
