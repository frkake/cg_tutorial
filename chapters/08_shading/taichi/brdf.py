"""第08章: BRDF (Taichi 版).

Cook-Torrance PBR シェーディングを Taichi カーネルで実装する. 1 スレッド = 1 画素.

完全なコード: chapters/08_shading/taichi/brdf.py
"""
import math

import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()

PI = math.pi


@ti.func
def fresnel(cos_theta: ti.f32, f0: ti.f32) -> ti.f32:
    x = 1.0 - cos_theta
    return f0 + (1.0 - f0) * x * x * x * x * x


@ti.kernel
def shade_kernel(
    normals: ti.types.ndarray(dtype=ti.f32, ndim=3),  # (H, W, 3)
    mask: ti.types.ndarray(dtype=ti.i32, ndim=2),     # (H, W)
    light_dir: ti.types.ndarray(dtype=ti.f32, ndim=1),
    view_dir: ti.types.ndarray(dtype=ti.f32, ndim=1),
    albedo: ti.types.ndarray(dtype=ti.f32, ndim=1),
    roughness: ti.f32,
    metallic: ti.f32,
    out: ti.types.ndarray(dtype=ti.f32, ndim=3),      # (H, W, 3)
):
    H = normals.shape[0]
    W = normals.shape[1]
    a = roughness * roughness
    a2 = a * a
    for y, x in ti.ndrange(H, W):
        if mask[y, x] == 0:
            out[y, x, 0] = 0.03
            out[y, x, 1] = 0.03
            out[y, x, 2] = 0.04
            continue
        nx = normals[y, x, 0]
        ny = normals[y, x, 1]
        nz = normals[y, x, 2]
        lx = light_dir[0]
        ly = light_dir[1]
        lz = light_dir[2]
        vx = view_dir[0]
        vy = view_dir[1]
        vz = view_dir[2]
        hx = lx + vx
        hy = ly + vy
        hz = lz + vz
        hlen = ti.sqrt(hx * hx + hy * hy + hz * hz) + 1e-8
        hx /= hlen
        hy /= hlen
        hz /= hlen
        n_dot_l = ti.max(nx * lx + ny * ly + nz * lz, 0.0)
        n_dot_v = ti.max(nx * vx + ny * vy + nz * vz, 1e-4)
        n_dot_h = ti.max(nx * hx + ny * hy + nz * hz, 0.0)
        v_dot_h = ti.max(vx * hx + vy * hy + vz * hz, 0.0)
        denom = n_dot_h * n_dot_h * (a2 - 1.0) + 1.0
        D = a2 / (PI * denom * denom + 1e-8)
        k = (a + 1.0) * (a + 1.0) / 8.0
        G = (n_dot_v / (n_dot_v * (1.0 - k) + k + 1e-8)) * (
            n_dot_l / (n_dot_l * (1.0 - k) + k + 1e-8)
        )
        F = fresnel(v_dot_h, 0.04 * (1.0 - metallic) + metallic * 0.5)
        spec = (D * G * F) / (4.0 * n_dot_v * n_dot_l + 1e-8)
        kd = (1.0 - F) * (1.0 - metallic)
        out[y, x, 0] = (kd * albedo[0] / PI + spec) * n_dot_l
        out[y, x, 1] = (kd * albedo[1] / PI + spec) * n_dot_l
        out[y, x, 2] = (kd * albedo[2] / PI + spec) * n_dot_l


def shade_np(
    normals: np.ndarray,
    mask: np.ndarray,
    light_dir: np.ndarray,
    view_dir: np.ndarray,
    albedo: np.ndarray,
    roughness: float,
    metallic: float,
):
    H, W, _ = normals.shape
    out = np.zeros((H, W, 3), dtype=np.float32)
    shade_kernel(
        normals.astype(np.float32),
        mask.astype(np.int32),
        light_dir.astype(np.float32),
        view_dir.astype(np.float32),
        albedo.astype(np.float32),
        float(roughness),
        float(metallic),
        out,
    )
    return out
