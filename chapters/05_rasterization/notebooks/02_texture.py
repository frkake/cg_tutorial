"""marimo 原本: 第05章 テクスチャマッピングの可視化."""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo
    import torch

    from cg_tutorial.loader import load_chapter_module

    tex_mod = load_chapter_module("05_rasterization", "pytorch", "texture")
    interp_mod = load_chapter_module("05_rasterization", "pytorch", "interpolation")
    return interp_mod, mo, tex_mod, torch


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第05章: テクスチャマッピング

        - UV 座標系 (左下原点) と画像座標系 (左上原点) の対応
        - 最近傍 vs バイリニア
        - MipMap (2x2 平均)

        完全なコード: `chapters/05_rasterization/pytorch/texture.py`
        """
    )
    return


@app.cell
def __(tex_mod, torch):
    # 8x8 市松パターンを作る
    size = 8
    xs = torch.arange(size)
    ys = torch.arange(size)
    yy, xx = torch.meshgrid(ys, xs, indexing="ij")
    v = ((xx + yy) % 2).float()
    tex = v.unsqueeze(-1).expand(size, size, 3).contiguous()
    mips = tex_mod.build_mipmap(tex, levels=3)
    return mips, size, tex


@app.cell
def __(mips):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, len(mips), figsize=(3 * len(mips), 3))
    for i, m in enumerate(mips):
        axes[i].imshow(m.numpy())
        axes[i].set_title(f"mip {i}: {m.shape[0]}x{m.shape[1]}")
        axes[i].axis("off")
    plt.show()
    return axes, fig, i, m, plt


@app.cell
def __(tex, tex_mod, torch):
    # 32x32 の出力を高解像度サンプリング — バイリニアは滑らか、nearest はエッジがくっきり
    H, W = 32, 32
    ys = torch.linspace(0, 1, H)
    xs = torch.linspace(0, 1, W)
    gy, gx = torch.meshgrid(ys, xs, indexing="ij")
    uv = torch.stack([gx, 1 - gy], dim=-1)  # image 座標系に合わせる
    near = tex_mod.sample_nearest(tex, uv)
    bil = tex_mod.sample_bilinear(tex, uv)
    return bil, gx, gy, near, uv, xs, ys


@app.cell
def __(bil, near):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(6, 3))
    axes[0].imshow(near.numpy())
    axes[0].set_title("nearest")
    axes[1].imshow(bil.numpy())
    axes[1].set_title("bilinear")
    for ax in axes:
        ax.axis("off")
    plt.show()
    return axes, fig, plt


if __name__ == "__main__":
    app.run()
