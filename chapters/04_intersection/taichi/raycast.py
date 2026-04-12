"""第04章: レイキャスタ (Taichi 版).

PyTorch 版 ``pytorch/raycast.py::raycast_sphere`` と同じ仕様で単一球に対する
深度画像と法線画像を生成する. カーネルレベルでは 1 ピクセル = 1 スレッドで
球交差と法線計算を行い、戻り値は numpy 配列.

完全なコード: chapters/04_intersection/taichi/raycast.py
"""
import math
import sys
from pathlib import Path

import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
from ray import make_pinhole_rays  # noqa: E402


@ti.kernel
def _raycast_sphere_kernel(
    origins: ti.types.ndarray(dtype=ti.f32, ndim=3),
    directions: ti.types.ndarray(dtype=ti.f32, ndim=3),
    center: ti.types.ndarray(dtype=ti.f32, ndim=1),
    radius: ti.f32,
    out_depth: ti.types.ndarray(dtype=ti.f32, ndim=2),
    out_normal: ti.types.ndarray(dtype=ti.f32, ndim=3),
):
    """(H, W, 3) origins/dirs と単一球の交差. 交差なし画素は深度 0, 法線 0."""
    for i, j in ti.ndrange(origins.shape[0], origins.shape[1]):
        ox = origins[i, j, 0] - center[0]
        oy = origins[i, j, 1] - center[1]
        oz = origins[i, j, 2] - center[2]
        dx = directions[i, j, 0]
        dy = directions[i, j, 1]
        dz = directions[i, j, 2]
        b = ox * dx + oy * dy + oz * dz
        c = ox * ox + oy * oy + oz * oz - radius * radius
        disc = b * b - c
        depth = 0.0
        nx = 0.0
        ny = 0.0
        nz = 0.0
        if disc >= 0.0:
            sq = ti.sqrt(disc)
            t0 = -b - sq
            t1 = -b + sq
            cand = t0 if t0 > 1e-6 else t1
            if cand > 1e-6:
                depth = cand
                hx = origins[i, j, 0] + cand * dx
                hy = origins[i, j, 1] + cand * dy
                hz = origins[i, j, 2] + cand * dz
                nx = (hx - center[0]) / radius
                ny = (hy - center[1]) / radius
                nz = (hz - center[2]) / radius
        out_depth[i, j] = depth
        out_normal[i, j, 0] = nx
        out_normal[i, j, 1] = ny
        out_normal[i, j, 2] = nz


def raycast_sphere(
    width: int,
    height: int,
    center: np.ndarray,
    radius: float,
    eye: np.ndarray,
    fov_y_deg: float = 45.0,
) -> tuple[np.ndarray, np.ndarray]:
    """単一球に対するレイキャスト. 戻り値 depth (H, W), normal (H, W, 3)."""
    rays = make_pinhole_rays(
        width,
        height,
        math.radians(fov_y_deg),
        eye.astype(np.float32),
        np.zeros(3, dtype=np.float32),
        np.array([0.0, 1.0, 0.0], dtype=np.float32),
    )
    depth = np.zeros((height, width), dtype=np.float32)
    normal = np.zeros((height, width, 3), dtype=np.float32)
    _raycast_sphere_kernel(
        rays.origin,
        rays.direction,
        center.astype(np.float32),
        float(radius),
        depth,
        normal,
    )
    return depth, normal
