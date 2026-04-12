"""第14章: 3DGS スプラッティング (Taichi 版).

完全なコード: chapters/14_gaussian_splatting/taichi/splatting.py

PyTorch 版と同じ数式を 1 スレッド 1 画素の粒度で Taichi カーネル化.
入力は事前に深度でソート済みを仮定する (PyTorch 側で sort).
"""
# NOTE: taichi 1.6 では `from __future__ import annotations` と併用すると
# カーネル引数注釈が文字列になり失敗するため使用しない.
import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def splat_kernel(
    uv: ti.types.ndarray(dtype=ti.f32, ndim=2),         # (G, 2)
    inv_cov: ti.types.ndarray(dtype=ti.f32, ndim=3),    # (G, 2, 2)
    opacity: ti.types.ndarray(dtype=ti.f32, ndim=1),    # (G,)
    color: ti.types.ndarray(dtype=ti.f32, ndim=2),      # (G, 3)
    out_rgb: ti.types.ndarray(dtype=ti.f32, ndim=3),    # (H, W, 3)
    height: ti.i32,
    width: ti.i32,
    num: ti.i32,
):
    for y, x in ti.ndrange(height, width):
        T = 1.0
        r = 0.0
        gr = 0.0
        b = 0.0
        for i in range(num):
            du = (x + 0.5) - uv[i, 0]
            dv = (y + 0.5) - uv[i, 1]
            m = (
                inv_cov[i, 0, 0] * du * du
                + (inv_cov[i, 0, 1] + inv_cov[i, 1, 0]) * du * dv
                + inv_cov[i, 1, 1] * dv * dv
            )
            if m < 60.0:
                g = ti.exp(-0.5 * m)
                a = opacity[i] * g
                if a > 0.999:
                    a = 0.999
                w = T * a
                r += w * color[i, 0]
                gr += w * color[i, 1]
                b += w * color[i, 2]
                T *= 1.0 - a
                if T < 1e-4:
                    break
        out_rgb[y, x, 0] = r
        out_rgb[y, x, 1] = gr
        out_rgb[y, x, 2] = b


def rasterize_numpy(
    uv: np.ndarray,
    cov2d: np.ndarray,
    depth: np.ndarray,
    opacity: np.ndarray,
    color: np.ndarray,
    height: int,
    width: int,
) -> np.ndarray:
    """Taichi カーネルで画像を作る. PyTorch 版と同様の入出力仕様."""
    mask = depth > 0
    uv = uv[mask].astype(np.float32)
    cov2d = cov2d[mask].astype(np.float32)
    depth = depth[mask].astype(np.float32)
    opacity = opacity[mask].astype(np.float32)
    color = color[mask].astype(np.float32)
    if uv.shape[0] == 0:
        return np.zeros((height, width, 3), dtype=np.float32)

    order = np.argsort(depth)
    uv = np.ascontiguousarray(uv[order])
    cov2d = np.ascontiguousarray(cov2d[order])
    opacity = np.ascontiguousarray(opacity[order])
    color = np.ascontiguousarray(color[order])
    inv_cov = np.linalg.inv(cov2d).astype(np.float32)
    inv_cov = np.ascontiguousarray(inv_cov)

    out = np.zeros((height, width, 3), dtype=np.float32)
    splat_kernel(uv, inv_cov, opacity, color, out, height, width, uv.shape[0])
    return out
