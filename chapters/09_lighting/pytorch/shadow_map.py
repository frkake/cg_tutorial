"""第09章: シャドウマッピング (PyTorch 版).

光源視点の深度バッファを生成し、シェーディング時に遮蔽判定を行う.
ここでは単一球シーンに対する解析的なシャドウマップを第04章の
``raycast_sphere`` を使って構築する.

完全なコード: chapters/09_lighting/pytorch/shadow_map.py
"""
from __future__ import annotations

from dataclasses import dataclass

import torch

from cg_tutorial.loader import load_chapter_module

raycast_mod = load_chapter_module("04_intersection", "pytorch", "raycast")


@dataclass
class ShadowMap:
    depth: torch.Tensor  # (H, W)
    light_eye: torch.Tensor  # (3,)
    resolution: int


def render_shadow_map(
    light_pos: torch.Tensor,
    sphere_center: torch.Tensor,
    sphere_radius: float,
    resolution: int = 128,
) -> ShadowMap:
    """光源視点から単一球の深度バッファを生成する."""
    depth, _ = raycast_mod.raycast_sphere(
        resolution, resolution, sphere_center, sphere_radius, light_pos
    )
    # depth == 0 は背景 -> 無限遠
    depth = torch.where(depth > 0, depth, torch.full_like(depth, float("inf")))
    return ShadowMap(depth=depth, light_eye=light_pos.clone(), resolution=resolution)


def in_shadow(
    shadow_map: ShadowMap,
    world_points: torch.Tensor,
    bias: float = 1e-2,
) -> torch.Tensor:
    """ワールド点 (..., 3) がシャドウマップ上で遮蔽されているか.

    ここでは単純に「光源から見て最初のヒット距離より遠ければ影」という
    距離比較版. 正確な UV 射影は行わず、最近傍深度をサンプリングする.
    """
    to_p = world_points - shadow_map.light_eye
    dist = to_p.norm(dim=-1)
    # シャドウマップ中央のピクセルの深度を近似として利用 (教材用簡易実装)
    ref = shadow_map.depth[shadow_map.resolution // 2, shadow_map.resolution // 2]
    return dist > (ref + bias)
