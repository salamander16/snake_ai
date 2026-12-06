# @author: Sander Schepers (with Vibe)
# @date: 2026-12-06
"""Shared CLI helpers for bot runners: env flags, run flags, episode loop.

Used by `bots.hardcoded` and `bots.hamiltonian` so every bot runner accepts
the same flags with the same defaults and prints results the same way.
"""

from __future__ import annotations

import argparse

from env import SnakeConfig, SnakeEnv, play_episode

from .base import Bot


def add_run_args(p: argparse.ArgumentParser) -> None:
    """Add the run flags: --visual, --delay, --episodes."""
    p.add_argument("--visual", action="store_true", help="watch the game live in the terminal")
    p.add_argument("--delay", type=float, default=0.05, help="seconds between frames when visual")
    p.add_argument("--episodes", type=int, default=1)


def add_env_args(p: argparse.ArgumentParser) -> None:
    """Add the environment variation flags (--width, --shape, --seed, ...)."""
    p.add_argument("--width", type=int, default=15)
    p.add_argument("--height", type=int, default=15)
    p.add_argument("--shape", choices=["square", "rectangle", "circle"], default="square")
    p.add_argument("--apples", type=int, default=1, help="simultaneous apples")
    p.add_argument("--max-steps", type=int, default=10_000,
                   help="episode truncation cap (immortal snakes only)")
    p.add_argument("--seed", type=int, default=0)


def config_from_args(args: argparse.Namespace) -> SnakeConfig:
    """Build a SnakeConfig from parsed args that went through `add_env_args`."""
    return SnakeConfig(
        board_width=args.width,
        board_height=args.height,
        board_shape=args.shape,
        num_apples=args.apples,
        max_steps=args.max_steps,
        seed=args.seed,
    )


def run_bot(bot_cls: type[Bot], args: argparse.Namespace) -> None:
    """Build the env + bot from parsed args and run `args.episodes` episodes."""
    env = SnakeEnv(config_from_args(args))
    bot = bot_cls(env)
    results = []
    for ep in range(args.episodes):
        r = play_episode(env, bot.act, visual=args.visual, delay=args.delay)
        results.append(r)
        if not args.visual or args.episodes > 1:
            print(
                f"episode {ep}: score={r['score']:g} apples={r['apples_eaten']} "
                f"len={r['length']} steps={r['steps']} cause={r['death_cause']}"
            )
    if args.episodes > 1:
        n = len(results)
        print(
            f"mean score={sum(r['score'] for r in results) / n:.2f} "
            f"mean apples={sum(r['apples_eaten'] for r in results) / n:.2f} "
            f"mean steps={sum(r['steps'] for r in results) / n:.1f}"
        )
