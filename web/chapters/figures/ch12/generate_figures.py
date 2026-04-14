"""Generate figures for Chapter 12 (Differentiable Rendering).

Usage:
    uv run python docs/textbook/figures/ch12/generate_figures.py

Output: docs/textbook/figures/ch12/*.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
import matplotlib.patches as patches
from matplotlib.patches import FancyArrowPatch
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


def _draw_box(ax, xy, w, h, text, color, fontsize=10):
    """Draw a rounded box with centered text."""
    ax.add_patch(patches.FancyBboxPatch(
        xy, w, h, boxstyle="round,pad=0.1",
        facecolor=color, alpha=0.2, edgecolor=color, lw=2))
    ax.text(xy[0] + w / 2, xy[1] + h / 2, text, color=color,
            fontsize=fontsize, ha="center", va="center", fontweight="bold")


def _draw_arrow(ax, start, end, color):
    """Draw an arrow between two points."""
    ax.annotate("", xy=end, xytext=start,
                arrowprops=dict(arrowstyle="->,head_width=0.3",
                                color=color, lw=2))


# ──────────────────────────────────────────────
# Fig 1: Forward vs Inverse Rendering
# ──────────────────────────────────────────────
def fig_forward_vs_inverse():
    plt.style.use("dark_background")
    fig, axes = plt.subplots(2, 1, figsize=(10, 6), facecolor=BG)

    for ax in axes:
        ax.set_facecolor(BG)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 2)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)

    # --- Top: Forward rendering ---
    ax = axes[0]
    ax.set_title("Forward Rendering", color=C_GREEN, fontsize=12, fontweight="bold")
    _draw_box(ax, (0.5, 0.4), 2.0, 1.2, "3D Scene\nParams\n(mesh, tex)", C_GREEN, 9)
    _draw_box(ax, (4.0, 0.4), 2.0, 1.2, "Renderer\n$f(\\theta)$", C_BLUE, 10)
    _draw_box(ax, (7.5, 0.4), 2.0, 1.2, "2D Image", C_YELLOW, 10)
    _draw_arrow(ax, (2.6, 1.0), (3.9, 1.0), C_WHITE)
    _draw_arrow(ax, (6.1, 1.0), (7.4, 1.0), C_WHITE)

    # --- Bottom: Inverse rendering ---
    ax = axes[1]
    ax.set_title("Inverse (Differentiable) Rendering", color=C_RED, fontsize=12, fontweight="bold")
    _draw_box(ax, (0.5, 0.4), 2.0, 1.2, "Target\nImage", C_YELLOW, 10)
    _draw_box(ax, (4.0, 0.4), 2.0, 1.2, "Loss +\n$\\nabla_{\\theta}$", C_RED, 10)
    _draw_box(ax, (7.5, 0.4), 2.0, 1.2, "3D Scene\nParams\n(optimized)", C_GREEN, 9)
    _draw_arrow(ax, (2.6, 1.0), (3.9, 1.0), C_WHITE)
    _draw_arrow(ax, (6.1, 1.0), (7.4, 1.0), C_WHITE)
    # Feedback loop arrow
    ax.annotate("", xy=(8.5, 0.35), xytext=(8.5, -0.1),
                arrowprops=dict(arrowstyle="->", color=C_PURPLE, lw=1.5,
                                connectionstyle="arc3,rad=0"))
    ax.text(9.2, 0.0, "iterate", color=C_PURPLE, fontsize=9, fontstyle="italic")

    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "forward_vs_inverse.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  forward_vs_inverse.png")


# ──────────────────────────────────────────────
# Fig 2: Hard vs Soft Edge
# ──────────────────────────────────────────────
def fig_hard_vs_soft_edge():
    plt.style.use("dark_background")
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), facecolor=BG)

    x = np.linspace(-5, 5, 500)

    # Hard edge (step function)
    ax = axes[0]
    ax.set_facecolor(BG)
    hard = np.where(x >= 0, 1.0, 0.0)
    ax.plot(x, hard, color=C_RED, lw=3)
    ax.set_title("Hard Edge (Step)", color=C_WHITE, fontsize=12, fontweight="bold")
    ax.set_xlabel("$x$", color=C_GRAY, fontsize=11)
    ax.set_ylabel("Coverage", color=C_GRAY, fontsize=11)
    ax.text(1.5, 0.5, "$\\frac{\\partial}{\\partial x} = 0$\n(almost everywhere)",
            color=C_RED, fontsize=10, ha="center",
            bbox=dict(boxstyle="round,pad=0.3", facecolor=BG, edgecolor=C_RED, alpha=0.8))
    ax.set_ylim(-0.15, 1.15)
    ax.tick_params(colors=C_GRAY)
    ax.grid(True, alpha=0.1, color=C_GRAY)
    for spine in ax.spines.values():
        spine.set_color(C_GRAY)

    # Soft edge (sigmoid)
    ax = axes[1]
    ax.set_facecolor(BG)
    for sigma_val, c, lbl in [(0.5, C_BLUE, "$\\sigma=0.5$"),
                               (1.0, C_GREEN, "$\\sigma=1.0$"),
                               (2.0, C_YELLOW, "$\\sigma=2.0$")]:
        soft = 1.0 / (1.0 + np.exp(-sigma_val * x))
        ax.plot(x, soft, color=c, lw=2.5, label=lbl)
    ax.set_title("Soft Edge (Sigmoid)", color=C_WHITE, fontsize=12, fontweight="bold")
    ax.set_xlabel("$x$", color=C_GRAY, fontsize=11)
    ax.set_ylabel("Coverage", color=C_GRAY, fontsize=11)
    ax.text(2.0, 0.3, "$\\frac{\\partial}{\\partial x} \\neq 0$\n(differentiable)",
            color=C_GREEN, fontsize=10, ha="center",
            bbox=dict(boxstyle="round,pad=0.3", facecolor=BG, edgecolor=C_GREEN, alpha=0.8))
    ax.legend(fontsize=9, facecolor=BG, edgecolor=C_GRAY, loc="upper left")
    ax.set_ylim(-0.15, 1.15)
    ax.tick_params(colors=C_GRAY)
    ax.grid(True, alpha=0.1, color=C_GRAY)
    for spine in ax.spines.values():
        spine.set_color(C_GRAY)

    fig.suptitle("Hard vs Soft Rasterization Edges", color=C_WHITE,
                 fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "hard_vs_soft_edge.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  hard_vs_soft_edge.png")


# ──────────────────────────────────────────────
# Fig 3: Gradient Flow
# ──────────────────────────────────────────────
def fig_gradient_flow():
    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(10, 5), facecolor=BG)
    ax.set_facecolor(BG)

    # Pipeline boxes
    boxes = [
        (0.3, 1.0, "Scene\nParams $\\theta$", C_GREEN),
        (2.5, 1.0, "Diff.\nRenderer", C_BLUE),
        (4.7, 1.0, "Rendered\nImage $\\hat{I}$", C_YELLOW),
        (6.9, 1.0, "Loss\n$\\mathcal{L}$", C_RED),
    ]
    bw, bh = 1.6, 1.2
    for bx, by, txt, c in boxes:
        _draw_box(ax, (bx, by), bw, bh, txt, c, 10)

    # Forward arrows (top)
    for i in range(len(boxes) - 1):
        x1 = boxes[i][0] + bw + 0.05
        x2 = boxes[i + 1][0] - 0.05
        y = boxes[i][1] + bh * 0.65
        _draw_arrow(ax, (x1, y), (x2, y), C_WHITE)

    ax.text(5.0, 2.35, "Forward pass", color=C_WHITE, fontsize=10,
            ha="center", fontstyle="italic")

    # Backward arrows (bottom) -- gradient flow
    for i in range(len(boxes) - 1, 0, -1):
        x1 = boxes[i][0] - 0.05
        x2 = boxes[i - 1][0] + bw + 0.05
        y = boxes[i][1] + bh * 0.3
        _draw_arrow(ax, (x1, y), (x2, y), C_PURPLE)

    ax.text(5.0, 0.75, "Backward pass: $\\nabla_{\\theta} \\mathcal{L}$",
            color=C_PURPLE, fontsize=10, ha="center", fontstyle="italic")

    # Update arrow
    ax.annotate("", xy=(1.1, 0.9), xytext=(1.1, 0.4),
                arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=2,
                                connectionstyle="arc3,rad=0"))
    ax.text(1.1, 0.25, "$\\theta \\leftarrow \\theta - \\eta \\nabla_{\\theta}\\mathcal{L}$",
            color=C_GREEN, fontsize=10, ha="center", fontweight="bold")

    ax.set_xlim(-0.2, 9.5)
    ax.set_ylim(-0.1, 2.8)
    ax.set_aspect("equal")
    ax.set_title("Gradient Flow Through Differentiable Renderer",
                 color=C_WHITE, fontsize=13, fontweight="bold", pad=10)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)

    fig.tight_layout()
    fig.savefig(OUT / "gradient_flow.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  gradient_flow.png")


if __name__ == "__main__":
    print("Generating Chapter 12 figures...")
    fig_forward_vs_inverse()
    fig_hard_vs_soft_edge()
    fig_gradient_flow()
    print(f"Done! Saved to {OUT}")
