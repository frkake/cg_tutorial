"""第04章: Möller–Trumbore によるレイ-三角形交差 (PyTorch 版).

完全なコード: chapters/04_intersection/pytorch/triangle.py
"""
from __future__ import annotations

import torch

EPS = 1e-7


def intersect_triangle(
    origin: torch.Tensor,
    direction: torch.Tensor,
    v0: torch.Tensor,
    v1: torch.Tensor,
    v2: torch.Tensor,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """バッチレイと単一三角形の交差.

    戻り値:
        t: (...,) 交差距離 (+inf が無交差)
        bary_uv: (..., 2) バリセントリック (u, v), w = 1 - u - v
        hit_mask: (...,) bool
    """
    e1 = v1 - v0
    e2 = v2 - v0
    p = torch.cross(direction, e2.expand_as(direction), dim=-1)
    det = (e1 * p).sum(dim=-1)
    valid = det.abs() > EPS
    inv_det = 1.0 / det.clamp(min=EPS)
    # det が負でも処理できるようにサイン込みで
    inv_det = torch.where(det.abs() > EPS, 1.0 / det, torch.zeros_like(det))
    t_vec = origin - v0
    u = (t_vec * p).sum(dim=-1) * inv_det
    q = torch.cross(t_vec, e1.expand_as(t_vec), dim=-1)
    v = (direction * q).sum(dim=-1) * inv_det
    t = (e2.expand_as(q) * q).sum(dim=-1) * inv_det
    hit = valid & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > EPS)
    t = torch.where(hit, t, torch.full_like(t, float("inf")))
    bary = torch.stack([u, v], dim=-1)
    return t, bary, hit


def interpolate_barycentric(
    bary_uv: torch.Tensor, a0: torch.Tensor, a1: torch.Tensor, a2: torch.Tensor
) -> torch.Tensor:
    """頂点属性のバリセントリック補間. a* は (..., C), bary_uv は (..., 2)."""
    u = bary_uv[..., 0:1]
    v = bary_uv[..., 1:2]
    w = 1.0 - u - v
    return w * a0 + u * a1 + v * a2
