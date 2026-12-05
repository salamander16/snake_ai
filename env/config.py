# @author: sander schepers (with Mistral Large 4), Sander Schepers (with Vibe)
# @date: 2026-12-05
"""Configuration for the Snake environment.

Every experiment variation from the README is a config option, not a code
change: speed, number of apples, apple values, terrain, board shape.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SnakeConfig:
    """All knobs for one Snake game variation.

    Attributes:
        board_width / board_height: grid dimensions in cells.
        board_shape: "square", "rectangle", or "circle". "circle" masks cells
            outside the inscribed circle; "square" forces width == height.
        num_apples: how many apples are on the field at the same time.
        apple_value: reward points for eating one apple.
        apple_growth: how many segments the snake grows per apple.
        speed: game ticks per environment step (1 = baseline).
        max_steps: episode is truncated after this many environment steps
            (prevents immortal snakes from skewing survival metrics).
        death_penalty: reward given when the snake dies.
        step_penalty: reward given per environment step (encourages efficiency
            when negative).
        obstacles: fixed wall cells (terrain). Cells outside the board shape
            are always walls.
        seed: random seed for apple placement. Fixed by default (0) so runs
            are reproducible; pass None for nondeterministic placement.
    """

    board_width: int = 15
    board_height: int = 15
    board_shape: str = "square"  # "square" | "rectangle" | "circle"
    num_apples: int = 1
    apple_value: float = 1.0
    apple_growth: int = 1
    speed: int = 1  # game ticks per env step
    max_steps: int = 1000
    death_penalty: float = -1.0
    step_penalty: float = 0.0
    obstacles: list[tuple[int, int]] = field(default_factory=list)
    seed: int | None = 0  # fixed by default: reproducible runs (None = nondeterministic)

    def __post_init__(self) -> None:
        if self.board_shape == "square":
            self.board_height = self.board_width
        if self.board_shape not in ("square", "rectangle", "circle"):
            raise ValueError(f"unknown board_shape: {self.board_shape!r}")
        if self.speed < 1:
            raise ValueError("speed must be >= 1")
        if self.num_apples < 1:
            raise ValueError("num_apples must be >= 1")
