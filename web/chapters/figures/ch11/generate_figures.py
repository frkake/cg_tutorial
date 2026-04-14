"""Generate figures for Chapter 11 (Volume Rendering).

Usage:
    uv run python docs/textbook/figures/ch11/generate_figures.py

Output: docs/textbook/figures/ch11/*.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
import numpy as np

OUT = Path(__file__).parent
DPI = 150
BG = "#0d1117"
C_BLUE = "#58a6ff"
C_RED = "#f97583"
C_GREEN = "#56d364"
C_YELLOW = "#e3b341"
C_GRAY = "#8b949e"
C_WHITE = "#c9d1d9"


# ──────────────────────────────────────────────
# Fig 1: Beer-Lambert Decay
# ──────────────────────────────────────────────
def fig_beer_lambert_decay():
    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(8, 5), facecolor=BG)
    ax.set_facecolor(BG)

    t = np.linspace(0, 5, 300)
    sigmas = [0.3, 0.7, 1.2, 2.0]
    colors = [C_BLUE, C_GREEN, C_YELLOW, C_RED]
    labels = [f"$\\sigma = {s}$" for s in sigmas]

    for sigma, color, label in zip(sigmas, colors, labels):
        transmittance = np.exp(-sigma * t)
        ax.plot(t, transmittance, color=color, lw=2.5, label=label)

    ax.set_xlabel("Distance $t$", color=C_WHITE, fontsize=12)
    ax.set_ylabel("Transmittance $T(t) = e^{-\\sigma t}$", color=C_WHITE, fontsize=12)
    ax.set_title("Beer-Lambert Law: Exponential Decay",
                 color=C_WHITE, fontsize=13, fontweight="bold")
    ax.legend(fontsize=10, facecolor=BG, edgecolor=C_GRAY, loc="upper right")
    ax.set_xlim(0, 5)
    ax.set_ylim(0, 1.05)
    ax.tick_params(colors=C_GRAY)
    ax.grid(True, alpha=0.15, color=C_GRAY)
    for spine in ax.spines.values():
        spine.set_color(C_GRAY)

    fig.tight_layout()
    fig.savefig(OUT / "beer_lambert_decay.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  beer_lambert_decay.png")


# ──────────────────────────────────────────────
# Fig 2: Ray Marching Samples
# ──────────────────────────────────────────────
def fig_ray_marching_samples():
    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(10, 5), facecolor=BG)
    ax.set_facecolor(BG)

    # Ray parameters
    t_near, t_far = 1.0, 8.0
    n_samples = 12
    t_samples = np.linspace(t_near, t_far, n_samples)
    dt = t_samples[1] - t_samples[0]

    # Simulated density curve (a smooth bump)
    t_fine = np.linspace(0, 9.5, 500)
    density = 0.8 * np.exp(-0.5 * ((t_fine - 4.5) / 1.0) ** 2) + \
              0.5 * np.exp(-0.5 * ((t_fine - 6.5) / 0.6) ** 2)

    # Plot density curve
    ax.fill_between(t_fine, 0, density, alpha=0.15, color=C_BLUE)
    ax.plot(t_fine, density, color=C_BLUE, lw=2, label="Density $\\sigma(t)$")

    # Draw ray as horizontal line
    ray_y = -0.12
    ax.annotate("", xy=(9.0, ray_y), xytext=(0.0, ray_y),
                arrowprops=dict(arrowstyle="->", color=C_WHITE, lw=2))
    ax.text(0.2, ray_y - 0.06, "Ray", color=C_WHITE, fontsize=10, fontweight="bold")

    # Sample points on ray
    density_at_samples = 0.8 * np.exp(-0.5 * ((t_samples - 4.5) / 1.0) ** 2) + \
                         0.5 * np.exp(-0.5 * ((t_samples - 6.5) / 0.6) ** 2)

    for i, (ts, ds) in enumerate(zip(t_samples, density_at_samples)):
        # Vertical dashed line from ray to density
        ax.plot([ts, ts], [ray_y, ds], color=C_YELLOW, lw=1, ls=":", alpha=0.6)
        # Point on the density curve
        ax.plot(ts, ds, "o", color=C_YELLOW, ms=7, zorder=5)
        # Point on the ray
        ax.plot(ts, ray_y, "|", color=C_GREEN, ms=12, mew=2, zorder=5)

    # t_near and t_far labels
    ax.text(t_near, ray_y - 0.1, "$t_{near}$", color=C_GREEN, fontsize=10,
            ha="center", va="top")
    ax.text(t_far, ray_y - 0.1, "$t_{far}$", color=C_GREEN, fontsize=10,
            ha="center", va="top")

    # Delta t annotation
    mid_idx = n_samples // 2
    ax.annotate("", xy=(t_samples[mid_idx + 1], ray_y + 0.03),
                xytext=(t_samples[mid_idx], ray_y + 0.03),
                arrowprops=dict(arrowstyle="<->", color=C_RED, lw=1.5))
    ax.text((t_samples[mid_idx] + t_samples[mid_idx + 1]) / 2, ray_y + 0.07,
            "$\\delta t$", color=C_RED, fontsize=10, ha="center")

    ax.set_xlabel("Distance along ray $t$", color=C_WHITE, fontsize=12)
    ax.set_ylabel("Density $\\sigma$", color=C_WHITE, fontsize=12)
    ax.set_title("Ray Marching: Sampling Points Along a Ray",
                 color=C_WHITE, fontsize=13, fontweight="bold")
    ax.legend(fontsize=10, facecolor=BG, edgecolor=C_GRAY, loc="upper right")
    ax.set_xlim(-0.3, 9.5)
    ax.set_ylim(-0.3, 1.1)
    ax.tick_params(colors=C_GRAY)
    ax.grid(True, alpha=0.1, color=C_GRAY)
    for spine in ax.spines.values():
        spine.set_color(C_GRAY)

    fig.tight_layout()
    fig.savefig(OUT / "ray_marching_samples.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  ray_marching_samples.png")


if __name__ == "__main__":
    print("Generating Chapter 11 figures...")
    fig_beer_lambert_decay()
    fig_ray_marching_samples()
    print(f"Done! Saved to {OUT}")
