"""marimo 原本: 第10章 BVH 可視化.

実行: uv run marimo edit chapters/10_acceleration/notebooks/01_bvh.py
完全なコード: chapters/10_acceleration/pytorch/
"""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo
    import torch

    from cg_tutorial.loader import load_chapter_module

    bvh_mod = load_chapter_module("10_acceleration", "pytorch", "bvh")
    aabb_mod = load_chapter_module("10_acceleration", "pytorch", "aabb")
    return aabb_mod, bvh_mod, mo, torch


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第10章: BVH 可視化

        ランダム点群に対して中点分割の BVH を構築し、各ノードの AABB を
        2D 投影して重ね描きします。上位ノードほど大きく、下位ほどタイトに
        なるのが観察ポイントです。
        """
    )
    return


@app.cell
def __(bvh_mod, torch):
    torch.manual_seed(0)
    pts = torch.rand(200, 3)
    bvh = bvh_mod.build_bvh(pts, leaf_size=4)
    return bvh, pts


@app.cell
def __(bvh, pts):
    import matplotlib.patches as patches
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(pts[:, 0].numpy(), pts[:, 1].numpy(), s=6, c="#222")
    for i, node in enumerate(bvh.nodes):
        lo, hi = node.aabb.lo, node.aabb.hi
        depth_color = plt.cm.viridis(min(i / len(bvh.nodes), 1.0))
        rect = patches.Rectangle(
            (lo[0].item(), lo[1].item()),
            (hi[0] - lo[0]).item(),
            (hi[1] - lo[1]).item(),
            linewidth=0.8,
            edgecolor=depth_color,
            facecolor="none",
        )
        ax.add_patch(rect)
    ax.set_aspect("equal")
    ax.set_title(f"BVH nodes (n={len(bvh.nodes)})")
    plt.show()
    return fig, ax


if __name__ == "__main__":
    app.run()
