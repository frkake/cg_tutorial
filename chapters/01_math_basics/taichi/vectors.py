"""第01章: ベクトル演算 (Taichi 版).

同じ API の PyTorch 版 (chapters/01_math_basics/pytorch/vectors.py) と比較してください.
Taichi 版は `@ti.kernel` で 1 スレッド = 1 要素の粒度で並列化されます.

完全なコード: chapters/01_math_basics/taichi/vectors.py
"""
import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def normalize_field(v: ti.types.ndarray(dtype=ti.f32, ndim=2)):
    """(N, 3) の各行を in-place で正規化する."""
    for i in range(v.shape[0]):
        s = ti.sqrt(v[i, 0] ** 2 + v[i, 1] ** 2 + v[i, 2] ** 2) + 1e-8
        v[i, 0] /= s
        v[i, 1] /= s
        v[i, 2] /= s


def normalize_numpy(arr):
    """numpy (N, 3) 配列を Taichi カーネル経由で正規化して返す."""
    import numpy as np

    out = arr.astype(np.float32).copy()
    normalize_field(out)
    return out
