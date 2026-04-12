"""3 系統 (PyTorch / Taichi / PyTorch3D) の比較ベンチマーク.

各章ごとに `benchmark/` モジュールを用意する設計 (追加タスク). 現時点では枠組みのみ.
"""
from __future__ import annotations

from cg_tutorial.backends import has_cuda, has_pytorch3d, has_taichi


def main() -> None:
    print("== バックエンド可用性 ==")
    print(f"  CUDA        : {has_cuda()}")
    print(f"  Taichi      : {has_taichi()}")
    print(f"  PyTorch3D   : {has_pytorch3d()}")
    print("\n章別ベンチマークは各章の benchmark.py で個別に実装します.")


if __name__ == "__main__":
    main()
