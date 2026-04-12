"""第04章: レイキャスタ (深度 / 法線画像生成) (PyTorch 版).

完全なコード: chapters/04_intersection/pytorch/raycast.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from sphere import intersect_sphere  # noqa: E402


def generate_rays(
    width: int, height: int, fov_y: float, eye: torch.Tensor, target: torch.Tensor, up: torch.Tensor
) -> tuple[torch.Tensor, torch.Tensor]:
    """ピンホールカメラから (H, W) 本のレイを生成. 戻り値 (origin, direction) 形状 (H, W, 3)."""
    aspect = width / height
    f = math.tan(fov_y * 0.5)
    # 右手系基底
    forward = (target - eye)
    forward = forward / forward.norm().clamp_min(1e-8)
    right = torch.cross(forward, up / up.norm(), dim=0)
    right = right / right.norm().clamp_min(1e-8)
    true_up = torch.cross(right, forward, dim=0)

    y = torch.linspace(1.0 - 1.0 / height, -1.0 + 1.0 / height, height)
    x = torch.linspace(-1.0 + 1.0 / width, 1.0 - 1.0 / width, width)
    yy, xx = torch.meshgrid(y, x, indexing="ij")
    dirs = (
        xx.unsqueeze(-1) * (aspect * f) * right
        + yy.unsqueeze(-1) * f * true_up
        + forward
    )
    dirs = dirs / dirs.norm(dim=-1, keepdim=True).clamp_min(1e-8)
    origins = eye.expand_as(dirs).clone()
    return origins, dirs


def raycast_sphere(
    width: int,
    height: int,
    center: torch.Tensor,
    radius: float,
    eye: torch.Tensor,
) -> tuple[torch.Tensor, torch.Tensor]:
    """単一球に対してレイキャストし、(H, W) の depth と (H, W, 3) の normal 画像を返す."""
    origins, dirs = generate_rays(
        width,
        height,
        math.radians(45),
        eye,
        torch.zeros(3),
        torch.tensor([0.0, 1.0, 0.0]),
    )
    t, hit = intersect_sphere(origins, dirs, center, radius)
    hit_points = origins + t.unsqueeze(-1) * dirs
    normals = (hit_points - center) / radius
    normals = torch.where(hit.unsqueeze(-1), normals, torch.zeros_like(normals))
    depth = torch.where(hit, t, torch.zeros_like(t))
    return depth, normals
