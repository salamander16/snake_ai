# @author: Sander Schepers (with Vibe)
# @date: 2026-12-05
"""Snake game environment with configurable variations.

Baseline (per README): 15x15 grid, 1 apple, snake grows by 1 per apple,
dies on wall or self-collision, 1 step per cycle.

Actions: 0 = up, 1 = right, 2 = down, 3 = left.
A reverse action (e.g. left while moving right) is ignored: the snake keeps
its current direction. One env step = exactly one game tick.
"""

from __future__ import annotations

import random
from typing import Any

import numpy as np

from .board_shape import BoardShape
from .config import SnakeConfig

UP, RIGHT, DOWN, LEFT = 0, 1, 2, 3
ACTIONS = (UP, RIGHT, DOWN, LEFT)
DELTAS = {UP: (0, -1), RIGHT: (1, 0), DOWN: (0, 1), LEFT: (-1, 0)}
OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}


def episode_seeds(master_seed: int, count: int) -> list[int]:
    """Derive `count` per-episode seeds from one master seed.

    Every episode gets a different seed, so a bot cannot memorize one fixed
    game, yet the whole sequence is reproducible from `master_seed` alone.
    Pass the same list to every bot so all bots play identical episodes.
    """
    rng = random.Random(master_seed)
    return [rng.getrandbits(64) for _ in range(count)]


