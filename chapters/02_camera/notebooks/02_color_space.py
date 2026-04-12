"""marimo 原本: 第02章 色空間とトーンマッピング.

実行: uv run marimo edit chapters/02_camera/notebooks/02_color_space.py
完全なコード: chapters/02_camera/pytorch/color.py
"""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo
    import torch

    from cg_tutorial.loader import load_chapter_module

    color = load_chapter_module("02_camera", "pytorch", "color")
    return color, mo, torch


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第02章: 色空間・トーンマッピング

        - `linear_to_srgb`: リニア色 → sRGB (ガンマ 1/2.2)
        - `srgb_to_linear`: 逆変換
        - `reinhard`: HDR の基本トーンマッパー `L/(1+L)`
        - `exposure`: 2^ev 倍のシャッター制御
        """
    )
    return


@app.cell
def __(color, torch):
    x = torch.linspace(0.0, 1.0, 6)
    srgb = color.linear_to_srgb(x)
    back = color.srgb_to_linear(srgb)
    print("linear :", x.tolist())
    print("sRGB   :", [round(v, 4) for v in srgb.tolist()])
    print("restore:", [round(v, 4) for v in back.tolist()])
    return back, srgb, x


@app.cell
def __(color, torch):
    hdr = torch.tensor([0.1, 1.0, 5.0, 20.0])
    print("HDR         :", hdr.tolist())
    print("Reinhard    :", [round(v, 4) for v in color.reinhard(hdr).tolist()])
    print("+1 EV       :", [round(v, 4) for v in color.exposure(hdr, 1.0).tolist()])
    print("-1 EV       :", [round(v, 4) for v in color.exposure(hdr, -1.0).tolist()])
    return (hdr,)


if __name__ == "__main__":
    app.run()
