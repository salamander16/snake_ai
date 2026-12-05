# @author: sander schepers (with Mistral Large 4)
# @date: 2026-12-05
"""Abstract base class for all Snake bots (object-oriented design).

Every bot subclasses `Bot` and implements `act(obs)`. A `Bot` instance is
callable, so it can be passed directly to `env.play_episode(env, bot)`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class Bot(ABC):
    """A Snake-playing agent.

    Subclasses must implement `act`. Optionally override `reset` for
    per-episode state (called by `play_episode` at the start of each episode).
    """

    name: str = "bot"

    @abstractmethod
    def act(self, obs: dict) -> int:
        """Choose an action for the observation.

        Actions: 0 = up, 1 = right, 2 = down, 3 = left.
        `obs` is the dict returned by `SnakeEnv.observe()`.
        """
        ...

    def reset(self) -> None:
        """Hook called at the start of every episode. Default: do nothing."""

    def __call__(self, obs: dict) -> int:
        """Makes a Bot usable wherever a plain policy function is expected."""
        return self.act(obs)
