"""第12章: 簡易ソフトエッジ三角形ラスタライザ (PyTorch 版).

硬い 'inside triangle?' 判定の代わりに, 3 本のエッジ関数を
シグモイドで鈍らせたソフトマスクを掛ける. SoftRas の最小模造.

エッジ関数 E_i(p) = (p - a_i) × (b_i - a_i)  (符号付き) を
  m_i(p) = σ(E_i(p) · s)
で [0, 1] に潰し, `min(m_0, m_1, m_2)` を三角形の被覆率とする.
min は ``-logsumexp(-x · k)`` でスムーズに近似できるが, 本章では
`prod(m_i)` 近似を使う (微分可能で実装が単純).

完全なコード: chapters/12_differentiable/pytorch/diff_rasterizer.py
"""
from __future__ import annotations

import torch


def _edge(p: torch.Tensor, a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
    """符号付きエッジ関数 (右回りで内側が正)."""
    return (p[..., 0] - a[0]) * (b[1] - a[1]) - (p[..., 1] - a[1]) * (b[0] - a[0])


def soft_triangle(
    v0: torch.Tensor,     # (2,)
    v1: torch.Tensor,     # (2,)
    v2: torch.Tensor,     # (2,)
    color: torch.Tensor,  # (3,)
    height: int,
    width: int,
    sharpness: float = 150.0,
) -> torch.Tensor:
    """ソフトエッジで三角形を描画. 戻り値 (H, W, 3)."""
    device = v0.device
    ys = torch.linspace(-1.0, 1.0, height, device=device)
    xs = torch.linspace(-1.0, 1.0, width, device=device)
    gy, gx = torch.meshgrid(ys, xs, indexing="ij")
    p = torch.stack([gx, gy], dim=-1)  # (H, W, 2)
    m0 = torch.sigmoid(_edge(p, v0, v1) * sharpness)
    m1 = torch.sigmoid(_edge(p, v1, v2) * sharpness)
    m2 = torch.sigmoid(_edge(p, v2, v0) * sharpness)
    alpha = m0 * m1 * m2  # (H, W)
    return alpha.unsqueeze(-1) * color


def render_soft_triangle_scene(
    verts: torch.Tensor,   # (T, 3, 2)
    colors: torch.Tensor,  # (T, 3)
    height: int,
    width: int,
    sharpness: float = 150.0,
) -> torch.Tensor:
    """複数三角形を over 合成. シンプルに前から順に上書き."""
    img = torch.zeros(height, width, 3, device=verts.device)
    for i in range(verts.shape[0]):
        tri = soft_triangle(verts[i, 0], verts[i, 1], verts[i, 2], colors[i], height, width, sharpness)
        # alpha はマスクの最大値で近似
        a = tri.max(dim=-1, keepdim=True).values
        img = tri + img * (1.0 - a)
    return img
