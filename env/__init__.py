# @author: Sander Schepers (with Vibe)
# @date: 2026-12-05
"""Snake environment package: configurable game + optional visualization."""

from .board_shape import BoardShape
from .config import SnakeConfig
from .render import play_episode
from .snake_env import DOWN, LEFT, RIGHT, UP, SnakeEnv

__all__ = [
    "BoardShape",
    "SnakeConfig",
    "SnakeEnv",
    "play_episode",
    "UP",
    "RIGHT",
    "DOWN",
    "LEFT",
]
