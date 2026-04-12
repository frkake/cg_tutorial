"""第07章: サンプリング (Taichi 版).

コサイン重み半球サンプルを Taichi カーネルで生成する (RNG はシンプルな xorshift).

完全なコード: chapters/07_monte_carlo/taichi/sampling.py
"""
import math

import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def cos_hemi_kernel(
    out: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (N, 3)
    seed: ti.i32,
):
    # 16-bit 線形合同法の 2 チャネル版 (int32 で完結するよう下位 15bit に丸める)
    for i in range(out.shape[0]):
        a = (seed * 1103 + i * 12345 + 7919) & 0x7FFF
        b = (seed * 2521 + i * 9371 + 31) & 0x7FFF
        a = (a * 1103 + 12345) & 0x7FFF
        b = (b * 2521 + 9371) & 0x7FFF
        u1 = (ti.f32(a) + 0.5) / 32768.0
        u2 = (ti.f32(b) + 0.5) / 32768.0
        r = ti.sqrt(u1)
        phi = 2.0 * math.pi * u2
        out[i, 0] = r * ti.cos(phi)
        out[i, 1] = r * ti.sin(phi)
        out[i, 2] = ti.sqrt(ti.max(1.0 - u1, 0.0))


def sample_cosine_hemisphere(n: int, seed: int = 0) -> np.ndarray:
    out = np.zeros((n, 3), dtype=np.float32)
    cos_hemi_kernel(out, int(seed))
    return out
