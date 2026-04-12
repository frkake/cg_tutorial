"""marimo 原本: 第09章 大域照明 (IBL / AO / GI).

実行: uv run marimo edit chapters/09_lighting/notebooks/02_gi.py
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

    ibl = load_chapter_module("09_lighting", "pytorch", "ibl")
    ao_mod = load_chapter_module("09_lighting", "pytorch", "ao")
    return ao_mod, ibl, mo, torch


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第09章: 大域照明

        - **IBL**: 合成環境マップから拡散 IBL を評価.
        - **AO**: 画面空間 AO と半球解析 AO.
        - **GI**: パストレーサに IBL を背景として結合 (`gi_pathtracer`).
        """
    )
    return


@app.cell
def __(ibl):
    import matplotlib.pyplot as plt

    env = ibl.make_synthetic_env_map(64, 128)
    plt.imshow(env.clamp(0, 1).numpy() ** (1 / 2.2))
    plt.title("synthetic env map (gamma)")
    plt.axis("off")
    plt.show()
    return env, plt


@app.cell
def __(ao_mod, torch):
    import matplotlib.pyplot as plt

    H, W = 32, 32
    depth = torch.ones(H, W)
    normals = torch.zeros(H, W, 3)
    normals[..., 2] = 1.0
    ao = ao_mod.ssao(depth, normals, samples=16, radius=0.1, seed=0)
    plt.imshow(ao.numpy(), cmap="gray", vmin=0, vmax=1)
    plt.title("SSAO (flat surface)")
    plt.show()
    return H, W, ao, depth, normals, plt


if __name__ == "__main__":
    app.run()
