"""第10章: BVH 可視化 — 出力画像生成スクリプト.

BVH の各ノードの AABB を 2D 投影して重ね描きし、`outputs/bvh_vis.png` として保存.
教材掲載用の静的画像を作る. marimo 版は `notebooks/01_bvh.py`.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.patches as patches
import matplotlib.pyplot as plt
import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from bvh import build_bvh  # noqa: E402


def main() -> None:
    torch.manual_seed(0)
    pts = torch.rand(200, 3)
    bvh = build_bvh(pts, leaf_size=4)

    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(pts[:, 0].numpy(), pts[:, 1].numpy(), s=8, c="#222", zorder=3)
    n = len(bvh.nodes)
    for i, node in enumerate(bvh.nodes):
        lo, hi = node.aabb.lo, node.aabb.hi
        color = plt.cm.viridis(i / max(n - 1, 1))
        rect = patches.Rectangle(
            (lo[0].item(), lo[1].item()),
            (hi[0] - lo[0]).item(),
            (hi[1] - lo[1]).item(),
            linewidth=0.9,
            edgecolor=color,
            facecolor="none",
        )
        ax.add_patch(rect)
    ax.set_aspect("equal")
    ax.set_xlim(-0.1, 1.1)
    ax.set_ylim(-0.1, 1.1)
    ax.set_title(f"BVH nodes visualization (N=200, nodes={n})")

    out = _HERE.parent / "outputs" / "bvh_vis.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    plt.close(fig)
    print(f"saved: {out}")


if __name__ == "__main__":
    main()
