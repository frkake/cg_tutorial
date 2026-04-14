"""Generate all figures for Chapter 5 (Rasterization).

Usage:
    uv run python docs/textbook/figures/ch05/generate_figures.py

Output: docs/textbook/figures/ch05/*.png
"""

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import matplotlib.colors as mcolors
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

OUT = Path(__file__).parent
DPI = 180

C_AXIS_X = "#e74c3c"
C_AXIS_Y = "#2ecc71"
C_AXIS_Z = "#3498db"
C_VEC_A = "#e67e22"
C_VEC_B = "#9b59b6"
C_RESULT = "#1abc9c"
C_GRAY = "#7f8c8d"
C_BG = "#fafafa"


def _edge_function(v0, v1, p):
    """Signed area * 2: positive if P is on the left of edge V0->V1."""
    return (v1[0] - v0[0]) * (p[1] - v0[1]) - (v1[1] - v0[1]) * (p[0] - v0[0])


# ──────────────────────────────────────────────
# Fig 1: Edge Function Sign Regions
# ──────────────────────────────────────────────
def fig_edge_function():
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5), facecolor=C_BG)

    # Triangle vertices (counter-clockwise)
    V0 = np.array([1.0, 1.0])
    V1 = np.array([5.0, 0.5])
    V2 = np.array([3.0, 4.5])

    edges = [
        ("Edge V0 -> V1", V0, V1, C_AXIS_X),
        ("Edge V1 -> V2", V1, V2, C_AXIS_Y),
        ("Edge V2 -> V0", V2, V0, C_AXIS_Z),
    ]

    grid_x = np.linspace(-0.5, 6.5, 300)
    grid_y = np.linspace(-0.5, 5.5, 300)
    X, Y = np.meshgrid(grid_x, grid_y)

    for ax, (title, va, vb, color) in zip(axes, edges):
        ax.set_xlim(-0.5, 6.5)
        ax.set_ylim(-0.5, 5.5)
        ax.set_aspect("equal")
        ax.set_facecolor(C_BG)

        # Compute edge function over grid
        E = (vb[0] - va[0]) * (Y - va[1]) - (vb[1] - va[1]) * (X - va[0])

        # Color regions: positive (left/inside) vs negative (right/outside)
        ax.contourf(X, Y, E, levels=[-1e6, 0, 1e6],
                    colors=["#ffcccc", "#ccffcc"], alpha=0.3)
        ax.contour(X, Y, E, levels=[0], colors=[color], linewidths=2)

        # Draw the full triangle outline
        tri_patch = plt.Polygon([V0, V1, V2], fill=False, edgecolor=C_GRAY,
                                lw=1.5, ls="--")
        ax.add_patch(tri_patch)

        # Highlight the current edge
        ax.plot([va[0], vb[0]], [va[1], vb[1]], color=color, lw=3, zorder=4)

        # Draw arrow direction
        mid = (va + vb) / 2
        d = vb - va
        d_norm = d / np.linalg.norm(d) * 0.4
        ax.annotate("", xy=mid + d_norm, xytext=mid - d_norm,
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=2))

        # Vertex labels
        for v, name in [(V0, "V0"), (V1, "V1"), (V2, "V2")]:
            ax.scatter(*v, color="black", s=50, zorder=5)
            ax.text(v[0] + 0.1, v[1] + 0.15, name, fontsize=10, fontweight="bold")

        # Region labels
        # Find a point on the positive side
        perp = np.array([-(vb[1] - va[1]), vb[0] - va[0]])
        perp = perp / np.linalg.norm(perp)
        pos_pt = mid + perp * 1.5
        neg_pt = mid - perp * 1.5
        # Clamp to visible area
        for pt, label, c in [(pos_pt, "E > 0\n(inside)", "#2ecc71"),
                              (neg_pt, "E < 0\n(outside)", "#e74c3c")]:
            if -0.3 < pt[0] < 6.3 and -0.3 < pt[1] < 5.3:
                ax.text(pt[0], pt[1], label, fontsize=9, ha="center", va="center",
                        color=c, fontweight="bold",
                        bbox=dict(boxstyle="round,pad=0.2", facecolor="white",
                                  edgecolor=c, alpha=0.8))

        ax.set_title(title, fontsize=11, fontweight="bold", color=color)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])

    fig.suptitle("Edge Function: Sign Regions (CCW winding)",
                 fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "edge_function.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 2: Z-Buffer Concept
# ──────────────────────────────────────────────
def fig_zbuffer():
    fig = plt.figure(figsize=(12, 5), facecolor=C_BG)

    # Left panel: 3D side view of two overlapping triangles
    ax1 = fig.add_subplot(1, 2, 1, projection="3d")

    # Triangle A (closer, red) at z=2
    triA = np.array([[0, 0, 2], [4, 0, 2], [2, 3, 2]])
    polyA = Poly3DCollection([triA], alpha=0.5, facecolor=C_AXIS_X,
                              edgecolor=C_AXIS_X, lw=2)
    ax1.add_collection3d(polyA)
    ax1.text(2, 1, 2.2, "A (z=2, closer)", fontsize=9, color=C_AXIS_X,
             fontweight="bold", ha="center")

    # Triangle B (farther, blue) at z=4, partially overlapping
    triB = np.array([[1, -0.5, 4], [5, -0.5, 4], [3, 2.5, 4]])
    polyB = Poly3DCollection([triB], alpha=0.4, facecolor=C_AXIS_Z,
                              edgecolor=C_AXIS_Z, lw=2)
    ax1.add_collection3d(polyB)
    ax1.text(3, 0.5, 4.2, "B (z=4, farther)", fontsize=9, color=C_AXIS_Z,
             fontweight="bold", ha="center")

    # Camera indicator
    ax1.scatter(2.5, 1, 0, color="black", s=80, zorder=10)
    ax1.text(2.5, 1, -0.5, "Camera", fontsize=9, ha="center", fontweight="bold")

    ax1.set_xlim(-0.5, 5.5)
    ax1.set_ylim(-1, 4)
    ax1.set_zlim(-0.5, 5)
    ax1.set_xlabel("X", fontsize=10)
    ax1.set_ylabel("Y", fontsize=10)
    ax1.set_zlabel("Z (depth)", fontsize=10)
    ax1.view_init(elev=15, azim=-70)
    ax1.set_title("Two Overlapping Triangles\n(side view)", fontsize=12, fontweight="bold")
    ax1.xaxis.pane.fill = False
    ax1.yaxis.pane.fill = False
    ax1.zaxis.pane.fill = False

    # Right panel: Z-buffer grid visualization
    ax2 = fig.add_subplot(1, 2, 2)
    ax2.set_facecolor(C_BG)

    n = 8
    zbuf = np.full((n, n), np.inf)
    color_buf = np.full((n, n, 3), 0.95)  # near-white background

    # Rasterize triangle B first (farther)
    V0b = np.array([1, 0.5])
    V1b = np.array([7, 0.5])
    V2b = np.array([4, 5.5])

    V0a = np.array([0, 0])
    V1a = np.array([5, 0])
    V2a = np.array([2.5, 4])

    color_a = np.array(mcolors.to_rgb(C_AXIS_X))
    color_b = np.array(mcolors.to_rgb(C_AXIS_Z))

    for iy in range(n):
        for ix in range(n):
            px, py = ix + 0.5, iy + 0.5

            # Check triangle B (z=4)
            e0b = _edge_function(V0b, V1b, (px, py))
            e1b = _edge_function(V1b, V2b, (px, py))
            e2b = _edge_function(V2b, V0b, (px, py))
            if e0b >= 0 and e1b >= 0 and e2b >= 0:
                zbuf[iy, ix] = 4.0
                color_buf[iy, ix] = color_b

            # Check triangle A (z=2) - overwrites if closer
            e0a = _edge_function(V0a, V1a, (px, py))
            e1a = _edge_function(V1a, V2a, (px, py))
            e2a = _edge_function(V2a, V0a, (px, py))
            if e0a >= 0 and e1a >= 0 and e2a >= 0:
                if 2.0 < zbuf[iy, ix]:
                    zbuf[iy, ix] = 2.0
                    color_buf[iy, ix] = color_a

    ax2.imshow(color_buf, origin="lower", extent=[0, n, 0, n])

    # Grid lines
    for i in range(n + 1):
        ax2.axhline(i, color=C_GRAY, lw=0.5, alpha=0.3)
        ax2.axvline(i, color=C_GRAY, lw=0.5, alpha=0.3)

    # Z-value labels in each cell
    for iy in range(n):
        for ix in range(n):
            z = zbuf[iy, ix]
            if z < np.inf:
                ax2.text(ix + 0.5, iy + 0.5, f"{z:.0f}",
                         ha="center", va="center", fontsize=8,
                         color="white", fontweight="bold")

    ax2.set_xlim(0, n)
    ax2.set_ylim(0, n)
    ax2.set_aspect("equal")
    ax2.set_title("Z-Buffer Result\n(number = depth, red wins where closer)",
                  fontsize=12, fontweight="bold")
    for sp in ax2.spines.values():
        sp.set_visible(False)
    ax2.set_xticks([])
    ax2.set_yticks([])

    fig.tight_layout(pad=2)
    fig.savefig(OUT / "zbuffer.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 3: Barycentric Coordinate Interpolation
# ──────────────────────────────────────────────
def fig_barycentric_interp():
    fig, ax = plt.subplots(1, 1, figsize=(8, 7), facecolor=C_BG)
    ax.set_facecolor(C_BG)

    # Triangle vertices
    V0 = np.array([1.0, 0.5])
    V1 = np.array([7.0, 0.5])
    V2 = np.array([4.0, 6.5])

    # Vertex colors (RGB)
    C0 = np.array([1.0, 0.0, 0.0])  # red
    C1 = np.array([0.0, 1.0, 0.0])  # green
    C2 = np.array([0.0, 0.0, 1.0])  # blue

    # Rasterize triangle with barycentric interpolation
    res = 400
    xs = np.linspace(0, 8, res)
    ys = np.linspace(0, 7, res)
    img = np.full((res, res, 3), 0.96)  # background

    # Precompute full-triangle area (2x)
    area = _edge_function(V0, V1, V2)

    for iy, y in enumerate(ys):
        for ix, x in enumerate(xs):
            p = (x, y)
            w0 = _edge_function(V1, V2, p)
            w1 = _edge_function(V2, V0, p)
            w2 = _edge_function(V0, V1, p)
            if w0 >= 0 and w1 >= 0 and w2 >= 0:
                w0 /= area
                w1 /= area
                w2 /= area
                color = w0 * C0 + w1 * C1 + w2 * C2
                img[iy, ix] = np.clip(color, 0, 1)

    ax.imshow(img, origin="lower", extent=[0, 8, 0, 7])

    # Triangle outline
    tri_patch = plt.Polygon([V0, V1, V2], fill=False, edgecolor="black", lw=2.5)
    ax.add_patch(tri_patch)

    # Vertex labels with color indicators
    labels = [
        (V0, "V0\n(1,0,0)", C_AXIS_X),
        (V1, "V1\n(0,1,0)", C_AXIS_Y),
        (V2, "V2\n(0,0,1)", C_AXIS_Z),
    ]
    for v, name, color in labels:
        ax.scatter(*v, color=color, s=120, zorder=5,
                   edgecolors="black", linewidths=1)
        off_y = -0.5 if v[1] < 3 else 0.3
        ax.text(v[0], v[1] + off_y, name, fontsize=11, ha="center",
                fontweight="bold", color=color,
                bbox=dict(boxstyle="round,pad=0.2", facecolor="white",
                          edgecolor=color, alpha=0.85))

    # Center point annotation
    center = (V0 + V1 + V2) / 3.0
    ax.scatter(*center, color="white", s=60, zorder=6,
               edgecolors="black", linewidths=1)
    ax.text(center[0] + 0.3, center[1] + 0.15,
            "Centroid (1/3, 1/3, 1/3)", fontsize=9,
            color=C_GRAY, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white",
                      edgecolor="#ccc", alpha=0.9))

    # Formula
    ax.text(0.3, 6.5,
            "Color(P) = w0*C0 + w1*C1 + w2*C2\n"
            "where w0 + w1 + w2 = 1",
            fontsize=10, color=C_GRAY, va="top",
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white",
                      edgecolor="#ccc", alpha=0.95))

    ax.set_xlim(0, 8)
    ax.set_ylim(0, 7)
    ax.set_aspect("equal")
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    ax.set_title("Barycentric Interpolation: Smooth Color Gradient",
                 fontsize=14, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(OUT / "barycentric_interp.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


if __name__ == "__main__":
    print("Generating Chapter 5 figures...")
    for name, fn in [
        ("edge_function", fig_edge_function),
        ("zbuffer", fig_zbuffer),
        ("barycentric_interp", fig_barycentric_interp),
    ]:
        fn()
        print(f"  ok  {name}.png")
    print(f"Done! Saved to {OUT}")
