"""第05章: テクスチャサンプリング (Taichi 版).

並列カーネル `@ti.kernel` でバイリニアサンプリングを行う.
UV 規約は PyTorch 版と同じ: (u, v) ∈ [0, 1]^2, v は上下反転.

完全なコード: chapters/05_rasterization/taichi/texture.py
"""
import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def sample_bilinear_kernel(
    tex: ti.types.ndarray(dtype=ti.f32, ndim=3),  # (TH, TW, C)
    uv: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (N, 2)
    out: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (N, C)
):
    TH = tex.shape[0]
    TW = tex.shape[1]
    C = tex.shape[2]
    N = uv.shape[0]
    for n in range(N):
        u = uv[n, 0]
        v = uv[n, 1]
        if u < 0.0:
            u = 0.0
        if u > 1.0:
            u = 1.0
        if v < 0.0:
            v = 0.0
        if v > 1.0:
            v = 1.0
        x = u * ti.f32(TW - 1)
        y = (1.0 - v) * ti.f32(TH - 1)
        x0 = ti.i32(ti.floor(x))
        y0 = ti.i32(ti.floor(y))
        x1 = x0 + 1
        y1 = y0 + 1
        if x1 > TW - 1:
            x1 = TW - 1
        if y1 > TH - 1:
            y1 = TH - 1
        if x0 < 0:
            x0 = 0
        if y0 < 0:
            y0 = 0
        tx = x - ti.f32(x0)
        ty = y - ti.f32(y0)
        for c in range(C):
            c00 = tex[y0, x0, c]
            c10 = tex[y0, x1, c]
            c01 = tex[y1, x0, c]
            c11 = tex[y1, x1, c]
            top = c00 * (1.0 - tx) + c10 * tx
            bot = c01 * (1.0 - tx) + c11 * tx
            out[n, c] = top * (1.0 - ty) + bot * ty


def sample_bilinear_np(tex: np.ndarray, uv: np.ndarray) -> np.ndarray:
    """(TH, TW, C) テクスチャから (N, 2) UV 位置をサンプリングして (N, C) 返す."""
    tex = np.ascontiguousarray(tex.astype(np.float32))
    uv = np.ascontiguousarray(uv.astype(np.float32))
    out = np.zeros((uv.shape[0], tex.shape[2]), dtype=np.float32)
    sample_bilinear_kernel(tex, uv, out)
    return out
