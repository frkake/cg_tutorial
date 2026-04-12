"""第11章: Ray marching によるプロシージャル雲レンダリング (PyTorch 版).

完全なコード: chapters/11_volume_rendering/pytorch/ray_marching.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from volume import volume_integral  # noqa: E402

from cg_tutorial.loader import load_chapter_module

raycast_mod = load_chapter_module("04_intersection", "pytorch", "raycast")


def density_fn(points: torch.Tensor) -> torch.Tensor:
    """プロシージャル密度場: 球状の雲 + ノイズ."""
    dist = torch.linalg.norm(points, dim=-1)
    base = torch.clamp(1.2 - dist, min=0.0) * 2.0
    noise = 0.5 * torch.sin(points[..., 0] * 3.0) * torch.cos(points[..., 1] * 3.0) * torch.sin(points[..., 2] * 3.0)
    return torch.clamp(base + noise, min=0.0)


def render(
    width: int,
    height: int,
    eye: torch.Tensor,
    samples: int = 64,
    t_near: float = 1.0,
    t_far: float = 6.0,
) -> torch.Tensor:
    origins, dirs = raycast_mod.generate_rays(
        width, height, math.radians(45), eye, torch.zeros(3), torch.tensor([0.0, 1.0, 0.0])
    )
    ts = torch.linspace(t_near, t_far, samples)  # (N,)
    delta = torch.full((samples,), (t_far - t_near) / samples)  # (N,)
    # (H, W, N, 3)
    sample_points = origins.unsqueeze(-2) + ts[None, None, :, None] * dirs.unsqueeze(-2)
    sigma = density_fn(sample_points)  # (H, W, N)
    # 赤紫っぽい色
    color_per_sample = torch.stack(
        [
            torch.ones_like(sigma) * 0.8,
            torch.ones_like(sigma) * 0.3 + 0.2 * torch.sin(sample_points[..., 1] * 2.0),
            torch.ones_like(sigma) * 0.6,
        ],
        dim=-1,
    )  # (H, W, N, 3)
    composite, _ = volume_integral(sigma, color_per_sample, delta.expand_as(sigma))
    return composite
