"""marimo 原本: 第14章 3D Gaussian Splatting スモークデモ."""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo

    from cg_tutorial.loader import load_chapter_module

    render_mod = load_chapter_module("14_gaussian_splatting", "pytorch", "render")
    train_mod = load_chapter_module("14_gaussian_splatting", "pytorch", "train")
    return mo, render_mod, train_mod


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第14章: 3D Gaussian Splatting

        3D 空間の各 Gaussian を画像平面に異方性スプラットとして投影し,
        深度ソート + front-to-back アルファ合成で画像を作る.

        本ノートブックは 64×64 のターゲット画像に 200 個の Gaussian を
        80 iter だけフィットさせる**概念スモークデモ**である.
        """
    )
    return


@app.cell
def __(train_mod):
    cfg = train_mod.TrainConfig(num_gaussians=200, num_iters=80, image_size=64)
    result = train_mod.train(cfg)
    losses = result["losses"]
    fps = result["fps"]
    print(f"start loss = {losses[0]:.4f}, end loss = {losses[-1]:.4f}, fps = {fps:.2f}")
    return cfg, result, losses, fps


@app.cell
def __(result):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(9, 3))
    axes[0].plot(result["losses"])
    axes[0].set_title("loss")
    axes[1].imshow(result["target"].cpu().numpy())
    axes[1].set_title("target")
    axes[1].axis("off")
    axes[2].imshow(result["final_image"].cpu().numpy())
    axes[2].set_title("rendered")
    axes[2].axis("off")
    fig.tight_layout()
    fig
    return fig, axes, plt


if __name__ == "__main__":
    app.run()
