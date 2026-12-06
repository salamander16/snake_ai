# @author: Sander Schepers (with Vibe)
# @date: 2026-12-05
"""Snake environment package: configurable game + optional visualization."""

from .board_shape import BoardShape
from .config import SnakeConfig
from .render import play_episode
from .snake_env import DOWN, LEFT, RIGHT, UP, SnakeEnv, episode_seeds

__all__ = [
    "BoardShape",
    "SnakeConfig",
    "SnakeEnv",
    "episode_seeds",
    "play_episode",
    "UP",
    "RIGHT",
    "DOWN",
    "LEFT",
]
