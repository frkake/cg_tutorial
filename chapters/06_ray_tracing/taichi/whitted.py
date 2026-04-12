"""第06章: Whitted レイトレーサ (Taichi 版).

教材向けの単純版: 単一球 + 拡散反射のみ (反射・屈折は省略). 1 スレッド 1 画素で
並列化する感覚を示す.

完全なコード: chapters/06_ray_tracing/taichi/whitted.py
"""
import math

import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def render_sphere_kernel(
    out: ti.types.ndarray(dtype=ti.f32, ndim=3),  # (H, W, 3)
    cx: ti.f32,
    cy: ti.f32,
    cz: ti.f32,
    radius: ti.f32,
    light_x: ti.f32,
    light_y: ti.f32,
    light_z: ti.f32,
):
    H = out.shape[0]
    W = out.shape[1]
    aspect = ti.f32(W) / ti.f32(H)
    fov = math.pi / 4.0
    f = ti.tan(fov * 0.5)
    ex, ey, ez = 0.0, 0.0, 3.0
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
        ox = ex - cx
        oy = ey - cy
        oz = ez - cz
        b = ox * dx + oy * dy + oz * dz
        c = ox * ox + oy * oy + oz * oz - radius * radius
        disc = b * b - c
        r = 0.05
        g = 0.05
        bl = 0.1
        if disc > 0.0:
            t = -b - ti.sqrt(disc)
            if t > 1e-3:
                px = ex + dx * t
                py = ey + dy * t
                pz = ez + dz * t
                nx = (px - cx) / radius
                ny = (py - cy) / radius
                nz = (pz - cz) / radius
                lx = light_x - px
                ly = light_y - py
                lz = light_z - pz
                ll = ti.sqrt(lx * lx + ly * ly + lz * lz) + 1e-8
                lx /= ll
                ly /= ll
                lz /= ll
                nl = ti.max(nx * lx + ny * ly + nz * lz, 0.0)
                r = 0.9 * nl
                g = 0.5 * nl
                bl = 0.3 * nl
        out[y, x, 0] = r
        out[y, x, 1] = g
        out[y, x, 2] = bl


def render_sphere(width: int, height: int) -> np.ndarray:
    img = np.zeros((height, width, 3), dtype=np.float32)
    render_sphere_kernel(img, 0.0, 0.0, 0.0, 1.0, 3.0, 3.0, 3.0)
    return img
