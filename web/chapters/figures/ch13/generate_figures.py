"""Generate figures for Chapter 13 (NeRF).

Usage:
    uv run python docs/textbook/figures/ch13/generate_figures.py

Output: docs/textbook/figures/ch13/*.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
import matplotlib.patches as patches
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
C_PURPLE = "#bc8cff"
C_ORANGE = "#f0883e"


def _draw_box(ax, xy, w, h, text, color, fontsize=10):
    ax.add_patch(patches.FancyBboxPatch(
        xy, w, h, boxstyle="round,pad=0.1",
        facecolor=color, alpha=0.2, edgecolor=color, lw=2))
    ax.text(xy[0] + w / 2, xy[1] + h / 2, text, color=color,
            fontsize=fontsize, ha="center", va="center", fontweight="bold")


def _draw_arrow(ax, start, end, color):
    ax.annotate("", xy=end, xytext=start,
                arrowprops=dict(arrowstyle="->,head_width=0.3",
                                color=color, lw=2))


# ──────────────────────────────────────────────
# Fig 1: NeRF Overview
# ──────────────────────────────────────────────
def fig_nerf_overview():
    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(10, 5), facecolor=BG)
    ax.set_facecolor(BG)

    # Pipeline boxes
    bw, bh = 1.8, 1.0
    boxes = [
        (0.2, 2.0, "Input\nImages", C_YELLOW, 9),
        (2.8, 2.0, "Rays\n$(\\mathbf{o}, \\mathbf{d})$", C_GREEN, 9),
        (5.4, 2.0, "MLP\n$F_\\Theta$", C_BLUE, 10),
        (8.0, 2.0, "$(\\sigma, \\mathbf{c})$\nper point", C_PURPLE, 9),
    ]
    for bx, by, txt, c, fs in boxes:
        _draw_box(ax, (bx, by), bw, bh, txt, c, fs)

    for i in range(len(boxes) - 1):
        x1 = boxes[i][0] + bw + 0.05
        x2 = boxes[i + 1][0] - 0.05
        y = boxes[i][1] + bh / 2
        _draw_arrow(ax, (x1, y), (x2, y), C_WHITE)

    # Volume rendering step
    _draw_box(ax, (5.4, 0.3), bw, bh, "Volume\nRendering", C_RED, 10)
    _draw_arrow(ax, (9.0, 2.0), (9.0, 1.35), C_WHITE)
    ax.plot([9.0, 7.25], [1.35, 1.35], color=C_WHITE, lw=2)
    ax.annotate("", xy=(7.25, 1.3), xytext=(7.25, 1.4),
                arrowprops=dict(arrowstyle="->", color=C_WHITE, lw=2))

    _draw_box(ax, (8.0, 0.3), bw, bh, "Novel View\nImage", C_ORANGE, 10)
    _draw_arrow(ax, (7.25, 0.8), (7.95, 0.8), C_WHITE)

    # Positional encoding annotation
    ax.text(4.1, 3.2, "Positional Encoding $\\gamma(\\mathbf{x})$",
            color=C_PURPLE, fontsize=9, fontstyle="italic",
            bbox=dict(boxstyle="round,pad=0.2", facecolor=BG,
                      edgecolor=C_PURPLE, alpha=0.8))
    ax.annotate("", xy=(5.4, 2.7), xytext=(4.8, 3.15),
                arrowprops=dict(arrowstyle="->", color=C_PURPLE, lw=1.5))

    ax.set_xlim(-0.3, 10.5)
    ax.set_ylim(-0.3, 3.8)
    ax.set_aspect("equal")
    ax.set_title("NeRF Pipeline Overview",
                 color=C_WHITE, fontsize=14, fontweight="bold", pad=10)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)

    fig.tight_layout()
    fig.savefig(OUT / "nerf_overview.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  nerf_overview.png")


# ──────────────────────────────────────────────
# Fig 2: Positional Encoding Effect
# ──────────────────────────────────────────────
def fig_positional_encoding_effect():
    plt.style.use("dark_background")
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), facecolor=BG)

    t = np.linspace(-1, 1, 500)

    # Left: sin components
    ax = axes[0]
    ax.set_facecolor(BG)
    L = 5
    colors = [C_BLUE, C_GREEN, C_YELLOW, C_RED, C_PURPLE]
    for i in range(L):
        freq = 2 ** i
        ax.plot(t, np.sin(freq * np.pi * t), color=colors[i], lw=1.8,
                alpha=0.8, label=f"$\\sin(2^{i}\\pi x)$")
    ax.set_title("Sine Components", color=C_WHITE, fontsize=12, fontweight="bold")
    ax.set_xlabel("$x$", color=C_GRAY, fontsize=11)
    ax.legend(fontsize=8, facecolor=BG, edgecolor=C_GRAY, loc="upper right")
    ax.tick_params(colors=C_GRAY)
    ax.grid(True, alpha=0.1, color=C_GRAY)
    for spine in ax.spines.values():
        spine.set_color(C_GRAY)

    # Right: cosine components
    ax = axes[1]
    ax.set_facecolor(BG)
    for i in range(L):
        freq = 2 ** i
        ax.plot(t, np.cos(freq * np.pi * t), color=colors[i], lw=1.8,
                alpha=0.8, label=f"$\\cos(2^{i}\\pi x)$")
    ax.set_title("Cosine Components", color=C_WHITE, fontsize=12, fontweight="bold")
    ax.set_xlabel("$x$", color=C_GRAY, fontsize=11)
    ax.legend(fontsize=8, facecolor=BG, edgecolor=C_GRAY, loc="upper right")
    ax.tick_params(colors=C_GRAY)
    ax.grid(True, alpha=0.1, color=C_GRAY)
    for spine in ax.spines.values():
        spine.set_color(C_GRAY)

    fig.suptitle("Positional Encoding: $\\gamma(x) = [\\sin(2^k\\pi x), \\cos(2^k\\pi x)]_{k=0}^{L-1}$",
                 color=C_WHITE, fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "positional_encoding_effect.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  positional_encoding_effect.png")


# ──────────────────────────────────────────────
# Fig 3: Hierarchical Sampling
# ──────────────────────────────────────────────
def fig_hierarchical_sampling():
    plt.style.use("dark_background")
    fig, axes = plt.subplots(2, 1, figsize=(10, 6), facecolor=BG,
                             gridspec_kw={"height_ratios": [1, 1]})

    rng = np.random.default_rng(42)
    t_near, t_far = 1.0, 8.0

    # Simulated density
    t_fine = np.linspace(0, 9, 500)
    density = 1.2 * np.exp(-0.5 * ((t_fine - 5.0) / 0.8) ** 2) + \
              0.4 * np.exp(-0.5 * ((t_fine - 3.0) / 0.5) ** 2)

    # --- Coarse sampling ---
    ax = axes[0]
    ax.set_facecolor(BG)
    n_coarse = 8
    t_coarse = np.linspace(t_near, t_far, n_coarse)

    ax.fill_between(t_fine, 0, density, alpha=0.1, color=C_BLUE)
    ax.plot(t_fine, density, color=C_BLUE, lw=2, label="True density")

    for tc in t_coarse:
        ax.axvline(tc, color=C_GREEN, lw=1.5, alpha=0.6, ls="--")
        ax.plot(tc, 0, "^", color=C_GREEN, ms=10, zorder=5)
    ax.plot([], [], "^", color=C_GREEN, ms=8, label="Coarse samples (uniform)")

    ax.set_title("Stage 1: Coarse Network (Uniform Samples)",
                 color=C_WHITE, fontsize=11, fontweight="bold")
    ax.set_ylabel("Density", color=C_GRAY, fontsize=10)
    ax.legend(fontsize=9, facecolor=BG, edgecolor=C_GRAY)
    ax.set_xlim(0, 9)
    ax.set_ylim(-0.1, 1.5)
    ax.tick_params(colors=C_GRAY)
    ax.grid(True, alpha=0.1, color=C_GRAY)
    for spine in ax.spines.values():
        spine.set_color(C_GRAY)

    # --- Fine sampling ---
    ax = axes[1]
    ax.set_facecolor(BG)

    ax.fill_between(t_fine, 0, density, alpha=0.1, color=C_BLUE)
    ax.plot(t_fine, density, color=C_BLUE, lw=2, label="True density")

    # Coarse samples still shown
    for tc in t_coarse:
        ax.plot(tc, 0, "^", color=C_GREEN, ms=8, zorder=5, alpha=0.5)

    # Fine samples: concentrated around high-density regions
    # Simulate importance sampling
    n_fine = 16
    weights = 1.2 * np.exp(-0.5 * ((t_coarse - 5.0) / 0.8) ** 2) + \
              0.4 * np.exp(-0.5 * ((t_coarse - 3.0) / 0.5) ** 2)
    weights = weights / weights.sum()
    # Sample around high-weight coarse bins
    t_fine_samples = []
    for _ in range(n_fine):
        bin_idx = rng.choice(len(t_coarse), p=weights)
        offset = rng.uniform(-0.3, 0.3)
        t_fine_samples.append(np.clip(t_coarse[bin_idx] + offset, t_near, t_far))
    t_fine_samples = np.sort(t_fine_samples)

    for tf in t_fine_samples:
        ax.axvline(tf, color=C_YELLOW, lw=1, alpha=0.4, ls=":")
        ax.plot(tf, 0, "v", color=C_YELLOW, ms=8, zorder=5)

    ax.plot([], [], "^", color=C_GREEN, ms=8, label="Coarse samples")
    ax.plot([], [], "v", color=C_YELLOW, ms=8, label="Fine samples (importance)")

    ax.set_title("Stage 2: Fine Network (Importance Sampling)",
                 color=C_WHITE, fontsize=11, fontweight="bold")
    ax.set_xlabel("Distance along ray $t$", color=C_GRAY, fontsize=10)
    ax.set_ylabel("Density", color=C_GRAY, fontsize=10)
    ax.legend(fontsize=9, facecolor=BG, edgecolor=C_GRAY)
    ax.set_xlim(0, 9)
    ax.set_ylim(-0.1, 1.5)
    ax.tick_params(colors=C_GRAY)
    ax.grid(True, alpha=0.1, color=C_GRAY)
    for spine in ax.spines.values():
        spine.set_color(C_GRAY)

    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "hierarchical_sampling.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  hierarchical_sampling.png")


# ──────────────────────────────────────────────
# Fig 4: Hierarchical Weights
# ──────────────────────────────────────────────
def fig_hierarchical_weights():
    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(10, 5), facecolor=BG)
    ax.set_facecolor(BG)

    rng = np.random.default_rng(42)
    t_near, t_far = 1.0, 8.0
    n_coarse = 16
    t_coarse = np.linspace(t_near, t_far, n_coarse)

    # Simulated weights from coarse network
    weights = 1.2 * np.exp(-0.5 * ((t_coarse - 5.0) / 0.8) ** 2) + \
              0.3 * np.exp(-0.5 * ((t_coarse - 3.0) / 0.5) ** 2) + 0.05
    weights = weights / weights.sum()

    # Plot weight distribution as bars
    bar_width = (t_far - t_near) / n_coarse * 0.8
    ax.bar(t_coarse, weights, width=bar_width, color=C_BLUE, alpha=0.6,
           edgecolor=C_BLUE, label="Coarse weights $w_i$")

    # CDF for inverse transform sampling
    cdf = np.cumsum(weights)
    cdf = np.insert(cdf, 0, 0)
    t_cdf = np.insert(t_coarse, 0, t_near - bar_width)

    ax2 = ax.twinx()
    ax2.plot(t_coarse, cdf[1:], color=C_GREEN, lw=2, ls="--", label="CDF")
    ax2.set_ylabel("CDF", color=C_GREEN, fontsize=11)
    ax2.tick_params(axis="y", colors=C_GREEN)
    ax2.set_ylim(0, 1.05)

    # Fine sample positions (importance sampled)
    n_fine = 24
    fine_u = np.sort(rng.uniform(0, 1, n_fine))
    t_fine_samples = np.interp(fine_u, cdf[1:], t_coarse)
    for tf in t_fine_samples:
        ax.axvline(tf, color=C_YELLOW, lw=0.8, alpha=0.4, ls=":")
    ax.scatter(t_fine_samples, np.zeros_like(t_fine_samples) - 0.005,
               color=C_YELLOW, marker="v", s=40, zorder=5,
               label="Fine samples")

    ax.set_xlabel("Distance along ray $t$", color=C_WHITE, fontsize=12)
    ax.set_ylabel("Weight", color=C_BLUE, fontsize=12)
    ax.set_title("Coarse Weights and Importance-Sampled Fine Positions",
                 color=C_WHITE, fontsize=13, fontweight="bold")
    ax.set_xlim(0.5, 8.5)
    ax.tick_params(colors=C_GRAY)
    ax.grid(True, alpha=0.1, color=C_GRAY)
    for spine in ax.spines.values():
        spine.set_color(C_GRAY)
    for spine in ax2.spines.values():
        spine.set_color(C_GRAY)

    # Combined legend
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, fontsize=9,
              facecolor=BG, edgecolor=C_GRAY, loc="upper left")

    fig.tight_layout()
    fig.savefig(OUT / "hierarchical_weights.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  hierarchical_weights.png")


if __name__ == "__main__":
    print("Generating Chapter 13 figures...")
    fig_nerf_overview()
    fig_positional_encoding_effect()
    fig_hierarchical_sampling()
    fig_hierarchical_weights()
    print(f"Done! Saved to {OUT}")
