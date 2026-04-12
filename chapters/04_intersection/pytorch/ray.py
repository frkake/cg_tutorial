"""第04章: レイ (PyTorch 版)."""
from __future__ import annotations

from dataclasses import dataclass

import torch


@dataclass
class Rays:
    """バッチレイ. origin, direction いずれも (..., 3)."""

    origin: torch.Tensor
    direction: torch.Tensor

    def at(self, t: torch.Tensor) -> torch.Tensor:
        """レイ上 t 位置の点. t: (...,) -> (..., 3)."""
        return self.origin + t.unsqueeze(-1) * self.direction
