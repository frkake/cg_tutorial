"""第09章: 光源 (Taichi 版).

PyTorch 版 `lights.py` と同じ光源モデルを Taichi カーネルで実装. 点光源の
逆二乗減衰と平行光源の一様放射を GPU/CPU カーネルで計算する.

完全なコード: chapters/09_lighting/taichi/lights.py
"""
import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def _point_light_kernel(
    positions: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (N, 3)
    light_pos: ti.types.ndarray(dtype=ti.f32, ndim=1),  # (3,)
    intensity: ti.types.ndarray(dtype=ti.f32, ndim=1),  # (3,)
    out_dir: ti.types.ndarray(dtype=ti.f32, ndim=2),
    out_dist: ti.types.ndarray(dtype=ti.f32, ndim=1),
    out_rad: ti.types.ndarray(dtype=ti.f32, ndim=2),
):
    for i in range(positions.shape[0]):
        tx = light_pos[0] - positions[i, 0]
        ty = light_pos[1] - positions[i, 1]
        tz = light_pos[2] - positions[i, 2]
        d = ti.sqrt(tx * tx + ty * ty + tz * tz)
        if d < 1e-6:
            d = 1e-6
        out_dir[i, 0] = tx / d
        out_dir[i, 1] = ty / d
        out_dir[i, 2] = tz / d
        out_dist[i] = d
        inv = 1.0 / (d * d)
        out_rad[i, 0] = intensity[0] * inv
        out_rad[i, 1] = intensity[1] * inv
        out_rad[i, 2] = intensity[2] * inv


def point_light(
    positions: np.ndarray,  # (N, 3)
    light_pos: np.ndarray,  # (3,)
    intensity: np.ndarray,  # (3,)
):
    """点光源サンプリング. (direction, distance, radiance) を返す."""
    n = positions.shape[0]
    out_dir = np.zeros((n, 3), dtype=np.float32)
    out_dist = np.zeros((n,), dtype=np.float32)
    out_rad = np.zeros((n, 3), dtype=np.float32)
    _point_light_kernel(
        positions.astype(np.float32),
        light_pos.astype(np.float32),
        intensity.astype(np.float32),
        out_dir,
        out_dist,
        out_rad,
    )
    return out_dir, out_dist, out_rad


@ti.kernel
def _directional_light_kernel(
    n: ti.i32,
    direction: ti.types.ndarray(dtype=ti.f32, ndim=1),
    radiance: ti.types.ndarray(dtype=ti.f32, ndim=1),
    out_dir: ti.types.ndarray(dtype=ti.f32, ndim=2),
    out_rad: ti.types.ndarray(dtype=ti.f32, ndim=2),
):
    for i in range(n):
        for k in ti.static(range(3)):
            out_dir[i, k] = direction[k]
            out_rad[i, k] = radiance[k]


def directional_light(n: int, direction: np.ndarray, radiance: np.ndarray):
    out_dir = np.zeros((n, 3), dtype=np.float32)
    out_rad = np.zeros((n, 3), dtype=np.float32)
    _directional_light_kernel(
        n, direction.astype(np.float32), radiance.astype(np.float32), out_dir, out_rad
    )
    return out_dir, out_rad
