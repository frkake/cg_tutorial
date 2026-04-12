"""marimo 原本: 第08章 BRDF パラメータを動かす."""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo

    from cg_tutorial.loader import load_chapter_module

    brdf = load_chapter_module("08_shading", "pytorch", "brdf")
    return brdf, mo


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第08章: Cook-Torrance PBR

        `roughness` と `metallic` を動かしてハイライトの形を観察する。
        """
    )
    return


@app.cell
def __(brdf):
    import matplotlib.pyplot as plt
    import torch

    roughness_values = [0.1, 0.3, 0.6, 0.9]
    L = torch.tensor([[0.3, 0.5, 0.8]]) / torch.tensor([0.3, 0.5, 0.8]).norm()
    V = torch.tensor([[0.0, 0.0, 1.0]])
    n = torch.tensor([[0.0, 0.0, 1.0]])
    albedo = torch.tensor([[0.8, 0.6, 0.2]])
    for r in roughness_values:
        out = brdf.cook_torrance(n, V, L, albedo, metallic=0.2, roughness=r)
        print(f"roughness={r}  radiance={out.tolist()}")
    return L, V, albedo, n, plt, r, roughness_values


if __name__ == "__main__":
    app.run()
