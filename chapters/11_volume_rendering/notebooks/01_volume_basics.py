"""marimo 原本: 第11章 ボリュームの透過率・累積の理解."""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo

    from cg_tutorial.loader import load_chapter_module

    vol = load_chapter_module("11_volume_rendering", "pytorch", "volume")
    return mo, vol


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第11章: 透過率と累積アルファ

        Beer-Lambert 則:  $T(t) = e^{-\int_0^t \sigma(s)\,ds}$

        均一密度での解析解と離散近似を比較する。
        """
    )
    return


@app.cell
def __(vol):
    import math
    import matplotlib.pyplot as plt
    import torch

    N = 50
    sigma = torch.full((1, N), 1.0)
    delta = torch.full((1, N), 0.1)
    T = vol.transmittance(sigma, delta)[0].numpy()
    t = [i * 0.1 for i in range(N)]
    analytic = [math.exp(-x) for x in t]
    plt.plot(t, T, "o", label="discrete")
    plt.plot(t, analytic, "-", label="analytic e^{-t}")
    plt.xlabel("t")
    plt.ylabel("transmittance")
    plt.legend()
    plt.show()
    return N, T, analytic, delta, plt, sigma, t


if __name__ == "__main__":
    app.run()
