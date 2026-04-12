"""第06章: シャドウレイ (PyTorch 版).

ヒット点から光源方向にレイを飛ばし、途中に別のオブジェクトがあるかを判定する.
あれば影 (in_shadow=True). 数値誤差対策として原点を法線方向に微小オフセットし、
光源との距離より手前でヒットした場合のみ遮蔽と見なす.

完全なコード: chapters/06_ray_tracing/pytorch/shadow.py
"""
from __future__ import annotations

from typing import Callable

import torch


def in_shadow(
    hit_points: torch.Tensor,
    normals: torch.Tensor,
    light_position: torch.Tensor,
    closest_hit_fn: Callable[[torch.Tensor, torch.Tensor], tuple[torch.Tensor, torch.Tensor]],
    eps: float = 1e-3,
) -> torch.Tensor:
    """シャドウレイで遮蔽判定を行う.

    Args:
        hit_points:     (..., 3) ヒット点.
        normals:        (..., 3) 単位法線 (外向き).
        light_position: (3,) 点光源位置.
        closest_hit_fn: 最近ヒット関数 (origins, dirs) -> (idx, t). idx=-1 miss.
        eps:            自己交差回避オフセット.

    Returns:
        (...,) bool — 遮蔽されているかどうか.
    """
    to_light = light_position - hit_points
    dist = to_light.norm(dim=-1).clamp_min(1e-8)
    L = to_light / dist.unsqueeze(-1)
    origin = hit_points + normals * eps
    _, t = closest_hit_fn(origin, L)
    return t < dist
