# @author: Sander Schepers (with Vibe)
# @date: 2026-12-06
"""Hamiltonian benchmark bot: pure cycle following — slow but safe.

This bot is the *reference* benchmark: it plays the safest possible game and
is intentionally not optimized for speed.

Backbone: a Hamiltonian cycle over the playable cells when one exists (any
full rectangle with an even side — constructed directly; other masks via a
budgeted Warnsdorff search). Following the cycle is always safe: the body
stays a contiguous segment of it, so the next cycle cell is never a
collision, until the board is full (= win). No shortcuts are taken on purpose.

When no single cycle covers the whole board (e.g. odd x odd full grids —
bipartite parity forbids one), the bot uses a **cycle cover**: multiple
disjoint cycles covering as many cells as possible (ideally skipping only 1
square). It follows the current cycle; when an apple spawns on a square of
another cycle, it switches to that cycle (walking there with tail-safe
moves, then resuming pure cycle following). An apple on an uncovered square
(the skipped cells) is fetched with the same tail-safe detour.

Because everything is computed from `env.valid`, this works for any board
shape — square, rectangle, circle, custom matrix, obstacles.

Run it:
    python -m bots.hamiltonian --episodes 5 --seed 0
    python -m bots.hamiltonian --visual --shape rectangle --width 20 --height 10
"""

from __future__ import annotations

import sys

import numpy as np

from env import DOWN, LEFT, RIGHT, UP, SnakeEnv
from env.snake_env import OPPOSITE

from .base import Bot
from .hardcoded import DELTAS, apple_distance_map, is_safe_move

DELTA_TO_ACTION = {(0, -1): UP, (1, 0): RIGHT, (0, 1): DOWN, (-1, 0): LEFT}

# Node budgets for the cycle searches: keep construction fast on boards
# where no (full) cycle exists.
_SEARCH_BUDGET = 2_000_000
_COVER_BUDGET = 4_000_000


def _grid(valid: np.ndarray) -> tuple[list[tuple[int, int]], dict[tuple[int, int], list[tuple[int, int]]]]:
    h, w = valid.shape
    cells = [(x, y) for y in range(h) for x in range(w) if valid[y, x]]
    cell_set = set(cells)
    adj = {
        c: [
            n
            for n in ((c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1))
            if n in cell_set
        ]
        for c in cells
    }
    return cells, adj


def _snake_cycle(w: int, h: int) -> list[tuple[int, int]]:
    """Explicit Hamiltonian cycle of a full w x h rectangle, for even w."""
    cycle = [(x, 0) for x in range(w)]  # top row, left -> right
    cycle += [(w - 1, y) for y in range(1, h)]  # right column, down
    c, up = w - 2, True
    while c >= 1:  # snake the inner columns, right -> left
        rows = range(h - 1, 0, -1) if up else range(1, h)
        cycle += [(c, y) for y in rows]
        up = not up
        c -= 1
    cycle += [(0, y) for y in range(h - 1, 0, -1)]  # left column back up; closes to (0, 0)
    return cycle


def _odd_rectangle_cycle(w: int, h: int) -> list[tuple[int, int]]:
    """One cycle covering a full odd x odd w x h rectangle minus ONE cell.

    Start from the explicit cycle of the even (w-1) x h sub-rectangle and
    insert detours through the last column into its right-column edges,
    absorbing every last-column cell except the final one (skipped square).
    """
    base = _snake_cycle(w - 1, h)  # even width -> explicit cycle
    cycle: list[tuple[int, int]] = []
    n = len(base)
    for i in range(n):
        a = base[i]
        b = base[(i + 1) % n]
        # vertical edge down the right column of the sub-rectangle (x = w-2)
        if a[0] == w - 2 and b == (w - 2, a[1] + 1) and a[1] % 2 == 0 and a[1] < h - 1:
            # detour via the last column; b itself is appended next iteration
            cycle += [a, (w - 1, a[1]), (w - 1, a[1] + 1)]
        else:
            cycle.append(a)
    return cycle


def _rectangle_cycle(valid: np.ndarray) -> list[tuple[int, int]] | None:
    """Hamiltonian cycle of a full rectangular board, or None (odd x odd)."""
    h, w = valid.shape
    if w < 2 or h < 2 or not valid.all():
        return None
    if w % 2 == 0:
        return _snake_cycle(w, h)
    if h % 2 == 0:
        return [(y, x) for (x, y) in _snake_cycle(h, w)]  # transpose
    return None


