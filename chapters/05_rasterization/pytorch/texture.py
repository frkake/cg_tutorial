"""第05章: テクスチャマッピング (PyTorch 版).

- `sample_nearest`: 最近傍サンプリング
- `sample_bilinear`: バイリニアサンプリング
- `build_mipmap`: 2x2 平均ダウンサンプリングで MipMap レベルを生成

UV 規約: (u, v) ∈ [0, 1]^2, 原点左下. 画像は (H, W, C), 原点左上.
ゆえに v=0 → y=H-1 (最下行) と対応させる.

完全なコード: chapters/05_rasterization/pytorch/texture.py
"""
from __future__ import annotations

import torch


def _uv_to_xy(uv: torch.Tensor, width: int, height: int) -> tuple[torch.Tensor, torch.Tensor]:
    """UV を画素座標 (x, y) に. v は上下反転."""
    u = uv[..., 0].clamp(0.0, 1.0) * (width - 1)
    v = (1.0 - uv[..., 1].clamp(0.0, 1.0)) * (height - 1)
    return u, v


def sample_nearest(tex: torch.Tensor, uv: torch.Tensor) -> torch.Tensor:
    """最近傍サンプリング. tex: (H, W, C), uv: (..., 2) → (..., C)."""
    H, W = tex.shape[:2]
    u, v = _uv_to_xy(uv, W, H)
    ix = u.round().long().clamp(0, W - 1)
    iy = v.round().long().clamp(0, H - 1)
    return tex[iy, ix]


def sample_bilinear(tex: torch.Tensor, uv: torch.Tensor) -> torch.Tensor:
    """バイリニアサンプリング. tex: (H, W, C), uv: (..., 2) → (..., C)."""
    H, W = tex.shape[:2]
    u, v = _uv_to_xy(uv, W, H)
    x0 = u.floor().long().clamp(0, W - 1)
    y0 = v.floor().long().clamp(0, H - 1)
    x1 = (x0 + 1).clamp(0, W - 1)
    y1 = (y0 + 1).clamp(0, H - 1)
    tx = (u - x0.to(u.dtype)).unsqueeze(-1)
    ty = (v - y0.to(v.dtype)).unsqueeze(-1)
    c00 = tex[y0, x0]
    c10 = tex[y0, x1]
    c01 = tex[y1, x0]
    c11 = tex[y1, x1]
    top = c00 * (1 - tx) + c10 * tx
    bot = c01 * (1 - tx) + c11 * tx
    return top * (1 - ty) + bot * ty


def build_mipmap(tex: torch.Tensor, levels: int = 4) -> list[torch.Tensor]:
    """2x2 平均で MipMap を作る. 戻り値[0] は元テクスチャ (参照を共有)."""
    mips = [tex]
    cur = tex
    for _ in range(levels - 1):
        H, W = cur.shape[:2]
        if H < 2 or W < 2:
            break
        H2, W2 = H // 2, W // 2
        cropped = cur[: H2 * 2, : W2 * 2]
        # (H2, 2, W2, 2, C) → 平均
        reshaped = cropped.reshape(H2, 2, W2, 2, -1).mean(dim=(1, 3))
        mips.append(reshaped)
        cur = reshaped
    return mips
