"""第05章: ラスタライザ (Taichi 版).

Taichi らしく `@ti.kernel` でエッジ関数 + 深度テストを並列画素評価する.
1 スレッド = 1 画素.

完全なコード: chapters/05_rasterization/taichi/rasterizer.py
"""
import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.func
def edge(ax: ti.f32, ay: ti.f32, bx: ti.f32, by: ti.f32, cx: ti.f32, cy: ti.f32) -> ti.f32:
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


@ti.kernel
def rasterize_kernel(
    tris2d: ti.types.ndarray(dtype=ti.f32, ndim=3),  # (F, 3, 2)
    tris_z: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (F, 3)
    tris_color: ti.types.ndarray(dtype=ti.f32, ndim=3),  # (F, 3, 3)
    color: ti.types.ndarray(dtype=ti.f32, ndim=3),  # (H, W, 3) out
    depth: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (H, W) out
):
    H = color.shape[0]
    W = color.shape[1]
    F = tris2d.shape[0]
    for y, x in ti.ndrange(H, W):
        px = ti.f32(x) + 0.5
        py = ti.f32(y) + 0.5
        best_z = depth[y, x]
        r = color[y, x, 0]
        g = color[y, x, 1]
        b = color[y, x, 2]
        for i in range(F):
            v0x = tris2d[i, 0, 0]
            v0y = tris2d[i, 0, 1]
            v1x = tris2d[i, 1, 0]
            v1y = tris2d[i, 1, 1]
            v2x = tris2d[i, 2, 0]
            v2y = tris2d[i, 2, 1]
            area = edge(v0x, v0y, v1x, v1y, v2x, v2y)
            if ti.abs(area) > 1e-6:
                w0 = edge(v1x, v1y, v2x, v2y, px, py) / area
                w1 = edge(v2x, v2y, v0x, v0y, px, py) / area
                w2 = edge(v0x, v0y, v1x, v1y, px, py) / area
                if w0 >= 0.0 and w1 >= 0.0 and w2 >= 0.0:
                    z = w0 * tris_z[i, 0] + w1 * tris_z[i, 1] + w2 * tris_z[i, 2]
                    if z < best_z:
                        best_z = z
                        r = w0 * tris_color[i, 0, 0] + w1 * tris_color[i, 1, 0] + w2 * tris_color[i, 2, 0]
                        g = w0 * tris_color[i, 0, 1] + w1 * tris_color[i, 1, 1] + w2 * tris_color[i, 2, 1]
                        b = w0 * tris_color[i, 0, 2] + w1 * tris_color[i, 1, 2] + w2 * tris_color[i, 2, 2]
        color[y, x, 0] = r
        color[y, x, 1] = g
        color[y, x, 2] = b
        depth[y, x] = best_z


def rasterize_np(
    tris2d: np.ndarray, tris_z: np.ndarray, tris_color: np.ndarray, height: int, width: int
):
    color = np.zeros((height, width, 3), dtype=np.float32)
    depth = np.full((height, width), 1e30, dtype=np.float32)
    rasterize_kernel(
        tris2d.astype(np.float32),
        tris_z.astype(np.float32),
        tris_color.astype(np.float32),
        color,
        depth,
    )
    return color, depth
