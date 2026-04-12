"""第03章: SDF (Signed Distance Function) 評価 (PyTorch 版).

完全なコード: chapters/03_scene_representation/pytorch/sdf.py
SDF は内側で負、外側で正、表面で 0 の符号付距離関数.
"""
from __future__ import annotations

import torch


def sphere(p: torch.Tensor, center: torch.Tensor, radius: float) -> torch.Tensor:
    """(..., 3) の点に対し、球の SDF (...,)."""
    return torch.linalg.norm(p - center, dim=-1) - radius


def box(p: torch.Tensor, center: torch.Tensor, half_extents: torch.Tensor) -> torch.Tensor:
    """軸平行ボックスの SDF."""
    q = torch.abs(p - center) - half_extents
    outside = torch.linalg.norm(torch.clamp(q, min=0.0), dim=-1)
    inside = torch.clamp(q.max(dim=-1).values, max=0.0)
    return outside + inside


def torus(p: torch.Tensor, center: torch.Tensor, major_r: float, minor_r: float) -> torch.Tensor:
    d = p - center
    q = torch.stack([torch.linalg.norm(d[..., [0, 2]], dim=-1) - major_r, d[..., 1]], dim=-1)
    return torch.linalg.norm(q, dim=-1) - minor_r


def union(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
    return torch.minimum(a, b)


def intersect(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
    return torch.maximum(a, b)


def subtract(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
    return torch.maximum(a, -b)
