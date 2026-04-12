"""第06章: Whitted-style レイトレーサー (PyTorch 版).

完全なコード: chapters/06_ray_tracing/pytorch/whitted.py

最小限の機能: 球のシーン + 拡散反射 + 影 + 反射 (再帰). 教材向けに可読性最優先.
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
class SphereObj:
    center: torch.Tensor
    radius: float
    color: torch.Tensor
    reflectivity: float = 0.0


@dataclass
class PointLight:
    position: torch.Tensor
    intensity: torch.Tensor  # (3,)


def closest_hit(
    origins: torch.Tensor, dirs: torch.Tensor, spheres: list[SphereObj]
) -> tuple[torch.Tensor, torch.Tensor]:
    """(H, W, 3) の origins/dirs に対し、最近ヒット球の index と t を返す.

    戻り値: (idx, t). idx: (H, W) int, -1 が miss. t: (H, W) float, +inf が miss.
    """
    best_t = torch.full(origins.shape[:-1], float("inf"))
    best_idx = torch.full(origins.shape[:-1], -1, dtype=torch.int64)
    for i, s in enumerate(spheres):
        t, hit = sphere_mod.intersect_sphere(origins, dirs, s.center, s.radius)
        closer = hit & (t < best_t)
        best_t = torch.where(closer, t, best_t)
        best_idx = torch.where(closer, torch.full_like(best_idx, i), best_idx)
    return best_idx, best_t


def shade_at_hit(
    hit_points: torch.Tensor,
    normals: torch.Tensor,
    view_dirs: torch.Tensor,
    sphere_colors: torch.Tensor,
    light: PointLight,
    spheres: list[SphereObj],
) -> torch.Tensor:
    """簡易 Lambert + 影."""
    to_light = light.position - hit_points
    light_dist = to_light.norm(dim=-1, keepdim=True).clamp_min(1e-6)
    L = to_light / light_dist
    # shadow ray
    shadow_origin = hit_points + normals * 1e-3
    _, shadow_t = closest_hit(shadow_origin, L, spheres)
    in_shadow = shadow_t < light_dist.squeeze(-1)
    ndotl = torch.clamp((normals * L).sum(dim=-1, keepdim=True), min=0.0)
    direct = sphere_colors * light.intensity * ndotl
    direct = torch.where(in_shadow.unsqueeze(-1), sphere_colors * 0.1, direct)
    return direct


def trace(
    origins: torch.Tensor,
    dirs: torch.Tensor,
    spheres: list[SphereObj],
    light: PointLight,
    depth: int = 3,
    background: tuple[float, float, float] = (0.05, 0.05, 0.1),
) -> torch.Tensor:
    """再帰トレース. 反射のみ (屈折は簡略版のため未実装). 戻り値: (..., 3)."""
    if depth == 0:
        return torch.zeros_like(origins)
    idx, t = closest_hit(origins, dirs, spheres)
    bg = torch.tensor(background)
    result = bg.expand_as(origins).clone()
    hit_mask = idx >= 0
    if not hit_mask.any():
        return result
    hit_points = origins + t.unsqueeze(-1) * dirs
    # 球ごとにベクトル化せず簡単に: ループ
    sphere_color_buf = torch.zeros_like(origins)
    normals_buf = torch.zeros_like(origins)
    reflectivity_buf = torch.zeros(origins.shape[:-1])
    for i, s in enumerate(spheres):
        sel = idx == i
        if not sel.any():
            continue
        normals = (hit_points - s.center) / s.radius
        sphere_color_buf = torch.where(sel.unsqueeze(-1), s.color.expand_as(origins), sphere_color_buf)
        normals_buf = torch.where(sel.unsqueeze(-1), normals, normals_buf)
        reflectivity_buf = torch.where(sel, torch.full_like(reflectivity_buf, s.reflectivity), reflectivity_buf)
    direct = shade_at_hit(hit_points, normals_buf, -dirs, sphere_color_buf, light, spheres)
    # 反射レイ
    refl_dirs = dirs - 2.0 * (dirs * normals_buf).sum(dim=-1, keepdim=True) * normals_buf
    refl_origin = hit_points + normals_buf * 1e-3
    refl_color = trace(refl_origin, refl_dirs, spheres, light, depth - 1, background)
    combined = (1.0 - reflectivity_buf.unsqueeze(-1)) * direct + reflectivity_buf.unsqueeze(-1) * refl_color
    result = torch.where(hit_mask.unsqueeze(-1), combined, result)
    return result


def render(
    width: int,
    height: int,
    spheres: list[SphereObj],
    light: PointLight,
    eye: torch.Tensor,
    target: torch.Tensor = torch.zeros(3),
    fov_y: float = math.radians(45),
    depth: int = 3,
) -> torch.Tensor:
    origins, dirs = raycast_mod.generate_rays(
        width, height, fov_y, eye, target, torch.tensor([0.0, 1.0, 0.0])
    )
    return trace(origins, dirs, spheres, light, depth)
