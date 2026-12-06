# @author: Sander Schepers (with Vibe)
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
    python -m bots.hardcoded --visual --apples 3 --shape circle
"""

from __future__ import annotations

import argparse
from collections import deque

from env import DOWN, LEFT, RIGHT, UP

from .base import Bot
from .cli import add_env_args, add_run_args, run_bot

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


def apple_distance_map(
    apples: list[tuple[int, int]],
    blocked: set[tuple[int, int]],
    valid,
) -> dict[tuple[int, int], int]:
    """BFS distance from every reachable cell to the nearest apple."""
    dist: dict[tuple[int, int], int] = {}
    for apple in apples:
        for cell, d in bfs_distances(apple, blocked, valid).items():
            if cell not in dist or d < dist[cell]:
                dist[cell] = d
    return dist


def is_safe_move(
    head: tuple[int, int],
    snake: list[tuple[int, int]],
    target: tuple[int, int],
    apples: list[tuple[int, int]],
    valid,
) -> bool:
    """True if moving head -> target leaves the tail reachable (no trap).

    Simulates the move (growing when the target holds an apple) and checks
    via BFS that the new head can still reach the new tail.
    """
    new_snake = [target, *snake]
    if target not in apples:
        new_snake.pop()  # tail frees up unless we grow
    new_body = set(new_snake[:-1])
    tail = new_snake[-1]
    w, h = valid.shape[1], valid.shape[0]
    reach = bfs_distances(new_snake[0], new_body | {tail}, valid)
    # bfs_distances excludes blocked cells, so check the tail's neighbors:
    return any(n in reach for n in _neighbors(tail, w, h)) or new_snake[0] == tail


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
        apple_dist = apple_distance_map(apples, body, valid)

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
            if not is_safe_move(head, snake, nxt, apples, valid):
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


def main() -> None:
    p = argparse.ArgumentParser(description="Run the hardcoded Snake bot.")
    add_run_args(p)
    add_env_args(p)  # --seed, --width/--height, --shape, --apples, --max-steps
    args = p.parse_args()
    run_bot(HardcodedBot, args)


if __name__ == "__main__":
    main()
