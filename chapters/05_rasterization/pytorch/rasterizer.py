"""第05章: ソフトウェアラスタライザ (PyTorch 版).

エッジ関数 + Z バッファ方式. 全画素 × 全三角形の組で評価するシンプルな実装.
完全なコード: chapters/05_rasterization/pytorch/rasterizer.py
"""
from __future__ import annotations

import torch


def edge_function(a: torch.Tensor, b: torch.Tensor, c: torch.Tensor) -> torch.Tensor:
    """(..., 2) に対し (B.x - A.x)*(C.y - A.y) - (B.y - A.y)*(C.x - A.x)."""
    return (b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (
        c[..., 0] - a[..., 0]
    )


def rasterize(
    tris_2d: torch.Tensor,  # (F, 3, 2) 画素座標
    tris_depth: torch.Tensor,  # (F, 3) 各頂点の深度 (クリップ後の z)
    tris_color: torch.Tensor,  # (F, 3, 3) 頂点色
    width: int,
    height: int,
) -> tuple[torch.Tensor, torch.Tensor]:
    """単純全画素ループのラスタライズ. 教材用で O(W*H*F).

    戻り値: color (H, W, 3), depth (H, W). 未描画は (0, 0, 0) と +inf.
    """
    color = torch.zeros(height, width, 3, dtype=torch.float32)
    depth = torch.full((height, width), float("inf"), dtype=torch.float32)

    ys = torch.arange(height, dtype=torch.float32) + 0.5
    xs = torch.arange(width, dtype=torch.float32) + 0.5
    yy, xx = torch.meshgrid(ys, xs, indexing="ij")
    pixel = torch.stack([xx, yy], dim=-1)  # (H, W, 2)

    for i in range(tris_2d.shape[0]):
        v0, v1, v2 = tris_2d[i, 0], tris_2d[i, 1], tris_2d[i, 2]
        area = edge_function(v0, v1, v2)
        if area.abs() < 1e-6:
            continue
        w0 = edge_function(v1, v2, pixel) / area
        w1 = edge_function(v2, v0, pixel) / area
        w2 = edge_function(v0, v1, pixel) / area
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        if not inside.any():
            continue
        z = w0 * tris_depth[i, 0] + w1 * tris_depth[i, 1] + w2 * tris_depth[i, 2]
        c = (
            w0.unsqueeze(-1) * tris_color[i, 0]
            + w1.unsqueeze(-1) * tris_color[i, 1]
            + w2.unsqueeze(-1) * tris_color[i, 2]
        )
        closer = inside & (z < depth)
        depth = torch.where(closer, z, depth)
        color = torch.where(closer.unsqueeze(-1), c, color)
    return color, depth
