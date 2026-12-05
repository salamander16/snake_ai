# @author: sander schepers (with Mistral Large 4), Sander Schepers (with Vibe)
# @date: 2026-12-05
"""Hardcoded benchmark bot: BFS pathfinding to the apple + safety checks.

Strategy per step:
1. Consider the (up to 4) legal neighbor cells of the head.
2. A move is "safe" if, after making it, the snake can still reach its own
   tail (BFS reachability) -- i.e. it does not paint itself into a corner.
3. Among safe moves, pick the one that minimizes BFS distance to the nearest
   apple. If no safe move exists, fall back to any non-lethal move (survive
   as long as possible).

Run it (baseline, headless):
    python -m bots.hardcoded

Watch it play live in the terminal:
    python -m bots.hardcoded --visual --delay 0.08

Try a variation:
    python -m bots.hardcoded --visual --speed 3 --apples 3 --shape circle
"""

from __future__ import annotations

import argparse
from collections import deque

from env import DOWN, LEFT, RIGHT, UP, SnakeConfig, SnakeEnv, play_episode

from .base import Bot

DELTAS = {UP: (0, -1), RIGHT: (1, 0), DOWN: (0, 1), LEFT: (-1, 0)}


def _neighbors(cell: tuple[int, int], w: int, h: int) -> list[tuple[int, int]]:
    x, y = cell
    out = []
    for dx, dy in DELTAS.values():
        nx, ny = x + dx, y + dy
        if 0 <= nx < w and 0 <= ny < h:
            out.append((nx, ny))
    return out


def bfs_distances(
    start: tuple[int, int],
    blocked: set[tuple[int, int]],
    valid,
) -> dict[tuple[int, int], int]:
    """BFS distances from start over playable, non-blocked cells."""
    dist = {start: 0}
    queue: deque[tuple[int, int]] = deque([start])
    while queue:
        cell = queue.popleft()
        for nxt in _neighbors(cell, valid.shape[1], valid.shape[0]):
            if valid[nxt[1], nxt[0]] and nxt not in blocked and nxt not in dist:
                dist[nxt] = dist[cell] + 1
                queue.append(nxt)
    return dist


class HardcodedBot(Bot):
    """Hand-coded policy. Stateless: acts on the observation dict alone."""

    name = "hardcoded"

    def __init__(self, env: SnakeEnv) -> None:
        self.env = env

    def act(self, obs: dict) -> int:
        cfg = self.env.config
        snake: list[tuple[int, int]] = obs["snake"]
        head = snake[0]
        apples: list[tuple[int, int]] = obs["apples"]
        valid = self.env.valid
        w, h = cfg.board_width, cfg.board_height

        # Cells the body occupies. The tail cell frees up unless we eat this
        # tick; to stay conservative we treat the tail as blocked when the
        # head is adjacent to an apple (we might grow).
        may_grow = any(
            abs(head[0] - ax) + abs(head[1] - ay) == 1 for ax, ay in apples
        )
        body = set(snake) if may_grow else set(snake[:-1])

        # Distance to nearest apple, for tie-breaking / fallback scoring.
        apple_dist: dict[tuple[int, int], int] = {}
        for apple in apples:
            for cell, d in bfs_distances(apple, body, valid).items():
                if cell not in apple_dist or d < apple_dist[cell]:
                    apple_dist[cell] = d

        best_action: int | None = None
        best_key: tuple | None = None
        fallback_action: int | None = None

        for action, (dx, dy) in DELTAS.items():
            nxt = (head[0] + dx, head[1] + dy)
            if not (0 <= nxt[0] < w and 0 <= nxt[1] < h):
                continue
            if not valid[nxt[1], nxt[0]]:
                continue
            if nxt in body:
                continue
            if fallback_action is None:
                fallback_action = action  # non-lethal move

            # Simulate the move, then check the snake can still reach its tail.
            new_snake = [nxt, *snake]
            if nxt in apples:
                pass  # grows: tail stays
            else:
                new_snake.pop()
            new_body = set(new_snake[:-1])
            tail = new_snake[-1]
            reach = bfs_distances(new_snake[0], new_body | {tail}, valid)
            # note: BFS from head; blocked includes tail so we ask "is tail reachable"
            # -- bfs_distances excludes blocked cells, so check neighbors of tail instead:
            safe = any(
                n in reach for n in _neighbors(tail, w, h)
            ) or new_snake[0] == tail
            if not safe:
                continue

            d_apple = apple_dist.get(nxt, 10**9)
            key = (d_apple, action)
            if best_key is None or key < best_key:
                best_key = key
                best_action = action

        if best_action is not None:
            return best_action
        if fallback_action is not None:
            return fallback_action
        return UP  # doomed anyway; any action is fine


def build_env(args: argparse.Namespace) -> SnakeEnv:
    cfg = SnakeConfig(
        board_width=args.width,
        board_height=args.height,
        board_shape=args.shape,
        num_apples=args.apples,
        speed=args.speed,
        max_steps=args.max_steps,
        seed=args.seed,
    )
    return SnakeEnv(cfg)


def main() -> None:
    p = argparse.ArgumentParser(description="Run the hardcoded Snake bot.")
    p.add_argument("--visual", action="store_true", help="watch the game live in the terminal")
    p.add_argument("--delay", type=float, default=0.05, help="seconds between frames when visual")
    p.add_argument("--episodes", type=int, default=1)
    p.add_argument("--seed", type=int, default=0)
    # environment variation knobs
    p.add_argument("--width", type=int, default=15)
    p.add_argument("--height", type=int, default=15)
    p.add_argument("--shape", choices=["square", "rectangle", "circle"], default="square")
    p.add_argument("--apples", type=int, default=1, help="simultaneous apples")
    p.add_argument("--speed", type=int, default=1, help="game ticks per step")
    p.add_argument("--max-steps", type=int, default=10_000, help="episode truncation cap (immortal snakes only)")
    args = p.parse_args()

    env = build_env(args)
    bot = HardcodedBot(env)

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


if __name__ == "__main__":
    main()
