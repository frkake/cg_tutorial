"""第10章: BVH — Taichi カーネル版 (最小概念実装).

Taichi で並列レイ-AABB テストを書いてみる例. BVH 自体の構築は Python 側で行い、
遍歴段階だけ `@ti.kernel` を使う.

完全なコード: chapters/10_acceleration/taichi/bvh.py
"""
import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def batch_ray_aabb(
    origins: ti.types.ndarray(dtype=ti.f32, ndim=2),
    directions: ti.types.ndarray(dtype=ti.f32, ndim=2),
    aabb_lo: ti.types.ndarray(dtype=ti.f32, ndim=1),
    aabb_hi: ti.types.ndarray(dtype=ti.f32, ndim=1),
    out_hit: ti.types.ndarray(dtype=ti.i32, ndim=1),
):
    """(N, 3) のレイ群と 1 つの AABB の hit 判定. out_hit: (N,)."""
    for i in range(origins.shape[0]):
        t_enter = ti.f32(-1e30)
        t_exit = ti.f32(1e30)
        hit_val = 1
        for k in ti.static(range(3)):
            d = directions[i, k]
            safe = d
            if ti.abs(d) < 1e-8:
                safe = 1e-8
            inv = 1.0 / safe
            t1 = (aabb_lo[k] - origins[i, k]) * inv
            t2 = (aabb_hi[k] - origins[i, k]) * inv
            tmin = ti.min(t1, t2)
            tmax = ti.max(t1, t2)
            if tmin > t_enter:
                t_enter = tmin
            if tmax < t_exit:
                t_exit = tmax
        if t_enter > t_exit:
            hit_val = 0
        if t_exit < 0.0:
            hit_val = 0
        out_hit[i] = hit_val


def numpy_ray_aabb(origins_np: np.ndarray, dirs_np: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    out = np.zeros(origins_np.shape[0], dtype=np.int32)
    batch_ray_aabb(origins_np.astype(np.float32), dirs_np.astype(np.float32), lo.astype(np.float32), hi.astype(np.float32), out)
    return out.astype(bool)