def _dfs_hamiltonian_cycle(
    cells: list[tuple[int, int]], adj: dict, budget: int
) -> list[tuple[int, int]] | None:
    """Warnsdorff backtracking search for a cycle covering ALL given cells."""
    if len(cells) < 4:
        return None
    # A cycle needs equal black/white counts (the grid graph is bipartite).
    black = sum(1 for (x, y) in cells if (x + y) % 2 == 0)
    if black != len(cells) - black:
        return None
    start = min(cells, key=lambda c: len(adj[c]))
    path = [start]
    visited = {start}
    used = [0]
    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old_limit, len(cells) + 100))
    try:

        def dfs(cur: tuple[int, int]) -> bool:
            if used[0] >= budget:
                return False
            used[0] += 1
            if len(path) == len(cells):
                return start in adj[cur]  # closes the cycle
            # Warnsdorff's rule: try the most constrained neighbors first.
            candidates = sorted(
                (n for n in adj[cur] if n not in visited),
                key=lambda n: sum(1 for m in adj[n] if m not in visited),
            )
            for n in candidates:
                visited.add(n)
                path.append(n)
                if dfs(n):
                    return True
                path.pop()
                visited.remove(n)
            return False

        found = dfs(start)
    finally:
        sys.setrecursionlimit(old_limit)
    return path if found else None


def _dfs_any_cycle(
    cells: set[tuple[int, int]], adj: dict, budget: int
) -> list[tuple[int, int]] | None:
    """Warnsdorff DFS for ANY cycle (length >= 4) within the given cells."""
    if len(cells) < 4:
        return None
    start = min(cells, key=lambda c: len(adj[c]))
    path = [start]
    on_path = {start: 0}  # cell -> position in path
    used = [0]
    result: list[list[tuple[int, int]] | None] = [None]
    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old_limit, len(cells) + 100))
    try:

        def dfs(cur: tuple[int, int]) -> None:
            if result[0] is not None or used[0] >= budget:
                return
            used[0] += 1
            # Warnsdorff's rule: try the most constrained neighbors first.
            candidates = sorted(
                (n for n in adj[cur] if n not in on_path),
                key=lambda n: sum(1 for m in adj[n] if m not in on_path),
            )
            if not candidates:
                # Dead end: a back-edge to an earlier path vertex closes a
                # cycle. Accepting it only here (not earlier) keeps the path
                # maximal, so the cycle found is as long as possible.
                for n in adj[cur]:
                    if n in on_path and len(path) - on_path[n] >= 4:
                        result[0] = path[on_path[n]:]
                        return
                return
            for n in candidates:
                on_path[n] = len(path)
                path.append(n)
                dfs(n)
                if result[0] is not None:
                    return
                path.pop()
                del on_path[n]

        dfs(start)
    finally:
        sys.setrecursionlimit(old_limit)
    return result[0]


def hamiltonian_cycle(valid: np.ndarray) -> list[tuple[int, int]] | None:
    """Hamiltonian cycle over all playable cells of `valid`, or None."""
    rect = _rectangle_cycle(valid)
    if rect is not None:
        return rect
    cells, adj = _grid(valid)
    return _dfs_hamiltonian_cycle(cells, adj, _SEARCH_BUDGET)


def cycle_cover(valid: np.ndarray) -> list[list[tuple[int, int]]]:
    """Disjoint cycles covering as many playable cells as possible.

    Full rectangles: one cycle (skipping a single square when odd x odd).
    Other masks: a full Hamiltonian cycle if the search finds one, otherwise a
    greedy cover of multiple cycles.
    """
    h, w = valid.shape
    if w >= 3 and h >= 3 and valid.all() and w % 2 == 1 and h % 2 == 1:
        return [_odd_rectangle_cycle(w, h)]
    full = hamiltonian_cycle(valid)
    cells, adj = _grid(valid)
    if full is not None:
        return [full]
    cover: list[list[tuple[int, int]]] = []
    remaining = set(cells)
    budget = _COVER_BUDGET
    while remaining and budget > 0:
        sub_adj = {c: [n for n in adj[c] if n in remaining] for c in remaining}
        cyc = _dfs_any_cycle(remaining, sub_adj, min(budget, _SEARCH_BUDGET))
        if cyc is None:
            break
        budget -= len(cyc) * 1000  # rough accounting; keeps total time bounded
        cover.append(cyc)
        remaining -= set(cyc)
    return cover


