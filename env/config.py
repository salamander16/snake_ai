# @author: Sander Schepers (with Vibe)
# @date: 2026-12-05
"""Configuration for the Snake environment.

Every experiment variation from the README is a config option, not a code
change: number of apples, apple growth, terrain, board shape.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .board_shape import BoardShape


@dataclass
class SnakeConfig:
    """All knobs for one Snake game variation.

    Attributes:
        board_width / board_height: grid dimensions in cells. When
            board_shape_matrix is set, these are derived from the matrix.
        board_shape: premade shape name: "square", "rectangle", or "circle".
            "circle" masks cells outside the inscribed circle; "square"
            forces width == height. Ignored when board_shape_matrix is set.
        board_shape_matrix: optional custom board shape as a 2D matrix
            (1/True = playable, 0/False = wall), e.g. [[1,1,1],[1,0,1],[1,1,1]].
            The matrix dimensions override board_width / board_height.
        num_apples: how many apples are on the field at the same time.
        apple_growth: how many segments the snake grows per apple; eating an
            apple also scores (and rewards) this many points.
        max_steps: episode is truncated after this many environment steps.
            Only truly immortal snakes hit this cap; a snake that fills the
            board still completes the game earlier (death_cause="board_full").
        death_penalty: reward given when the snake dies.
        step_penalty: reward given per environment step (encourages efficiency
            when negative).
        obstacles: fixed wall cells (terrain). Cells outside the board shape
            are always walls.
        seed: master seed for apple placement. Fixed by default (0) so runs
            are reproducible; pass None for nondeterministic placement.
            Benchmarks derive per-episode seeds from this master seed via
            `env.episode_seeds(seed, n)` so every episode is a different
            game while the whole run stays reproducible.
    """

    board_width: int = 15
    board_height: int = 15
    board_shape: str = "square"  # "square" | "rectangle" | "circle"
    board_shape_matrix: list[list[int]] | None = None  # custom shape; overrides board_shape
    num_apples: int = 1
    apple_growth: int = 1
    max_steps: int = 10_000  # episode truncation cap (immortal snakes only)
    death_penalty: float = -1.0
    step_penalty: float = 0.0
    obstacles: list[tuple[int, int]] = field(default_factory=list)
    seed: int | None = 0  # fixed by default: reproducible runs (None = nondeterministic)

    def __post_init__(self) -> None:
        if self.board_shape_matrix is not None:
            shape = BoardShape.from_matrix(self.board_shape_matrix)
            self.board_width = shape.width
            self.board_height = shape.height
        else:
            if self.board_shape == "square":
                self.board_height = self.board_width
            if self.board_shape not in BoardShape.PREMADE_SHAPES:
                raise ValueError(
                    f"unknown board_shape: {self.board_shape!r}; "
                    f"expected one of {BoardShape.PREMADE_SHAPES} or set board_shape_matrix"
                )
        if self.num_apples < 1:
            raise ValueError("num_apples must be >= 1")

    @property
    def shape_label(self) -> str:
        """Human-readable shape name for logs/rendering ("matrix" if custom)."""
        return "matrix" if self.board_shape_matrix is not None else self.board_shape
