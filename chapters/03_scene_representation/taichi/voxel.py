"""第03章: ボクセル化 (Taichi 版).

Taichi カーネルで格子点を直接評価し球 SDF からボクセル占有を作る.
PyTorch 版 (voxel.voxelize_sdf) と同じ `(D, H, W)` 形状を返す.
"""
import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def _voxelize_sphere_kernel(
    occ: ti.types.ndarray(dtype=ti.i32, ndim=3),
    ox: ti.f32, oy: ti.f32, oz: ti.f32,
    voxel_size: ti.f32,
    cx: ti.f32, cy: ti.f32, cz: ti.f32,
    radius: ti.f32,
):
    # occ は (D, H, W). インデックスは (k, j, i) で世界座標 = origin + (i,j,k)*voxel_size.
    for k, j, i in ti.ndrange(occ.shape[0], occ.shape[1], occ.shape[2]):
        x = ox + i * voxel_size
        y = oy + j * voxel_size
        z = oz + k * voxel_size
        dx = x - cx
        dy = y - cy
        dz = z - cz
        d = ti.sqrt(dx * dx + dy * dy + dz * dz) - radius
        occ[k, j, i] = 1 if d <= 0.0 else 0


def voxelize_sphere(origin, resolution: int, voxel_size: float, center, radius: float) -> np.ndarray:
    """球 SDF のボクセル占有 (D=H=W=resolution) を bool 配列で返す."""
    ox, oy, oz = [float(x) for x in np.asarray(origin).reshape(-1)[:3]]
    cx, cy, cz = [float(x) for x in np.asarray(center).reshape(-1)[:3]]
    occ = np.zeros((resolution, resolution, resolution), dtype=np.int32)
    _voxelize_sphere_kernel(occ, ox, oy, oz, float(voxel_size), cx, cy, cz, float(radius))
    return occ.astype(bool)
