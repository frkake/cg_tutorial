"""marimo 原本: 第08章 PBR マテリアルスイープ.

Cook-Torrance PBR の (roughness, metallic) をスイープし、
ハイライト形状・BRDF ローブ・金属/非金属の違いを観察する.
"""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo

    from cg_tutorial.loader import load_chapter_module

    brdf = load_chapter_module("08_shading", "pytorch", "brdf")
    vis = load_chapter_module("08_shading", "pytorch", "brdf_visualize")
    return brdf, mo, vis


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第08章: PBR マテリアルスイープ

        Cook-Torrance BRDF を `roughness`, `metallic` で動かして、
        ハイライトの形と反射の色付きを観察する。
        """
    )
    return


@app.cell
def __(mo):
    roughness = mo.ui.slider(0.05, 1.0, step=0.05, value=0.3, label="roughness")
    metallic = mo.ui.slider(0.0, 1.0, step=0.05, value=0.0, label="metallic")
    return metallic, roughness


@app.cell
def __(metallic, roughness):
    metallic, roughness
    return


@app.cell
def __(brdf, metallic, roughness):
    import torch

    n = torch.tensor([[0.0, 0.0, 1.0]])
    v = torch.tensor([[0.0, 0.0, 1.0]])
    l = torch.tensor([[0.3, 0.5, 0.8]])
    l = l / l.norm(dim=-1, keepdim=True)
    albedo = torch.tensor([[0.9, 0.6, 0.2]])
    radiance = brdf.cook_torrance(
        n, v, l, albedo, metallic=float(metallic.value), roughness=float(roughness.value)
    )
    print(
        f"roughness={roughness.value:.2f} metallic={metallic.value:.2f} "
        f"radiance={radiance.tolist()}"
    )
    return albedo, l, n, radiance, torch, v


@app.cell
def __(mo):
    mo.md(
        r"""
        ## BRDF ローブの極座標プロット

        `roughness` を複数まとめて描画すると、荒い表面ほどローブが平たく広がるのが分かる。
        """
    )
    return


@app.cell
def __(vis):
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(7, 7))
    ax = fig.add_subplot(111, projection="polar")
    import math as _math

    theta_l = _math.radians(45.0)
    for r in [0.1, 0.3, 0.6, 0.9]:
        theta_v, rad = vis.sample_lobe(roughness=r, metallic=0.0, theta_l=theta_l)
        ax.plot(theta_v + _math.pi / 2, rad, label=f"r={r}", linewidth=2)
    ax.set_thetamin(0)
    ax.set_thetamax(180)
    ax.set_title("Cook-Torrance lobes")
    ax.legend(loc="upper right", bbox_to_anchor=(1.25, 1.1))
    fig
    return ax, fig, plt, r, rad, theta_l, theta_v


@app.cell
def __(mo):
    mo.md(
        r"""
        ## PBR マテリアル球グリッド

        Taichi 版の `pbr.build_grid()` で (metallic × roughness) の球を一気にレンダリング。
        """
    )
    return


@app.cell
def __():
    from cg_tutorial.loader import load_chapter_module

    ti_pbr = load_chapter_module("08_shading", "taichi", "pbr")
    grid = ti_pbr.build_grid(size=64)
    print("grid shape:", grid.shape, "range:", float(grid.min()), float(grid.max()))
    return grid, ti_pbr


if __name__ == "__main__":
    app.run()
