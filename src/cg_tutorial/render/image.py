"""フレームバッファ — 全章で共有する画像バッファ表現."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import torch

from cg_tutorial.utils.image_io import save_image


@dataclass
class FrameBuffer:
    """(H, W, C) の色バッファと (H, W) の深度バッファを保持する.

    - `color` は float テンソル、値域は [0, 1] を想定 (HDR も可).
    - `depth` は near-plane 以上 far-plane 以下の距離を想定. 未描画は +inf.
    - `device` は作成時に決まる.
    """

    height: int
    width: int
    channels: int = 3
    device: torch.device | str = "cpu"

    def __post_init__(self) -> None:
        self.color = torch.zeros(
            (self.height, self.width, self.channels), dtype=torch.float32, device=self.device
        )
        self.depth = torch.full(
            (self.height, self.width), float("inf"), dtype=torch.float32, device=self.device
        )

    def clear(self, background: tuple[float, ...] = (0.0, 0.0, 0.0)) -> None:
        bg = torch.tensor(background, device=self.device, dtype=self.color.dtype)
        self.color[:] = bg
        self.depth[:] = float("inf")

    def save(self, path: str | Path, *, gamma: float | None = 2.2) -> Path:
        return save_image(path, self.color, gamma=gamma)

    @property
    def shape(self) -> tuple[int, int, int]:
        return (self.height, self.width, self.channels)
