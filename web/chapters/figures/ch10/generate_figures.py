"""Generate figures for Chapter 10 (Acceleration Structures).

Usage:
    uv run python docs/textbook/figures/ch10/generate_figures.py

Output: docs/textbook/figures/ch10/*.png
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


# ──────────────────────────────────────────────
# Fig 1: BVH Tree Structure
# ──────────────────────────────────────────────
def fig_bvh_tree_structure():
    plt.style.use("dark_background")
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), facecolor=BG,
                             gridspec_kw={"width_ratios": [1.2, 1]})

    # --- Left panel: spatial view with AABBs ---
    ax = axes[0]
    ax.set_facecolor(BG)
    ax.set_title("Spatial View (AABBs)", color=C_WHITE, fontsize=12, fontweight="bold")

    # Define simple objects as small rectangles
    objects = [
        (0.5, 0.5, 1.0, 0.8, C_RED, "A"),
        (2.0, 0.3, 0.8, 1.0, C_RED, "B"),
        (4.0, 0.5, 1.0, 0.7, C_GREEN, "C"),
        (5.5, 0.2, 0.7, 1.2, C_GREEN, "D"),
    ]

    for x, y, w, h, c, label in objects:
        ax.add_patch(patches.Rectangle((x, y), w, h, facecolor=c, alpha=0.4,
                                       edgecolor=c, lw=1.5))
        ax.text(x + w / 2, y + h / 2, label, color=C_WHITE, fontsize=11,
                ha="center", va="center", fontweight="bold")

    # Child AABBs
    ax.add_patch(patches.Rectangle((0.2, 0.1), 3.0, 1.5,
                                   facecolor="none", edgecolor=C_YELLOW,
                                   lw=2, ls="--", label="Left child"))
    ax.add_patch(patches.Rectangle((3.7, 0.0), 2.8, 1.6,
                                   facecolor="none", edgecolor=C_BLUE,
                                   lw=2, ls="--", label="Right child"))

    # Root AABB
    ax.add_patch(patches.Rectangle((0.0, -0.1), 6.7, 1.9,
                                   facecolor="none", edgecolor=C_WHITE,
                                   lw=2.5, label="Root"))

    ax.set_xlim(-0.5, 7.5)
    ax.set_ylim(-0.5, 2.5)
    ax.set_aspect("equal")
    ax.legend(loc="upper right", fontsize=8, facecolor=BG, edgecolor=C_GRAY)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)

    # --- Right panel: tree diagram ---
    ax2 = axes[1]
    ax2.set_facecolor(BG)
    ax2.set_title("Tree Structure", color=C_WHITE, fontsize=12, fontweight="bold")

    # Node positions (x, y)
    nodes = {
        "Root": (0.5, 0.9),
        "Left": (0.25, 0.55),
        "Right": (0.75, 0.55),
        "A": (0.12, 0.2),
        "B": (0.38, 0.2),
        "C": (0.62, 0.2),
        "D": (0.88, 0.2),
    }
    node_colors = {
        "Root": C_WHITE, "Left": C_YELLOW, "Right": C_BLUE,
        "A": C_RED, "B": C_RED, "C": C_GREEN, "D": C_GREEN,
    }

    # Draw edges
    edges = [("Root", "Left"), ("Root", "Right"),
             ("Left", "A"), ("Left", "B"),
             ("Right", "C"), ("Right", "D")]
    for p, c in edges:
        px, py = nodes[p]
        cx, cy = nodes[c]
        ax2.plot([px, cx], [py, cy], color=C_GRAY, lw=1.5, zorder=1)

    # Draw nodes
    for name, (x, y) in nodes.items():
        circle = plt.Circle((x, y), 0.06, facecolor=BG,
                             edgecolor=node_colors[name], lw=2.5, zorder=2)
        ax2.add_patch(circle)
        ax2.text(x, y, name, color=node_colors[name], fontsize=8,
                 ha="center", va="center", fontweight="bold", zorder=3)

    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1.1)
    ax2.set_aspect("equal")
    ax2.set_xticks([])
    ax2.set_yticks([])
    for spine in ax2.spines.values():
        spine.set_visible(False)

    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "bvh_tree_structure.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  bvh_tree_structure.png")


# ──────────────────────────────────────────────
# Fig 2: Slab Test
# ──────────────────────────────────────────────
def fig_slab_test():
    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(8, 5), facecolor=BG)
    ax.set_facecolor(BG)

    # AABB
    bmin = np.array([1.0, 0.5])
    bmax = np.array([4.0, 3.0])
    ax.add_patch(patches.Rectangle(bmin, bmax[0] - bmin[0], bmax[1] - bmin[1],
                                   facecolor=C_BLUE, alpha=0.15,
                                   edgecolor=C_BLUE, lw=2))
    ax.text(2.5, 1.75, "AABB", color=C_BLUE, fontsize=12,
            ha="center", va="center", fontweight="bold")

    # Ray
    ray_o = np.array([0.0, 0.0])
    ray_d = np.array([1.0, 0.7])
    ray_d = ray_d / np.linalg.norm(ray_d)
    t_end = 6.0
    ax.annotate("", xy=ray_o + ray_d * t_end, xytext=ray_o,
                arrowprops=dict(arrowstyle="->", color=C_WHITE, lw=2))
    ax.text(0.2, 0.3, "Ray", color=C_WHITE, fontsize=10, fontweight="bold")

    # Compute slab intersections
    # X slabs
    tx1 = (bmin[0] - ray_o[0]) / ray_d[0]
    tx2 = (bmax[0] - ray_o[0]) / ray_d[0]
    # Y slabs
    ty1 = (bmin[1] - ray_o[1]) / ray_d[1]
    ty2 = (bmax[1] - ray_o[1]) / ray_d[1]

    # Draw slab lines
    for tx, lbl in [(tx1, "$t_{x,min}$"), (tx2, "$t_{x,max}$")]:
        p = ray_o + ray_d * tx
        ax.axvline(x=p[0], color=C_RED, alpha=0.4, ls="--", lw=1)
        ax.plot(p[0], p[1], "o", color=C_RED, ms=8, zorder=5)
        ax.text(p[0] + 0.1, p[1] + 0.3, lbl, color=C_RED, fontsize=10)

    for ty, lbl in [(ty1, "$t_{y,min}$"), (ty2, "$t_{y,max}$")]:
        p = ray_o + ray_d * ty
        ax.axhline(y=p[1], color=C_GREEN, alpha=0.4, ls="--", lw=1)
        ax.plot(p[0], p[1], "o", color=C_GREEN, ms=8, zorder=5)
        ax.text(p[0] + 0.1, p[1] - 0.35, lbl, color=C_GREEN, fontsize=10)

    # Overlap interval
    t_enter = max(min(tx1, tx2), min(ty1, ty2))
    t_exit = min(max(tx1, tx2), max(ty1, ty2))
    p_enter = ray_o + ray_d * t_enter
    p_exit = ray_o + ray_d * t_exit
    ax.plot([p_enter[0], p_exit[0]], [p_enter[1], p_exit[1]],
            color=C_YELLOW, lw=5, alpha=0.7, solid_capstyle="round", zorder=4)
    mid = (p_enter + p_exit) / 2
    ax.text(mid[0], mid[1] + 0.3, "Overlap\n(hit!)", color=C_YELLOW,
            fontsize=10, ha="center", fontweight="bold")

    # Interval bars on the side
    bar_x = 5.8
    ax.plot([bar_x, bar_x], [tx1 * 0.7, tx2 * 0.7], color=C_RED, lw=6, alpha=0.6)
    ax.text(bar_x + 0.2, (tx1 + tx2) * 0.35, "X slab", color=C_RED, fontsize=9, va="center")
    bar_x2 = 6.3
    ax.plot([bar_x2, bar_x2], [ty1 * 0.7, ty2 * 0.7], color=C_GREEN, lw=6, alpha=0.6)
    ax.text(bar_x2 + 0.2, (ty1 + ty2) * 0.35, "Y slab", color=C_GREEN, fontsize=9, va="center")

    ax.set_xlim(-0.5, 7.5)
    ax.set_ylim(-0.5, 4.5)
    ax.set_aspect("equal")
    ax.set_title("Slab Test: Ray-AABB Intersection", color=C_WHITE,
                 fontsize=13, fontweight="bold")
    ax.set_xlabel("x", color=C_GRAY)
    ax.set_ylabel("y", color=C_GRAY)
    ax.tick_params(colors=C_GRAY)
    for spine in ax.spines.values():
        spine.set_color(C_GRAY)

    fig.tight_layout()
    fig.savefig(OUT / "slab_test.png", dpi=DPI,
                bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("  ok  slab_test.png")


if __name__ == "__main__":
    print("Generating Chapter 10 figures...")
    fig_bvh_tree_structure()
    fig_slab_test()
    print(f"Done! Saved to {OUT}")
