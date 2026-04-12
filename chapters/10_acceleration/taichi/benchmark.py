"""第10章: Taichi 版ベンチマーク.

Taichi カーネル (`batch_ray_aabb`) で複数レイ vs 1 AABB の hit 判定にかかる時間を
測り、NumPy ブルートフォースと比較する. 結果は stdout へ. 教材向け簡易版.

完全なコード: chapters/10_acceleration/taichi/benchmark.py
"""
import sys
import time
from pathlib import Path

import numpy as np

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from bvh import batch_ray_aabb  # noqa: E402


def numpy_ray_aabb(origins: np.ndarray, dirs: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    safe = np.where(np.abs(dirs) < 1e-8, 1e-8, dirs)
    inv = 1.0 / safe
    t1 = (lo - origins) * inv
    t2 = (hi - origins) * inv
    tmin = np.minimum(t1, t2).max(axis=-1)
    tmax = np.maximum(t1, t2).min(axis=-1)
    return (tmin <= tmax) & (tmax >= 0.0)


def main() -> None:
    rng = np.random.default_rng(0)
    N = 100_000
    origins = rng.random((N, 3), dtype=np.float32) * 2 - 1
    dirs = rng.standard_normal((N, 3)).astype(np.float32)
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True) + 1e-9
    lo = np.array([-0.2, -0.2, -0.2], dtype=np.float32)
    hi = np.array([0.2, 0.2, 0.2], dtype=np.float32)

    out = np.zeros(N, dtype=np.int32)
    batch_ray_aabb(origins, dirs, lo, hi, out)  # warmup / JIT
    t0 = time.perf_counter()
    batch_ray_aabb(origins, dirs, lo, hi, out)
    t_ti = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    _ = numpy_ray_aabb(origins, dirs, lo, hi)
    t_np = (time.perf_counter() - t0) * 1000

    print(f"N={N}  taichi={t_ti:.2f}ms  numpy={t_np:.2f}ms  hits={int(out.sum())}")


if __name__ == "__main__":
    main()
