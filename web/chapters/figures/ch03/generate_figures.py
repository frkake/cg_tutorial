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
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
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
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), facecolor=C_BG,
                             gridspec_kw={"right": 0.88})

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

    cbar_ax = fig.add_axes([0.91, 0.15, 0.015, 0.7])
    cb = fig.colorbar(im, cax=cbar_ax)
    cb.set_label("SDF value", fontsize=10)

    # Legend
    axes[0].text(-2.8, -2.5, "-- A (orange)\n-- B (purple)\nBlack = result boundary",
                 fontsize=8, color=C_GRAY,
                 bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                           edgecolor="#ccc", alpha=0.9))

    fig.suptitle("SDF Boolean Operations (2D)", fontsize=14, fontweight="bold")
    fig.savefig(OUT / "sdf_operations.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 4: Mesh Face Normals
# ──────────────────────────────────────────────
def fig_mesh_face_normals():
    fig = plt.figure(figsize=(9, 7), facecolor=C_BG)
    ax = fig.add_subplot(111, projection="3d")

    # A small mesh of 4 triangles forming a bumpy surface
    verts = np.array([
        [0.0, 0.0, 0.0],   # V0
        [2.0, 0.0, 0.0],   # V1
        [4.0, 0.0, 0.0],   # V2
        [1.0, 2.0, 0.5],   # V3
        [3.0, 2.0, 0.3],   # V4
        [2.0, 3.5, 0.8],   # V5
    ])
    faces = [[0, 1, 3], [1, 2, 4], [1, 4, 3], [3, 4, 5]]
    face_colors = [C_AXIS_Z, C_VEC_B, C_RESULT, C_VEC_A]

    for i, face in enumerate(faces):
        tri = [verts[f] for f in face]
        poly = Poly3DCollection([tri], alpha=0.2, facecolor=face_colors[i],
                                edgecolor=C_GRAY, lw=1.5)
        ax.add_collection3d(poly)

        # Compute and draw face normal
        v0, v1, v2 = verts[face[0]], verts[face[1]], verts[face[2]]
        center = (v0 + v1 + v2) / 3.0
        e1 = v1 - v0
        e2 = v2 - v0
        normal = np.cross(e1, e2)
        normal = normal / np.linalg.norm(normal) * 0.7
        ax.quiver(center[0], center[1], center[2],
                  normal[0], normal[1], normal[2],
                  color=face_colors[i], arrow_length_ratio=0.2, lw=2.5)
        ax.text(center[0] + normal[0] * 0.3,
                center[1] + normal[1] * 0.3,
                center[2] + normal[2] + 0.15,
                f"n{i}", fontsize=10, color=face_colors[i], fontweight="bold")

    # Draw vertices
    for i, v in enumerate(verts):
        ax.scatter(*v, color=C_AXIS_X, s=50, zorder=5, edgecolors="black", linewidths=0.5)
        ax.text(v[0] + 0.1, v[1] + 0.1, v[2] + 0.08,
                f"V{i}", fontsize=9, color=C_AXIS_X, fontweight="bold")

    ax.text(3.5, 0.0, -0.4,
            "Face Normal (面法線)\nn = (V1-V0) x (V2-V0)",
            fontsize=9, color=C_GRAY,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                      edgecolor="#ccc", alpha=0.9))

    ax.set_xlim(-0.5, 4.5)
    ax.set_ylim(-0.5, 4.0)
    ax.set_zlim(-0.5, 2.0)
    _style_3d(ax, "Face Normals (面法線)", elev=30, azim=-50)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_zticks([])
    fig.tight_layout()
    fig.savefig(OUT / "mesh_face_normals.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 5: Mesh Vertex Normals
# ──────────────────────────────────────────────
def fig_mesh_vertex_normals():
    fig = plt.figure(figsize=(9, 7), facecolor=C_BG)
    ax = fig.add_subplot(111, projection="3d")

    verts = np.array([
        [0.0, 0.0, 0.0],   # V0
        [2.0, 0.0, 0.0],   # V1
        [4.0, 0.0, 0.0],   # V2
        [1.0, 2.0, 0.5],   # V3
        [3.0, 2.0, 0.3],   # V4
        [2.0, 3.5, 0.8],   # V5
    ])
    faces = [[0, 1, 3], [1, 2, 4], [1, 4, 3], [3, 4, 5]]

    # Compute face normals
    face_normals = []
    for face in faces:
        v0, v1, v2 = verts[face[0]], verts[face[1]], verts[face[2]]
        e1 = v1 - v0
        e2 = v2 - v0
        n = np.cross(e1, e2)
        n = n / np.linalg.norm(n)
        face_normals.append(n)

    # Draw faces
    for i, face in enumerate(faces):
        tri = [verts[f] for f in face]
        poly = Poly3DCollection([tri], alpha=0.12, facecolor=C_AXIS_Z,
                                edgecolor=C_GRAY, lw=1.5)
        ax.add_collection3d(poly)

        # Draw face normals (thin, faded)
        v0, v1, v2 = verts[face[0]], verts[face[1]], verts[face[2]]
        center = (v0 + v1 + v2) / 3.0
        fn = face_normals[i] * 0.4
        ax.quiver(center[0], center[1], center[2],
                  fn[0], fn[1], fn[2],
                  color=C_GRAY, arrow_length_ratio=0.2, lw=1.0, alpha=0.5)

    # Compute vertex normals as area-weighted average
    vertex_normals = np.zeros_like(verts)
    for i, face in enumerate(faces):
        for vi in face:
            vertex_normals[vi] += face_normals[i]
    for i in range(len(verts)):
        norm = np.linalg.norm(vertex_normals[i])
        if norm > 1e-8:
            vertex_normals[i] /= norm

    # Draw vertex normals
    for i, v in enumerate(verts):
        ax.scatter(*v, color=C_AXIS_X, s=60, zorder=5, edgecolors="black", linewidths=0.5)
        ax.text(v[0] + 0.1, v[1] + 0.1, v[2] + 0.08,
                f"V{i}", fontsize=9, color=C_AXIS_X, fontweight="bold")
        vn = vertex_normals[i] * 0.7
        if np.linalg.norm(vn) > 1e-8:
            ax.quiver(v[0], v[1], v[2], vn[0], vn[1], vn[2],
                      color=C_RESULT, arrow_length_ratio=0.2, lw=2.5)

    ax.text(3.5, 0.0, -0.4,
            "Vertex Normal (頂点法線)\n= 隣接面法線の加重平均\n"
            "Teal = vertex normal\nGray = face normal",
            fontsize=9, color=C_GRAY,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                      edgecolor="#ccc", alpha=0.9))

    ax.set_xlim(-0.5, 4.5)
    ax.set_ylim(-0.5, 4.0)
    ax.set_zlim(-0.5, 2.0)
    _style_3d(ax, "Vertex Normals (頂点法線): Weighted Average", elev=30, azim=-50)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_zticks([])
    fig.tight_layout()
    fig.savefig(OUT / "mesh_vertex_normals.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 6: Half-Edge Data Structure
# ──────────────────────────────────────────────
def fig_halfedge_structure():
    fig, ax = plt.subplots(1, 1, figsize=(10, 7), facecolor=C_BG)
    ax.set_facecolor(C_BG)
    ax.set_xlim(-0.5, 8.5)
    ax.set_ylim(-1.0, 6.5)
    ax.set_aspect("equal")
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    # Two triangles sharing an edge
    V0 = np.array([1.0, 0.5])
    V1 = np.array([4.0, 0.5])
    V2 = np.array([2.5, 4.0])
    V3 = np.array([5.5, 3.5])

    # Draw faces
    tri1 = plt.Polygon([V0, V1, V2], fill=True, facecolor=C_AXIS_Z, alpha=0.08,
                        edgecolor="none")
    tri2 = plt.Polygon([V1, V3, V2], fill=True, facecolor=C_VEC_B, alpha=0.08,
                        edgecolor="none")
    ax.add_patch(tri1)
    ax.add_patch(tri2)

    # Draw half-edges with arrows (offset from edge center for twin visibility)
    def draw_halfedge(ax, start, end, color, label, offset_dir=1, lw=2):
        """Draw a half-edge arrow slightly offset from the edge."""
        mid = (start + end) / 2.0
        d = end - start
        perp = np.array([-d[1], d[0]])
        perp = perp / np.linalg.norm(perp) * 0.12 * offset_dir
        s = start + perp
        e = end + perp
        ax.annotate("", xy=e, xytext=s,
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=lw))
        label_pos = mid + perp * 2.5
        ax.text(label_pos[0], label_pos[1], label, fontsize=8, color=color,
                fontweight="bold", ha="center", va="center")

    # Face 0 half-edges (CCW: V0->V1->V2->V0)
    draw_halfedge(ax, V0, V1, C_AXIS_Z, "he0", offset_dir=1)
    draw_halfedge(ax, V1, V2, C_AXIS_Z, "he1", offset_dir=1)
    draw_halfedge(ax, V2, V0, C_AXIS_Z, "he2", offset_dir=1)

    # Face 1 half-edges (CCW: V1->V3->V2->V1)
    draw_halfedge(ax, V1, V3, C_VEC_B, "he3", offset_dir=1)
    draw_halfedge(ax, V3, V2, C_VEC_B, "he4", offset_dir=1)
    draw_halfedge(ax, V2, V1, C_VEC_B, "he5", offset_dir=-1)

    # Highlight shared edge and twins
    ax.plot([V1[0], V2[0]], [V1[1], V2[1]], color=C_VEC_A, lw=3, alpha=0.4, zorder=1)
    mid_shared = (V1 + V2) / 2.0
    ax.text(mid_shared[0] + 0.6, mid_shared[1] + 0.2, "Twin pair\n(he1 <-> he5)",
            fontsize=9, color=C_VEC_A, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white",
                      edgecolor=C_VEC_A, alpha=0.9))

    # Vertices
    for v, name in [(V0, "V0"), (V1, "V1"), (V2, "V2"), (V3, "V3")]:
        ax.scatter(*v, color=C_AXIS_X, s=100, zorder=5, edgecolors="black", linewidths=1)
        off = {"V0": (-0.3, -0.3), "V1": (0.15, -0.3), "V2": (-0.3, 0.2), "V3": (0.15, 0.2)}
        ax.text(v[0] + off[name][0], v[1] + off[name][1],
                name, fontsize=12, fontweight="bold", color=C_AXIS_X)

    # Face labels
    c1 = (V0 + V1 + V2) / 3.0
    c2 = (V1 + V3 + V2) / 3.0
    ax.text(c1[0], c1[1], "Face 0", fontsize=11, ha="center", va="center",
            color=C_AXIS_Z, fontweight="bold", alpha=0.6)
    ax.text(c2[0], c2[1], "Face 1", fontsize=11, ha="center", va="center",
            color=C_VEC_B, fontweight="bold", alpha=0.6)

    # Structure diagram on the right
    ax.text(6.5, 5.5,
            "Half-Edge Structure\n"
            "─────────────\n"
            "HalfEdge:\n"
            "  .vertex  → 始点\n"
            "  .twin    → 逆方向HE\n"
            "  .next    → 次のHE\n"
            "  .face    → 所属面\n"
            "─────────────\n"
            "Each edge has 2\n"
            "opposing half-edges",
            fontsize=9, color=C_GRAY, va="top",
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white",
                      edgecolor="#ccc", alpha=0.95))

    ax.set_title("Half-Edge Data Structure (ハーフエッジ構造)",
                 fontsize=14, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(OUT / "halfedge_structure.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 7: Mesh Quality
# ──────────────────────────────────────────────
def fig_mesh_quality():
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5), facecolor=C_BG)

    titles = [
        ("Good: Equilateral\n(良い: 正三角形)", C_RESULT),
        ("Acceptable: Moderate\n(許容: やや扁平)", C_VEC_A),
        ("Bad: Degenerate\n(悪い: 退縮三角形)", C_AXIS_X),
    ]
    triangles = [
        # Equilateral
        np.array([[2, 0.5], [4, 0.5], [3, 0.5 + math.sqrt(3)]]),
        # Moderate (isosceles, not terrible)
        np.array([[1.5, 0.5], [4.5, 0.5], [3, 3.0]]),
        # Degenerate (very thin / sliver)
        np.array([[0.5, 1.5], [5.5, 1.5], [3, 1.8]]),
    ]

    for ax, (title, color), tri in zip(axes, titles, triangles):
        ax.set_xlim(-0.5, 6.5)
        ax.set_ylim(-0.5, 4.5)
        ax.set_aspect("equal")
        ax.set_facecolor(C_BG)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])

        poly = plt.Polygon(tri, fill=True, facecolor=color, alpha=0.2,
                            edgecolor=color, lw=2.5)
        ax.add_patch(poly)

        # Draw vertices
        for i, v in enumerate(tri):
            ax.scatter(*v, color="black", s=40, zorder=5)

        # Compute and display angles
        for i in range(3):
            p0 = tri[i]
            p1 = tri[(i + 1) % 3]
            p2 = tri[(i + 2) % 3]
            e1 = p1 - p0
            e2 = p2 - p0
            cos_a = np.dot(e1, e2) / (np.linalg.norm(e1) * np.linalg.norm(e2))
            angle = math.degrees(math.acos(np.clip(cos_a, -1, 1)))
            # Place angle text near vertex
            bisect = (e1 / np.linalg.norm(e1) + e2 / np.linalg.norm(e2))
            if np.linalg.norm(bisect) > 1e-8:
                bisect = bisect / np.linalg.norm(bisect) * 0.6
            ax.text(p0[0] + bisect[0], p0[1] + bisect[1],
                    f"{angle:.0f}°", fontsize=9, ha="center", va="center",
                    color=color, fontweight="bold")

        # Aspect ratio metric
        edges = [np.linalg.norm(tri[(i+1)%3] - tri[i]) for i in range(3)]
        ar = max(edges) / min(edges)
        ax.text(3.0, -0.2, f"Edge ratio: {ar:.1f}",
                fontsize=10, ha="center", color=C_GRAY, fontweight="bold")

        ax.set_title(title, fontsize=11, fontweight="bold", color=color)

    fig.suptitle("Mesh Quality: Triangle Shape Comparison (メッシュ品質)",
                 fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "mesh_quality.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 8: Point Cloud Density
# ──────────────────────────────────────────────
def fig_pointcloud_density():
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5), facecolor=C_BG)

    rng = np.random.default_rng(42)
    counts = [50, 500, 5000]
    labels = [
        "Sparse (疎) — 50 pts",
        "Medium (中) — 500 pts",
        "Dense (密) — 5000 pts",
    ]

    for ax, n, label in zip(axes, counts, labels):
        # Sample points on a circle (2D cross section of sphere)
        theta = rng.uniform(0, 2 * np.pi, n)
        r = np.sqrt(rng.uniform(0.0, 1.0, n))  # uniform disk sampling
        x = r * np.cos(theta)
        y = r * np.sin(theta)

        ax.scatter(x, y, s=max(1, 20 - n // 300), color=C_AXIS_Z, alpha=0.6)
        circle = plt.Circle((0, 0), 1.0, fill=False, color=C_GRAY, lw=1.5, ls="--")
        ax.add_patch(circle)

        ax.set_xlim(-1.5, 1.5)
        ax.set_ylim(-1.5, 1.5)
        ax.set_aspect("equal")
        ax.set_facecolor(C_BG)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(label, fontsize=11, fontweight="bold")

    fig.suptitle("Point Cloud Density Comparison (点群密度の比較)",
                 fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "pointcloud_density.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 9: SDF Boolean Operations (detailed contour)
# ──────────────────────────────────────────────
def fig_sdf_boolean():
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), facecolor=C_BG,
                             gridspec_kw={"right": 0.88})

    grid = np.linspace(-3, 3, 400)
    X, Y = np.meshgrid(grid, grid)

    # Circle A at (-0.5, 0), r=1.3; Box B centered at (0.5, 0), half-size 1.0
    sdf_a = np.sqrt((X + 0.5) ** 2 + Y**2) - 1.3
    sdf_b = np.maximum(np.abs(X - 0.5), np.abs(Y)) - 1.0

    operations = [
        ("Union (和): min(A, B)", np.minimum(sdf_a, sdf_b)),
        ("Intersection (積): max(A, B)", np.maximum(sdf_a, sdf_b)),
        ("Difference (差): max(A, -B)", np.maximum(sdf_a, -sdf_b)),
    ]

    for ax, (title, sdf) in zip(axes, operations):
        # Draw contour levels
        levels = np.linspace(-2, 2, 21)
        im = ax.contourf(X, Y, sdf, levels=levels, cmap="RdBu_r", alpha=0.6)
        ax.contour(X, Y, sdf, levels=[0], colors=["black"], linewidths=2.5)
        # Show original outlines
        ax.contour(X, Y, sdf_a, levels=[0], colors=[C_VEC_A],
                   linewidths=1.2, linestyles="--")
        ax.contour(X, Y, sdf_b, levels=[0], colors=[C_VEC_B],
                   linewidths=1.2, linestyles="--")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_aspect("equal")
        ax.set_facecolor(C_BG)

    cbar_ax = fig.add_axes([0.91, 0.15, 0.015, 0.7])
    cb = fig.colorbar(im, cax=cbar_ax)
    cb.set_label("SDF value", fontsize=10)

    axes[0].text(-2.8, -2.5, "-- Circle A (orange)\n-- Box B (purple)\nBlack = result",
                 fontsize=8, color=C_GRAY,
                 bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                           edgecolor="#ccc", alpha=0.9))

    fig.suptitle("SDF Boolean Operations (ブーリアン演算)",
                 fontsize=14, fontweight="bold")
    fig.savefig(OUT / "sdf_boolean.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 10: Sphere Tracing
# ──────────────────────────────────────────────
def fig_sphere_tracing():
    fig, ax = plt.subplots(1, 1, figsize=(10, 6), facecolor=C_BG)
    ax.set_facecolor(C_BG)
    ax.set_xlim(-1, 10)
    ax.set_ylim(-3, 3.5)
    ax.set_aspect("equal")
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    # Scene: a circle (2D cross-section of sphere) at (7, 0), r=1.5
    scene_center = np.array([7.0, 0.0])
    scene_radius = 1.5
    circle = plt.Circle(scene_center, scene_radius, fill=True,
                         facecolor=C_AXIS_Z, alpha=0.15,
                         edgecolor=C_AXIS_Z, lw=2)
    ax.add_patch(circle)
    ax.text(scene_center[0], scene_center[1], "Object", fontsize=10,
            ha="center", va="center", color=C_AXIS_Z, fontweight="bold")

    # Ray origin and direction
    ray_o = np.array([0.0, 1.0])
    ray_d = np.array([1.0, -0.15])
    ray_d = ray_d / np.linalg.norm(ray_d)

    # Draw full ray
    ray_end = ray_o + ray_d * 10
    ax.plot([ray_o[0], ray_end[0]], [ray_o[1], ray_end[1]],
            color=C_VEC_A, lw=1, ls="--", alpha=0.4)
    ax.scatter(*ray_o, color=C_VEC_A, s=80, zorder=5)
    ax.text(ray_o[0] - 0.5, ray_o[1] + 0.3, "Origin", fontsize=10,
            color=C_VEC_A, fontweight="bold")

    # Sphere tracing steps
    t = 0.0
    step_colors = [C_AXIS_X, C_VEC_A, C_VEC_B, C_RESULT, "#e3b341"]
    for step in range(5):
        p = ray_o + ray_d * t
        # SDF: distance to circle
        sdf_val = np.linalg.norm(p - scene_center) - scene_radius
        if sdf_val < 0.05:
            # Hit!
            ax.scatter(*p, color=C_AXIS_X, s=100, zorder=6, marker="*",
                       edgecolors="black", linewidths=0.5)
            ax.text(p[0] + 0.2, p[1] + 0.3, f"HIT! (step {step})",
                    fontsize=10, color=C_AXIS_X, fontweight="bold")
            break

        color = step_colors[step % len(step_colors)]
        # Draw SDF circle (march sphere)
        sdf_circle = plt.Circle(p, sdf_val, fill=False,
                                 color=color, lw=1.5, ls="-", alpha=0.6)
        ax.add_patch(sdf_circle)
        ax.scatter(*p, color=color, s=50, zorder=5)
        ax.text(p[0], p[1] + 0.3, f"p{step}\nd={sdf_val:.2f}",
                fontsize=8, ha="center", color=color, fontweight="bold")

        # Advance along ray by SDF distance
        t += sdf_val

    # Legend
    ax.text(0.0, -2.5,
            "Sphere Tracing:\n"
            "1. Evaluate SDF at current point\n"
            "2. Step forward by SDF distance (safe)\n"
            "3. Repeat until SDF ≈ 0 (hit)",
            fontsize=9, color=C_GRAY,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white",
                      edgecolor="#ccc", alpha=0.95))

    ax.set_title("Sphere Tracing (スフィアトレーシング)",
                 fontsize=14, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(OUT / "sphere_tracing.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 11: SDF Slices
# ──────────────────────────────────────────────
def fig_sdf_slices():
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), facecolor=C_BG,
                             gridspec_kw={"right": 0.88})

    grid = np.linspace(-2, 2, 300)
    X, Y = np.meshgrid(grid, grid)

    slices = [
        ("z = 0 (center)", 0.0),
        ("z = 0.5", 0.5),
        ("z = 0.9", 0.9),
    ]

    for ax, (title, z_val) in zip(axes, slices):
        sdf = np.sqrt(X**2 + Y**2 + z_val**2) - 1.0
        im = ax.imshow(sdf, extent=[-2, 2, -2, 2], origin="lower",
                       cmap="coolwarm", vmin=-1.2, vmax=1.2)
        ax.contour(X, Y, sdf, levels=[0], colors=["black"], linewidths=2)
        ax.contour(X, Y, sdf, levels=np.arange(-1, 1.5, 0.25),
                   colors=[C_GRAY], linewidths=0.5, alpha=0.5)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_aspect("equal")

    cbar_ax = fig.add_axes([0.91, 0.15, 0.015, 0.7])
    cb = fig.colorbar(im, cax=cbar_ax)
    cb.set_label("SDF distance", fontsize=10)

    fig.suptitle("Sphere SDF Cross-Sections (球SDFの断面スライス)",
                 fontsize=14, fontweight="bold")
    fig.savefig(OUT / "sdf_slices.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 12: Voxel Resolution Comparison
# ──────────────────────────────────────────────
def fig_voxel_resolution():
    fig = plt.figure(figsize=(14, 5), facecolor=C_BG)

    resolutions = [4, 8, 16]
    labels = ["Low (4³)", "Medium (8³)", "High (16³)"]

    for idx, (n_vox, label) in enumerate(zip(resolutions, labels)):
        ax = fig.add_subplot(1, 3, idx + 1, projection="3d")

        coords = np.linspace(-1, 1, n_vox + 1)
        centers = (coords[:-1] + coords[1:]) / 2.0
        cx, cy, cz = np.meshgrid(centers, centers, centers)
        dist = np.sqrt(cx**2 + cy**2 + cz**2)
        mask = dist <= 1.0
        filled = np.zeros((n_vox, n_vox, n_vox), dtype=bool)
        filled[mask] = True
        colors_vox = np.empty(filled.shape, dtype=object)
        colors_vox[filled] = C_AXIS_Z
        ax.voxels(filled, facecolors=colors_vox, edgecolor="#999",
                  alpha=0.3, linewidth=0.3)
        ax.set_xlim(0, n_vox)
        ax.set_ylim(0, n_vox)
        ax.set_zlim(0, n_vox)
        ax.set_title(f"{label}\n({filled.sum()} voxels)", fontsize=11, fontweight="bold")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_zticks([])
        ax.xaxis.pane.fill = False
        ax.yaxis.pane.fill = False
        ax.zaxis.pane.fill = False
        ax.view_init(elev=20, azim=-60)

    fig.suptitle("Voxel Resolution Comparison (ボクセル解像度の比較)",
                 fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "voxel_resolution.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


if __name__ == "__main__":
    print("Generating Chapter 3 figures...")
    for name, fn in [
        ("mesh_representation", fig_mesh_representation),
        ("four_representations", fig_four_representations),
        ("sdf_operations", fig_sdf_operations),
        ("mesh_face_normals", fig_mesh_face_normals),
        ("mesh_vertex_normals", fig_mesh_vertex_normals),
        ("halfedge_structure", fig_halfedge_structure),
        ("mesh_quality", fig_mesh_quality),
        ("pointcloud_density", fig_pointcloud_density),
        ("sdf_boolean", fig_sdf_boolean),
        ("sphere_tracing", fig_sphere_tracing),
        ("sdf_slices", fig_sdf_slices),
        ("voxel_resolution", fig_voxel_resolution),
    ]:
        fn()
        print(f"  ok  {name}.png")
    print(f"Done! Saved to {OUT}")
