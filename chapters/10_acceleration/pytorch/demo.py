"""第10章 デモ: BVH 構築とブルートフォース探索のベンチマーク."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from bvh import build_bvh, traverse_bvh  # noqa: E402


def main() -> None:
    torch.manual_seed(0)
    for N in (100, 1000, 5000):
        pts = torch.rand(N, 3) * 10
        t0 = time.perf_counter()
        bvh = build_bvh(pts, leaf_size=8)
        t_build = time.perf_counter() - t0

        t0 = time.perf_counter()
        total = 0
        for _ in range(100):
            o = torch.rand(3) * 10 - 2
            d = torch.randn(3)
            d = d / d.norm()
            total += len(traverse_bvh(bvh, o, d))
        t_trav = time.perf_counter() - t0
        print(f"N={N:>5}  build={t_build*1000:.1f}ms  traverse(100 rays)={t_trav*1000:.1f}ms  avg_candidates={total/100:.1f} / {N}")


if __name__ == "__main__":
    main()