class HamiltonianBot(Bot):
    """Follows the current cycle of the cover; switches cycles for apples.

    Deliberately slow (pure cycle following, no shortcuts): this is the safe
    reference benchmark other bots are compared against.
    """

    name = "hamiltonian"

    def __init__(self, env: SnakeEnv) -> None:
        self.env = env
        self._cycles = cycle_cover(env.valid)
        self._cell_cycle = {
            cell: i for i, cyc in enumerate(self._cycles) for cell in cyc
        }
        self._idx = [{cell: j for j, cell in enumerate(cyc)} for cyc in self._cycles]
        self._current = 0 if self._cycles else None

    def _follow(self, head: tuple[int, int]) -> tuple[int, int] | None:
        """Next cell on the current cycle (forward, else backward)."""
        ci = self._cell_cycle.get(head)
        if ci is None:
            return None
        cyc, idx = self._cycles[ci], self._idx[ci]
        return cyc[(idx[head] + 1) % len(cyc)]

    def act(self, obs: dict) -> int:
        snake: list[tuple[int, int]] = obs["snake"]
        head = snake[0]
        apples: list[tuple[int, int]] = obs["apples"]
        valid = self.env.valid
        w, h = valid.shape[1], valid.shape[0]

        # Non-lethal moves (tail frees up unless we grow into an apple). The
        # reverse of the current direction is excluded: the env ignores it.
        reverse = OPPOSITE[obs["direction"]]
        body_full = set(snake)
        moves: dict[int, tuple[int, int]] = {}
        for action, (dx, dy) in DELTAS.items():
            if action == reverse:
                continue
            t = (head[0] + dx, head[1] + dy)
            if not (0 <= t[0] < w and 0 <= t[1] < h):
                continue
            if not valid[t[1], t[0]]:
                continue
            body = body_full if t in apples else set(snake[:-1])
            if t in body:
                continue
            moves[action] = t
        if not moves:
            return UP  # doomed anyway; any action is fine

        apple_dist = apple_distance_map(apples, set(snake[:-1]), valid)

        def apple_d(t: tuple[int, int]) -> int:
            return apple_dist.get(t, 10**9)

        # Pure Hamiltonian follow: next free cell on the current cycle.
        # Only when the cycle is bigger than the snake (a snake longer than the
        # cycle cannot follow it); otherwise use the safety heuristic below.
        follow_action: int | None = None
        if self._cycles:
            hc = self._cell_cycle.get(head)
            if hc is not None and len(self._cycles[hc]) > len(snake):
                self._current = hc
                cur_idx = self._idx[hc]
                cyc = self._cycles[hc]
                for t in (cyc[(cur_idx[head] + 1) % len(cyc)], cyc[(cur_idx[head] - 1) % len(cyc)]):
                    for action, tt in moves.items():
                        if tt == t:
                            follow_action = action
                            break
                    if follow_action is not None:
                        break
                apple_on_current = any(a in cur_idx for a in apples)
                if (apple_on_current or not apples) and follow_action is not None:
                    return follow_action
            # else: the apple is on another cycle (or an uncovered square) ->
            # switch below; once the head lands on that cycle we follow it.

        # Switching / no cover: tail-safe moves toward the apple; if none is
        # safe, stay on the cycle (the safety backbone); last resort: any move.
        for action, t in sorted(moves.items(), key=lambda kv: apple_d(kv[1])):
            if is_safe_move(head, snake, t, apples, valid):
                return action
        if follow_action is not None:
            return follow_action
        return next(iter(moves))


def main() -> None:
    import argparse

    from .cli import add_env_args, add_run_args, run_bot

    p = argparse.ArgumentParser(description="Run the Hamiltonian benchmark Snake bot.")
    add_run_args(p)
    add_env_args(p)
    args = p.parse_args()
    run_bot(HamiltonianBot, args)


if __name__ == "__main__":
    main()
