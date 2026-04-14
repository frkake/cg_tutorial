"""Generate all figures for Chapter 2 (Camera & Projection).

Usage:
    uv run python docs/textbook/figures/ch02/generate_figures.py
"""

import math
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
C_BG = "#fafafa"
C_GRAY = "#7f8c8d"
C_A = "#e67e22"
C_B = "#3498db"
C_C = "#2ecc71"
C_D = "#9b59b6"
C_R = "#e74c3c"


# ── Fig 1: Pinhole Camera Model ──
def fig_pinhole_camera():
    fig, ax = plt.subplots(1, 1, figsize=(10, 5), facecolor=C_BG)
    ax.set_xlim(-1, 8); ax.set_ylim(-3, 3); ax.set_aspect("equal")
    ax.set_facecolor(C_BG)
    for sp in ax.spines.values(): sp.set_visible(False)
    ax.set_xticks([]); ax.set_yticks([])

    # Image plane (left)
    img_x = 1.0
    ax.plot([img_x, img_x], [-2, 2], color=C_B, lw=3, label="Image plane")
    ax.text(img_x, 2.3, "Image plane", ha="center", fontsize=11, color=C_B, fontweight="bold")

    # Pinhole (center)
    pin_x = 3.0
    ax.scatter(pin_x, 0, color="black", s=100, zorder=5)
    ax.text(pin_x, 0.35, "Pinhole (eye)", ha="center", fontsize=11, fontweight="bold")

    # Scene objects (right)
    scene_pts = [(6.5, 1.5), (7.0, -0.5), (5.5, -1.8)]
    colors = [C_R, C_C, C_D]
    names = ["A", "B", "C"]

    for (sx, sy), col, name in zip(scene_pts, colors, names):
        ax.scatter(sx, sy, color=col, s=80, zorder=5)
        ax.text(sx + 0.2, sy + 0.15, name, fontsize=12, color=col, fontweight="bold")

        # Ray through pinhole to image plane
        # Line from scene point through pinhole
        dx = pin_x - sx
        dy = 0 - sy
        t = (img_x - pin_x) / dx if abs(dx) > 1e-6 else 0
        img_y = 0 + t * dy  # inverted image

        ax.plot([sx, pin_x], [sy, 0], color=col, lw=1, alpha=0.5)
        ax.plot([pin_x, img_x], [0, img_y], color=col, lw=1.5, ls="--")
        ax.scatter(img_x, img_y, color=col, s=40, zorder=4)
        ax.text(img_x - 0.4, img_y, f"{name}'", fontsize=10, color=col)

    # Annotations
    ax.annotate("", xy=(pin_x, -2.5), xytext=(img_x, -2.5),
                arrowprops=dict(arrowstyle="<->", color=C_GRAY, lw=1.5))
    ax.text((pin_x + img_x) / 2, -2.7, "f (focal length)", ha="center", fontsize=10, color=C_GRAY)

    ax.text(6.2, 2.3, "Scene objects", fontsize=11, color=C_GRAY, fontweight="bold")
    ax.text(0.5, -2.8, "Image is inverted\n(CG places image plane in front)", fontsize=9,
            color=C_GRAY, ha="center", style="italic")

    ax.set_title("Pinhole Camera Model", fontsize=14, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(OUT / "pinhole_camera.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ── Fig 2: Coordinate Pipeline ──
def fig_coord_pipeline():
    fig, ax = plt.subplots(1, 1, figsize=(13, 3.5), facecolor=C_BG)
    ax.set_xlim(-0.5, 12.5); ax.set_ylim(-1, 2.5)
    ax.set_aspect("equal"); ax.set_facecolor(C_BG)
    for sp in ax.spines.values(): sp.set_visible(False)
    ax.set_xticks([]); ax.set_yticks([])

    stages = [
        ("Model\nSpace", "#f39c12"),
        ("World\nSpace", "#e74c3c"),
        ("Camera\n(View)", "#3498db"),
        ("Clip\nSpace", "#9b59b6"),
        ("NDC\n[-1,1]^3", "#2ecc71"),
        ("Pixel\n(u, v)", "#1abc9c"),
    ]
    transforms = ["M", "V", "P", "/w", "viewport"]

    bw, bh = 1.6, 1.2
    gap = 0.5
    for i, (name, color) in enumerate(stages):
        x = i * (bw + gap)
        rect = patches.FancyBboxPatch((x, 0.2), bw, bh, boxstyle="round,pad=0.1",
                                       facecolor=color, alpha=0.15, edgecolor=color, lw=2)
        ax.add_patch(rect)
        ax.text(x + bw / 2, 0.2 + bh / 2, name, ha="center", va="center",
                fontsize=10, fontweight="bold", color=color)

        if i < len(transforms):
            ax.annotate("", xy=(x + bw + 0.05, 0.8), xytext=(x + bw + gap - 0.05, 0.8),
                        arrowprops=dict(arrowstyle="<-", color="#333", lw=2))
            ax.text(x + bw + gap / 2, 1.6, transforms[i], ha="center", fontsize=11,
                    fontweight="bold", color="#333",
                    bbox=dict(boxstyle="round,pad=0.2", facecolor="#fff", edgecolor="#ccc"))

    ax.set_title("Coordinate Transformation Pipeline", fontsize=14, fontweight="bold", pad=10)
    fig.tight_layout()
    fig.savefig(OUT / "coord_pipeline.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ── Fig 3: Perspective Projection (similar triangles) ──
def fig_perspective_projection():
    fig, ax = plt.subplots(1, 1, figsize=(10, 5), facecolor=C_BG)
    ax.set_xlim(-1, 8); ax.set_ylim(-3, 3); ax.set_aspect("equal")
    ax.set_facecolor(C_BG)
    for sp in ax.spines.values(): sp.set_visible(False)
    ax.set_xticks([]); ax.set_yticks([])

    # Camera at origin
    ax.scatter(0, 0, color="black", s=80, zorder=5)
    ax.text(0.15, 0.25, "Camera (eye)", fontsize=10, fontweight="bold")

    # Near plane
    near = 2.0
    ax.plot([near, near], [-1.8, 1.8], color=C_B, lw=2.5)
    ax.text(near, 2.1, "Near plane (z = -n)", ha="center", fontsize=10, color=C_B, fontweight="bold")

    # Scene point
    pz, py = 6.0, 2.0
    ax.scatter(pz, py, color=C_R, s=80, zorder=5)
    ax.text(pz + 0.15, py + 0.2, f"P = (y_c, z_c) = ({py}, -{pz})", fontsize=10, color=C_R)

    # Projection line
    ax.plot([0, pz + 0.5], [0, py * (pz + 0.5) / pz], color=C_R, lw=1, ls="--", alpha=0.5)
    proj_y = py * near / pz
    ax.scatter(near, proj_y, color=C_C, s=60, zorder=5)
    ax.text(near + 0.15, proj_y + 0.15, f"P' = n*y_c/(-z_c) = {proj_y:.2f}", fontsize=10, color=C_C)

    # Similar triangles annotation
    # Triangle 1: camera -> near point
    ax.plot([0, near, near, 0], [0, proj_y, 0, 0], color=C_C, lw=1, alpha=0.3)
    # Triangle 2: camera -> scene point
    ax.plot([0, pz, pz, 0], [0, py, 0, 0], color=C_R, lw=1, alpha=0.3)

    ax.annotate("", xy=(0, -1.5), xytext=(near, -1.5),
                arrowprops=dict(arrowstyle="<->", color=C_GRAY, lw=1.5))
    ax.text(near / 2, -1.8, "n", ha="center", fontsize=11, color=C_GRAY, fontweight="bold")

    ax.annotate("", xy=(0, -2.3), xytext=(pz, -2.3),
                arrowprops=dict(arrowstyle="<->", color=C_GRAY, lw=1.5))
    ax.text(pz / 2, -2.6, "-z_c", ha="center", fontsize=11, color=C_GRAY, fontweight="bold")

    ax.text(4, 2.5, "Similar triangles:\ny_proj / n = y_c / (-z_c)\ny_proj = n * y_c / (-z_c)",
            fontsize=10, color=C_GRAY, bbox=dict(boxstyle="round", facecolor="white", edgecolor="#ccc"))

    ax.set_title("Perspective Projection: Similar Triangles", fontsize=14, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(OUT / "perspective_projection.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ── Fig 4: Depth Precision ──
def fig_depth_precision():
    fig, ax = plt.subplots(1, 1, figsize=(9, 5), facecolor=C_BG)

    configs = [
        (0.1, 100, C_C, "near=0.1, far=100"),
        (0.1, 1000, C_B, "near=0.1, far=1000"),
        (0.01, 10000, C_R, "near=0.01, far=10000"),
    ]

    for n, f, color, label in configs:
        z_c = np.linspace(-n, -f, 500)
        z_ndc = (f + n) / (f - n) + 2 * f * n / ((f - n) * z_c)
        ax.plot(-z_c, z_ndc, color=color, lw=2, label=label)

    ax.set_xlabel("Distance from camera (-z_c)", fontsize=12)
    ax.set_ylabel("z_NDC", fontsize=12)
    ax.set_xscale("log")
    ax.set_title("Depth Precision: z_NDC vs Camera Distance\n(most precision near the camera)",
                 fontsize=13, fontweight="bold")
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)
    ax.axhline(-1, color=C_GRAY, ls=":", lw=1, alpha=0.5)
    ax.axhline(1, color=C_GRAY, ls=":", lw=1, alpha=0.5)
    ax.text(0.15, -0.8, "near", fontsize=9, color=C_GRAY)
    ax.text(500, 0.8, "far", fontsize=9, color=C_GRAY)

    fig.tight_layout()
    fig.savefig(OUT / "depth_precision.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


if __name__ == "__main__":
    print("Generating Chapter 2 figures...")
    for name, fn in [
        ("pinhole_camera", fig_pinhole_camera),
        ("coord_pipeline", fig_coord_pipeline),
        ("perspective_projection", fig_perspective_projection),
        ("depth_precision", fig_depth_precision),
    ]:
        fn()
        print(f"  ok  {name}.png")
    print(f"Done! Saved to {OUT}")
