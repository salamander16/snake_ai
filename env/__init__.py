# @author: sander
# @author: vibe
# @date: 2026-12-04
"""Snake environment package: configurable game + optional visualization."""

from .config import SnakeConfig
from .render import play_episode
from .snake_env import DOWN, LEFT, RIGHT, UP, SnakeEnv

__all__ = [
    "SnakeConfig",
    "SnakeEnv",
    "play_episode",
    "UP",
    "RIGHT",
    "DOWN",
    "LEFT",
]
