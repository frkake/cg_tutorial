"""Generate all figures for Chapter 6 (Whitted Ray Tracing).

Usage:
    uv run python docs/textbook/figures/ch06/generate_figures.py

Output: docs/textbook/figures/ch06/*.png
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
# Fig 1: Whitted Ray Tracing Tree
# ──────────────────────────────────────────────
def fig_ray_tree():
    fig, ax = plt.subplots(figsize=(12, 7), facecolor=C_BG)
    ax.set_facecolor(C_BG)
    ax.set_xlim(-0.5, 10.5)
    ax.set_ylim(-0.5, 7.5)
    ax.set_aspect("equal")
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    # Tree layout positions (x, y)
    # Level 0: Eye -> Primary hit
    # Level 1: Reflect, Refract
    # Level 2: Each splits again + shadow rays

    def node(x, y, label, color, size=0.35):
        circle = plt.Circle((x, y), size, facecolor=color, edgecolor="black",
                             lw=1.5, alpha=0.85, zorder=5)
        ax.add_patch(circle)
        ax.text(x, y, label, ha="center", va="center", fontsize=8,
                fontweight="bold", color="white", zorder=6)

    def edge(x1, y1, x2, y2, color, label="", lw=2):
        ax.annotate("", xy=(x2, y2 + 0.35), xytext=(x1, y1 - 0.35),
                     arrowprops=dict(arrowstyle="-|>", color=color, lw=lw))
        if label:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(mx + 0.15, my, label, fontsize=8, color=color, fontweight="bold")

    def shadow_ray(x, y, color=C_A):
        ax.annotate("", xy=(x + 1.0, y + 0.6), xytext=(x + 0.3, y + 0.1),
                     arrowprops=dict(arrowstyle="-|>", color=color, lw=1.5, ls="--"))
        ax.text(x + 1.1, y + 0.65, "shadow", fontsize=7, color=color)

    # Eye
    ax.text(5, 7.2, "Eye", fontsize=12, ha="center", fontweight="bold", color=C_GRAY)
    ax.annotate("", xy=(5, 6.35), xytext=(5, 7.0),
                 arrowprops=dict(arrowstyle="-|>", color=C_GRAY, lw=2.5))

    # Level 0: Primary hit
    node(5, 6, "Hit 0", C_B)
    shadow_ray(5, 6)

    # Level 1
    edge(5, 6, 3, 4, C_R, "reflect")
    edge(5, 6, 7, 4, C_T, "refract")

    node(3, 4, "Hit 1R", C_R)
    node(7, 4, "Hit 1T", C_T)
    shadow_ray(3, 4)
    shadow_ray(7, 4)

    # Level 2 from reflection
    edge(3, 4, 1.5, 2, C_R, "reflect")
    edge(3, 4, 4.5, 2, C_T, "refract")

    node(1.5, 2, "Hit 2R", C_R)
    node(4.5, 2, "Hit 2T", C_T)
    shadow_ray(1.5, 2)
    shadow_ray(4.5, 2)

    # Level 2 from refraction
    edge(7, 4, 5.8, 2, C_R, "reflect")
    edge(7, 4, 8.5, 2, C_T, "refract")

    node(5.8, 2, "Hit 2R", C_R)
    node(8.5, 2, "Hit 2T", C_T)
    shadow_ray(5.8, 2)
    shadow_ray(8.5, 2)

    # Depth labels
    for depth, y_pos in [(0, 6), (1, 4), (2, 2)]:
        ax.text(-0.3, y_pos, f"depth {depth}", fontsize=9, color=C_GRAY,
                ha="right", va="center", fontstyle="italic")

    ax.set_title("Whitted Ray Tracing Tree\nPrimary ray splits into reflection + refraction at each surface",
                 fontsize=13, fontweight="bold", pad=14)

    # Legend
    legend_items = [
        (C_R, "Reflection ray"),
        (C_T, "Refraction ray"),
        (C_A, "Shadow ray (dashed)"),
    ]
    for i, (c, lbl) in enumerate(legend_items):
        ax.plot([], [], color=c, lw=2, label=lbl,
                ls="--" if c == C_A else "-")
    ax.legend(loc="lower right", fontsize=10, framealpha=0.9)

    fig.tight_layout()
    fig.savefig(OUT / "ray_tree.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 2: Reflection and Refraction
# ──────────────────────────────────────────────
def fig_reflection_refraction():
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), facecolor=C_BG)

    for ax in axes:
        ax.set_facecolor(C_BG)
        ax.set_aspect("equal")
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])

    # --- Left: Reflection ---
    ax = axes[0]
    ax.set_xlim(-2.5, 2.5)
    ax.set_ylim(-1.0, 3.5)
    ax.set_title("Reflection", fontsize=13, fontweight="bold", pad=10)

    # Surface
    ax.plot([-2.2, 2.2], [0, 0], color=C_GRAY, lw=3, solid_capstyle="round")
    ax.fill_between([-2.2, 2.2], -0.8, 0, color=C_GRAY, alpha=0.1)
    ax.text(1.8, -0.5, "surface", fontsize=9, color=C_GRAY)

    # Normal
    ax.annotate("", xy=(0, 2.5), xytext=(0, 0),
                 arrowprops=dict(arrowstyle="-|>", color=C_B, lw=2.5))
    ax.text(0.15, 2.6, "N", fontsize=14, color=C_B, fontweight="bold")

    # Incident ray
    theta_i = np.radians(40)
    ix, iy = -np.sin(theta_i) * 2.2, np.cos(theta_i) * 2.2
    ax.annotate("", xy=(0, 0), xytext=(ix, iy),
                 arrowprops=dict(arrowstyle="-|>", color=C_R, lw=2.5))
    ax.text(ix - 0.3, iy + 0.05, "I (incident)", fontsize=10, color=C_R, fontweight="bold")

    # Reflected ray
    rx, ry = np.sin(theta_i) * 2.2, np.cos(theta_i) * 2.2
    ax.annotate("", xy=(rx, ry), xytext=(0, 0),
                 arrowprops=dict(arrowstyle="-|>", color=C_G, lw=2.5))
    ax.text(rx + 0.1, ry + 0.05, "R (reflected)", fontsize=10, color=C_G, fontweight="bold")

    # Angle arcs
    arc_t = np.linspace(np.pi / 2 - theta_i, np.pi / 2, 30)
    r_arc = 0.7
    ax.plot(r_arc * np.cos(arc_t), r_arc * np.sin(arc_t), color=C_P, lw=1.5)
    ax.text(-0.55, 0.9, r"$\theta_i$", fontsize=13, color=C_P, fontweight="bold")

    arc_t2 = np.linspace(np.pi / 2, np.pi / 2 + theta_i, 30)
    ax.plot(r_arc * np.cos(arc_t2), r_arc * np.sin(arc_t2), color=C_P, lw=1.5)
    ax.text(0.35, 0.9, r"$\theta_r$", fontsize=13, color=C_P, fontweight="bold")

    ax.text(0, -0.8, r"$\theta_i = \theta_r$", fontsize=12, ha="center",
            color=C_P, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=C_P, alpha=0.8))

    # --- Right: Refraction ---
    ax = axes[1]
    ax.set_xlim(-2.5, 2.5)
    ax.set_ylim(-3.0, 3.5)
    ax.set_title("Refraction (Snell's Law)", fontsize=13, fontweight="bold", pad=10)

    # Surface
    ax.plot([-2.2, 2.2], [0, 0], color=C_GRAY, lw=3, solid_capstyle="round")
    ax.fill_between([-2.2, 2.2], -2.8, 0, color=C_B, alpha=0.06)
    ax.text(-2.0, 0.3, "n1 (air)", fontsize=10, color=C_A, fontweight="bold")
    ax.text(-2.0, -0.5, "n2 (glass)", fontsize=10, color=C_T, fontweight="bold")

    # Normal
    ax.annotate("", xy=(0, 2.5), xytext=(0, 0),
                 arrowprops=dict(arrowstyle="-|>", color=C_B, lw=2, ls="--"))
    ax.plot([0, 0], [0, -2.5], color=C_B, lw=1.5, ls="--")
    ax.text(0.15, 2.6, "N", fontsize=14, color=C_B, fontweight="bold")

    # Incident ray
    theta_i = np.radians(40)
    ix, iy = -np.sin(theta_i) * 2.2, np.cos(theta_i) * 2.2
    ax.annotate("", xy=(0, 0), xytext=(ix, iy),
                 arrowprops=dict(arrowstyle="-|>", color=C_R, lw=2.5))
    ax.text(ix - 0.3, iy + 0.05, "I", fontsize=12, color=C_R, fontweight="bold")

    # Refracted ray (Snell: n1*sin(theta_i) = n2*sin(theta_t))
    n1, n2 = 1.0, 1.5
    theta_t = np.arcsin(n1 / n2 * np.sin(theta_i))
    tx, ty = np.sin(theta_t) * 2.2, -np.cos(theta_t) * 2.2
    ax.annotate("", xy=(tx, ty), xytext=(0, 0),
                 arrowprops=dict(arrowstyle="-|>", color=C_T, lw=2.5))
    ax.text(tx + 0.1, ty - 0.15, "T (refracted)", fontsize=10, color=C_T, fontweight="bold")

    # Angle arcs
    arc_t = np.linspace(np.pi / 2 - theta_i, np.pi / 2, 30)
    r_arc = 0.8
    ax.plot(r_arc * np.cos(arc_t), r_arc * np.sin(arc_t), color=C_A, lw=1.5)
    ax.text(-0.65, 1.0, r"$\theta_i$", fontsize=13, color=C_A, fontweight="bold")

    arc_t2 = np.linspace(-np.pi / 2, -np.pi / 2 + theta_t, 30)
    r_arc2 = 0.9
    ax.plot(r_arc2 * np.cos(arc_t2), r_arc2 * np.sin(arc_t2), color=C_T, lw=1.5)
    ax.text(0.25, -1.1, r"$\theta_t$", fontsize=13, color=C_T, fontweight="bold")

    ax.text(0, -2.6, r"$n_1 \sin\theta_i = n_2 \sin\theta_t$", fontsize=12, ha="center",
            color=C_P, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=C_P, alpha=0.8))

    fig.tight_layout(pad=2)
    fig.savefig(OUT / "reflection_refraction.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


if __name__ == "__main__":
    print("Generating Chapter 6 figures...")
    for name, fn in [
        ("ray_tree", fig_ray_tree),
        ("reflection_refraction", fig_reflection_refraction),
    ]:
        fn()
        print(f"  ok  {name}.png")
    print(f"Done! Saved to {OUT}")
