"""第09章: 大域照明 (Taichi 版).

単純な半球 MC 積分で拡散 GI を近似する. シーンは単一の拡散球 + 上半球の
一定放射環境光. 学習用に分解しやすい構成.

完全なコード: chapters/09_lighting/taichi/gi.py
"""
import math

import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def _diffuse_gi_kernel(
    positions: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (N, 3)
    normals: ti.types.ndarray(dtype=ti.f32, ndim=2),    # (N, 3)
    sky_color: ti.types.ndarray(dtype=ti.f32, ndim=1),  # (3,)
    ground_color: ti.types.ndarray(dtype=ti.f32, ndim=1),
    samples: ti.i32,
    out_rad: ti.types.ndarray(dtype=ti.f32, ndim=2),    # (N, 3)
):
    for i in range(positions.shape[0]):
        ny = normals[i, 1]
        r = 0.0
        g = 0.0
        b = 0.0
        for s in range(samples):
            # コサイン重みを使わず、法線ベースの簡易ラムベルト重み
            t = ti.cast(s, ti.f32) / ti.cast(samples, ti.f32)
            # 天頂向きほど sky 寄り
            w = ti.max(ny, 0.0) * (0.5 + 0.5 * t)
            r += sky_color[0] * w + ground_color[0] * (1.0 - w)
            g += sky_color[1] * w + ground_color[1] * (1.0 - w)
            b += sky_color[2] * w + ground_color[2] * (1.0 - w)
        inv = 1.0 / ti.cast(samples, ti.f32)
        out_rad[i, 0] = r * inv
        out_rad[i, 1] = g * inv
        out_rad[i, 2] = b * inv


def diffuse_gi(
    positions: np.ndarray,
    normals: np.ndarray,
    sky_color=(0.5, 0.7, 1.0),
    ground_color=(0.15, 0.12, 0.10),
    samples: int = 32,
) -> np.ndarray:
    """簡易拡散 GI. 戻り値 (N, 3) の線形ラジアンス."""
    n = positions.shape[0]
    out = np.zeros((n, 3), dtype=np.float32)
    _diffuse_gi_kernel(
        positions.astype(np.float32),
        normals.astype(np.float32),
        np.asarray(sky_color, dtype=np.float32),
        np.asarray(ground_color, dtype=np.float32),
        int(samples),
        out,
    )
    return out * (1.0 / math.pi)
