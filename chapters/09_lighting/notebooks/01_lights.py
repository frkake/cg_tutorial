"""marimo 原本: 第09章 光源モデル.

実行: uv run marimo edit chapters/09_lighting/notebooks/01_lights.py
完全なコード: chapters/09_lighting/pytorch/
"""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo
    import torch

    from cg_tutorial.loader import load_chapter_module

    lights = load_chapter_module("09_lighting", "pytorch", "lights")
    shadow_map = load_chapter_module("09_lighting", "pytorch", "shadow_map")
    return lights, mo, shadow_map, torch


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第09章: 光源モデル

        点光源 / 平行光源 / 面光源の 3 種類を比較し、影 (シャドウマップ) の
        基本を確認します。
        """
    )
    return


@app.cell
def __(lights, torch):
    pl = lights.PointLight(torch.tensor([2.0, 2.0, 2.0]), torch.tensor([20.0, 20.0, 20.0]))
    hit = torch.tensor([[1.0, 0.0, 0.0], [3.0, 0.0, 0.0]])
    d, dist, rad = pl.sample(hit)
    print("distances:", dist)
    print("radiance:", rad)
    return d, dist, hit, pl, rad


@app.cell
def __(shadow_map, torch):
    sm = shadow_map.render_shadow_map(
        light_pos=torch.tensor([0.0, 0.0, 3.0]),
        sphere_center=torch.zeros(3),
        sphere_radius=1.0,
        resolution=64,
    )
    import matplotlib.pyplot as plt

    d = sm.depth.clone()
    d[~torch.isfinite(d)] = 0.0
    plt.imshow(d.numpy(), cmap="viridis")
    plt.title("shadow map depth")
    plt.colorbar()
    plt.show()
    return plt, sm


if __name__ == "__main__":
    app.run()
