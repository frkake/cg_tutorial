"""第04章: レイ-球交差 (PyTorch 版).

完全なコード: chapters/04_intersection/pytorch/sphere.py

二次方程式 `||o + t·d - c||^2 = r^2` を展開して `t` を解く.
"""
from __future__ import annotations

import torch


def intersect_sphere(
    origin: torch.Tensor, direction: torch.Tensor, center: torch.Tensor, radius: float
) -> tuple[torch.Tensor, torch.Tensor]:
    """(..., 3) のレイと単一球の交差.

    戻り値: (t, hit_mask). t は最小正交差距離、交差なしは +inf.
    direction は正規化済みを想定.
    """
    oc = origin - center
    b = (oc * direction).sum(dim=-1)
    c = (oc * oc).sum(dim=-1) - radius * radius
    disc = b * b - c
    hit = disc >= 0.0
    sqrt_disc = torch.sqrt(torch.clamp(disc, min=0.0))
    t0 = -b - sqrt_disc
    t1 = -b + sqrt_disc
    # 最小正の t を選ぶ
    t = torch.where(t0 > 1e-6, t0, t1)
    hit = hit & (t > 1e-6)
    t = torch.where(hit, t, torch.full_like(t, float("inf")))
    return t, hit
