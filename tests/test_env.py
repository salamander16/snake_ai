# @author: Sander Schepers (with Vibe)
# @date: 2026-12-05
"""Sanity tests for the Snake environment. Run: python -m tests.test_env"""

import unittest

import numpy as np

from env import DOWN, LEFT, RIGHT, UP, BoardShape, SnakeConfig, SnakeEnv, episode_seeds, play_episode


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

    def test_apple_growth_config(self):
        env = SnakeEnv(SnakeConfig(board_width=6, apple_growth=2, seed=0))
        env.reset()
        env.apples = [(env.snake[0][0] + 1, env.snake[0][1])]
        _, r, _, _ = env.step(RIGHT)
        self.assertEqual(env.score, 2.0)  # score per apple = apple_growth
        self.assertEqual(r, 2.0)
        self.assertEqual(len(env.snake), 5)

    def test_step_advances_exactly_one_tick(self):
        env = SnakeEnv(SnakeConfig(board_width=15, seed=0))
        env.reset()
        x0 = env.snake[0][0]
        env.step(RIGHT)
        self.assertEqual(env.snake[0][0] - x0, 1)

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

    def test_reset_with_seed_is_reproducible(self):
        a = SnakeEnv(SnakeConfig(seed=0))
        b = SnakeEnv(SnakeConfig(seed=0))
        a.reset(seed=123)
        b.reset(seed=123)
        self.assertEqual(a.observe(), b.observe())
        # a different episode seed gives a different game
        c = SnakeEnv(SnakeConfig(seed=0))
        c.reset(seed=124)
        self.assertNotEqual(a.observe()["apples"], c.observe()["apples"])

    def test_episode_seeds_reproducible_and_distinct(self):
        s1 = episode_seeds(0, 20)
        self.assertEqual(s1, episode_seeds(0, 20))  # same master -> same sequence
        self.assertEqual(len(set(s1)), 20)  # every episode gets its own seed
        self.assertNotEqual(s1, episode_seeds(1, 20))  # different master -> different games

    def test_episode_seeds_give_different_games(self):
        apples_per_episode = []
        for s in episode_seeds(0, 5):
            env = SnakeEnv(SnakeConfig(seed=0))
            env.reset(seed=s)
            apples_per_episode.append(tuple(env.apples))
        self.assertGreater(len(set(apples_per_episode)), 1)

    def test_play_episode_seed_makes_runs_reproducible(self):
        def run():
            env = SnakeEnv(SnakeConfig(board_width=5, seed=0))
            return play_episode(env, lambda obs: 1, seed=7)  # always right

        self.assertEqual(run(), run())


class TestBoardShape(unittest.TestCase):
    def test_square(self):
        s = BoardShape.square(4)
        self.assertEqual(s.mask.shape, (4, 4))
        self.assertTrue(s.mask.all())
        self.assertEqual((s.width, s.height), (4, 4))

    def test_rectangle(self):
        s = BoardShape.rectangle(20, 10)
        self.assertEqual(s.mask.shape, (10, 20))
        self.assertTrue(s.mask.all())

    def test_circle(self):
        s = BoardShape.circle(15)
        self.assertEqual(s.mask.shape, (15, 15))
        self.assertFalse(s.mask[0, 0])  # corner is a wall
        self.assertTrue(s.mask[7, 7])  # center is playable
        # one-arg circle == circle(d, d)
        self.assertTrue(np.array_equal(s.mask, BoardShape.circle(15, 15).mask))

    def test_circle_rectangular_board(self):
        s = BoardShape.circle(20, 10)
        self.assertEqual(s.mask.shape, (10, 20))
        self.assertFalse(s.mask[0, 0])
        self.assertTrue(s.mask[4, 9] or s.mask[5, 10])  # near center playable

    def test_from_matrix(self):
        m = [[1, 1, 1], [1, 0, 1], [1, 1, 1]]
        s = BoardShape.from_matrix(m)
        self.assertEqual(s.mask.shape, (3, 3))
        self.assertFalse(s.mask[1, 1])
        self.assertTrue(s.mask[0, 0])
        self.assertEqual(int(s.mask.sum()), 8)

    def test_from_matrix_accepts_bool_and_numpy(self):
        s = BoardShape.from_matrix(np.array([[True, False], [True, True]]))
        self.assertEqual(s.mask.shape, (2, 2))
        self.assertFalse(s.mask[0, 1])

    def test_from_matrix_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            BoardShape.from_matrix([[1, 1], [1]])  # ragged
        with self.assertRaises(ValueError):
            BoardShape.from_matrix([1, 1, 1])  # not 2D
        with self.assertRaises(ValueError):
            BoardShape.from_matrix([[0, 0], [0, 0]])  # no playable cells

    def test_invalid_dimensions_raise(self):
        with self.assertRaises(ValueError):
            BoardShape.square(0)
        with self.assertRaises(ValueError):
            BoardShape.rectangle(5, 0)
        with self.assertRaises(ValueError):
            BoardShape.circle(-3)

    def test_env_with_shape_matrix(self):
        m = [
            [1, 1, 1, 1, 1],
            [1, 1, 1, 1, 1],
            [1, 1, 0, 1, 1],
            [1, 1, 1, 1, 1],
            [1, 1, 1, 1, 1],
        ]
        env = SnakeEnv(SnakeConfig(board_shape_matrix=m, seed=0))
        self.assertEqual((env.config.board_width, env.config.board_height), (5, 5))
        self.assertFalse(env.valid[2, 2])
        self.assertTrue(env.valid[0, 0])
        self.assertEqual(env.valid.shape, (5, 5))
        self.assertEqual(env.config.shape_label, "matrix")
        # matrix overrides board_shape and width/height
        env2 = SnakeEnv(SnakeConfig(board_shape="circle", board_width=99, board_height=99,
                                    board_shape_matrix=m, seed=0))
        self.assertEqual(env2.valid.shape, (5, 5))
        self.assertTrue(env2.valid[0, 0])  # not a circle mask

    def test_env_matrix_playable_episode(self):
        # plus-shaped board: snake starts at center, game runs without crash
        m = [
            [0, 0, 1, 0, 0],
            [0, 0, 1, 0, 0],
            [1, 1, 1, 1, 1],
            [0, 0, 1, 0, 0],
            [0, 0, 1, 0, 0],
        ]
        env = SnakeEnv(SnakeConfig(board_shape_matrix=m, seed=0))
        env.reset()
        self.assertTrue(env.valid[2, 2])
        self.assertFalse(env.valid[0, 0])
        done = False
        for _ in range(20):
            _, _, done, _ = env.step(RIGHT)
            if done:
                break
        self.assertTrue(done)  # eventually dies (wall/self/max_steps)

    def test_env_matrix_with_obstacles(self):
        m = [[1, 1, 1], [1, 1, 1], [1, 1, 1]]
        env = SnakeEnv(SnakeConfig(board_shape_matrix=m, obstacles=[(1, 1)], seed=0))
        self.assertFalse(env.valid[1, 1])

    def test_env_rejects_unknown_shape_name(self):
        with self.assertRaises(ValueError):
            SnakeConfig(board_shape="hexagon")


if __name__ == "__main__":
    unittest.main(verbosity=2)
