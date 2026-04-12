"""marimo 原本: 第12章 パラメータ最適化.

球の位置・色を Adam で最適化し, 損失曲線と最終画像を見る.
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
        # 第12章: Adam でパラメータを最適化する

        レンダリング誤差 $\mathcal{L} = \|I_{\theta} - I^*\|^2$ を
        `loss.backward()` で勾配へ変換し, Adam で更新する.
        """
    )
    return


@app.cell
def __(diff_sphere):
    import matplotlib.pyplot as plt
    import torch

    target = diff_sphere.render_soft_sphere(
        torch.tensor([0.25, 0.15]), torch.tensor(0.3), torch.tensor([0.9, 0.3, 0.2]), 64, 64
    )
    model, losses = diff_sphere.optimize_to_target(target, iters=120, lr=0.05)
    fig, axs = plt.subplots(1, 3, figsize=(9, 3))
    axs[0].imshow(target.numpy()); axs[0].set_title("target"); axs[0].axis("off")
    axs[1].imshow(model().detach().numpy()); axs[1].set_title("after opt"); axs[1].axis("off")
    axs[2].plot(losses); axs[2].set_xlabel("iter"); axs[2].set_ylabel("MSE"); axs[2].set_title("loss")
    plt.show()
    return axs, fig, losses, model, plt, target, torch


if __name__ == "__main__":
    app.run()
