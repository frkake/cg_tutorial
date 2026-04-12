"""marimo 原本: 第07章 パストレーシングと spp 比較."""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo
    import torch

    from cg_tutorial.loader import load_chapter_module

    pathtracer = load_chapter_module("07_monte_carlo", "pytorch", "pathtracer")
    nee = load_chapter_module("07_monte_carlo", "pytorch", "nee")
    mis = load_chapter_module("07_monte_carlo", "pytorch", "mis")
    return mo, pathtracer, nee, mis, torch


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第07章: パストレーシング

        光輸送方程式 $L_o = \int f_r\, L_i \cos\theta\, d\omega$ をモンテカルロで
        推定する最小パストレーサー。Cornell Box 風シーンでサンプル数 (spp) を
        変えながらノイズの減り方を観察します。

        ## 関連モジュール
        - `pytorch/pathtracer.py` — コサイン重みサンプリングのみの素朴版
        - `pytorch/nee.py` — Next Event Estimation (光源を直接サンプル)
        - `pytorch/mis.py` — 複数 pdf を重み付けする MIS
        """
    )
    return


@app.cell
def __(pathtracer, torch):
    Sphere = pathtracer.Sphere
    scene = [
        Sphere(
            torch.tensor([0.0, 5.0, 0.0]),
            1.2,
            torch.zeros(3),
            emission=torch.tensor([6.0, 6.0, 6.0]),
        ),
        Sphere(
            torch.tensor([0.0, -101.0, 0.0]),
            100.0,
            torch.tensor([0.7, 0.7, 0.7]),
            emission=torch.zeros(3),
        ),
        Sphere(
            torch.tensor([-102.0, 0.0, 0.0]),
            100.0,
            torch.tensor([0.9, 0.1, 0.1]),
            emission=torch.zeros(3),
        ),
        Sphere(
            torch.tensor([102.0, 0.0, 0.0]),
            100.0,
            torch.tensor([0.1, 0.9, 0.1]),
            emission=torch.zeros(3),
        ),
        Sphere(
            torch.tensor([0.0, 0.0, -102.0]),
            100.0,
            torch.tensor([0.7, 0.7, 0.7]),
            emission=torch.zeros(3),
        ),
    ]
    return Sphere, scene


@app.cell
def __(pathtracer, scene, torch):
    import matplotlib.pyplot as plt

    spps = [1, 4, 16, 64]
    fig, axes = plt.subplots(1, len(spps), figsize=(12, 3))
    for ax, spp in zip(axes, spps):
        img = pathtracer.render(
            64, 64, scene, eye=torch.tensor([0.0, 0.0, 4.0]), samples=spp, max_depth=4, seed=spp
        )
        ax.imshow(img.clamp(0, 1) ** (1 / 2.2))
        ax.set_title(f"{spp} spp")
        ax.axis("off")
    fig
    return fig, plt, spps


@app.cell
def __(mo):
    mo.md(
        r"""
        ## 収束の観察
        サンプル数が 4 倍になるとノイズ (標準偏差) はおよそ 2 倍 (1/√N) で
        減少します。下のグラフは中心 16x16 画素の輝度標準偏差を spp に対して
        プロットしたものです。
        """
    )
    return


@app.cell
def __(pathtracer, scene, torch, plt):
    ns = [1, 2, 4, 8, 16, 32, 64]
    stds = []
    for n in ns:
        img = pathtracer.render(
            32, 32, scene, eye=torch.tensor([0.0, 0.0, 4.0]), samples=n, max_depth=3, seed=1234
        )
        patch = img[8:24, 8:24]
        stds.append(float(patch.std().item()))

    fig2, ax = plt.subplots(figsize=(4, 3))
    ax.loglog(ns, stds, "o-", label="measured")
    ax.loglog(ns, [stds[0] / (n ** 0.5) for n in ns], "--", label="1/√N")
    ax.set_xlabel("spp")
    ax.set_ylabel("std (center patch)")
    ax.legend()
    fig2
    return ax, fig2, ns, stds


if __name__ == "__main__":
    app.run()
