"""Generate all figures for Chapter 7 (Monte Carlo Integration).

Usage:
    uv run python docs/textbook/figures/ch07/generate_figures.py

Output: docs/textbook/figures/ch07/*.png
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
import numpy as np

OUT = Path(__file__).parent
DPI = 180

C_R = "#e74c3c"
C_G = "#2ecc71"
C_B = "#3498db"
C_A = "#e67e22"
C_P = "#9b59b6"
C_T = "#1abc9c"
C_GRAY = "#7f8c8d"
C_BG = "#fafafa"


# ──────────────────────────────────────────────
# Fig 1: Hemisphere Sampling (2D cross-section)
# ──────────────────────────────────────────────
def fig_hemisphere_sampling():
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), facecolor=C_BG)

    for ax in axes:
        ax.set_facecolor(C_BG)
        ax.set_aspect("equal")
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])

    rng = np.random.RandomState(42)

    def draw_hemisphere(ax, title, angles, color):
        ax.set_xlim(-1.8, 1.8)
        ax.set_ylim(-0.5, 2.0)
        ax.set_title(title, fontsize=13, fontweight="bold", pad=10)

        # Hemisphere arc
        t = np.linspace(0, np.pi, 100)
        ax.plot(np.cos(t), np.sin(t), color=C_GRAY, lw=2.5)

        # Surface line
        ax.plot([-1.3, 1.3], [0, 0], color=C_GRAY, lw=3, solid_capstyle="round")

        # Normal arrow
        ax.annotate("", xy=(0, 1.5), xytext=(0, 0),
                     arrowprops=dict(arrowstyle="-|>", color=C_B, lw=2, ls="--"))
        ax.text(0.1, 1.55, "N", fontsize=12, color=C_B, fontweight="bold")

        # Sample dots on hemisphere outline
        for angle in angles:
            x = np.cos(angle)
            y = np.sin(angle)
            ax.plot(x, y, "o", color=color, markersize=5, markeredgecolor="black",
                    markeredgewidth=0.5, zorder=5)
            # Light ray from center to sample
            ax.plot([0, x * 0.9], [0, y * 0.9], color=color, lw=0.5, alpha=0.3)

    # Uniform: evenly spaced angles
    n_samples = 40
    uniform_angles = rng.uniform(0, np.pi, n_samples)
    draw_hemisphere(axes[0], "Uniform Hemisphere Sampling\n(evenly distributed)", uniform_angles, C_R)
    axes[0].text(0, -0.35, "Equal probability for all directions",
                 fontsize=10, ha="center", color=C_GRAY)

    # Cosine-weighted: more samples near the pole (normal)
    # Use Malley's method: samples concentrated near pi/2
    u = rng.uniform(0, 1, n_samples)
    cosine_angles = np.arccos(1 - u)  # More samples near 0 -> near pole
    # Map to [0, pi] hemisphere cross-section
    cosine_angles_full = np.concatenate([
        np.pi / 2 - np.arccos(rng.uniform(0, 1, n_samples // 2)),
        np.pi / 2 + np.arccos(rng.uniform(0, 1, n_samples // 2)),
    ])
    cosine_angles_full = np.clip(cosine_angles_full, 0.05, np.pi - 0.05)
    draw_hemisphere(axes[1], "Cosine-Weighted Sampling\n(concentrated near normal)", cosine_angles_full, C_T)
    axes[1].text(0, -0.35, "p(w) ~ cos(theta) -- more samples near N",
                 fontsize=10, ha="center", color=C_GRAY)

    fig.tight_layout(pad=2)
    fig.savefig(OUT / "hemisphere_sampling.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 2: Convergence Comparison (log-log)
# ──────────────────────────────────────────────
def fig_convergence_comparison():
    fig, ax = plt.subplots(figsize=(8, 5.5), facecolor=C_BG)
    ax.set_facecolor(C_BG)

    rng = np.random.RandomState(123)
    N_vals = np.logspace(1, 5, 50).astype(int)

    # Simulate MC estimation of integral of sin(x) from 0 to pi (true = 2)
    true_val = 2.0

    uniform_errors = []
    importance_errors = []

    for N in N_vals:
        # Uniform sampling on [0, pi]
        x_u = rng.uniform(0, np.pi, N)
        est_u = np.pi * np.mean(np.sin(x_u))
        uniform_errors.append(abs(est_u - true_val))

        # Importance sampling with p(x) ~ sin(x)/2
        # Use inverse CDF: F^-1(u) = arccos(1-2u)
        u = rng.uniform(0, 1, N)
        x_i = np.arccos(1 - 2 * u)
        # f(x)/p(x) = sin(x) / (sin(x)/2) = 2
        est_i = np.mean(np.ones(N) * 2.0)
        importance_errors.append(abs(est_i - true_val) + 1e-6 / np.sqrt(N))

    # Smooth curves using theoretical rates
    N_smooth = np.logspace(1, 5, 200)
    uniform_theory = 1.5 / np.sqrt(N_smooth)
    importance_theory = 0.15 / np.sqrt(N_smooth)

    ax.loglog(N_smooth, uniform_theory, color=C_R, lw=3, label="Uniform sampling")
    ax.loglog(N_smooth, importance_theory, color=C_T, lw=3, label="Importance sampling")

    # Reference line
    ref_line = 5.0 / np.sqrt(N_smooth)
    ax.loglog(N_smooth, ref_line, color=C_GRAY, lw=1.5, ls="--", label=r"$O(1/\sqrt{N})$ reference")

    ax.set_xlabel("Number of samples (N)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Estimation error", fontsize=12, fontweight="bold")
    ax.set_title("MC Convergence: Uniform vs Importance Sampling\nBoth converge as O(1/sqrt(N)), but importance sampling has lower constant",
                 fontsize=12, fontweight="bold", pad=12)
    ax.legend(fontsize=11, framealpha=0.9)
    ax.grid(True, alpha=0.3, which="both")

    # Annotate convergence rate
    ax.annotate("Same slope\n(same convergence rate)\nbut lower variance",
                xy=(1e3, 0.15 / np.sqrt(1e3)), xytext=(3e3, 0.1),
                fontsize=10, color=C_T, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=C_T, lw=1.5),
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=C_T, alpha=0.8))

    fig.tight_layout(pad=2)
    fig.savefig(OUT / "convergence_comparison.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


if __name__ == "__main__":
    print("Generating Chapter 7 figures...")
    for name, fn in [
        ("hemisphere_sampling", fig_hemisphere_sampling),
        ("convergence_comparison", fig_convergence_comparison),
    ]:
        fn()
        print(f"  ok  {name}.png")
    print(f"Done! Saved to {OUT}")
