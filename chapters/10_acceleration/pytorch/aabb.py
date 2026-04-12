"""第10章: AABB (Axis-Aligned Bounding Box) (PyTorch 版).

完全なコード: chapters/10_acceleration/pytorch/aabb.py
"""
from __future__ import annotations

from dataclasses import dataclass

import torch


@dataclass
class AABB:
    lo: torch.Tensor  # (3,)
    hi: torch.Tensor  # (3,)

    def union(self, other: AABB) -> AABB:
        return AABB(torch.minimum(self.lo, other.lo), torch.maximum(self.hi, other.hi))

    def center(self) -> torch.Tensor:
        return 0.5 * (self.lo + self.hi)

    def surface_area(self) -> float:
        d = self.hi - self.lo
        return float(2.0 * (d[0] * d[1] + d[1] * d[2] + d[2] * d[0]))


def aabb_of_points(points: torch.Tensor) -> AABB:
    return AABB(points.min(dim=0).values, points.max(dim=0).values)


def aabb_of_triangles(tris: torch.Tensor) -> AABB:
    """(F, 3, 3) から 1 つの AABB."""
    flat = tris.reshape(-1, 3)
    return AABB(flat.min(dim=0).values, flat.max(dim=0).values)


def ray_aabb(origin: torch.Tensor, direction: torch.Tensor, aabb: AABB) -> tuple[torch.Tensor, torch.Tensor]:
    """スラブテスト. 戻り値 (t_enter, hit_mask).

    direction に 0 成分が含まれてもよい: その軸では origin が [lo, hi] に含まれる
    ことを要求する (そうでなければ miss).
    """
    safe_dir = torch.where(direction.abs() < 1e-8, torch.full_like(direction, 1e-8), direction)
    inv = 1.0 / safe_dir
    t1 = (aabb.lo - origin) * inv
    t2 = (aabb.hi - origin) * inv
    tmin = torch.minimum(t1, t2)
    tmax = torch.maximum(t1, t2)
    t_enter = tmin.max(dim=-1).values
    t_exit = tmax.min(dim=-1).values
    hit = (t_enter <= t_exit) & (t_exit >= 0)
    return t_enter.clamp_min(0.0), hit


def inflate(aabb: AABB, eps: float = 1e-4) -> AABB:
    """退化 AABB (点) を小さく膨らませる."""
    return AABB(aabb.lo - eps, aabb.hi + eps)
