"""第04章: 交差判定 (Taichi 版).

レイ-球交差を Taichi カーネルで実装する. PyTorch 版 (`sphere.py`) と同じ二次方程式を
1 スレッド 1 レイの粒度で並列評価する.

完全なコード: chapters/04_intersection/taichi/intersection.py
"""
import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def intersect_sphere_kernel(
    origins: ti.types.ndarray(dtype=ti.f32, ndim=2),
    directions: ti.types.ndarray(dtype=ti.f32, ndim=2),
    center: ti.types.ndarray(dtype=ti.f32, ndim=1),
    radius: ti.f32,
    out_t: ti.types.ndarray(dtype=ti.f32, ndim=1),
    out_hit: ti.types.ndarray(dtype=ti.i32, ndim=1),
):
    """(N, 3) origins/directions と単一球の交差. out_t, out_hit: (N,)."""
    for i in range(origins.shape[0]):
        ox = origins[i, 0] - center[0]
        oy = origins[i, 1] - center[1]
        oz = origins[i, 2] - center[2]
        b = ox * directions[i, 0] + oy * directions[i, 1] + oz * directions[i, 2]
        c = ox * ox + oy * oy + oz * oz - radius * radius
        disc = b * b - c
        t = 1e30
        h = 0
        if disc >= 0.0:
            sq = ti.sqrt(disc)
            t0 = -b - sq
            t1 = -b + sq
            cand = t0 if t0 > 1e-6 else t1
            if cand > 1e-6:
                t = cand
                h = 1
        out_t[i] = t
        out_hit[i] = h


def intersect_sphere_np(
    origins: np.ndarray, dirs: np.ndarray, center: np.ndarray, radius: float
):
    n = origins.shape[0]
    t = np.zeros(n, dtype=np.float32)
    hit = np.zeros(n, dtype=np.int32)
    intersect_sphere_kernel(
        origins.astype(np.float32),
        dirs.astype(np.float32),
        center.astype(np.float32),
        float(radius),
        t,
        hit,
    )
    return t, hit.astype(bool)
