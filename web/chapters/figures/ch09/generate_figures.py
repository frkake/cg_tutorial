"""Generate all figures for Chapter 9 (Lighting & Shadows).

Usage:
    uv run python docs/textbook/figures/ch09/generate_figures.py

Output: docs/textbook/figures/ch09/*.png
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
# Fig 1: Light Type Comparison
# ──────────────────────────────────────────────
def fig_light_type_comparison():
    fig, axes = plt.subplots(1, 3, figsize=(15, 5), facecolor=C_BG)

    for ax in axes:
        ax.set_facecolor(C_BG)
        ax.set_aspect("equal")
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xlim(-3, 3)
        ax.set_ylim(-1, 4.5)

        # Ground plane
        ax.plot([-2.5, 2.5], [0, 0], color=C_GRAY, lw=3, solid_capstyle="round")

    # --- Point Light ---
    ax = axes[0]
    ax.set_title("Point Light", fontsize=13, fontweight="bold", pad=10)

    # Light source (dot)
    ax.plot(0, 3.5, "o", color=C_A, markersize=15, markeredgecolor="black",
            markeredgewidth=1, zorder=5)
    ax.text(0.3, 3.6, "point source", fontsize=9, color=C_A)

    # Radial rays
    for angle_deg in np.linspace(-70, 70, 9):
        angle = np.radians(angle_deg - 90)
        dx = np.cos(angle) * 2.5
        dy = np.sin(angle) * 2.5
        ax.annotate("", xy=(dx, 3.5 + dy), xytext=(0, 3.5),
                     arrowprops=dict(arrowstyle="-|>", color=C_A, lw=1.5, alpha=0.6))

    # Intensity falloff note
    ax.text(0, -0.6, "Intensity falls off as 1/r^2", fontsize=9,
            ha="center", color=C_GRAY)

    # --- Directional Light ---
    ax = axes[1]
    ax.set_title("Directional Light", fontsize=13, fontweight="bold", pad=10)

    # Parallel rays from top
    for x in np.linspace(-1.5, 1.5, 7):
        ax.annotate("", xy=(x, 0.3), xytext=(x, 4.0),
                     arrowprops=dict(arrowstyle="-|>", color=C_B, lw=2, alpha=0.6))

    ax.text(0, 4.3, "infinitely distant source", fontsize=9, ha="center", color=C_B)
    ax.text(0, -0.6, "Constant intensity everywhere\n(sun-like)", fontsize=9,
            ha="center", color=C_GRAY)

    # --- Area Light ---
    ax = axes[2]
    ax.set_title("Area Light", fontsize=13, fontweight="bold", pad=10)

    # Area light rectangle
    rect = patches.FancyBboxPatch((-1.0, 3.2), 2.0, 0.5,
                                   boxstyle="round,pad=0.05",
                                   facecolor=C_T, edgecolor="black",
                                   lw=1.5, alpha=0.7)
    ax.add_patch(rect)
    ax.text(0, 3.45, "area source", fontsize=9, ha="center", color="white",
            fontweight="bold")

    # Rays from different points on the area light
    for lx in np.linspace(-0.8, 0.8, 5):
        for tx in np.linspace(-1.0, 1.0, 3):
            ax.annotate("", xy=(tx, 0.3), xytext=(lx, 3.2),
                         arrowprops=dict(arrowstyle="-|>", color=C_T, lw=0.8, alpha=0.3))

    # Soft shadow indication
    ax.fill_between([-1.8, -0.8], -0.05, -0.3, color=C_GRAY, alpha=0.15)
    ax.fill_between([-0.8, 0.8], -0.05, -0.3, color=C_GRAY, alpha=0.35)
    ax.fill_between([0.8, 1.8], -0.05, -0.3, color=C_GRAY, alpha=0.15)
    ax.text(0, -0.6, "Soft shadows with penumbra", fontsize=9,
            ha="center", color=C_GRAY)

    fig.tight_layout(pad=2)
    fig.savefig(OUT / "light_type_comparison.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 2: Shadow Map Concept
# ──────────────────────────────────────────────
def fig_shadow_map_concept():
    fig, axes = plt.subplots(1, 2, figsize=(13, 6), facecolor=C_BG)

    for ax in axes:
        ax.set_facecolor(C_BG)
        ax.set_aspect("equal")
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])

    # --- Left: Pass 1 - Light's view ---
    ax = axes[0]
    ax.set_xlim(-1, 10)
    ax.set_ylim(-1, 8)
    ax.set_title("Pass 1: Render depth from light\n(build shadow map)", fontsize=12,
                 fontweight="bold", pad=10, color=C_A)

    # Light source
    ax.plot(1, 7, "o", color=C_A, markersize=14, markeredgecolor="black",
            markeredgewidth=1, zorder=5)
    ax.text(1.5, 7.2, "Light", fontsize=11, color=C_A, fontweight="bold")

    # Objects (simple rectangles)
    obj1 = patches.Rectangle((3, 3), 1.5, 2.5, facecolor=C_B, edgecolor="black",
                               lw=1.5, alpha=0.7)
    obj2 = patches.Rectangle((6, 1), 2, 1.5, facecolor=C_T, edgecolor="black",
                               lw=1.5, alpha=0.7)
    ax.add_patch(obj1)
    ax.add_patch(obj2)
    ax.text(3.75, 4.25, "A", fontsize=11, ha="center", color="white", fontweight="bold")
    ax.text(7, 1.75, "B", fontsize=11, ha="center", color="white", fontweight="bold")

    # Ground
    ax.plot([0, 9.5], [0, 0], color=C_GRAY, lw=3)

    # Rays from light to objects (depth measurements)
    for target, depth_lbl in [((3.75, 5.5), "d=2.1"), ((4.5, 3), "d=4.5"),
                               ((7, 2.5), "d=5.0"), ((8, 0), "d=7.8")]:
        ax.annotate("", xy=target, xytext=(1, 7),
                     arrowprops=dict(arrowstyle="-|>", color=C_A, lw=1.2, alpha=0.5))

    # Depth buffer visualization
    db = patches.FancyBboxPatch((0.5, -0.8), 8, 0.5, boxstyle="round,pad=0.05",
                                 facecolor="white", edgecolor=C_A, lw=1.5)
    ax.add_patch(db)
    ax.text(4.5, -0.55, "Shadow Map (depth buffer from light)", fontsize=9,
            ha="center", color=C_A, fontweight="bold")

    # --- Right: Pass 2 - Camera's view ---
    ax = axes[1]
    ax.set_xlim(-1, 10)
    ax.set_ylim(-1, 8)
    ax.set_title("Pass 2: Render from camera\n(compare depths for shadow test)", fontsize=12,
                 fontweight="bold", pad=10, color=C_P)

    # Camera
    cam_pts = np.array([[8, 6], [8.4, 6.6], [8.8, 6]])
    cam = plt.Polygon(cam_pts, facecolor=C_P, edgecolor="black", lw=1.5, zorder=5)
    ax.add_patch(cam)
    ax.text(8.4, 6.8, "Camera", fontsize=11, color=C_P, fontweight="bold")

    # Light (smaller)
    ax.plot(1, 7, "o", color=C_A, markersize=10, markeredgecolor="black",
            markeredgewidth=1, zorder=5, alpha=0.5)
    ax.text(0.5, 7.3, "Light", fontsize=9, color=C_A, alpha=0.7)

    # Objects
    obj1 = patches.Rectangle((3, 3), 1.5, 2.5, facecolor=C_B, edgecolor="black",
                               lw=1.5, alpha=0.7)
    obj2 = patches.Rectangle((6, 1), 2, 1.5, facecolor=C_T, edgecolor="black",
                               lw=1.5, alpha=0.7)
    ax.add_patch(obj1)
    ax.add_patch(obj2)

    # Ground
    ax.plot([0, 9.5], [0, 0], color=C_GRAY, lw=3)

    # Shadow region behind object A
    shadow = patches.Polygon([(4.5, 0), (4.5, 3), (7, 0)],
                              facecolor=C_GRAY, alpha=0.2, edgecolor="none")
    ax.add_patch(shadow)

    # Camera ray to lit point
    ax.annotate("", xy=(3, 4), xytext=(8.4, 6),
                 arrowprops=dict(arrowstyle="-|>", color=C_G, lw=2))
    ax.text(2.2, 4.2, "LIT\nd_frag <= d_shadow",
            fontsize=9, color=C_G, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor=C_G, alpha=0.8))

    # Camera ray to shadowed point
    ax.annotate("", xy=(5.5, 0), xytext=(8.4, 6),
                 arrowprops=dict(arrowstyle="-|>", color=C_R, lw=2))
    ax.text(5.8, 0.5, "IN SHADOW\nd_frag > d_shadow",
            fontsize=9, color=C_R, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor=C_R, alpha=0.8))

    fig.tight_layout(pad=2)
    fig.savefig(OUT / "shadow_map_concept.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


if __name__ == "__main__":
    print("Generating Chapter 9 figures...")
    for name, fn in [
        ("light_type_comparison", fig_light_type_comparison),
        ("shadow_map_concept", fig_shadow_map_concept),
    ]:
        fn()
        print(f"  ok  {name}.png")
    print(f"Done! Saved to {OUT}")
