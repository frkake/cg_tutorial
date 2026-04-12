"""第02章: カメラ (Taichi 版).

Taichi カーネルでビュー行列 × 投影行列 × 点群 を並列適用する.
PyTorch 版 (chapters/02_camera/pytorch/camera.py) と結果が一致することを検証する教材.
"""

import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def transform_points_kernel(
    points: ti.types.ndarray(dtype=ti.f32, ndim=2),
    mat: ti.types.ndarray(dtype=ti.f32, ndim=2),
    out: ti.types.ndarray(dtype=ti.f32, ndim=2),
):
    """(N, 3) 点群に 4×4 同次行列 (w=1) を適用して (N, 3) を返す.

    Taichi らしい書き方: 各行 i に 1 スレッド割り当て、内部ループで 4x4 を展開する.
    """
    for i in range(points.shape[0]):
        x = points[i, 0] * mat[0, 0] + points[i, 1] * mat[0, 1] + points[i, 2] * mat[0, 2] + mat[0, 3]
        y = points[i, 0] * mat[1, 0] + points[i, 1] * mat[1, 1] + points[i, 2] * mat[1, 2] + mat[1, 3]
        z = points[i, 0] * mat[2, 0] + points[i, 1] * mat[2, 1] + points[i, 2] * mat[2, 2] + mat[2, 3]
        w = points[i, 0] * mat[3, 0] + points[i, 1] * mat[3, 1] + points[i, 2] * mat[3, 2] + mat[3, 3]
        inv_w = 1.0 / w if ti.abs(w) > 1e-12 else 1.0
        out[i, 0] = x * inv_w
        out[i, 1] = y * inv_w
        out[i, 2] = z * inv_w


def transform_points(points_np: np.ndarray, mat_np: np.ndarray) -> np.ndarray:
    out = np.zeros_like(points_np, dtype=np.float32)
    transform_points_kernel(points_np.astype(np.float32), mat_np.astype(np.float32), out)
    return out
