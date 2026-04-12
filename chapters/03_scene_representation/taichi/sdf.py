"""第03章: SDF 評価 (Taichi 版).

PyTorch 版 (chapters/03_scene_representation/pytorch/sdf.py) と
同じ数式を Taichi カーネルで並列評価する. 公開関数は numpy 入出力で、
PyTorch 版との数値比較テストに使う.
"""
import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def _sphere_kernel(
    points: ti.types.ndarray(dtype=ti.f32, ndim=2),
    cx: ti.f32, cy: ti.f32, cz: ti.f32,
    radius: ti.f32,
    out: ti.types.ndarray(dtype=ti.f32, ndim=1),
):
    for i in range(points.shape[0]):
        dx = points[i, 0] - cx
        dy = points[i, 1] - cy
        dz = points[i, 2] - cz
        out[i] = ti.sqrt(dx * dx + dy * dy + dz * dz) - radius


@ti.kernel
def _box_kernel(
    points: ti.types.ndarray(dtype=ti.f32, ndim=2),
    cx: ti.f32, cy: ti.f32, cz: ti.f32,
    hx: ti.f32, hy: ti.f32, hz: ti.f32,
    out: ti.types.ndarray(dtype=ti.f32, ndim=1),
):
    for i in range(points.shape[0]):
        qx = ti.abs(points[i, 0] - cx) - hx
        qy = ti.abs(points[i, 1] - cy) - hy
        qz = ti.abs(points[i, 2] - cz) - hz
        ox = ti.max(qx, 0.0)
        oy = ti.max(qy, 0.0)
        oz = ti.max(qz, 0.0)
        outside = ti.sqrt(ox * ox + oy * oy + oz * oz)
        inside = ti.min(ti.max(qx, ti.max(qy, qz)), 0.0)
        out[i] = outside + inside


@ti.kernel
def _torus_kernel(
    points: ti.types.ndarray(dtype=ti.f32, ndim=2),
    cx: ti.f32, cy: ti.f32, cz: ti.f32,
    major_r: ti.f32, minor_r: ti.f32,
    out: ti.types.ndarray(dtype=ti.f32, ndim=1),
):
    for i in range(points.shape[0]):
        dx = points[i, 0] - cx
        dy = points[i, 1] - cy
        dz = points[i, 2] - cz
        radial = ti.sqrt(dx * dx + dz * dz) - major_r
        out[i] = ti.sqrt(radial * radial + dy * dy) - minor_r


def _prep(points):
    arr = np.ascontiguousarray(np.asarray(points, dtype=np.float32))
    if arr.ndim != 2 or arr.shape[1] != 3:
        raise ValueError(f"points must be (N, 3), got {arr.shape}")
    out = np.empty(arr.shape[0], dtype=np.float32)
    return arr, out


def sphere(points, center, radius: float) -> np.ndarray:
    arr, out = _prep(points)
    cx, cy, cz = [float(x) for x in np.asarray(center).reshape(-1)[:3]]
    _sphere_kernel(arr, cx, cy, cz, float(radius), out)
    return out


def box(points, center, half_extents) -> np.ndarray:
    arr, out = _prep(points)
    cx, cy, cz = [float(x) for x in np.asarray(center).reshape(-1)[:3]]
    hx, hy, hz = [float(x) for x in np.asarray(half_extents).reshape(-1)[:3]]
    _box_kernel(arr, cx, cy, cz, hx, hy, hz, out)
    return out


def torus(points, center, major_r: float, minor_r: float) -> np.ndarray:
    arr, out = _prep(points)
    cx, cy, cz = [float(x) for x in np.asarray(center).reshape(-1)[:3]]
    _torus_kernel(arr, cx, cy, cz, float(major_r), float(minor_r), out)
    return out
