"""marimo 原本: 第11章 Ray marching とプロシージャル雲の可視化.

実行: uv run marimo edit chapters/11_volume_rendering/notebooks/02_ray_marching.py
完全なコード: chapters/11_volume_rendering/pytorch/volume_renderer.py
"""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo

    from cg_tutorial.loader import load_chapter_module

    vr_mod = load_chapter_module("11_volume_rendering", "pytorch", "volume_renderer")
    return mo, vr_mod


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第11章: Ray marching とボリュームレンダラ

        - 密度場 $\sigma(\mathbf{x})$ と色 $c(\mathbf{x})$ を与えて、レイに沿って離散積分。
        - `VolumeRenderer` は `volume.volume_integral` + サンプル生成をまとめたもの。
        - 断面図で密度場を確認 → レンダリング結果で合成を確認。
        """
    )
    return


@app.cell
def __(vr_mod):
    import torch

    renderer = vr_mod.VolumeRenderer(samples=64)
    img, acc = renderer.render(128, 128, eye=torch.tensor([0.0, 0.0, 4.0]))
    slice_ = renderer.density_slice(resolution=128, axis=2, coord=0.0)
    return acc, img, renderer, slice_, torch


@app.cell
def __(img, slice_):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(8, 4))
    axes[0].imshow(slice_.numpy(), cmap="magma")
    axes[0].set_title("density slice (z=0)")
    axes[0].axis("off")
    axes[1].imshow(img.clamp(0, 1).numpy())
    axes[1].set_title("volume render")
    axes[1].axis("off")
    plt.show()
    return axes, fig, plt


@app.cell
def __(mo):
    mo.md(
        r"""
        ## サンプル本数の影響

        $N$ を増やすと解析解への収束が進み、バンディング(縞)が消えていくのを確認できます。
        """
    )
    return


@app.cell
def __(torch, vr_mod):
    import matplotlib.pyplot as plt2

    fig2, axs = plt2.subplots(1, 3, figsize=(10, 3.5))
    for ax, n in zip(axs, [8, 32, 128]):
        r = vr_mod.VolumeRenderer(samples=n)
        im, _ = r.render(96, 96, eye=torch.tensor([0.0, 0.0, 4.0]))
        ax.imshow(im.clamp(0, 1).numpy())
        ax.set_title(f"N={n}")
        ax.axis("off")
    plt2.show()
    return ax, axs, fig2, im, n, plt2, r


if __name__ == "__main__":
    app.run()
