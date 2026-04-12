"""第13章: 学習済み NeRF からノベルビューを描画.

完全なコード: chapters/13_nerf/pytorch/render.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from dataset import generate_rays  # noqa: E402
from nerf_network import NeRFNetwork  # noqa: E402
from train import render_rays  # noqa: E402


def _look_at_pose(eye: torch.Tensor) -> torch.Tensor:
    target = torch.zeros(3)
    up = torch.tensor([0.0, 1.0, 0.0])
    f = target - eye
    f = f / torch.linalg.norm(f)
    r = torch.linalg.cross(f, up)
    r = r / torch.linalg.norm(r)
    u = torch.linalg.cross(r, f)
    m = torch.eye(4)
    m[:3, 0] = r
    m[:3, 1] = u
    m[:3, 2] = -f
    m[:3, 3] = eye
    return m


@torch.no_grad()
def render_novel_view(
    model: NeRFNetwork,
    angle_rad: float = math.pi / 7,
    radius: float = 2.5,
    image_size: int = 32,
    num_samples: int = 48,
    t_near: float = 1.0,
    t_far: float = 4.0,
    chunk: int = 1024,
) -> torch.Tensor:
    """学習済みモデルで指定角度のビューを描画. (H, W, 3)."""
    model.eval()
    eye = torch.tensor([radius * math.sin(angle_rad), 0.3, radius * math.cos(angle_rad)])
    pose = _look_at_pose(eye)
    focal = image_size * 1.2
    origins, dirs = generate_rays(pose, focal, image_size, image_size)
    H, W, _ = origins.shape
    o_flat = origins.reshape(-1, 3)
    d_flat = dirs.reshape(-1, 3)
    out: list[torch.Tensor] = []
    for i in range(0, o_flat.shape[0], chunk):
        rgb, _ = render_rays(
            model, o_flat[i : i + chunk], d_flat[i : i + chunk], t_near, t_far, num_samples, perturb=False
        )
        out.append(rgb)
    return torch.cat(out, dim=0).reshape(H, W, 3).clamp(0.0, 1.0)
