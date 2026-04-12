"""第04章: レイ-平面交差 (PyTorch 版)."""
from __future__ import annotations

import torch


def intersect_plane(
    origin: torch.Tensor, direction: torch.Tensor, point: torch.Tensor, normal: torch.Tensor
) -> tuple[torch.Tensor, torch.Tensor]:
    """無限平面との交差. 交差なしは +inf."""
    denom = (direction * normal).sum(dim=-1)
    parallel = denom.abs() < 1e-6
    safe_denom = torch.where(parallel, torch.ones_like(denom), denom)
    t = ((point - origin) * normal).sum(dim=-1) / safe_denom
    hit = (~parallel) & (t > 1e-6)
    t = torch.where(hit, t, torch.full_like(t, float("inf")))
    return t, hit
