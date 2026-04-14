"""Generate all figures for Chapter 3 (3D Representations).

Usage:
    uv run python docs/textbook/figures/ch03/generate_figures.py

Output: docs/textbook/figures/ch03/*.png
"""

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import matplotlib.tri as mtri
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
from mpl_toolkits.mplot3d.art3d import Poly3DCollection, Line3DCollection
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


def _style_3d(ax, title="", elev=25, azim=-60):
    ax.set_xlabel("X", color=C_AXIS_X, fontweight="bold", fontsize=12)
    ax.set_ylabel("Y", color=C_AXIS_Y, fontweight="bold", fontsize=12)
    ax.set_zlabel("Z", color=C_AXIS_Z, fontweight="bold", fontsize=12)
    ax.view_init(elev=elev, azim=azim)
    if title:
        ax.set_title(title, fontsize=13, fontweight="bold", pad=14)
    ax.xaxis.pane.fill = False
    ax.yaxis.pane.fill = False
    ax.zaxis.pane.fill = False


# ──────────────────────────────────────────────
# Fig 1: Mesh Representation
# ──────────────────────────────────────────────
def fig_mesh_representation():
    fig = plt.figure(figsize=(9, 7), facecolor=C_BG)
    ax = fig.add_subplot(111, projection="3d")

    # Define a small mesh: two triangles sharing an edge
    verts = np.array([
        [0.0, 0.0, 0.0],   # V0
        [2.0, 0.0, 0.0],   # V1
        [1.0, 1.8, 0.0],   # V2
        [3.0, 1.5, 0.3],   # V3
    ])
    faces = [[0, 1, 2], [1, 3, 2]]

    # Draw faces with transparency
    for i, face in enumerate(faces):
        tri = [verts[f] for f in face]
        color = C_AXIS_Z if i == 0 else C_VEC_B
        poly = Poly3DCollection([tri], alpha=0.15, facecolor=color,
                                edgecolor=color, lw=0.5)
        ax.add_collection3d(poly)

    # Draw edges
    edges = [(0, 1), (1, 2), (2, 0), (1, 3), (3, 2)]
    for i0, i1 in edges:
        p0, p1 = verts[i0], verts[i1]
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], [p0[2], p1[2]],
                color=C_GRAY, lw=2, zorder=3)

    # Draw vertices
    for i, v in enumerate(verts):
        ax.scatter(*v, color=C_AXIS_X, s=80, zorder=5, edgecolors="black", linewidths=0.5)
        offset = np.array([0.1, 0.1, 0.08])
        ax.text(v[0] + offset[0], v[1] + offset[1], v[2] + offset[2],
                f"V{i}", fontsize=12, fontweight="bold", color=C_AXIS_X)

    # Face normals
    for i, face in enumerate(faces):
        v0, v1, v2 = verts[face[0]], verts[face[1]], verts[face[2]]
        center = (v0 + v1 + v2) / 3.0
        e1 = v1 - v0
        e2 = v2 - v0
        normal = np.cross(e1, e2)
        normal = normal / np.linalg.norm(normal) * 0.6
        ax.quiver(center[0], center[1], center[2],
                  normal[0], normal[1], normal[2],
                  color=C_VEC_A, arrow_length_ratio=0.2, lw=2.5)
        ax.text(center[0] + normal[0] * 0.5, center[1] + normal[1] * 0.5,
                center[2] + normal[2] + 0.15,
                f"n_f{i}", fontsize=10, color=C_VEC_A, fontweight="bold")

    # Vertex normal at V2 (shared vertex) - average of face normals
    f0_verts = [verts[j] for j in faces[0]]
    f1_verts = [verts[j] for j in faces[1]]
    n0 = np.cross(f0_verts[1] - f0_verts[0], f0_verts[2] - f0_verts[0])
    n0 = n0 / np.linalg.norm(n0)
    n1 = np.cross(f1_verts[1] - f1_verts[0], f1_verts[2] - f1_verts[0])
    n1 = n1 / np.linalg.norm(n1)
    vn = (n0 + n1) / 2.0
    vn = vn / np.linalg.norm(vn) * 0.7
    v2 = verts[2]
    ax.quiver(v2[0], v2[1], v2[2], vn[0], vn[1], vn[2],
              color=C_RESULT, arrow_length_ratio=0.2, lw=2.5)
    ax.text(v2[0] + vn[0] + 0.1, v2[1] + vn[1], v2[2] + vn[2] + 0.15,
            "n_v2", fontsize=10, color=C_RESULT, fontweight="bold")

    # Legend annotations
    ax.text(2.5, 0.0, -0.5, "Red dots = vertices\nGray lines = edges\n"
            "Orange arrows = face normals\nTeal arrow = vertex normal",
            fontsize=9, color=C_GRAY,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                      edgecolor="#ccc", alpha=0.9))

    ax.set_xlim(-0.5, 3.5)
    ax.set_ylim(-0.5, 2.5)
    ax.set_zlim(-0.5, 1.5)
    _style_3d(ax, "Triangle Mesh: Vertices, Edges, Faces, Normals", elev=30, azim=-50)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_zticks([])
    fig.tight_layout()
    fig.savefig(OUT / "mesh_representation.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 2: Four Representations of a sphere
# ──────────────────────────────────────────────
def fig_four_representations():
    fig = plt.figure(figsize=(14, 4), facecolor=C_BG)

    # --- Panel 1: Triangle Mesh ---
    ax1 = fig.add_subplot(1, 4, 1, projection="3d")
    u = np.linspace(0, 2 * np.pi, 16)
    v = np.linspace(0, np.pi, 10)
    x = np.outer(np.cos(u), np.sin(v))
    y = np.outer(np.sin(u), np.sin(v))
    z = np.outer(np.ones_like(u), np.cos(v))
    ax1.plot_wireframe(x, y, z, color=C_AXIS_Z, lw=0.5, alpha=0.6)
    ax1.set_xlim(-1.3, 1.3)
    ax1.set_ylim(-1.3, 1.3)
    ax1.set_zlim(-1.3, 1.3)
    ax1.set_title("Triangle Mesh", fontsize=11, fontweight="bold", pad=8)
    ax1.set_xticks([])
    ax1.set_yticks([])
    ax1.set_zticks([])
    ax1.xaxis.pane.fill = False
    ax1.yaxis.pane.fill = False
    ax1.zaxis.pane.fill = False
    ax1.view_init(elev=20, azim=-60)

    # --- Panel 2: Point Cloud ---
    ax2 = fig.add_subplot(1, 4, 2, projection="3d")
    rng = np.random.default_rng(42)
    phi = rng.uniform(0, 2 * np.pi, 400)
    cos_theta = rng.uniform(-1, 1, 400)
    theta = np.arccos(cos_theta)
    px = np.sin(theta) * np.cos(phi)
    py = np.sin(theta) * np.sin(phi)
    pz = np.cos(theta)
    ax2.scatter(px, py, pz, c=pz, cmap="viridis", s=4, alpha=0.8)
    ax2.set_xlim(-1.3, 1.3)
    ax2.set_ylim(-1.3, 1.3)
    ax2.set_zlim(-1.3, 1.3)
    ax2.set_title("Point Cloud", fontsize=11, fontweight="bold", pad=8)
    ax2.set_xticks([])
    ax2.set_yticks([])
    ax2.set_zticks([])
    ax2.xaxis.pane.fill = False
    ax2.yaxis.pane.fill = False
    ax2.zaxis.pane.fill = False
    ax2.view_init(elev=20, azim=-60)

    # --- Panel 3: SDF (2D cross-section heatmap) ---
    ax3 = fig.add_subplot(1, 4, 3)
    grid = np.linspace(-2, 2, 200)
    X, Y = np.meshgrid(grid, grid)
    sdf = np.sqrt(X**2 + Y**2) - 1.0  # sphere SDF
    im = ax3.imshow(sdf, extent=[-2, 2, -2, 2], origin="lower",
                    cmap="RdBu_r", vmin=-1.5, vmax=1.5)
    ax3.contour(X, Y, sdf, levels=[0], colors=["black"], linewidths=2)
    ax3.set_title("SDF (cross-section)", fontsize=11, fontweight="bold", pad=8)
    ax3.set_xticks([])
    ax3.set_yticks([])
    ax3.set_aspect("equal")
    cb = fig.colorbar(im, ax=ax3, fraction=0.046, pad=0.04)
    cb.set_label("distance", fontsize=9)

    # --- Panel 4: Voxel Grid ---
    ax4 = fig.add_subplot(1, 4, 4, projection="3d")
    n_vox = 8
    coords = np.linspace(-1, 1, n_vox + 1)
    centers = (coords[:-1] + coords[1:]) / 2.0
    cx, cy, cz = np.meshgrid(centers, centers, centers)
    dist = np.sqrt(cx**2 + cy**2 + cz**2)
    mask = dist <= 1.0
    filled = np.zeros((n_vox, n_vox, n_vox), dtype=bool)
    filled[mask] = True
    colors_vox = np.empty(filled.shape, dtype=object)
    colors_vox[filled] = C_AXIS_Z
    ax4.voxels(filled, facecolors=colors_vox, edgecolor="#999", alpha=0.3, linewidth=0.3)
    ax4.set_xlim(0, n_vox)
    ax4.set_ylim(0, n_vox)
    ax4.set_zlim(0, n_vox)
    ax4.set_title("Voxel Grid", fontsize=11, fontweight="bold", pad=8)
    ax4.set_xticks([])
    ax4.set_yticks([])
    ax4.set_zticks([])
    ax4.xaxis.pane.fill = False
    ax4.yaxis.pane.fill = False
    ax4.zaxis.pane.fill = False
    ax4.view_init(elev=20, azim=-60)

    fig.suptitle("Four Ways to Represent a Sphere", fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "four_representations.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 3: SDF Boolean Operations (2D)
# ──────────────────────────────────────────────
def fig_sdf_operations():
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5), facecolor=C_BG)

    grid = np.linspace(-3, 3, 400)
    X, Y = np.meshgrid(grid, grid)

    # Two circles: A centered at (-0.5, 0), B at (0.5, 0), radius 1.2
    sdf_a = np.sqrt((X + 0.6) ** 2 + Y**2) - 1.2
    sdf_b = np.sqrt((X - 0.6) ** 2 + Y**2) - 1.2

    operations = [
        ("Union: min(A, B)", np.minimum(sdf_a, sdf_b)),
        ("Intersection: max(A, B)", np.maximum(sdf_a, sdf_b)),
        ("Subtraction: max(A, -B)", np.maximum(sdf_a, -sdf_b)),
    ]

    for ax, (title, sdf) in zip(axes, operations):
        im = ax.imshow(sdf, extent=[-3, 3, -3, 3], origin="lower",
                       cmap="RdBu_r", vmin=-1.5, vmax=1.5)
        ax.contour(X, Y, sdf, levels=[0], colors=["black"], linewidths=2.5)
        # Show original circle outlines
        ax.contour(X, Y, sdf_a, levels=[0], colors=[C_VEC_A],
                   linewidths=1, linestyles="--")
        ax.contour(X, Y, sdf_b, levels=[0], colors=[C_VEC_B],
                   linewidths=1, linestyles="--")
        ax.set_title(title, fontsize=12, fontweight="bold")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_aspect("equal")

    # Shared colorbar
    cb = fig.colorbar(im, ax=axes, fraction=0.02, pad=0.02)
    cb.set_label("SDF value", fontsize=10)

    # Legend
    axes[0].text(-2.8, -2.5, "-- A (orange)\n-- B (purple)\nBlack = result boundary",
                 fontsize=8, color=C_GRAY,
                 bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                           edgecolor="#ccc", alpha=0.9))

    fig.suptitle("SDF Boolean Operations (2D)", fontsize=14, fontweight="bold", y=1.01)
    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "sdf_operations.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


if __name__ == "__main__":
    print("Generating Chapter 3 figures...")
    for name, fn in [
        ("mesh_representation", fig_mesh_representation),
        ("four_representations", fig_four_representations),
        ("sdf_operations", fig_sdf_operations),
    ]:
        fn()
        print(f"  ok  {name}.png")
    print(f"Done! Saved to {OUT}")
