"""第09章: GI パストレーサー (第07章の発展, PyTorch 版).

第07章のパストレーサーに環境マップ (IBL) を背景放射として統合し、
ヒットしなかったレイは環境マップからのラジアンスを加算する.

完全なコード: chapters/09_lighting/pytorch/gi_pathtracer.py
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

import torch

from cg_tutorial.loader import load_chapter_module

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
from ibl import sample_env_map  # noqa: E402

sphere_mod = load_chapter_module("04_intersection", "pytorch", "sphere")
raycast_mod = load_chapter_module("04_intersection", "pytorch", "raycast")
pt_mod = load_chapter_module("07_monte_carlo", "pytorch", "pathtracer")


@dataclass
class GIScene:
    spheres: list  # list[pt_mod.Sphere]
    env: torch.Tensor  # (H, W, 3) 環境マップ


def render_gi(
    scene: GIScene,
    width: int,
    height: int,
    eye: torch.Tensor,
    samples: int = 8,
    max_depth: int = 3,
    seed: int = 0,
) -> torch.Tensor:
    """パストレーシング + IBL. 戻り値: (H, W, 3) のラジアンス."""
    accum = torch.zeros(height, width, 3)
    for sp in range(samples):
        origins, dirs = raycast_mod.generate_rays(
            width,
            height,
            math.radians(45),
            eye,
            torch.zeros(3),
            torch.tensor([0.0, 1.0, 0.0]),
        )
        throughput = torch.ones_like(origins)
        radiance = torch.zeros_like(origins)
        for bounce in range(max_depth):
            idx, t = pt_mod._closest(origins, dirs, scene.spheres)
            hit_mask = idx >= 0
            # ミスしたレイ: 環境マップからのラジアンスを加算して終了
            if not hit_mask.all():
                miss = ~hit_mask
                if miss.any():
                    env_rad = sample_env_map(scene.env, dirs)
                    radiance = radiance + torch.where(
                        miss.unsqueeze(-1), throughput * env_rad, torch.zeros_like(radiance)
                    )
            if not hit_mask.any():
                break
            hit_points = origins + torch.where(
                hit_mask, t, torch.zeros_like(t)
            ).unsqueeze(-1) * dirs
            albedo = torch.zeros_like(origins)
            emission = torch.zeros_like(origins)
            normals = torch.zeros_like(origins)
            for i, s in enumerate(scene.spheres):
                sel = idx == i
                if not sel.any():
                    continue
                n = (hit_points - s.center) / s.radius
                n = torch.where((dirs * n).sum(-1, keepdim=True) > 0, -n, n)
                albedo = torch.where(sel.unsqueeze(-1), s.albedo.expand_as(origins), albedo)
                emission = torch.where(sel.unsqueeze(-1), s.emission.expand_as(origins), emission)
                normals = torch.where(sel.unsqueeze(-1), n, normals)
            radiance = radiance + torch.where(
                hit_mask.unsqueeze(-1), throughput * emission, torch.zeros_like(radiance)
            )
            t_axis, b_axis = pt_mod._local_basis(normals)
            local = pt_mod.sample_cosine_hemisphere(
                origins.shape[:-1], seed=seed * 9973 + sp * 101 + bounce
            )
            new_dir = (
                local[..., 0:1] * t_axis
                + local[..., 1:2] * b_axis
                + local[..., 2:3] * normals
            )
            new_dir = new_dir / new_dir.norm(dim=-1, keepdim=True).clamp_min(1e-8)
            throughput = torch.where(
                hit_mask.unsqueeze(-1), throughput * albedo, throughput
            )
            origins = torch.where(
                hit_mask.unsqueeze(-1), hit_points + normals * 1e-3, origins
            )
            dirs = torch.where(hit_mask.unsqueeze(-1), new_dir, dirs)
        accum = accum + radiance
    return accum / samples
