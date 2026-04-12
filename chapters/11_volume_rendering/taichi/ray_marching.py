"""第11章: Ray marching (Taichi 版).

プロシージャル密度場の体積積分を Taichi カーネルで並列化する.
1 スレッド 1 画素. サンプル本数 N は静的に決める.

完全なコード: chapters/11_volume_rendering/taichi/ray_marching.py
"""
import math

import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.func
def density(x: ti.f32, y: ti.f32, z: ti.f32) -> ti.f32:
    r = ti.sqrt(x * x + y * y + z * z)
    base = ti.max(1.2 - r, 0.0) * 2.0
    noise = 0.5 * ti.sin(x * 3.0) * ti.cos(y * 3.0) * ti.sin(z * 3.0)
    return ti.max(base + noise, 0.0)


@ti.kernel
def render_volume_kernel(
    out: ti.types.ndarray(dtype=ti.f32, ndim=3),  # (H, W, 3)
    t_near: ti.f32,
    t_far: ti.f32,
    n_samples: ti.i32,
):
    H = out.shape[0]
    W = out.shape[1]
    aspect = ti.f32(W) / ti.f32(H)
    fov = math.pi / 4.0
    f = ti.tan(fov * 0.5)
    ex, ey, ez = 0.0, 0.0, 4.0
    for y, x in ti.ndrange(H, W):
        u = (2.0 * (ti.f32(x) + 0.5) / ti.f32(W) - 1.0) * f * aspect
        v = (1.0 - 2.0 * (ti.f32(y) + 0.5) / ti.f32(H)) * f
        dx = u
        dy = v
        dz = -1.0
        dlen = ti.sqrt(dx * dx + dy * dy + dz * dz)
        dx /= dlen
        dy /= dlen
        dz /= dlen
        dt = (t_far - t_near) / ti.f32(n_samples)
        T = 1.0
        cr = 0.0
        cg = 0.0
        cb = 0.0
        for i in range(n_samples):
            t = t_near + (ti.f32(i) + 0.5) * dt
            px = ex + dx * t
            py = ey + dy * t
            pz = ez + dz * t
            sigma = density(px, py, pz)
            alpha = 1.0 - ti.exp(-sigma * dt)
            w = T * alpha
            cr += w * 0.8
            cg += w * (0.3 + 0.2 * ti.sin(py * 2.0))
            cb += w * 0.6
            T *= 1.0 - alpha
        out[y, x, 0] = cr
        out[y, x, 1] = cg
        out[y, x, 2] = cb


def render_volume(width: int, height: int, samples: int = 32) -> np.ndarray:
    out = np.zeros((height, width, 3), dtype=np.float32)
    render_volume_kernel(out, 1.0, 6.0, int(samples))
    return out
