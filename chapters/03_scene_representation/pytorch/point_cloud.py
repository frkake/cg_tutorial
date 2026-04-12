"""第03章: 点群 (PyTorch 版).

完全なコード: chapters/03_scene_representation/pytorch/point_cloud.py
"""
from __future__ import annotations

from dataclasses import dataclass

import torch


@dataclass
class PointCloud:
    points: torch.Tensor  # (N, 3)
    colors: torch.Tensor | None = None  # (N, 3) optional, in [0, 1]

    @property
    def size(self) -> int:
        return int(self.points.shape[0])


def sample_sphere_surface(n: int, radius: float = 1.0, seed: int = 0) -> PointCloud:
    g = torch.Generator().manual_seed(seed)
    u = torch.rand(n, generator=g)
    v = torch.rand(n, generator=g)
    theta = 2.0 * torch.pi * u
    phi = torch.acos(2.0 * v - 1.0)
    x = radius * torch.sin(phi) * torch.cos(theta)
    y = radius * torch.sin(phi) * torch.sin(theta)
    z = radius * torch.cos(phi)
    return PointCloud(points=torch.stack([x, y, z], dim=1))


def mesh_to_point_cloud(vertices: torch.Tensor, faces: torch.Tensor, n: int, seed: int = 0) -> PointCloud:
    """面積加重で面上に点をサンプリングする."""
    fv = vertices[faces]  # (F, 3, 3)
    e1 = fv[:, 1] - fv[:, 0]
    e2 = fv[:, 2] - fv[:, 0]
    face_area = 0.5 * torch.linalg.norm(torch.cross(e1, e2, dim=-1), dim=-1)
    probs = face_area / face_area.sum()
    g = torch.Generator().manual_seed(seed)
    idx = torch.multinomial(probs, n, replacement=True, generator=g)
    # バリセントリック座標をランダムサンプリング
    u = torch.rand(n, generator=g)
    v = torch.rand(n, generator=g)
    mask = (u + v) > 1.0
    u[mask] = 1.0 - u[mask]
    v[mask] = 1.0 - v[mask]
    w = 1.0 - u - v
    tris = fv[idx]  # (n, 3, 3)
    points = w.unsqueeze(-1) * tris[:, 0] + u.unsqueeze(-1) * tris[:, 1] + v.unsqueeze(-1) * tris[:, 2]
    return PointCloud(points=points)
