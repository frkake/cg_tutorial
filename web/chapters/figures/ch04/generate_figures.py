"""Generate all figures for Chapter 4 (Ray Intersection).

Usage:
    uv run python docs/textbook/figures/ch04/generate_figures.py

Output: docs/textbook/figures/ch04/*.png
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

C_AXIS_X = "#e74c3c"
C_AXIS_Y = "#2ecc71"
C_AXIS_Z = "#3498db"
C_VEC_A = "#e67e22"
C_VEC_B = "#9b59b6"
C_RESULT = "#1abc9c"
C_GRAY = "#7f8c8d"
C_BG = "#fafafa"


# ──────────────────────────────────────────────
# Fig 1: Ray-Sphere Intersection (3 discriminant cases)
# ──────────────────────────────────────────────
def fig_ray_sphere():
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5), facecolor=C_BG)

    cases = [
        ("Two intersections (D > 0)", (0.0, 0.0), (1.0, 0.0), (3.0, 0.0), 1.2),
        ("One intersection (D = 0)", (0.0, 1.2), (1.0, 0.0), (3.0, 0.0), 1.2),
        ("No intersection (D < 0)", (0.0, 2.0), (1.0, 0.0), (3.0, 0.0), 1.2),
    ]

    for ax, (title, origin, direction, center, radius) in zip(axes, cases):
        ax.set_xlim(-1, 6)
        ax.set_ylim(-2.5, 3)
        ax.set_aspect("equal")
        ax.set_facecolor(C_BG)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])

        # Draw sphere (circle)
        circle = plt.Circle(center, radius, fill=False, color=C_AXIS_Z,
                            lw=2.5, linestyle="-")
        ax.add_patch(circle)
        ax.scatter(*center, color=C_AXIS_Z, s=30, zorder=5)
        ax.text(center[0], center[1] - 0.3, "C", fontsize=10,
                ha="center", color=C_AXIS_Z, fontweight="bold")

        # Draw ray
        o = np.array(origin)
        d = np.array(direction)
        d = d / np.linalg.norm(d)
        ray_end = o + d * 5.5
        ax.annotate("", xy=ray_end, xytext=o,
                    arrowprops=dict(arrowstyle="-|>", color=C_VEC_A, lw=2))
        ax.scatter(*o, color=C_VEC_A, s=50, zorder=5)
        ax.text(o[0] - 0.3, o[1] + 0.2, "O", fontsize=10,
                color=C_VEC_A, fontweight="bold")
        ax.text(ray_end[0] - 0.8, ray_end[1] + 0.25, "r(t) = O + td",
                fontsize=9, color=C_VEC_A)

        # Compute intersections analytically
        oc = o - np.array(center)
        a_coef = np.dot(d, d)
        b_coef = 2.0 * np.dot(oc, d)
        c_coef = np.dot(oc, oc) - radius**2
        disc = b_coef**2 - 4 * a_coef * c_coef

        if disc > 1e-6:
            t1 = (-b_coef - math.sqrt(disc)) / (2 * a_coef)
            t2 = (-b_coef + math.sqrt(disc)) / (2 * a_coef)
            for t in [t1, t2]:
                pt = o + d * t
                ax.scatter(*pt, color=C_AXIS_X, s=70, zorder=6,
                           edgecolors="black", linewidths=0.5)
                ax.text(pt[0] + 0.1, pt[1] + 0.25, f"t={t:.1f}",
                        fontsize=9, color=C_AXIS_X, fontweight="bold")
        elif disc > -1e-6:
            t1 = -b_coef / (2 * a_coef)
            pt = o + d * t1
            ax.scatter(*pt, color=C_AXIS_X, s=70, zorder=6,
                       edgecolors="black", linewidths=0.5)
            ax.text(pt[0] + 0.1, pt[1] + 0.25, f"t={t1:.1f}",
                    fontsize=9, color=C_AXIS_X, fontweight="bold")

        disc_label = f"D = {disc:.2f}"
        ax.text(3.0, -2.0, disc_label, fontsize=10, ha="center",
                fontweight="bold", color=C_GRAY,
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#ccc"))

        ax.set_title(title, fontsize=11, fontweight="bold")

    fig.suptitle("Ray-Sphere Intersection: Discriminant Cases",
                 fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "ray_sphere.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 2: Moller-Trumbore (ray-triangle, barycentric)
# ──────────────────────────────────────────────
def fig_moller_trumbore():
    fig, ax = plt.subplots(1, 1, figsize=(8, 7), facecolor=C_BG)
    ax.set_xlim(-0.5, 5)
    ax.set_ylim(-0.5, 5)
    ax.set_aspect("equal")
    ax.set_facecolor(C_BG)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    # Triangle vertices
    V0 = np.array([0.5, 0.5])
    V1 = np.array([4.5, 0.5])
    V2 = np.array([2.0, 4.5])
    tri = plt.Polygon([V0, V1, V2], fill=True, facecolor=C_AXIS_Z,
                      alpha=0.12, edgecolor=C_AXIS_Z, lw=2.5)
    ax.add_patch(tri)

    # Vertex labels
    for v, name in [(V0, "V0"), (V1, "V1"), (V2, "V2")]:
        ax.scatter(*v, color=C_AXIS_X, s=80, zorder=5,
                   edgecolors="black", linewidths=0.5)
        offset = {"V0": (-0.35, -0.25), "V1": (0.15, -0.25), "V2": (-0.1, 0.2)}
        ax.text(v[0] + offset[name][0], v[1] + offset[name][1],
                name, fontsize=12, fontweight="bold", color=C_AXIS_X)

    # Hit point P with barycentric coords
    u_bc, v_bc = 0.3, 0.25
    w_bc = 1.0 - u_bc - v_bc
    P = w_bc * V0 + u_bc * V1 + v_bc * V2
    ax.scatter(*P, color=C_VEC_A, s=100, zorder=6, edgecolors="black", linewidths=0.5)
    ax.text(P[0] + 0.15, P[1] + 0.15,
            f"P (u={u_bc:.2f}, v={v_bc:.2f}, w={w_bc:.2f})",
            fontsize=10, color=C_VEC_A, fontweight="bold")

    # Sub-triangles for barycentric visualization
    # w region (opposite V0)
    sub1 = plt.Polygon([P, V1, V2], fill=True, facecolor=C_AXIS_X, alpha=0.08, edgecolor=C_AXIS_X, lw=1, ls="--")
    ax.add_patch(sub1)
    c1 = (P + V1 + V2) / 3
    ax.text(c1[0], c1[1], "w", fontsize=14, ha="center", va="center",
            color=C_AXIS_X, fontweight="bold", alpha=0.6)

    # u region (opposite V1 -- note: weight opposite to vertex)
    sub2 = plt.Polygon([P, V0, V2], fill=True, facecolor=C_VEC_B, alpha=0.08, edgecolor=C_VEC_B, lw=1, ls="--")
    ax.add_patch(sub2)
    c2 = (P + V0 + V2) / 3
    # Actually u is the weight for V1, so the sub-triangle opposite V1 is (P, V0, V2)
    # Let's label by convention: u corresponds to V1 edge
    ax.text(c2[0] - 0.1, c2[1], "u", fontsize=14, ha="center", va="center",
            color=C_VEC_B, fontweight="bold", alpha=0.6)

    sub3 = plt.Polygon([P, V0, V1], fill=True, facecolor=C_RESULT, alpha=0.08, edgecolor=C_RESULT, lw=1, ls="--")
    ax.add_patch(sub3)
    c3 = (P + V0 + V1) / 3
    ax.text(c3[0], c3[1], "v", fontsize=14, ha="center", va="center",
            color=C_RESULT, fontweight="bold", alpha=0.6)

    # Draw dashed lines from P to vertices
    for v in [V0, V1, V2]:
        ax.plot([P[0], v[0]], [P[1], v[1]], color=C_GRAY, lw=1, ls=":", alpha=0.5)

    # Ray coming from above-left
    ray_origin = np.array([0.5, 4.5])
    ray_dir = P - ray_origin
    ray_dir_norm = ray_dir / np.linalg.norm(ray_dir)
    ax.annotate("", xy=P, xytext=ray_origin,
                arrowprops=dict(arrowstyle="-|>", color=C_VEC_A, lw=2))
    ax.text(ray_origin[0] - 0.3, ray_origin[1], "Ray", fontsize=11,
            color=C_VEC_A, fontweight="bold")

    # Formula box
    ax.text(3.2, 4.2, "P = (1-u-v)V0 + uV1 + vV2\n"
            "Valid hit: u >= 0, v >= 0, u+v <= 1",
            fontsize=10, color=C_GRAY,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white",
                      edgecolor="#ccc", alpha=0.95))

    ax.set_title("Moller-Trumbore: Ray-Triangle Intersection\nBarycentric Coordinates",
                 fontsize=13, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(OUT / "moller_trumbore.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 3: Ray-AABB Slab Test
# ──────────────────────────────────────────────
def fig_ray_aabb():
    fig, ax = plt.subplots(1, 1, figsize=(9, 7), facecolor=C_BG)
    ax.set_xlim(-1, 9)
    ax.set_ylim(-1, 7)
    ax.set_aspect("equal")
    ax.set_facecolor(C_BG)
    for sp in ax.spines.values():
        sp.set_visible(False)

    # AABB
    bmin = np.array([3.0, 1.5])
    bmax = np.array([7.0, 5.0])
    rect = patches.Rectangle(bmin, bmax[0] - bmin[0], bmax[1] - bmin[1],
                              fill=True, facecolor=C_AXIS_Z, alpha=0.1,
                              edgecolor=C_AXIS_Z, lw=2.5)
    ax.add_patch(rect)
    ax.text(5.0, 3.25, "AABB", fontsize=14, ha="center", va="center",
            color=C_AXIS_Z, fontweight="bold", alpha=0.5)

    # Ray
    ray_o = np.array([0.5, 0.5])
    ray_d = np.array([1.0, 0.65])
    ray_d = ray_d / np.linalg.norm(ray_d)

    # Compute slab intersections
    # X slabs
    tx1 = (bmin[0] - ray_o[0]) / ray_d[0]
    tx2 = (bmax[0] - ray_o[0]) / ray_d[0]
    # Y slabs
    ty1 = (bmin[1] - ray_o[1]) / ray_d[1]
    ty2 = (bmax[1] - ray_o[1]) / ray_d[1]

    t_enter = max(min(tx1, tx2), min(ty1, ty2))
    t_exit = min(max(tx1, tx2), max(ty1, ty2))

    # Draw extended slab lines
    # X slab boundaries (vertical lines, extend beyond view)
    for xval, label in [(bmin[0], "x_min"), (bmax[0], "x_max")]:
        ax.axvline(xval, color=C_AXIS_X, lw=1.5, ls="--", alpha=0.4)
        ax.text(xval + 0.1, 6.5, label, fontsize=9, color=C_AXIS_X, fontweight="bold")
    # Y slab boundaries (horizontal lines)
    for yval, label in [(bmin[1], "y_min"), (bmax[1], "y_max")]:
        ax.axhline(yval, color=C_AXIS_Y, lw=1.5, ls="--", alpha=0.4)
        ax.text(8.2, yval + 0.1, label, fontsize=9, color=C_AXIS_Y, fontweight="bold")

    # Draw ray
    ray_end = ray_o + ray_d * 11
    ax.annotate("", xy=(ray_end[0], ray_end[1]), xytext=ray_o,
                arrowprops=dict(arrowstyle="-|>", color=C_VEC_A, lw=2))
    ax.scatter(*ray_o, color=C_VEC_A, s=60, zorder=5)
    ax.text(ray_o[0] - 0.4, ray_o[1] + 0.2, "O", fontsize=11,
            color=C_VEC_A, fontweight="bold")

    # Mark intersection t-values on the ray
    all_ts = [
        (tx1, "tx1", C_AXIS_X),
        (tx2, "tx2", C_AXIS_X),
        (ty1, "ty1", C_AXIS_Y),
        (ty2, "ty2", C_AXIS_Y),
    ]
    for t, label, color in all_ts:
        pt = ray_o + ray_d * t
        if -1 < pt[0] < 9 and -1 < pt[1] < 7:
            ax.scatter(*pt, color=color, s=60, zorder=6, edgecolors="black", linewidths=0.5)
            ax.text(pt[0] + 0.15, pt[1] + 0.25, f"{label}={t:.1f}",
                    fontsize=9, color=color, fontweight="bold")

    # Highlight entry and exit
    p_enter = ray_o + ray_d * t_enter
    p_exit = ray_o + ray_d * t_exit
    ax.scatter(*p_enter, color=C_RESULT, s=120, zorder=7, marker="D",
               edgecolors="black", linewidths=1)
    ax.text(p_enter[0] - 0.8, p_enter[1] - 0.5,
            f"ENTER\nt={t_enter:.1f}", fontsize=9, color=C_RESULT, fontweight="bold")
    ax.scatter(*p_exit, color=C_AXIS_X, s=120, zorder=7, marker="D",
               edgecolors="black", linewidths=1)
    ax.text(p_exit[0] + 0.2, p_exit[1] - 0.5,
            f"EXIT\nt={t_exit:.1f}", fontsize=9, color=C_AXIS_X, fontweight="bold")

    # Highlight the segment inside AABB
    ax.plot([p_enter[0], p_exit[0]], [p_enter[1], p_exit[1]],
            color=C_RESULT, lw=4, alpha=0.5, solid_capstyle="round")

    # Formula
    ax.text(0.5, 6.0,
            "t_enter = max(min(tx1,tx2), min(ty1,ty2))\n"
            "t_exit  = min(max(tx1,tx2), max(ty1,ty2))\n"
            "Hit if t_enter <= t_exit and t_exit >= 0",
            fontsize=9, color=C_GRAY,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white",
                      edgecolor="#ccc", alpha=0.95))

    ax.set_xticks(range(0, 9))
    ax.set_yticks(range(0, 7))
    ax.tick_params(labelsize=7, colors=C_GRAY)
    ax.grid(True, alpha=0.15)

    ax.set_title("Ray-AABB Slab Test", fontsize=14, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(OUT / "ray_aabb.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 4: AABB Slab Method (3-axis)
# ──────────────────────────────────────────────
def fig_aabb_slab():
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5), facecolor=C_BG)

    bmin = np.array([3.0, 1.5])
    bmax = np.array([6.0, 4.5])
    ray_o = np.array([0.5, 0.5])
    ray_d = np.array([1.0, 0.6])
    ray_d = ray_d / np.linalg.norm(ray_d)

    slab_info = [
        ("X-Slab", 0, C_AXIS_X, "x"),
        ("Y-Slab", 1, C_AXIS_Y, "y"),
        ("Combined (Hit region)", None, C_RESULT, "both"),
    ]

    # Precompute t-values
    tx1 = (bmin[0] - ray_o[0]) / ray_d[0]
    tx2 = (bmax[0] - ray_o[0]) / ray_d[0]
    ty1 = (bmin[1] - ray_o[1]) / ray_d[1]
    ty2 = (bmax[1] - ray_o[1]) / ray_d[1]

    for ax, (title, axis_idx, color, mode) in zip(axes, slab_info):
        ax.set_xlim(-0.5, 8.5)
        ax.set_ylim(-0.5, 6.5)
        ax.set_aspect("equal")
        ax.set_facecolor(C_BG)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])

        # Draw AABB
        rect = patches.Rectangle(bmin, bmax[0] - bmin[0], bmax[1] - bmin[1],
                                  fill=True, facecolor=C_AXIS_Z, alpha=0.08,
                                  edgecolor=C_AXIS_Z, lw=2)
        ax.add_patch(rect)

        # Draw ray
        ray_end = ray_o + ray_d * 10
        ax.plot([ray_o[0], ray_end[0]], [ray_o[1], ray_end[1]],
                color=C_VEC_A, lw=1.5, alpha=0.6)
        ax.scatter(*ray_o, color=C_VEC_A, s=50, zorder=5)

        if mode == "x":
            # Highlight X slab
            ax.axvspan(bmin[0], bmax[0], alpha=0.15, color=C_AXIS_X)
            ax.axvline(bmin[0], color=C_AXIS_X, lw=2, ls="--")
            ax.axvline(bmax[0], color=C_AXIS_X, lw=2, ls="--")
            # Mark interval on ray
            for t, label in [(tx1, f"tx1={tx1:.1f}"), (tx2, f"tx2={tx2:.1f}")]:
                pt = ray_o + ray_d * t
                ax.scatter(*pt, color=C_AXIS_X, s=70, zorder=6,
                           edgecolors="black", linewidths=0.5)
                ax.text(pt[0] + 0.15, pt[1] + 0.25, label, fontsize=8,
                        color=C_AXIS_X, fontweight="bold")
            # Highlight segment
            p1 = ray_o + ray_d * min(tx1, tx2)
            p2 = ray_o + ray_d * max(tx1, tx2)
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=C_AXIS_X, lw=5, alpha=0.4)

        elif mode == "y":
            ax.axhspan(bmin[1], bmax[1], alpha=0.15, color=C_AXIS_Y)
            ax.axhline(bmin[1], color=C_AXIS_Y, lw=2, ls="--")
            ax.axhline(bmax[1], color=C_AXIS_Y, lw=2, ls="--")
            for t, label in [(ty1, f"ty1={ty1:.1f}"), (ty2, f"ty2={ty2:.1f}")]:
                pt = ray_o + ray_d * t
                ax.scatter(*pt, color=C_AXIS_Y, s=70, zorder=6,
                           edgecolors="black", linewidths=0.5)
                ax.text(pt[0] + 0.15, pt[1] + 0.25, label, fontsize=8,
                        color=C_AXIS_Y, fontweight="bold")
            p1 = ray_o + ray_d * min(ty1, ty2)
            p2 = ray_o + ray_d * max(ty1, ty2)
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=C_AXIS_Y, lw=5, alpha=0.4)

        else:  # combined
            # Show both slabs faintly
            ax.axvspan(bmin[0], bmax[0], alpha=0.06, color=C_AXIS_X)
            ax.axhspan(bmin[1], bmax[1], alpha=0.06, color=C_AXIS_Y)
            # Compute intersection interval
            t_enter = max(min(tx1, tx2), min(ty1, ty2))
            t_exit = min(max(tx1, tx2), max(ty1, ty2))
            p_enter = ray_o + ray_d * t_enter
            p_exit = ray_o + ray_d * t_exit
            ax.plot([p_enter[0], p_exit[0]], [p_enter[1], p_exit[1]],
                    color=C_RESULT, lw=6, alpha=0.5, solid_capstyle="round")
            ax.scatter(*p_enter, color=C_RESULT, s=100, zorder=7, marker="D",
                       edgecolors="black", linewidths=1)
            ax.scatter(*p_exit, color=C_AXIS_X, s=100, zorder=7, marker="D",
                       edgecolors="black", linewidths=1)
            ax.text(p_enter[0] - 0.8, p_enter[1] - 0.5, "Enter", fontsize=9,
                    color=C_RESULT, fontweight="bold")
            ax.text(p_exit[0] + 0.2, p_exit[1] + 0.3, "Exit", fontsize=9,
                    color=C_AXIS_X, fontweight="bold")
            ax.text(1.0, 5.5, "Hit = overlap of\nX and Y intervals",
                    fontsize=9, color=C_GRAY,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                              edgecolor="#ccc", alpha=0.9))

        ax.set_title(title, fontsize=11, fontweight="bold", color=color)

    fig.suptitle("AABB Slab Method (スラブ法)",
                 fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout(pad=1.5)
    fig.savefig(OUT / "aabb_slab.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 5: Self-Intersection Problem
# ──────────────────────────────────────────────
def fig_self_intersection():
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), facecolor=C_BG)

    for ax_idx, (ax, title, has_offset) in enumerate(zip(
        axes,
        ["Without ε offset (自己交差あり)", "With ε offset (自己交差なし)"],
        [False, True],
    )):
        ax.set_xlim(-0.5, 8)
        ax.set_ylim(-1, 5)
        ax.set_aspect("equal")
        ax.set_facecolor(C_BG)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])

        # Surface line
        ax.plot([0, 7.5], [1.5, 1.5], color=C_AXIS_Z, lw=3)
        ax.text(0.5, 1.0, "Surface (表面)", fontsize=10, color=C_AXIS_Z, fontweight="bold")

        # Surface normal
        ax.annotate("", xy=(3.5, 3.0), xytext=(3.5, 1.5),
                    arrowprops=dict(arrowstyle="-|>", color=C_RESULT, lw=2))
        ax.text(3.7, 2.5, "n", fontsize=11, color=C_RESULT, fontweight="bold")

        # Hit point
        hit = np.array([3.5, 1.5])
        ax.scatter(*hit, color=C_AXIS_X, s=80, zorder=6, edgecolors="black", linewidths=0.5)
        ax.text(hit[0] + 0.2, hit[1] - 0.4, "Hit point", fontsize=9, color=C_AXIS_X)

        if has_offset:
            # Offset origin
            eps = 0.3
            offset_pt = hit + np.array([0, eps])
            ax.scatter(*offset_pt, color=C_VEC_A, s=80, zorder=6,
                       edgecolors="black", linewidths=0.5)
            ax.text(offset_pt[0] + 0.2, offset_pt[1] + 0.15,
                    f"Origin + εn", fontsize=9, color=C_VEC_A, fontweight="bold")

            # epsilon bracket
            ax.annotate("", xy=(3.0, hit[1]), xytext=(3.0, offset_pt[1]),
                        arrowprops=dict(arrowstyle="<->", color=C_VEC_A, lw=1.5))
            ax.text(2.4, hit[1] + eps / 2, "ε", fontsize=12, color=C_VEC_A,
                    fontweight="bold", ha="center", va="center")

            # Secondary ray from offset point
            ax.annotate("", xy=(6.5, 4.0), xytext=offset_pt,
                        arrowprops=dict(arrowstyle="-|>", color=C_VEC_A, lw=2))
            ax.text(5.5, 3.5, "Reflected ray\n(correct)", fontsize=9,
                    color=C_VEC_A, fontweight="bold")

            ax.text(1.0, 4.2, "Shadow acne\nresolved!",
                    fontsize=11, color=C_RESULT, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                              edgecolor=C_RESULT, alpha=0.9))
        else:
            # Secondary ray from hit point — hits surface immediately
            ax.annotate("", xy=(5.0, 3.0), xytext=hit,
                        arrowprops=dict(arrowstyle="-|>", color=C_VEC_A, lw=2))

            # False self-intersection marker
            false_hit = hit + np.array([0.01, -0.01])
            ax.scatter(*false_hit, color=C_AXIS_X, s=120, zorder=7, marker="x",
                       linewidths=3)
            ax.text(hit[0] + 0.3, hit[1] + 0.3,
                    "Self-intersection!\nt ≈ 0 (false hit)",
                    fontsize=9, color=C_AXIS_X, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.2", facecolor="white",
                              edgecolor=C_AXIS_X, alpha=0.9))

            # Show shadow acne artifact
            ax.text(1.0, 4.2, "Shadow acne\nartifact!",
                    fontsize=11, color=C_AXIS_X, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                              edgecolor=C_AXIS_X, alpha=0.9))

        ax.set_title(title, fontsize=12, fontweight="bold",
                     color=C_RESULT if has_offset else C_AXIS_X)

    fig.suptitle("Self-Intersection Problem (自己交差問題)",
                 fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout(pad=2)
    fig.savefig(OUT / "self_intersection.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


if __name__ == "__main__":
    print("Generating Chapter 4 figures...")
    for name, fn in [
        ("ray_sphere", fig_ray_sphere),
        ("moller_trumbore", fig_moller_trumbore),
        ("ray_aabb", fig_ray_aabb),
        ("aabb_slab", fig_aabb_slab),
        ("self_intersection", fig_self_intersection),
    ]:
        fn()
        print(f"  ok  {name}.png")
    print(f"Done! Saved to {OUT}")
