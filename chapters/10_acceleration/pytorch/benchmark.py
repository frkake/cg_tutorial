"""第10章: ブルートフォース / BVH / 一様グリッドのベンチマーク (PyTorch 版).

近傍点クエリ (半径探索) を題材に 3 手法の計算時間を測る. 結果を
`outputs/benchmark.png` に棒グラフとして保存する.

完全なコード: chapters/10_acceleration/pytorch/benchmark.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from grid import build_grid, query_cell  # noqa: E402
from kdtree import build_kdtree, radius_search  # noqa: E402


def brute_force_radius(points: torch.Tensor, query: torch.Tensor, radius: float) -> list[int]:
    d = points - query
    mask = (d * d).sum(dim=-1) <= radius * radius
    return torch.nonzero(mask, as_tuple=False).flatten().tolist()


def _timeit(fn, repeats: int = 50) -> float:
    t0 = time.perf_counter()
    for _ in range(repeats):
        fn()
    return (time.perf_counter() - t0) * 1000.0 / repeats


def run(N: int = 2000, radius: float = 0.1) -> dict[str, float]:
    torch.manual_seed(0)
    pts = torch.rand(N, 3)
    kdt = build_kdtree(pts, leaf_size=8)
    grid = build_grid(pts, resolution=16)

    q = torch.tensor([0.5, 0.5, 0.5])
    ms_brute = _timeit(lambda: brute_force_radius(pts, q, radius))
    ms_kd = _timeit(lambda: radius_search(kdt, q, radius))
    ms_grid = _timeit(lambda: query_cell(grid, q))
    return {"brute_force": ms_brute, "kdtree": ms_kd, "grid": ms_grid}


def save_plot(results: dict[str, float], out_path: Path) -> None:
    import matplotlib.pyplot as plt

    labels = list(results.keys())
    values = [results[k] for k in labels]
    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.bar(labels, values, color=["#c33", "#39c", "#3a3"])
    ax.set_ylabel("time per query [ms]")
    ax.set_title("radius-search benchmark (N=2000)")
    for i, v in enumerate(values):
        ax.text(i, v, f"{v:.3f}", ha="center", va="bottom", fontsize=9)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def main() -> None:
    results = run()
    for k, v in results.items():
        print(f"{k:<12} {v:7.4f} ms / query")
    save_plot(results, _HERE.parent / "outputs" / "benchmark.png")


if __name__ == "__main__":
    main()
