"""第09章: シャドウ (Taichi 版).

単一球シーンに対して、各シェーディング点から光源へ向かうシャドウレイを
キャストし、自己以外の遮蔽物で遮られていれば影と判定する.

完全なコード: chapters/09_lighting/taichi/shadow.py
"""
import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def _shadow_ray_kernel(
    positions: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (N, 3) シェーディング点
    light_pos: ti.types.ndarray(dtype=ti.f32, ndim=1),  # (3,)
    occluder_center: ti.types.ndarray(dtype=ti.f32, ndim=1),
    occluder_radius: ti.f32,
    out_shadow: ti.types.ndarray(dtype=ti.f32, ndim=1),
):
    for i in range(positions.shape[0]):
        ox = positions[i, 0]
        oy = positions[i, 1]
        oz = positions[i, 2]
        dx = light_pos[0] - ox
        dy = light_pos[1] - oy
        dz = light_pos[2] - oz
        length = ti.sqrt(dx * dx + dy * dy + dz * dz)
        inv = 1.0 / (length + 1e-8)
        dx *= inv
        dy *= inv
        dz *= inv
        # オフセット (self-shadow 回避)
        ox += dx * 1e-3
        oy += dy * 1e-3
        oz += dz * 1e-3
        cx = ox - occluder_center[0]
        cy = oy - occluder_center[1]
        cz = oz - occluder_center[2]
        b = cx * dx + cy * dy + cz * dz
        c = cx * cx + cy * cy + cz * cz - occluder_radius * occluder_radius
        disc = b * b - c
        shadow = 0.0
        if disc >= 0.0:
            sq = ti.sqrt(disc)
            t0 = -b - sq
            if t0 > 1e-4 and t0 < length:
                shadow = 1.0
        out_shadow[i] = shadow


def shadow_rays(
    positions: np.ndarray,
    light_pos: np.ndarray,
    occluder_center: np.ndarray,
    occluder_radius: float,
) -> np.ndarray:
    """戻り値: (N,) — 1.0 が影、0.0 が光到達."""
    n = positions.shape[0]
    out = np.zeros((n,), dtype=np.float32)
    _shadow_ray_kernel(
        positions.astype(np.float32),
        light_pos.astype(np.float32),
        occluder_center.astype(np.float32),
        float(occluder_radius),
        out,
    )
    return out
