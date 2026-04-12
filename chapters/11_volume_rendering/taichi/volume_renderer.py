"""第11章: ボリュームレンダラ (Taichi 版).

`ray_marching.py` のカーネルを一段抽象化し、密度係数や色係数を外部から
差し替えられるレンダラを提供する. 密度場の 2D スライスを返すユーティリティ
も用意する.

完全なコード: chapters/11_volume_rendering/taichi/volume_renderer.py
"""
import math

import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.func
def _blob_sigma(x: ti.f32, y: ti.f32, z: ti.f32) -> ti.f32:
    r = ti.sqrt(x * x + y * y + z * z)
    return ti.max(1.5 - r * 1.2, 0.0) * 3.0


@ti.kernel
def _render_kernel(
    out: ti.types.ndarray(dtype=ti.f32, ndim=3),   # (H, W, 3)
    alpha_out: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (H, W)
    eye_x: ti.f32,
    eye_y: ti.f32,
    eye_z: ti.f32,
    t_near: ti.f32,
    t_far: ti.f32,
    n_samples: ti.i32,
    fov: ti.f32,
):
    H = out.shape[0]
    W = out.shape[1]
    aspect = ti.f32(W) / ti.f32(H)
    f = ti.tan(fov * 0.5)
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
        acc = 0.0
        for i in range(n_samples):
            t = t_near + (ti.f32(i) + 0.5) * dt
            px = eye_x + dx * t
            py = eye_y + dy * t
            pz = eye_z + dz * t
            sigma = _blob_sigma(px, py, pz)
            alpha = 1.0 - ti.exp(-sigma * dt)
            w = T * alpha
            up = (py + 1.0) * 0.5
            cr += w * (0.8 + 0.2 * up)
            cg += w * (0.5 + 0.3 * up)
            cb += w * (0.3 + 0.6 * up)
            acc += w
            T *= 1.0 - alpha
        out[y, x, 0] = cr
        out[y, x, 1] = cg
        out[y, x, 2] = cb
        alpha_out[y, x] = acc


@ti.kernel
def _density_slice_kernel(
    out: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (R, R)
    lo: ti.f32,
    hi: ti.f32,
    z_coord: ti.f32,
):
    R = out.shape[0]
    for j, i in ti.ndrange(R, R):
        x = lo + (hi - lo) * (ti.f32(i) + 0.5) / ti.f32(R)
        y = lo + (hi - lo) * (ti.f32(R - 1 - j) + 0.5) / ti.f32(R)
        out[j, i] = _blob_sigma(x, y, z_coord)


class VolumeRenderer:
    """Taichi カーネルを薄くラップするレンダラ."""

    def __init__(
        self,
        t_near: float = 1.0,
        t_far: float = 6.0,
        samples: int = 64,
        fov_deg: float = 45.0,
    ):
        self.t_near = t_near
        self.t_far = t_far
        self.samples = samples
        self.fov = math.radians(fov_deg)

    def render(self, width: int, height: int, eye):
        """(H, W, 3) の RGB と (H, W) の累積アルファを numpy で返す."""
        img = np.zeros((height, width, 3), dtype=np.float32)
        acc = np.zeros((height, width), dtype=np.float32)
        ex, ey, ez = float(eye[0]), float(eye[1]), float(eye[2])
        _render_kernel(
            img, acc, ex, ey, ez, self.t_near, self.t_far, int(self.samples), self.fov
        )
        return img, acc

    def density_slice(self, resolution: int = 128, z_coord: float = 0.0) -> np.ndarray:
        out = np.zeros((resolution, resolution), dtype=np.float32)
        _density_slice_kernel(out, -1.5, 1.5, float(z_coord))
        return out
