"""第09章: スクリーンスペース AO (簡易 SSAO) (PyTorch 版).

ビュー空間の深度・法線バッファを使って、各画素で半球サンプリングし、
近傍の深度との比較で遮蔽率を計算する. カーネルは教材用に縮小.

完全なコード: chapters/09_lighting/pytorch/ao.py
"""
from __future__ import annotations

import math

import torch


def ssao(
    depth: torch.Tensor,
    normals: torch.Tensor,
    samples: int = 16,
    radius: float = 0.1,
    seed: int = 0,
) -> torch.Tensor:
    """簡易 SSAO.

    Args:
        depth: (H, W) ビュー空間深度 (正値, 0 は背景).
        normals: (H, W, 3) ワールド/ビュー法線.
        samples: サンプル数.
        radius: サンプリング半径 (深度空間).
    Returns:
        (H, W) の遮蔽率 [0, 1]. 1 = 開放, 0 = 完全遮蔽.
    """
    H, W = depth.shape
    g = torch.Generator().manual_seed(seed)
    occ = torch.zeros(H, W)
    valid = depth > 0
    for _ in range(samples):
        u1 = torch.rand(H, W, generator=g) * 2 - 1
        u2 = torch.rand(H, W, generator=g) * 2 - 1
        u3 = torch.rand(H, W, generator=g)
        offset = torch.stack([u1, u2, u3], dim=-1)
        offset = offset / offset.norm(dim=-1, keepdim=True).clamp_min(1e-8)
        # 法線半球に反転
        sign = (offset * normals).sum(-1, keepdim=True)
        offset = torch.where(sign < 0, -offset, offset)
        offset = offset * radius
        # xy オフセットで画素をサンプル (integer shift)
        dx = (offset[..., 0] * W).long()
        dy = (offset[..., 1] * H).long()
        ys = torch.clamp(
            torch.arange(H).unsqueeze(1).expand(H, W) + dy, 0, H - 1
        )
        xs = torch.clamp(
            torch.arange(W).unsqueeze(0).expand(H, W) + dx, 0, W - 1
        )
        sample_depth = depth[ys, xs]
        expected = depth + offset[..., 2] * radius
        closer = (sample_depth > 0) & (sample_depth < expected - 1e-4)
        occ = occ + closer.float()
    ao = 1.0 - occ / samples
    return torch.where(valid, ao, torch.ones_like(ao))


def cosine_hemisphere_ao(
    normals: torch.Tensor, samples: int = 32, seed: int = 0
) -> torch.Tensor:
    """合成シーン用の解析 AO. ここでは法線の y 成分を開放度の近似とする.

    (H, W, 3) -> (H, W).
    """
    # 簡易: 上向き成分ほど開けている
    y = normals[..., 1].clamp(-1.0, 1.0)
    base = (y * 0.5 + 0.5)
    g = torch.Generator().manual_seed(seed)
    noise = torch.rand(*y.shape, generator=g) * 0.05
    return (base - noise).clamp(0.0, 1.0) * (1.0 / math.pi * math.pi)
