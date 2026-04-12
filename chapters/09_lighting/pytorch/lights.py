"""第09章: 光源モデル (PyTorch 版).

完全なコード: chapters/09_lighting/pytorch/lights.py
"""
from __future__ import annotations

from dataclasses import dataclass

import torch


@dataclass
class PointLight:
    position: torch.Tensor
    intensity: torch.Tensor  # (3,)

    def sample(self, hit_points: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """点光源. (direction, distance, radiance) を返す."""
        to_light = self.position - hit_points
        dist = to_light.norm(dim=-1, keepdim=True).clamp_min(1e-6)
        d = to_light / dist
        # 逆二乗則で減衰
        radiance = self.intensity / (dist * dist)
        return d, dist.squeeze(-1), radiance


@dataclass
class DirectionalLight:
    direction: torch.Tensor  # 単位ベクトル (光源→表面への逆向き: つまり表面→光源方向)
    radiance: torch.Tensor  # (3,)

    def sample(self, hit_points: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        d = self.direction.expand_as(hit_points)
        dist = torch.full(hit_points.shape[:-1], float("inf"))
        rad = self.radiance.expand_as(hit_points)
        return d, dist, rad


@dataclass
class AreaLight:
    """矩形面光源. 2 軸ベクトル u, v で表現."""

    corner: torch.Tensor  # (3,)
    u_axis: torch.Tensor  # (3,)
    v_axis: torch.Tensor  # (3,)
    radiance: torch.Tensor  # (3,)

    def area(self) -> float:
        return float(torch.linalg.norm(torch.cross(self.u_axis, self.v_axis, dim=0)))

    def sample(self, n: int, seed: int = 0) -> tuple[torch.Tensor, torch.Tensor]:
        """n 点を一様サンプリングして (position, pdf) を返す. pdf = 1 / area."""
        g = torch.Generator().manual_seed(seed)
        u = torch.rand(n, generator=g)
        v = torch.rand(n, generator=g)
        pos = self.corner + u[:, None] * self.u_axis + v[:, None] * self.v_axis
        pdf = torch.full((n,), 1.0 / max(self.area(), 1e-8))
        return pos, pdf


def ambient_occlusion(
    positions: torch.Tensor, normals: torch.Tensor, samples: int, sdf_fn, max_dist: float = 1.0
) -> torch.Tensor:
    """SDF ベースの単純 AO. (..., 3) 入力 -> (...,) の遮蔽率."""
    ao = torch.zeros(positions.shape[:-1])
    g = torch.Generator().manual_seed(0)
    for _ in range(samples):
        u1 = torch.rand(positions.shape[:-1], generator=g)
        step = 0.02 + u1 * max_dist
        p = positions + normals * step.unsqueeze(-1)
        d = sdf_fn(p)
        ao = ao + (d < step * 0.5).float()
    return 1.0 - ao / samples
