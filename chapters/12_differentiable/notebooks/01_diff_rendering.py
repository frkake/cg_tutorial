"""marimo 原本: 第12章 微分可能レンダリング入門.

ソフトディスクのレンダリングが (中心・半径・色) に対し
微分可能であることを可視化する.
"""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo

    from cg_tutorial.loader import load_chapter_module

    diff_sphere = load_chapter_module("12_differentiable", "pytorch", "diff_sphere")
    return diff_sphere, mo


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第12章: 微分可能レンダリング入門

        硬い `if` を **シグモイド** に置き換えるだけで, 球 (ディスク) は
        パラメータに対し微分可能になる:

        $$\alpha(p) = \sigma\!\big((r^2 - \|p-c\|^2)\,\kappa\big)$$

        以下ではターゲット画像と現在の描画, その差分を並べる.
        """
    )
    return


@app.cell
def __(diff_sphere):
    import matplotlib.pyplot as plt
    import torch

    target = diff_sphere.render_soft_sphere(
        torch.tensor([0.2, 0.1]), torch.tensor(0.3), torch.tensor([0.9, 0.4, 0.2]), 64, 64
    )
    init = diff_sphere.render_soft_sphere(
        torch.tensor([-0.3, -0.3]), torch.tensor(0.2), torch.tensor([0.3, 0.3, 0.6]), 64, 64
    )
    fig, axs = plt.subplots(1, 3, figsize=(9, 3))
    axs[0].imshow(target.numpy()); axs[0].set_title("target"); axs[0].axis("off")
    axs[1].imshow(init.numpy()); axs[1].set_title("init"); axs[1].axis("off")
    axs[2].imshow(((target - init) ** 2).sum(-1).numpy(), cmap="magma"); axs[2].set_title("L2 diff"); axs[2].axis("off")
    plt.show()
    return axs, fig, init, plt, target, torch


if __name__ == "__main__":
    app.run()
