"""第07章: パストレーサー (Taichi 版).

PyTorch 版 ``chapters/07_monte_carlo/pytorch/pathtracer.py`` と同じ仕様
(球のみ、Lambert BRDF、コサイン重みサンプリング) を Taichi カーネルで
実装する. シーンはホスト側で numpy 配列 (centers, radii, albedos, emissions)
に詰めて渡し、カーネル内で近接交差 → 反射 → 累積を行う.

完全なコード: chapters/07_monte_carlo/taichi/pathtracer.py

NOTE: Taichi カーネルでは ``from __future__ import annotations`` を
使用しない (Taichi の型解析が正しく動かないため).
"""
import math
import sys
from pathlib import Path

import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()

_HERE = Path(__file__).resolve().parent
if str(_HERE.parent.parent / "04_intersection" / "taichi") not in sys.path:
    sys.path.insert(0, str(_HERE.parent.parent / "04_intersection" / "taichi"))
from ray import make_pinhole_rays  # noqa: E402

_INV_24BIT = 1.0 / 16777216.0


@ti.kernel
def _render_kernel(
    origins: ti.types.ndarray(dtype=ti.f32, ndim=3),  # (H, W, 3)
    directions: ti.types.ndarray(dtype=ti.f32, ndim=3),
    centers: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (S, 3)
    radii: ti.types.ndarray(dtype=ti.f32, ndim=1),  # (S,)
    albedos: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (S, 3)
    emissions: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (S, 3)
    out: ti.types.ndarray(dtype=ti.f32, ndim=3),  # (H, W, 3)
    samples: ti.i32,
    max_depth: ti.i32,
    seed: ti.i32,
):
    S = radii.shape[0]
    H = origins.shape[0]
    W = origins.shape[1]
    for i, j in ti.ndrange(H, W):
        acc_r = 0.0
        acc_g = 0.0
        acc_b = 0.0
        for sp in range(samples):
            ox = origins[i, j, 0]
            oy = origins[i, j, 1]
            oz = origins[i, j, 2]
            dx = directions[i, j, 0]
            dy = directions[i, j, 1]
            dz = directions[i, j, 2]
            tr_r = 1.0
            tr_g = 1.0
            tr_b = 1.0
            r_r = 0.0
            r_g = 0.0
            r_b = 0.0
            rng = (seed * 1973 + (i * W + j) * 9277 + sp * 26699) | 1
            for _bounce in range(max_depth):
                best_t = 1e30
                best_i = -1
                for k in range(S):
                    cx = centers[k, 0]
                    cy = centers[k, 1]
                    cz = centers[k, 2]
                    rad = radii[k]
                    ex = ox - cx
                    ey = oy - cy
                    ez = oz - cz
                    b = ex * dx + ey * dy + ez * dz
                    c = ex * ex + ey * ey + ez * ez - rad * rad
                    disc = b * b - c
                    if disc > 0.0:
                        sq = ti.sqrt(disc)
                        t0 = -b - sq
                        t1 = -b + sq
                        cand = t0 if t0 > 1e-3 else t1
                        if cand > 1e-3 and cand < best_t:
                            best_t = cand
                            best_i = k
                if best_i < 0:
                    break
                hx = ox + best_t * dx
                hy = oy + best_t * dy
                hz = oz + best_t * dz
                nx = (hx - centers[best_i, 0]) / radii[best_i]
                ny = (hy - centers[best_i, 1]) / radii[best_i]
                nz = (hz - centers[best_i, 2]) / radii[best_i]
                if nx * dx + ny * dy + nz * dz > 0.0:
                    nx = -nx
                    ny = -ny
                    nz = -nz
                r_r += tr_r * emissions[best_i, 0]
                r_g += tr_g * emissions[best_i, 1]
                r_b += tr_b * emissions[best_i, 2]
                # コサイン重み半球サンプル (xorshift)
                rng = (rng * 1664525 + 1013904223) & 0x7FFFFFFF
                u1 = ti.cast(rng & 0xFFFFFF, ti.f32) * _INV_24BIT
                rng = (rng * 1664525 + 1013904223) & 0x7FFFFFFF
                u2 = ti.cast(rng & 0xFFFFFF, ti.f32) * _INV_24BIT
                rr = ti.sqrt(u1)
                phi = 2.0 * math.pi * u2
                lx = rr * ti.cos(phi)
                ly = rr * ti.sin(phi)
                lz = ti.sqrt(ti.max(1.0 - u1, 0.0))
                # 接空間基底
                ax = 0.0
                ay = 0.0
                az = 1.0
                if ti.abs(nz) > 0.999:
                    ax = 1.0
                    az = 0.0
                tx = ay * nz - az * ny
                ty = az * nx - ax * nz
                tz = ax * ny - ay * nx
                tn = ti.sqrt(tx * tx + ty * ty + tz * tz) + 1e-8
                tx /= tn
                ty /= tn
                tz /= tn
                bx = ny * tz - nz * ty
                by = nz * tx - nx * tz
                bz = nx * ty - ny * tx
                ndx = lx * tx + ly * bx + lz * nx
                ndy = lx * ty + ly * by + lz * ny
                ndz = lx * tz + ly * bz + lz * nz
                nn = ti.sqrt(ndx * ndx + ndy * ndy + ndz * ndz) + 1e-8
                ndx /= nn
                ndy /= nn
                ndz /= nn
                tr_r *= albedos[best_i, 0]
                tr_g *= albedos[best_i, 1]
                tr_b *= albedos[best_i, 2]
                ox = hx + nx * 1e-3
                oy = hy + ny * 1e-3
                oz = hz + nz * 1e-3
                dx = ndx
                dy = ndy
                dz = ndz
            acc_r += r_r
            acc_g += r_g
            acc_b += r_b
        inv = 1.0 / ti.cast(samples, ti.f32)
        out[i, j, 0] = acc_r * inv
        out[i, j, 1] = acc_g * inv
        out[i, j, 2] = acc_b * inv


def render(
    width: int,
    height: int,
    centers: np.ndarray,
    radii: np.ndarray,
    albedos: np.ndarray,
    emissions: np.ndarray,
    eye: np.ndarray,
    samples: int = 16,
    max_depth: int = 4,
    seed: int = 0,
) -> np.ndarray:
    """球パストレーサーを Taichi カーネルで実行する.

    Args:
        centers: (S, 3) float32
        radii: (S,) float32
        albedos: (S, 3) float32
        emissions: (S, 3) float32
    Returns:
        (H, W, 3) float32 HDR image
    """
    rays = make_pinhole_rays(
        width,
        height,
        math.radians(45),
        eye.astype(np.float32),
        np.zeros(3, dtype=np.float32),
        np.array([0.0, 1.0, 0.0], dtype=np.float32),
    )
    out = np.zeros((height, width, 3), dtype=np.float32)
    _render_kernel(
        rays.origin,
        rays.direction,
        centers.astype(np.float32),
        radii.astype(np.float32),
        albedos.astype(np.float32),
        emissions.astype(np.float32),
        out,
        int(samples),
        int(max_depth),
        int(seed),
    )
    return out