class SnakeEnv:
    """A single Snake game instance. Not thread-safe; make one per episode."""

    def __init__(self, config: SnakeConfig | None = None) -> None:
        self.config = config or SnakeConfig()
        self._rng = random.Random(self.config.seed)
        self._build_mask()
        self.reset()

    # ------------------------------------------------------------------ setup

    def _build_mask(self) -> None:
        """valid[y, x] = True if the cell is playable (inside shape, no wall)."""
        cfg = self.config
        if cfg.board_shape_matrix is not None:
            shape = BoardShape.from_matrix(cfg.board_shape_matrix)
        elif cfg.board_shape == "circle":
            shape = BoardShape.circle(cfg.board_width, cfg.board_height)
        else:  # square / rectangle (config forces height == width for square)
            shape = BoardShape.rectangle(cfg.board_width, cfg.board_height)
        valid = shape.mask.copy()
        for (ox, oy) in cfg.obstacles:
            if 0 <= ox < cfg.board_width and 0 <= oy < cfg.board_height:
                valid[oy, ox] = False
        self.valid = valid

    def reset(self, seed: int | None = None) -> dict[str, Any]:
        """Start a new episode. Returns the initial observation.

        Pass `seed` to reseed the apple-placement RNG for this episode
        (reproducible per-episode games, e.g. from `episode_seeds`). With
        `seed=None` the current RNG state carries over to the next episode.
        """
        if seed is not None:
            self._rng = random.Random(seed)
        cfg = self.config
        # Start in the middle, length 3, moving right.
        cx, cy = cfg.board_width // 2, cfg.board_height // 2
        self.snake: list[tuple[int, int]] = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction: int = RIGHT
        self.score: float = 0.0
        self.apples_eaten: int = 0
        self.steps: int = 0
        self.done: bool = False
        self.death_cause: str | None = None
        self.apples: list[tuple[int, int]] = []
        for _ in range(cfg.num_apples):
            self._spawn_apple()
        return self.observe()

    def _spawn_apple(self) -> None:
        free = [
            (x, y)
            for y in range(self.config.board_height)
            for x in range(self.config.board_width)
            if self.valid[y, x]
            and (x, y) not in self.snake
            and (x, y) not in self.apples
        ]
        if not free:  # board full: instant win condition
            self.done = True
            self.death_cause = "board_full"
            return
        self.apples.append(self._rng.choice(free))

    # ------------------------------------------------------------------- core

    def step(self, action: int) -> tuple[dict[str, Any], float, bool, dict[str, Any]]:
        """Advance exactly one game tick in the chosen direction.

        Returns (observation, reward, done, info).
        """
        if self.done:
            return self.observe(), 0.0, True, {"already_done": True}
        if action not in ACTIONS:
            raise ValueError(f"invalid action {action!r}; expected one of {ACTIONS}")
        if action != OPPOSITE[self.direction]:
            self.direction = action

        prev_eaten = self.apples_eaten
        reward = self._tick()
        self.steps += 1
        reward += self.config.step_penalty
        info: dict[str, Any] = {"ate": self.apples_eaten - prev_eaten}
        if self.steps >= self.config.max_steps and not self.done:
            self.done = True
            self.death_cause = "max_steps"
            info["truncated"] = True
        return self.observe(), reward, self.done, info

    def _tick(self) -> float:
        """One game tick. Returns the reward for this tick."""
        dx, dy = DELTAS[self.direction]
        hx, hy = self.snake[0]
        nx, ny = hx + dx, hy + dy

        hit_wall = not (0 <= nx < self.config.board_width and 0 <= ny < self.config.board_height)
        hit_terrain = not hit_wall and not self.valid[ny, nx]
        # The tail cell frees up this tick unless we grow, so moving into the
        # current tail cell is legal (checked against body minus tail).
        body = self.snake[:-1] if (nx, ny) not in self.apples else self.snake
        hit_self = not hit_wall and not hit_terrain and (nx, ny) in body

        if hit_wall or hit_terrain or hit_self:
            self.done = True
            self.death_cause = "wall" if hit_wall or hit_terrain else "self"
            return self.config.death_penalty

        self.snake.insert(0, (nx, ny))
        if (nx, ny) in self.apples:
            self.apples.remove((nx, ny))
            growth = self.config.apple_growth
            self.score += growth  # score per apple = apple_growth
            self.apples_eaten += 1
            # grow by `growth` segments: keep the tail, plus extra copies
            for _ in range(growth - 1):
                self.snake.append(self.snake[-1])
            self._spawn_apple()
            return float(growth)
        self.snake.pop()
        return 0.0

    # ------------------------------------------------------------ observation

    def observe(self) -> dict[str, Any]:
        """Full state as a dict (for bots that want structured data)."""
        return {
            "snake": list(self.snake),
            "direction": self.direction,
            "apples": list(self.apples),
            "score": self.score,
            "steps": self.steps,
            "done": self.done,
        }

    def grid_observation(self) -> np.ndarray:
        """(3, H, W) float array: channel 0 = body, 1 = head, 2 = apples.

        Ready to feed a CNN/DQN. Wall/masked cells are all-zero channels.
        """
        h, w = self.config.board_height, self.config.board_width
        grid = np.zeros((3, h, w), dtype=np.float32)
        for (x, y) in self.snake:
            grid[0, y, x] = 1.0
        hx, hy = self.snake[0]
        grid[1, hy, hx] = 1.0
        for (x, y) in self.apples:
            grid[2, y, x] = 1.0
        grid *= self.valid[None, :, :]
        return grid

    # -------------------------------------------------------------- rendering

    SYMBOLS = {"head": "@", "body": "o", "apple": "*", "wall": "#", "empty": "."}

    def render(self) -> str:
        """ASCII frame of the current board (also usable headless/logged)."""
        cfg = self.config
        s = self.SYMBOLS
        rows = []
        for y in range(cfg.board_height):
            row = []
            for x in range(cfg.board_width):
                if not self.valid[y, x]:
                    row.append(s["wall"])
                elif (x, y) == self.snake[0]:
                    row.append(s["head"])
                elif (x, y) in self.snake:
                    row.append(s["body"])
                elif (x, y) in self.apples:
                    row.append(s["apple"])
                else:
                    row.append(s["empty"])
            rows.append("".join(row))
        header = (
            f"score={self.score:g} apples_eaten={self.apples_eaten} "
            f"len={len(self.snake)} step={self.steps} "
            f"shape={cfg.shape_label}"
        )
        lines = [header, *rows]
        if self.done:
            lines.append(f"done={self.done} cause={self.death_cause}")
        return "\n".join(lines)
