"""marimo 原本: 第07章 モンテカルロ積分の収束を見る."""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo

    from cg_tutorial.loader import load_chapter_module

    mc = load_chapter_module("07_monte_carlo", "pytorch", "mc_integration")
    return mc, mo


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第07章: モンテカルロ積分の収束

        $\pi$ の推定値がサンプル数に応じて収束する様子を確認します。
        """
    )
    return


@app.cell
def __(mc):
    import matplotlib.pyplot as plt
    import math

    ns = [100, 500, 1000, 5000, 20000, 100000]
    estimates = []
    for n in ns:
        est, _ = mc.estimate_pi(n, seed=42)
        estimates.append(est)
    plt.semilogx(ns, estimates, "o-", label="MC estimate")
    plt.axhline(math.pi, color="red", linestyle="--", label="π")
    plt.xlabel("N samples")
    plt.ylabel("estimate")
    plt.legend()
    plt.show()
    return estimates, ns, plt


if __name__ == "__main__":
    app.run()
