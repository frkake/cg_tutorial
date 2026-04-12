"""第06章: プライマリレイキャスティングレンダラ (PyTorch 版).

``whitted.py`` は再帰トレース込みの完成版. 本モジュールは「プライマリレイだけ」を
飛ばして最近ヒット結果 (色 / 深度 / 法線) を返す教材向けの薄い層で、影・反射を
加える前段として働く.

完全なコード: chapters/06_ray_tracing/pytorch/raycaster.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import torch

from cg_tutorial.loader import load_chapter_module

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

raycast_mod = load_chapter_module("04_intersection", "pytorch", "raycast")
whitted = load_chapter_module("06_ray_tracing", "pytorch", "whitted")


def primary_rays(
    width: int,
    height: int,
    eye: torch.Tensor,
    target: torch.Tensor = torch.zeros(3),
    fov_y: float = math.radians(45.0),
) -> tuple[torch.Tensor, torch.Tensor]:
    """ピンホールから (H, W, 3) の origins/dirs を生成する."""
    return raycast_mod.generate_rays(
        width, height, fov_y, eye, target, torch.tensor([0.0, 1.0, 0.0])
    )


def cast(
    width: int,
    height: int,
    spheres: list[whitted.SphereObj],
    eye: torch.Tensor,
    background: tuple[float, float, float] = (0.05, 0.05, 0.1),
) -> dict[str, torch.Tensor]:
    """プライマリレイのみを飛ばしヒット情報をまとめた辞書を返す.

    Keys:
        color:   (H, W, 3) 拡散色 (ライティングなし, ヒットしない画素は背景).
        depth:   (H, W) float, miss は +inf.
        normal:  (H, W, 3), miss は 0.
        hit:     (H, W) bool.
    """
    origins, dirs = primary_rays(width, height, eye)
    idx, t = whitted.closest_hit(origins, dirs, spheres)
    hit_mask = idx >= 0
    hit_points = origins + t.unsqueeze(-1) * dirs
    color = torch.tensor(background).expand_as(origins).clone()
    normal = torch.zeros_like(origins)
    for i, s in enumerate(spheres):
        sel = idx == i
        if not sel.any():
            continue
        n = (hit_points - s.center) / s.radius
        color = torch.where(sel.unsqueeze(-1), s.color.expand_as(color), color)
        normal = torch.where(sel.unsqueeze(-1), n, normal)
    depth = torch.where(hit_mask, t, torch.full_like(t, float("inf")))
    return {"color": color, "depth": depth, "normal": normal, "hit": hit_mask}
