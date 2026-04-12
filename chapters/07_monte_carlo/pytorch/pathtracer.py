"""第07章: 最小限のパストレーサー (PyTorch 版).

完全なコード: chapters/07_monte_carlo/pytorch/pathtracer.py

- 球のみ
- 拡散 BRDF (Lambert) のみ
- 反射方向はコサイン重み付きサンプリング
- 直接光計算は最後の球面光源ヒットのみ (NEE なしの教材版)
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from cg_tutorial.loader import load_chapter_module

sphere_mod = load_chapter_module("04_intersection", "pytorch", "sphere")
raycast_mod = load_chapter_module("04_intersection", "pytorch", "raycast")


@dataclass
class Sphere:
    center: torch.Tensor
    radius: float
    albedo: torch.Tensor
    emission: torch.Tensor  # (3,)


def _closest(o: torch.Tensor, d: torch.Tensor, sps: list[Sphere]):
    best_t = torch.full(o.shape[:-1], float("inf"))
    best_i = torch.full(o.shape[:-1], -1, dtype=torch.int64)
    for i, s in enumerate(sps):
        t, hit = sphere_mod.intersect_sphere(o, d, s.center, s.radius)
        closer = hit & (t < best_t)
        best_t = torch.where(closer, t, best_t)
        best_i = torch.where(closer, torch.full_like(best_i, i), best_i)
    return best_i, best_t


def _local_basis(n: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """法線 n から接空間基底 (t, b) を作る."""
    a = torch.where(
        n[..., 2:3].abs() < 0.999,
        torch.tensor([0.0, 0.0, 1.0]).expand_as(n),
        torch.tensor([1.0, 0.0, 0.0]).expand_as(n),
    )
    t = torch.cross(a, n, dim=-1)
    t = t / t.norm(dim=-1, keepdim=True).clamp_min(1e-8)
    b = torch.cross(n, t, dim=-1)
    return t, b


def sample_cosine_hemisphere(shape, seed=0):
    g = torch.Generator().manual_seed(seed)
    u1 = torch.rand(shape, generator=g)
    u2 = torch.rand(shape, generator=g)
    r = torch.sqrt(u1)
    phi = 2.0 * math.pi * u2
    x = r * torch.cos(phi)
    y = r * torch.sin(phi)
    z = torch.sqrt((1.0 - u1).clamp_min(0.0))
    return torch.stack([x, y, z], dim=-1)


def render(
    width: int,
    height: int,
    spheres: list[Sphere],
    eye: torch.Tensor,
    samples: int = 16,
    max_depth: int = 4,
    seed: int = 0,
) -> torch.Tensor:
    accum = torch.zeros(height, width, 3, dtype=torch.float32)
    for sp in range(samples):
        origins, dirs = raycast_mod.generate_rays(
            width, height, math.radians(45), eye, torch.zeros(3), torch.tensor([0.0, 1.0, 0.0])
        )
        throughput = torch.ones_like(origins)
        radiance = torch.zeros_like(origins)
        for bounce in range(max_depth):
            idx, t = _closest(origins, dirs, spheres)
            hit_mask = idx >= 0
            if not hit_mask.any():
                break
            hit_points = origins + t.unsqueeze(-1) * dirs
            albedo = torch.zeros_like(origins)
            emission = torch.zeros_like(origins)
            normals = torch.zeros_like(origins)
            for i, s in enumerate(spheres):
                sel = idx == i
                if not sel.any():
                    continue
                n = (hit_points - s.center) / s.radius
                n = torch.where((dirs * n).sum(-1, keepdim=True) > 0, -n, n)
                albedo = torch.where(sel.unsqueeze(-1), s.albedo.expand_as(origins), albedo)
                emission = torch.where(sel.unsqueeze(-1), s.emission.expand_as(origins), emission)
                normals = torch.where(sel.unsqueeze(-1), n, normals)
            radiance = radiance + throughput * emission
            # サンプリング
            t_axis, b_axis = _local_basis(normals)
            local = sample_cosine_hemisphere(origins.shape[:-1], seed=seed * 9973 + sp * 101 + bounce)
            new_dir = (
                local[..., 0:1] * t_axis + local[..., 1:2] * b_axis + local[..., 2:3] * normals
            )
            new_dir = new_dir / new_dir.norm(dim=-1, keepdim=True).clamp_min(1e-8)
            # BRDF = albedo / π, pdf = cosθ/π → BRDF*cos/pdf = albedo
            throughput = throughput * albedo
            origins = hit_points + normals * 1e-3
            dirs = new_dir
        accum = accum + radiance
    return accum / samples
