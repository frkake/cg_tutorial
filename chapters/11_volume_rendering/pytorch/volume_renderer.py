"""第11章: ボリュームレンダラ統合 (PyTorch 版).

`volume.py` の離散体積積分と `ray_marching.py` のサンプル生成を組み合わせ、
任意の密度・カラー関数を与えると画像を返す最小のレンダラ.
完全なコード: chapters/11_volume_rendering/pytorch/volume_renderer.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from volume import volume_integral  # noqa: E402

from cg_tutorial.loader import load_chapter_module

raycast_mod = load_chapter_module("04_intersection", "pytorch", "raycast")

DensityColorFn = Callable[[torch.Tensor], tuple[torch.Tensor, torch.Tensor]]


def blob_density_color(points: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """球状の煙を模すブロブ密度と高さでグラデーションするカラー.

    Args:
        points: (..., 3) サンプル点
    Returns:
        sigma (...,), color (..., 3)
    """
    dist = torch.linalg.norm(points, dim=-1)
    sigma = torch.clamp(1.5 - dist * 1.2, min=0.0) * 3.0
    up = (points[..., 1] + 1.0) * 0.5
    color = torch.stack(
        [0.8 + 0.2 * up, 0.5 + 0.3 * up, 0.3 + 0.6 * up],
        dim=-1,
    )
    return sigma, color


class VolumeRenderer:
    """密度・カラー関数からボリューム画像を生成するレンダラ."""

    def __init__(
        self,
        density_color_fn: DensityColorFn = blob_density_color,
        t_near: float = 1.0,
        t_far: float = 6.0,
        samples: int = 64,
        fov_deg: float = 45.0,
    ) -> None:
        self.density_color_fn = density_color_fn
        self.t_near = t_near
        self.t_far = t_far
        self.samples = samples
        self.fov_deg = fov_deg

    def render(
        self,
        width: int,
        height: int,
        eye: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """画像 (H, W, 3) と累積アルファ (H, W) を返す."""
        origins, dirs = raycast_mod.generate_rays(
            width,
            height,
            math.radians(self.fov_deg),
            eye,
            torch.zeros(3),
            torch.tensor([0.0, 1.0, 0.0]),
        )
        ts = torch.linspace(self.t_near, self.t_far, self.samples)  # (N,)
        dt = (self.t_far - self.t_near) / self.samples
        delta = torch.full((self.samples,), dt)  # (N,)
        # (H, W, N, 3)
        pts = origins.unsqueeze(-2) + ts[None, None, :, None] * dirs.unsqueeze(-2)
        sigma, color = self.density_color_fn(pts)  # (H, W, N), (H, W, N, 3)
        image, acc = volume_integral(sigma, color, delta.expand_as(sigma))
        return image, acc

    def density_slice(
        self,
        resolution: int = 128,
        axis: int = 2,
        coord: float = 0.0,
        bounds: tuple[float, float] = (-1.5, 1.5),
    ) -> torch.Tensor:
        """密度場の 2D スライスを可視化用に返す (H, W)."""
        lo, hi = bounds
        xs = torch.linspace(lo, hi, resolution)
        ys = torch.linspace(lo, hi, resolution)
        gy, gx = torch.meshgrid(ys, xs, indexing="ij")
        if axis == 2:
            pts = torch.stack([gx, gy, torch.full_like(gx, coord)], dim=-1)
        elif axis == 1:
            pts = torch.stack([gx, torch.full_like(gx, coord), gy], dim=-1)
        else:
            pts = torch.stack([torch.full_like(gx, coord), gx, gy], dim=-1)
        sigma, _ = self.density_color_fn(pts)
        return sigma
