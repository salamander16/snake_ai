# @author: Sander Schepers (with Vibe)
# @date: 2026-12-05
"""Optional live visualization for the Snake environment.

`play_episode(env, policy, visual=True, delay=0.05)` prints each frame to the
terminal so you can watch what an algorithm is doing. With `visual=False`
nothing is printed and the run is fully headless (fast, for experiments).
"""

from __future__ import annotations

import sys
import time
from collections.abc import Callable

from .snake_env import SnakeEnv

# A policy maps the observation dict to an action (0=up, 1=right, 2=down, 3=left).
Policy = Callable[[dict], int]


def play_episode(
    env: SnakeEnv,
    policy: Policy,
    visual: bool = False,
    delay: float = 0.0,
    clear_screen: bool = True,
    seed: int | None = None,
) -> dict:
    """Run one episode. Returns summary metrics.

    visual=True  -> print every frame (optionally clearing the terminal and
                    sleeping `delay` seconds between frames) so the run can
                    be watched live.
    visual=False -> headless, no output, suitable for batch experiments.
    seed         -> reseed the env for this episode (see `SnakeEnv.reset`), so
                    benchmarks can give every episode a different but
                    reproducible game via `env.episode_seeds`.
    """
    obs = env.reset(seed=seed)
    if hasattr(policy, "reset"):  # Bot instances get their per-episode hook
        policy.reset()
    if visual:
        _draw(env, clear_screen)
        if delay:
            time.sleep(delay)

    total_reward = 0.0
    while not env.done:
        action = policy(obs)
        obs, reward, done, info = env.step(action)
        total_reward += reward
        if visual:
            _draw(env, clear_screen)
            if delay:
                time.sleep(delay)

    return {
        "score": env.score,
        "apples_eaten": env.apples_eaten,
        "length": len(env.snake),
        "steps": env.steps,
        "total_reward": total_reward,
        "death_cause": env.death_cause,
    }


def _draw(env: SnakeEnv, clear_screen: bool) -> None:
    if clear_screen:
        sys.stdout.write("\033[2J\033[H")  # ANSI clear + cursor home
    sys.stdout.write(env.render() + "\n")
    sys.stdout.flush()
