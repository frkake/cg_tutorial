"""第14章: スプラッティング (PyTorch 版).

完全なコード: chapters/14_gaussian_splatting/pytorch/splatting.py

手順:
    1. 深度順にソート (近 → 遠)
    2. 画素ごとに各 Gaussian の 2D PDF を評価  g(p) = exp(-0.5 (p-μ)ᵀ Σ⁻¹ (p-μ))
    3. α_i = opacity_i * g_i(p) として front-to-back アルファコンポジット

純 PyTorch なので、タイル分割ではなく (G, H*W) の密な重み行列で計算する.
学習用の小規模デモ向けの素朴な実装.
"""
from __future__ import annotations

import torch


def _pixel_grid(height: int, width: int, device: torch.device) -> torch.Tensor:
    """(H*W, 2) ピクセル中心座標. 原点は左上, 軸は (u, v)."""
    ys = torch.arange(height, device=device, dtype=torch.float32) + 0.5
    xs = torch.arange(width, device=device, dtype=torch.float32) + 0.5
    vv, uu = torch.meshgrid(ys, xs, indexing="ij")
    return torch.stack([uu.reshape(-1), vv.reshape(-1)], dim=-1)


def rasterize(
    uv: torch.Tensor,          # (N, 2)
    cov2d: torch.Tensor,       # (N, 2, 2)
    depth: torch.Tensor,       # (N,)
    opacity: torch.Tensor,     # (N,)
    color: torch.Tensor,       # (N, 3)
    height: int,
    width: int,
    bg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> torch.Tensor:
    """(H, W, 3) 画像を返す. 深度でソートして front-to-back 合成."""
    device = uv.device
    # 可視な (z>0) のみ
    mask = depth > 0
    uv = uv[mask]
    cov2d = cov2d[mask]
    depth = depth[mask]
    opacity = opacity[mask]
    color = color[mask]
    if uv.shape[0] == 0:
        return torch.tensor(bg, device=device).expand(height, width, 3).clone()

    order = torch.argsort(depth)
    uv = uv[order]
    cov2d = cov2d[order]
    opacity = opacity[order]
    color = color[order]

    # 逆共分散 (G, 2, 2)
    inv_cov = torch.linalg.inv(cov2d)

    grid = _pixel_grid(height, width, device)                 # (P, 2)
    # diff: (G, P, 2)
    diff = grid.unsqueeze(0) - uv.unsqueeze(1)
    # mahalanobis² = diff · (Σ⁻¹ diff)
    tmp = torch.einsum("gij,gpj->gpi", inv_cov, diff)
    m2 = (diff * tmp).sum(-1)                                 # (G, P)
    # 数値安定のため大きすぎる値はクリップ
    g = torch.exp(-0.5 * m2.clamp_max(60.0))                  # (G, P)

    alpha = (opacity.unsqueeze(-1) * g).clamp(0.0, 0.999)     # (G, P)
    # front-to-back: T_i = Π_{j<i}(1-α_j)
    one_minus = 1.0 - alpha
    # exclusive cumprod
    cp = torch.cumprod(one_minus, dim=0)
    T = torch.ones_like(cp)
    T[1:] = cp[:-1]
    weights = T * alpha                                       # (G, P)

    rgb = torch.einsum("gp,gc->pc", weights, color)           # (P, 3)
    remainder = 1.0 - weights.sum(dim=0, keepdim=True).T      # (P, 1)
    bg_t = torch.tensor(bg, device=device, dtype=rgb.dtype)
    rgb = rgb + remainder * bg_t

    return rgb.reshape(height, width, 3)
