# @author Sander Schepers (with Mistral Large 4)
# @date 2026-12-05
"""Board shape utilities for the Snake environment.

A BoardShape decides which cells of a width x height grid are playable
(`mask[y, x] == True`) and which are walls (`False`).

Premade shapes (only the dimensions are needed):

    BoardShape.square(15)          # 15x15, all cells playable
    BoardShape.rectangle(20, 10)   # 20 wide x 10 high, all cells playable
    BoardShape.circle(15)          # 15x15, only the inscribed circle playable
    BoardShape.circle(20, 10)      # circle inscribed in a 20x10 board

Custom shape from a matrix (1/True = playable, 0/False = wall); the matrix
dimensions define the board size:

    BoardShape.from_matrix([[1, 1, 1],
                            [1, 0, 1],
                            [1, 1, 1]])
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np


class BoardShape:
    """Playable-cell mask of a board: `mask[y, x] == True` -> cell is playable."""

    PREMADE_SHAPES = ("square", "rectangle", "circle")

    def __init__(self, mask: np.ndarray) -> None:
        mask = np.asarray(mask, dtype=bool)
        if mask.ndim != 2 or 0 in mask.shape:
            raise ValueError(f"mask must be a non-empty 2D array, got shape {mask.shape}")
        if not mask.any():
            raise ValueError("board shape has no playable cells")
        self.mask = mask

    @property
    def width(self) -> int:
        return self.mask.shape[1]

    @property
    def height(self) -> int:
        return self.mask.shape[0]

    # --------------------------------------------------------- premade shapes

    @classmethod
    def square(cls, size: int) -> BoardShape:
        """`size` x `size` board, all cells playable."""
        if size < 1:
            raise ValueError(f"size must be >= 1, got {size}")
        return cls(np.ones((size, size), dtype=bool))

    @classmethod
    def rectangle(cls, width: int, height: int) -> BoardShape:
        """`width` x `height` board, all cells playable."""
        if width < 1 or height < 1:
            raise ValueError(f"width and height must be >= 1, got {width}x{height}")
        return cls(np.ones((height, width), dtype=bool))

    @classmethod
    def circle(cls, width: int, height: int | None = None) -> BoardShape:
        """Board where only the inscribed circle is playable (corners are walls).

        `circle(d)` is shorthand for `circle(d, d)`.
        """
        if height is None:
            height = width
        if width < 1 or height < 1:
            raise ValueError(f"width and height must be >= 1, got {width}x{height}")
        xs = np.arange(width)[None, :]
        ys = np.arange(height)[:, None]
        cx, cy = (width - 1) / 2, (height - 1) / 2
        r = min(width, height) / 2
        return cls((xs - cx) ** 2 + (ys - cy) ** 2 <= r**2)

    # ---------------------------------------------------------- custom shape

    @classmethod
    def from_matrix(cls, matrix: Sequence[Sequence[float]] | np.ndarray) -> BoardShape:
        """Custom shape from a matrix: entry nonzero/True = playable, 0/False = wall.

        The matrix must be rectangular and 2D; its shape sets the board size.
        """
        m = np.asarray(matrix)
        if m.ndim != 2:
            raise ValueError(f"matrix must be 2D, got {m.ndim}D")
        return cls(m.astype(bool))

    def __repr__(self) -> str:
        return (
            f"BoardShape(width={self.width}, height={self.height}, "
            f"playable={int(self.mask.sum())}/{self.mask.size})"
        )
