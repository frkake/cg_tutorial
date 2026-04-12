"""第13章: 合成データセット — プロシージャルな球シーン.

実データ (lego 等) を落とすと重くテストしにくいので、球のインプリシット密度場から
解析的に正解画像を作る. カメラはシーン中心を向けて円周上に配置する.

完全なコード: chapters/13_nerf/pytorch/dataset.py
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import torch


@dataclass
class SyntheticView:
    image: torch.Tensor  # (H, W, 3) in [0,1]
    pose: torch.Tensor  # (4, 4) camera-to-world
    focal: float
    height: int
    width: int


def _look_at(eye: torch.Tensor, target: torch.Tensor, up: torch.Tensor) -> torch.Tensor:
    f = target - eye
    f = f / torch.linalg.norm(f)
    r = torch.linalg.cross(f, up)
    r = r / torch.linalg.norm(r)
    u = torch.linalg.cross(r, f)
    m = torch.eye(4)
    m[:3, 0] = r
    m[:3, 1] = u
    m[:3, 2] = -f  # OpenGL 規約: -z が前方
    m[:3, 3] = eye
    return m


def generate_rays(pose: torch.Tensor, focal: float, H: int, W: int) -> tuple[torch.Tensor, torch.Tensor]:
    """pose (4,4) から (H, W, 3) の origins, dirs を作る."""
    i, j = torch.meshgrid(
        torch.arange(W, dtype=torch.float32),
        torch.arange(H, dtype=torch.float32),
        indexing="xy",
    )
    x = (i - W * 0.5) / focal
    y = -(j - H * 0.5) / focal
    dirs_cam = torch.stack([x, y, -torch.ones_like(x)], dim=-1)  # (H, W, 3)
    dirs_world = dirs_cam @ pose[:3, :3].T
    dirs_world = dirs_world / torch.linalg.norm(dirs_world, dim=-1, keepdim=True)
    origins = pose[:3, 3].expand_as(dirs_world)
    return origins, dirs_world


def _render_analytic_sphere(
    origins: torch.Tensor,  # (H, W, 3)
    dirs: torch.Tensor,  # (H, W, 3)
    radius: float = 0.6,
) -> torch.Tensor:
    """原点を中心とする半径 radius の球を簡易シェーディング."""
    # ‖o + t d‖ = r の最小 t (二次方程式)
    b = (origins * dirs).sum(dim=-1)
    c = (origins * origins).sum(dim=-1) - radius * radius
    disc = b * b - c
    hit = disc > 0.0
    t = -b - torch.sqrt(torch.clamp(disc, min=0.0))
    hit = hit & (t > 0.0)
    p = origins + t.unsqueeze(-1) * dirs
    n = p / (torch.linalg.norm(p, dim=-1, keepdim=True) + 1e-8)
    # 単純な Lambert + 位置ベースのカラフルな色
    light = torch.tensor([0.6, 0.8, 0.5])
    light = light / torch.linalg.norm(light)
    diffuse = torch.clamp((n * light).sum(dim=-1), min=0.0)
    base_color = 0.5 + 0.5 * n  # ノーマル -> 色
    shaded = base_color * diffuse.unsqueeze(-1) + 0.1
    bg = torch.ones_like(shaded)
    img = torch.where(hit.unsqueeze(-1), shaded, bg)
    return torch.clamp(img, 0.0, 1.0)


def make_synthetic_dataset(num_views: int = 6, image_size: int = 32, radius: float = 2.5) -> list[SyntheticView]:
    """円周上 num_views 枚のビューを生成."""
    views: list[SyntheticView] = []
    focal = image_size * 1.2
    up = torch.tensor([0.0, 1.0, 0.0])
    for k in range(num_views):
        angle = 2.0 * math.pi * k / num_views
        eye = torch.tensor([radius * math.sin(angle), 0.3, radius * math.cos(angle)])
        pose = _look_at(eye, torch.zeros(3), up)
        origins, dirs = generate_rays(pose, focal, image_size, image_size)
        img = _render_analytic_sphere(origins, dirs)
        views.append(SyntheticView(image=img, pose=pose, focal=focal, height=image_size, width=image_size))
    return views
