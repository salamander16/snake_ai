# @author: sander schepers (with Mistral Large 4)
# @date: 2026-12-05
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
