"""第05章: アンチエイリアシング (MSAA 概念実装).

実装は「スーパーサンプリング + 平均」. 真の MSAA はピクセル内で複数の
カバレッジサンプルを取りつつシェーディングは 1 回で済ませるが、教材用に
全サンプルでシェーディング (SSAA 相当) する. 概念理解にはこれで十分.

完全なコード: chapters/05_rasterization/pytorch/antialias.py
"""
from __future__ import annotations

import torch

from cg_tutorial.loader import load_chapter_module

_r = load_chapter_module("05_rasterization", "pytorch", "rasterizer")


def _downsample(img: torch.Tensor, factor: int) -> torch.Tensor:
    """(H*f, W*f, C) → (H, W, C) 平均ダウンサンプリング."""
    H, W, C = img.shape
    H2, W2 = H // factor, W // factor
    return img[: H2 * factor, : W2 * factor].reshape(H2, factor, W2, factor, C).mean(dim=(1, 3))


def rasterize_ssaa(
    tris_2d: torch.Tensor,  # (F, 3, 2) 画素座標 (最終解像度)
    tris_depth: torch.Tensor,  # (F, 3)
    tris_color: torch.Tensor,  # (F, 3, 3)
    width: int,
    height: int,
    samples: int = 4,
) -> torch.Tensor:
    """`samples` = 1 辺あたりのサンプル数 (合計 samples^2). 色画像のみ返す.

    最終解像度の `samples` 倍で普通のラスタライザを実行し、後処理で平均する.
    """
    big_w = width * samples
    big_h = height * samples
    big_tris = tris_2d * samples
    img_big, _ = _r.rasterize(big_tris, tris_depth, tris_color, big_w, big_h)
    return _downsample(img_big, samples)
