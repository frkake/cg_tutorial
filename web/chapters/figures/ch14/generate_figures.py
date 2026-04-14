"""Generate figures for Chapter 14 (3D Gaussian Splatting).

Usage:
    uv run python docs/textbook/figures/ch14/generate_figures.py

Output: docs/textbook/figures/ch14/*.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
import matplotlib.patches as patches
from matplotlib.patches import Ellipse
import numpy as np
from math import factorial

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
# Fig 1: NeRF vs 3DGS
# ──────────────────────────────────────────────
def fig_nerf_vs_3dgs():
    plt.style.use("dark_background")
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), facecolor=BG)

    # --- Left: NeRF (implicit MLP) ---
    ax = axes[0]
    ax.set_facecolor(BG)
    ax.set_title("NeRF (Implicit / MLP)", color=C_BLUE, fontsize=12, fontweight="bold")

    # MLP box
    _draw_box(ax, (2.5, 3.0), 3.0, 1.5, "MLP $F_\\Theta$\n(weights)", C_BLUE, 11)

    # Input arrow
    ax.text(1.0, 3.75, "$(\\mathbf{x}, \\mathbf{d})$", color=C_GREEN, fontsize=11,
            ha="center", fontweight="bold")
    _draw_arrow(ax, (1.5, 3.75), (2.4, 3.75), C_GREEN)

    # Output arrow
    ax.text(7.0, 3.75, "$(\\sigma, \\mathbf{c})$", color=C_YELLOW, fontsize=11,
            ha="center", fontweight="bold")
    _draw_arrow(ax, (5.6, 3.75), (6.3, 3.75), C_YELLOW)

    # Ray marching illustration
    ax.annotate("", xy=(7.0, 1.5), xytext=(1.0, 1.5),
                arrowprops=dict(arrowstyle="->", color=C_WHITE, lw=1.5))
    t_samples = np.linspace(1.5, 6.5, 10)
    for ts in t_samples:
        ax.plot(ts, 1.5, "o", color=C_RED, ms=5, alpha=0.7)
    ax.text(4.0, 0.8, "Query many points\n(slow per-pixel)", color=C_GRAY,
            fontsize=9, ha="center", fontstyle="italic")

    ax.set_xlim(0, 8)
    ax.set_ylim(0, 5.5)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)

    # --- Right: 3DGS (explicit Gaussians) ---
    ax = axes[1]
    ax.set_facecolor(BG)
    ax.set_title("3DGS (Explicit / Point-based)", color=C_GREEN,
                 fontsize=12, fontweight="bold")

    # Draw scattered Gaussians as ellipses
    rng = np.random.default_rng(42)
    n_gauss = 15
    for _ in range(n_gauss):
        cx = rng.uniform(1.5, 6.5)
        cy = rng.uniform(2.0, 5.0)
        w = rng.uniform(0.3, 1.0)
        h = rng.uniform(0.3, 1.0)
        angle = rng.uniform(0, 180)
        color = [C_RED, C_GREEN, C_BLUE, C_YELLOW, C_PURPLE][rng.integers(5)]
        ell = Ellipse((cx, cy), w, h, angle=angle,
                      facecolor=color, alpha=0.25, edgecolor=color, lw=1)
        ax.add_patch(ell)
        ax.plot(cx, cy, ".", color=color, ms=4)

    ax.text(4.0, 1.2, "Explicit Gaussians\n(fast rasterization)",
            color=C_GRAY, fontsize=9, ha="center", fontstyle="italic")

    # Properties annotation
    ax.text(4.0, 0.5, "$\\{\\mu, \\Sigma, \\alpha, SH\\}$ per Gaussian",
            color=C_WHITE, fontsize=9, ha="center",
            bbox=dict(boxstyle="round,pad=0.2", facecolor=BG,
                      edgecolor=C_GRAY, alpha=0.8))

    ax.set_xlim(0, 8)
    ax.set_ylim(0, 5.5)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)

    fig.suptitle("NeRF vs 3D Gaussian Splatting", color=C_WHITE,
                 fontsize=14, fontweight="bold", y=1.01)
    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "nerf_vs_3dgs.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  nerf_vs_3dgs.png")


# ──────────────────────────────────────────────
# Fig 2: Isotropic vs Anisotropic Gaussian
# ──────────────────────────────────────────────
def fig_isotropic_vs_anisotropic():
    plt.style.use("dark_background")
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), facecolor=BG)

    x = np.linspace(-3, 3, 300)
    y = np.linspace(-3, 3, 300)
    X, Y = np.meshgrid(x, y)

    # Isotropic
    ax = axes[0]
    ax.set_facecolor(BG)
    sigma = 1.0
    Z = np.exp(-0.5 * (X ** 2 + Y ** 2) / sigma ** 2)
    ax.contourf(X, Y, Z, levels=20, cmap="Blues", alpha=0.7)
    ax.contour(X, Y, Z, levels=[0.1, 0.3, 0.5, 0.7, 0.9],
               colors=[C_BLUE], linewidths=1.5, alpha=0.8)
    ax.set_title("Isotropic ($\\Sigma = \\sigma^2 I$)",
                 color=C_WHITE, fontsize=12, fontweight="bold")
    ax.set_aspect("equal")
    ax.set_xlabel("x", color=C_GRAY)
    ax.set_ylabel("y", color=C_GRAY)
    ax.tick_params(colors=C_GRAY)
    for spine in ax.spines.values():
        spine.set_color(C_GRAY)

    # Anisotropic
    ax = axes[1]
    ax.set_facecolor(BG)
    # Rotated covariance
    angle = np.radians(30)
    a, b = 2.0, 0.5
    cos_a, sin_a = np.cos(angle), np.sin(angle)
    Xr = cos_a * X + sin_a * Y
    Yr = -sin_a * X + cos_a * Y
    Z = np.exp(-0.5 * (Xr ** 2 / a ** 2 + Yr ** 2 / b ** 2))
    ax.contourf(X, Y, Z, levels=20, cmap="Greens", alpha=0.7)
    ax.contour(X, Y, Z, levels=[0.1, 0.3, 0.5, 0.7, 0.9],
               colors=[C_GREEN], linewidths=1.5, alpha=0.8)

    # Show rotation arrow
    ax.annotate("", xy=(1.5 * np.cos(angle), 1.5 * np.sin(angle)),
                xytext=(0, 0),
                arrowprops=dict(arrowstyle="->", color=C_YELLOW, lw=2))
    ax.text(1.8 * np.cos(angle), 1.8 * np.sin(angle), "$R$",
            color=C_YELLOW, fontsize=12, fontweight="bold")

    ax.set_title("Anisotropic ($\\Sigma = R S^2 R^T$)",
                 color=C_WHITE, fontsize=12, fontweight="bold")
    ax.set_aspect("equal")
    ax.set_xlabel("x", color=C_GRAY)
    ax.set_ylabel("y", color=C_GRAY)
    ax.tick_params(colors=C_GRAY)
    for spine in ax.spines.values():
        spine.set_color(C_GRAY)

    fig.suptitle("Isotropic vs Anisotropic Gaussian", color=C_WHITE,
                 fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "isotropic_vs_anisotropic.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  isotropic_vs_anisotropic.png")


# ──────────────────────────────────────────────
# Fig 3: 3D to 2D Projection
# ──────────────────────────────────────────────
def fig_3d_to_2d_projection():
    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(10, 6), facecolor=BG)
    ax.set_facecolor(BG)

    # 3D Gaussian (represented as ellipse on the left)
    ell_3d = Ellipse((2.0, 3.5), 2.5, 1.5, angle=25,
                     facecolor=C_BLUE, alpha=0.3, edgecolor=C_BLUE, lw=2)
    ax.add_patch(ell_3d)
    ax.text(2.0, 3.5, "3D\nGaussian", color=C_WHITE, fontsize=10,
            ha="center", va="center", fontweight="bold")
    ax.text(2.0, 5.3, "$\\mathcal{G}(\\mu_{3D}, \\Sigma_{3D})$",
            color=C_BLUE, fontsize=11, ha="center")

    # Arrow for projection
    _draw_arrow(ax, (3.5, 3.5), (5.5, 3.5), C_YELLOW)
    ax.text(4.5, 4.0, "Projection\n$J W$", color=C_YELLOW, fontsize=10,
            ha="center", fontweight="bold")
    ax.text(4.5, 2.5, "$\\Sigma_{2D} = J W \\Sigma_{3D} W^T J^T$",
            color=C_YELLOW, fontsize=9, ha="center",
            bbox=dict(boxstyle="round,pad=0.2", facecolor=BG,
                      edgecolor=C_YELLOW, alpha=0.8))

    # 2D Gaussian (on the right, representing image plane)
    # Image plane border
    ax.add_patch(patches.Rectangle((5.8, 1.5), 3.5, 4.0,
                                   facecolor=C_GRAY, alpha=0.05,
                                   edgecolor=C_GRAY, lw=1.5, ls="--"))
    ax.text(7.55, 5.7, "Image Plane", color=C_GRAY, fontsize=10,
            ha="center", fontstyle="italic")

    ell_2d = Ellipse((7.55, 3.5), 2.0, 1.0, angle=15,
                     facecolor=C_GREEN, alpha=0.3, edgecolor=C_GREEN, lw=2)
    ax.add_patch(ell_2d)
    ax.text(7.55, 3.5, "2D\nSplat", color=C_WHITE, fontsize=10,
            ha="center", va="center", fontweight="bold")
    ax.text(7.55, 1.0, "$\\mathcal{G}(\\mu_{2D}, \\Sigma_{2D})$",
            color=C_GREEN, fontsize=11, ha="center")

    # Camera annotation
    ax.text(4.5, 1.0, "$J$: Jacobian of projection\n$W$: World-to-camera transform",
            color=C_GRAY, fontsize=9, ha="center",
            bbox=dict(boxstyle="round,pad=0.3", facecolor=BG,
                      edgecolor=C_GRAY, alpha=0.8))

    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.5)
    ax.set_aspect("equal")
    ax.set_title("3D Gaussian to 2D Splat Projection (EWA Splatting)",
                 color=C_WHITE, fontsize=13, fontweight="bold", pad=10)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)

    fig.tight_layout()
    fig.savefig(OUT / "3d_to_2d_projection.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  3d_to_2d_projection.png")


# ──────────────────────────────────────────────
# Fig 4: Spherical Harmonics Visualization
# ──────────────────────────────────────────────
def fig_sh_degrees():
    plt.style.use("dark_background")
    fig, axes = plt.subplots(4, 7, figsize=(10, 6), facecolor=BG,
                             subplot_kw={"projection": "polar"})

    max_l = 3
    theta = np.linspace(0, 2 * np.pi, 200)
    phi_val = np.pi / 2  # equatorial slice

    colors_per_l = [C_BLUE, C_GREEN, C_YELLOW, C_RED]

    for l_deg in range(max_l + 1):
        for m_idx, m_ord in enumerate(range(-l_deg, l_deg + 1)):
            col = m_idx + (3 - l_deg)  # center in the grid
            ax = axes[l_deg, col]
            ax.set_facecolor(BG)

            # Compute real spherical harmonic on equatorial circle
            # Manual associated Legendre + trig for the equatorial slice
            cos_phi = np.cos(phi_val)  # cos(pi/2) = 0
            # P_l^|m|(cos(pi/2)) values (precomputed for l=0..3)
            _plm = {
                (0, 0): 1.0,
                (1, 0): 0.0, (1, 1): 1.0,
                (2, 0): -0.5, (2, 1): 0.0, (2, 2): 3.0,
                (3, 0): 0.0, (3, 1): 1.5, (3, 2): 0.0, (3, 3): 15.0,
            }
            plm_val = _plm.get((l_deg, abs(m_ord)), 0.0)
            norm = np.sqrt((2 * l_deg + 1) / (4 * np.pi) *
                           factorial(l_deg - abs(m_ord)) /
                           factorial(l_deg + abs(m_ord)))
            if m_ord > 0:
                val = np.sqrt(2) * norm * plm_val * np.cos(m_ord * theta)
            elif m_ord < 0:
                val = np.sqrt(2) * norm * plm_val * np.sin(abs(m_ord) * theta)
            else:
                val = norm * plm_val * np.ones_like(theta)

            r = np.abs(val)
            color_pos = colors_per_l[l_deg]

            ax.fill_between(theta, 0, r, where=(val >= 0),
                            alpha=0.4, color=color_pos)
            ax.fill_between(theta, 0, r, where=(val < 0),
                            alpha=0.4, color=C_RED if l_deg != 3 else C_PURPLE)
            ax.plot(theta, r, color=color_pos, lw=1.2)
            ax.set_title(f"$Y_{l_deg}^{{{m_ord}}}$", color=C_WHITE,
                         fontsize=8, pad=2)
            ax.set_xticks([])
            ax.set_yticks([])
            ax.spines["polar"].set_color(C_GRAY)
            ax.spines["polar"].set_linewidth(0.5)

        # Hide unused axes in this row
        for col in range(7):
            if col < (3 - l_deg) or col > (3 + l_deg):
                axes[l_deg, col].set_visible(False)

    fig.suptitle("Spherical Harmonics (Degree 0-3, Equatorial Slice)",
                 color=C_WHITE, fontsize=13, fontweight="bold", y=1.01)
    fig.tight_layout(pad=0.5)
    fig.savefig(OUT / "sh_degrees.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  sh_degrees.png")


# ──────────────────────────────────────────────
# Fig 5: Densification (Clone / Split / Prune)
# ──────────────────────────────────────────────
def fig_densification():
    plt.style.use("dark_background")
    fig, axes = plt.subplots(1, 3, figsize=(10, 4), facecolor=BG)

    for ax in axes:
        ax.set_facecolor(BG)
        ax.set_xlim(0, 6)
        ax.set_ylim(0, 5)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)

    # --- Clone ---
    ax = axes[0]
    ax.set_title("Clone", color=C_GREEN, fontsize=13, fontweight="bold")
    ax.text(3.0, 4.5, "Under-reconstruction\n(small Gaussian, large grad)",
            color=C_GRAY, fontsize=8, ha="center", fontstyle="italic")

    # Original small Gaussian
    ell_orig = Ellipse((2.0, 2.5), 1.0, 0.8, angle=0,
                       facecolor=C_BLUE, alpha=0.3, edgecolor=C_BLUE, lw=2)
    ax.add_patch(ell_orig)
    ax.text(2.0, 2.5, "G", color=C_WHITE, fontsize=10, ha="center", va="center")

    # Arrow
    ax.annotate("", xy=(4.0, 2.5), xytext=(3.0, 2.5),
                arrowprops=dict(arrowstyle="->", color=C_WHITE, lw=2))

    # Cloned (two same-size Gaussians)
    ell_c1 = Ellipse((4.5, 3.0), 1.0, 0.8, angle=0,
                     facecolor=C_GREEN, alpha=0.3, edgecolor=C_GREEN, lw=2)
    ell_c2 = Ellipse((5.0, 2.0), 1.0, 0.8, angle=0,
                     facecolor=C_GREEN, alpha=0.3, edgecolor=C_GREEN, lw=2)
    ax.add_patch(ell_c1)
    ax.add_patch(ell_c2)
    ax.text(4.5, 3.0, "G", color=C_WHITE, fontsize=9, ha="center", va="center")
    ax.text(5.0, 2.0, "G'", color=C_WHITE, fontsize=9, ha="center", va="center")

    # --- Split ---
    ax = axes[1]
    ax.set_title("Split", color=C_YELLOW, fontsize=13, fontweight="bold")
    ax.text(3.0, 4.5, "Over-reconstruction\n(large Gaussian, large grad)",
            color=C_GRAY, fontsize=8, ha="center", fontstyle="italic")

    # Original large Gaussian
    ell_orig = Ellipse((1.8, 2.5), 2.5, 1.8, angle=15,
                       facecolor=C_BLUE, alpha=0.3, edgecolor=C_BLUE, lw=2)
    ax.add_patch(ell_orig)
    ax.text(1.8, 2.5, "G", color=C_WHITE, fontsize=10, ha="center", va="center")

    # Arrow
    ax.annotate("", xy=(4.0, 2.5), xytext=(3.3, 2.5),
                arrowprops=dict(arrowstyle="->", color=C_WHITE, lw=2))

    # Split (two smaller Gaussians)
    ell_s1 = Ellipse((4.3, 3.2), 1.2, 0.9, angle=15,
                     facecolor=C_YELLOW, alpha=0.3, edgecolor=C_YELLOW, lw=2)
    ell_s2 = Ellipse((5.0, 1.8), 1.2, 0.9, angle=15,
                     facecolor=C_YELLOW, alpha=0.3, edgecolor=C_YELLOW, lw=2)
    ax.add_patch(ell_s1)
    ax.add_patch(ell_s2)
    ax.text(4.3, 3.2, "G1", color=C_WHITE, fontsize=9, ha="center", va="center")
    ax.text(5.0, 1.8, "G2", color=C_WHITE, fontsize=9, ha="center", va="center")

    # --- Prune ---
    ax = axes[2]
    ax.set_title("Prune", color=C_RED, fontsize=13, fontweight="bold")
    ax.text(3.0, 4.5, "Low opacity or\ntoo large Gaussian",
            color=C_GRAY, fontsize=8, ha="center", fontstyle="italic")

    # Gaussian that will be removed
    ell_prune = Ellipse((2.0, 2.5), 1.5, 1.2, angle=0,
                        facecolor=C_RED, alpha=0.15, edgecolor=C_RED,
                        lw=2, ls="--")
    ax.add_patch(ell_prune)
    ax.text(2.0, 2.5, "G", color=C_RED, fontsize=10, ha="center",
            va="center", alpha=0.5)

    # Arrow
    ax.annotate("", xy=(4.0, 2.5), xytext=(3.2, 2.5),
                arrowprops=dict(arrowstyle="->", color=C_WHITE, lw=2))

    # X mark
    ax.text(4.8, 2.5, "X", color=C_RED, fontsize=28, ha="center",
            va="center", fontweight="bold")
    ax.text(4.8, 1.5, "Removed", color=C_RED, fontsize=9, ha="center",
            fontstyle="italic")

    fig.suptitle("Adaptive Density Control: Clone / Split / Prune",
                 color=C_WHITE, fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout(pad=1.0)
    fig.savefig(OUT / "densification.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  densification.png")


if __name__ == "__main__":
    print("Generating Chapter 14 figures...")
    fig_nerf_vs_3dgs()
    fig_isotropic_vs_anisotropic()
    fig_3d_to_2d_projection()
    fig_sh_degrees()
    fig_densification()
    print(f"Done! Saved to {OUT}")
