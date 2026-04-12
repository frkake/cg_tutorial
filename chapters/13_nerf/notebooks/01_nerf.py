"""marimo 原本: 第13章 NeRF 最小実装を触る."""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo

    from cg_tutorial.loader import load_chapter_module

    pe = load_chapter_module("13_nerf", "pytorch", "positional_encoding")
    net = load_chapter_module("13_nerf", "pytorch", "nerf_network")
    vr = load_chapter_module("13_nerf", "pytorch", "volume_rendering")
    ds = load_chapter_module("13_nerf", "pytorch", "dataset")
    tr = load_chapter_module("13_nerf", "pytorch", "train")
    rn = load_chapter_module("13_nerf", "pytorch", "render")
    return mo, pe, net, vr, ds, tr, rn


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第13章: NeRF — ニューラル輝度場

        NeRF は座標 $\mathbf{x}$ を MLP に通して密度 $\sigma$ と色 $\mathbf{c}$ を出し、
        レイに沿って体積積分してピクセル色を得る:

        $$C(\mathbf{r}) = \sum_i T_i (1 - e^{-\sigma_i \delta_i}) \mathbf{c}_i, \quad T_i = \prod_{j<i}(1-\alpha_j)$$

        高周波を表現するため入力は Fourier 位置エンコーディングを通す.
        本章では **32x32 / 6 ビュー / 300 iters** の極小設定で CPU でも動く.
        """
    )
    return


@app.cell
def __(pe):
    import torch

    enc = pe.PositionalEncoding(in_dim=3, num_freqs=6)
    x = torch.tensor([[0.1, 0.2, 0.3]])
    y = enc(x)
    print("out_dim:", enc.out_dim, "shape:", tuple(y.shape))
    return enc, torch, x, y


@app.cell
def __(ds):
    import matplotlib.pyplot as plt

    views = ds.make_synthetic_dataset(num_views=6, image_size=32)
    fig, axes = plt.subplots(1, 6, figsize=(12, 2))
    for ax, v in zip(axes, views):
        ax.imshow(v.image.numpy())
        ax.set_axis_off()
    plt.show()
    return axes, fig, plt, views


@app.cell
def __(plt, tr, views):
    _, losses = tr.train(views=views, iters=200, rays_per_batch=512, num_samples=32)
    plt.plot(losses)
    plt.yscale("log")
    plt.xlabel("iter")
    plt.ylabel("MSE")
    plt.show()
    return (losses,)


if __name__ == "__main__":
    app.run()
