"""第05章: 重心座標補間 (PyTorch 版).

- `barycentric`: 三角形の (重心座標 w0, w1, w2) を返す
- `interpolate`: 頂点属性を線形補間
- `interpolate_perspective`: 透視補正補間 (1/w での重み付け)

透視補正の要点:
    スクリーン空間の線形補間は 3D 線形属性を歪ませる. 各頂点の 1/w を
    重みに掛け、最後に総和の逆数で割ると、3D 線形量が復元できる.

完全なコード: chapters/05_rasterization/pytorch/interpolation.py
"""
from __future__ import annotations

import torch


def edge(a: torch.Tensor, b: torch.Tensor, c: torch.Tensor) -> torch.Tensor:
    """エッジ関数 (a, b, c は (..., 2))."""
    return (b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (
        c[..., 0] - a[..., 0]
    )


def barycentric(
    tri2d: torch.Tensor,  # (3, 2) 三角形の頂点 (画素座標)
    points: torch.Tensor,  # (..., 2)
) -> torch.Tensor:
    """(..., 3) の重心座標 (w0, w1, w2). 内部判定は w>=0."""
    v0, v1, v2 = tri2d[0], tri2d[1], tri2d[2]
    area = edge(v0, v1, v2)
    w0 = edge(v1, v2, points) / area
    w1 = edge(v2, v0, points) / area
    w2 = edge(v0, v1, points) / area
    return torch.stack([w0, w1, w2], dim=-1)


def interpolate(bary: torch.Tensor, attrs: torch.Tensor) -> torch.Tensor:
    """線形補間. bary: (..., 3), attrs: (3, C) → (..., C)."""
    return bary @ attrs


def interpolate_perspective(
    bary: torch.Tensor,  # (..., 3)
    attrs: torch.Tensor,  # (3, C)
    inv_w: torch.Tensor,  # (3,) 各頂点の 1/w
) -> torch.Tensor:
    """透視補正補間. attrs は 3D 線形な量 (例: UV, 頂点色) を想定."""
    weighted = bary * inv_w.unsqueeze(0)  # broadcasting to (..., 3)
    denom = weighted.sum(dim=-1, keepdim=True).clamp_min(1e-12)
    return (weighted @ attrs) / denom
