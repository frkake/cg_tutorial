"""marimo 原本: 第05章 ラスタライザの動作を可視化."""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo
    import torch

    from cg_tutorial.loader import load_chapter_module

    r = load_chapter_module("05_rasterization", "pytorch", "rasterizer")
    return mo, r, torch


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第05章: 三角形ラスタライズ

        エッジ関数を使った最小実装。完全なコードは
        `chapters/05_rasterization/pytorch/rasterizer.py`
        """
    )
    return


@app.cell
def __(r, torch):
    tris = torch.tensor([[[8.0, 4.0], [28.0, 4.0], [16.0, 28.0]]])
    depth = torch.zeros(1, 3)
    color = torch.tensor([[[1.0, 0.2, 0.3]] * 3])
    img, _ = r.rasterize(tris, depth, color, 32, 32)
    return color, depth, img, tris


@app.cell
def __(img):
    import matplotlib.pyplot as plt

    plt.imshow(img.numpy())
    plt.title("rasterized triangle")
    plt.show()
    return (plt,)


if __name__ == "__main__":
    app.run()
