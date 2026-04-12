"""marimo 原本: 第04章 レイ-プリミティブ交差の可視化.

実行: uv run marimo edit chapters/04_intersection/notebooks/01_ray_intersection.py
完全なコード: chapters/04_intersection/pytorch/
"""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo
    import torch

    from cg_tutorial.loader import load_chapter_module

    sphere_mod = load_chapter_module("04_intersection", "pytorch", "sphere")
    raycast_mod = load_chapter_module("04_intersection", "pytorch", "raycast")
    return mo, raycast_mod, sphere_mod, torch


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第04章: レイ-プリミティブ交差

        球面上の各点に対してレイを飛ばし、法線画像を得ます。
        `raycast_sphere` は内部で
        `generate_rays` → `intersect_sphere` → 法線計算 の 3 ステップを実行します。
        """
    )
    return


@app.cell
def __(raycast_mod, torch):
    depth, normals = raycast_mod.raycast_sphere(
        128, 128, center=torch.zeros(3), radius=1.0, eye=torch.tensor([0.0, 0.0, 3.0])
    )
    return depth, normals


@app.cell
def __(normals):
    import matplotlib.pyplot as plt

    vis = (normals * 0.5 + 0.5).numpy()
    plt.imshow(vis)
    plt.axis("off")
    plt.title("sphere normals")
    plt.show()
    return plt, vis


if __name__ == "__main__":
    app.run()
