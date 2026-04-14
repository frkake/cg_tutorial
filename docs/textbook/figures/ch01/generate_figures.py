"""Generate all figures for Chapter 1 (Math Basics).

Usage:
    uv run python docs/textbook/figures/ch01/generate_figures.py

Output: docs/textbook/figures/ch01/*.png
"""

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
import matplotlib.patches as patches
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


def _arrow3d(ax, start, end, color, lw=2.5, label=None):
    dx, dy, dz = np.array(end) - np.array(start)
    ax.quiver(*start, dx, dy, dz, color=color, arrow_length_ratio=0.12,
              linewidth=lw, label=label)


# ──────────────────────────────────────────────
# Fig 1: Coordinate Systems (RH vs LH)
# ──────────────────────────────────────────────
def fig_coordinate_systems():
    fig = plt.figure(figsize=(11, 5), facecolor=C_BG)
    for i, (title, z_sign) in enumerate([
        ("Right-handed (RH)\nOpenGL / Vulkan / This repo", 1),
        ("Left-handed (LH)\nDirectX / Unity", -1),
    ]):
        ax = fig.add_subplot(1, 2, i + 1, projection="3d")
        o = [0, 0, 0]
        _arrow3d(ax, o, [1.2, 0, 0], C_AXIS_X, lw=3)
        _arrow3d(ax, o, [0, 1.2, 0], C_AXIS_Y, lw=3)
        _arrow3d(ax, o, [0, 0, z_sign * 1.2], C_AXIS_Z, lw=3)
        ax.text(1.35, 0, 0, "X", color=C_AXIS_X, fontsize=15, fontweight="bold")
        ax.text(0, 1.35, 0, "Y", color=C_AXIS_Y, fontsize=15, fontweight="bold")
        ax.text(0, 0, z_sign * 1.35, "Z", color=C_AXIS_Z, fontsize=15, fontweight="bold")
        lim = 1.5
        ax.set_xlim(-0.2, lim)
        ax.set_ylim(-0.2, lim)
        ax.set_zlim(-lim if z_sign < 0 else -0.2, 0.2 if z_sign < 0 else lim)
        _style_3d(ax, title, elev=22, azim=-50)
        ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
    fig.tight_layout(pad=2)
    fig.savefig(OUT / "coordinate_systems.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 2: Point vs Vector (FIXED: clearly parallel arrows)
# ──────────────────────────────────────────────
def fig_point_vs_vector():
    fig = plt.figure(figsize=(11, 5), facecolor=C_BG)

    # -- Left panel: Position (point) --
    ax1 = fig.add_subplot(1, 2, 1, projection="3d")
    p = [2, 2.5, 1]
    _arrow3d(ax1, [0, 0, 0], p, C_VEC_A, lw=2.5)
    ax1.scatter(*p, color=C_VEC_A, s=80, zorder=5, edgecolors="black", linewidths=0.5)
    ax1.scatter(0, 0, 0, color="black", s=50, zorder=5)
    ax1.text(p[0] + 0.1, p[1] + 0.1, p[2] + 0.15,
             f"P = ({p[0]}, {p[1]}, {p[2]})", fontsize=11, color=C_VEC_A, fontweight="bold")
    ax1.text(0.15, -0.2, -0.1, "O", fontsize=11, fontweight="bold")
    ax1.set_xlim(-0.3, 3.5); ax1.set_ylim(-0.3, 3.5); ax1.set_zlim(-0.3, 2)
    _style_3d(ax1, "Position (point)\nw = 1", elev=22, azim=-45)

    # -- Right panel: Direction (vector) --
    ax2 = fig.add_subplot(1, 2, 2, projection="3d")
    # Use a clearly visible direction: purely along (1, 0.5, 0)
    d = np.array([1.5, 0.8, 0.0])
    # Three different starting points
    starts = [
        np.array([0.0, 0.0, 0.0]),
        np.array([0.5, 2.0, 0.0]),
        np.array([2.0, 0.5, 1.5]),
    ]
    colors = [C_VEC_B, C_VEC_B, C_VEC_B]
    alphas = [1.0, 0.7, 0.7]
    for s_pt, c, a in zip(starts, colors, alphas):
        end = s_pt + d
        ax2.quiver(s_pt[0], s_pt[1], s_pt[2], d[0], d[1], d[2],
                   color=c, arrow_length_ratio=0.1, linewidth=2.5, alpha=a)

    # Label only one arrow
    mid = starts[0] + d / 2
    ax2.text(mid[0], mid[1] + 0.3, mid[2], "d", fontsize=14, color=C_VEC_B,
             fontweight="bold")

    # Annotation
    ax2.text(2.5, 1.5, 1.0, "Same vector d\nfrom 3 origins\n(all parallel)",
             fontsize=10, color=C_VEC_B, ha="center",
             bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=C_VEC_B, alpha=0.8))

    ax2.set_xlim(-0.3, 4); ax2.set_ylim(-0.3, 3.5); ax2.set_zlim(-0.3, 2)
    _style_3d(ax2, "Direction (vector)\nw = 0, origin-free", elev=22, azim=-45)

    fig.tight_layout(pad=2)
    fig.savefig(OUT / "point_vs_vector.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 3: Dot Product
# ──────────────────────────────────────────────
def fig_dot_product():
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.5), facecolor=C_BG)
    cases = [
        ("Acute  (a . b > 0)", 35, C_VEC_A),
        ("Right angle  (a . b = 0)", 90, C_GRAY),
        ("Obtuse  (a . b < 0)", 140, C_VEC_B),
    ]
    for ax, (title, angle_deg, cb) in zip(axes, cases):
        ax.set_xlim(-1.6, 1.6); ax.set_ylim(-0.6, 1.6)
        ax.set_aspect("equal"); ax.set_facecolor(C_BG)
        a = np.array([1.0, 0.0])
        ax.annotate("", xy=a, xytext=(0, 0), arrowprops=dict(arrowstyle="-|>", color=C_VEC_A, lw=2.5))
        ax.text(a[0] + 0.08, a[1] + 0.08, "a", fontsize=14, color=C_VEC_A, fontweight="bold")
        rad = math.radians(angle_deg)
        b = np.array([math.cos(rad), math.sin(rad)])
        ax.annotate("", xy=b, xytext=(0, 0), arrowprops=dict(arrowstyle="-|>", color=cb, lw=2.5))
        ax.text(b[0] + 0.08, b[1] + 0.08, "b", fontsize=14, color=cb, fontweight="bold")
        # Angle arc
        tr = np.linspace(0, rad, 40)
        r = 0.3
        ax.plot(r * np.cos(tr), r * np.sin(tr), color=C_GRAY, lw=1.5)
        mid = rad / 2
        ax.text(0.45 * math.cos(mid), 0.45 * math.sin(mid),
                f"{angle_deg}\u00b0", fontsize=10, color=C_GRAY, ha="center")
        dot_val = np.dot(a, b)
        ax.set_title(f"{title}\na . b = {dot_val:.2f}", fontsize=12, fontweight="bold")
        ax.axhline(0, color="#ddd", lw=0.5); ax.axvline(0, color="#ddd", lw=0.5)
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values(): sp.set_visible(False)
    fig.tight_layout(pad=2)
    fig.savefig(OUT / "dot_product.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 4: Cross Product
# ──────────────────────────────────────────────
def fig_cross_product():
    fig = plt.figure(figsize=(7, 6), facecolor=C_BG)
    ax = fig.add_subplot(111, projection="3d")
    a = np.array([1.0, 0.0, 0.0])
    b = np.array([0.5, 1.0, 0.0])
    c = np.cross(a, b)  # = [0, 0, 1]

    _arrow3d(ax, [0, 0, 0], a, C_VEC_A, lw=3)
    _arrow3d(ax, [0, 0, 0], b, C_VEC_B, lw=3)
    _arrow3d(ax, [0, 0, 0], c, C_RESULT, lw=3)

    ax.text(a[0] + 0.08, a[1], a[2] - 0.1, "a = (1,0,0)", fontsize=11,
            color=C_VEC_A, fontweight="bold")
    ax.text(b[0] + 0.08, b[1] + 0.05, b[2], "b = (0.5,1,0)", fontsize=11,
            color=C_VEC_B, fontweight="bold")
    ax.text(c[0] - 0.1, c[1], c[2] + 0.1, "a x b = (0,0,1)", fontsize=11,
            color=C_RESULT, fontweight="bold")

    # Parallelogram
    verts = [[0, 0, 0], a.tolist(), (a + b).tolist(), b.tolist()]
    poly = Poly3DCollection([verts], alpha=0.12, facecolor=C_GRAY, edgecolor=C_GRAY, lw=1)
    ax.add_collection3d(poly)
    ax.text(0.75, 0.5, -0.2, "Area = |a x b|", fontsize=10, color=C_GRAY, ha="center")

    ax.set_xlim(-0.3, 1.8); ax.set_ylim(-0.3, 1.3); ax.set_zlim(-0.3, 1.3)
    _style_3d(ax, "Cross product: a x b\nperpendicular to both a and b", elev=25, azim=-40)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
    fig.tight_layout()
    fig.savefig(OUT / "cross_product.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 5: TRS Order
# ──────────────────────────────────────────────
def fig_trs_order():
    fig, axes = plt.subplots(1, 3, figsize=(15, 5), facecolor=C_BG)

    def cube(ax, cx, cy, sz, color, lbl="", alpha=0.5):
        r = patches.FancyBboxPatch((cx - sz / 2, cy - sz / 2), sz, sz,
                                    boxstyle="round,pad=0.03", facecolor=color,
                                    alpha=alpha, edgecolor="black", lw=1.5)
        ax.add_patch(r)
        if lbl:
            ax.text(cx, cy, lbl, ha="center", va="center", fontsize=9, fontweight="bold")

    for ax in axes:
        ax.set_xlim(-2, 8); ax.set_ylim(-4, 3)
        ax.set_aspect("equal"); ax.set_facecolor(C_BG)
        ax.axhline(0, color="#ddd", lw=0.5); ax.axvline(0, color="#ddd", lw=0.5)
        for sp in ax.spines.values(): sp.set_visible(False)
        ax.set_xticks(range(-1, 8)); ax.set_yticks(range(-4, 4))
        ax.tick_params(labelsize=7, colors=C_GRAY)
        ax.scatter(0, 0, color="black", s=30, zorder=5)
        ax.text(0.15, 0.25, "O", fontsize=9)

    # (1) Original P = (1, 0)
    axes[0].set_title("(1) Original object", fontsize=12, fontweight="bold")
    cube(axes[0], 1, 0, 0.8, "#3498db", "P")
    axes[0].annotate("P = (1, 0)", xy=(1, 0), xytext=(2.5, 1.5), fontsize=10,
                     arrowprops=dict(arrowstyle="->", color=C_GRAY))

    # (2) T*R*P: R first → then T.  Ry(90°) on (1,0,0) → (0,0,-1) → 2D: (0,-1)
    # Then T(+5,0): (5, -1)
    axes[1].set_title("(2) T * R * P\nRotate, then Translate", fontsize=12,
                      fontweight="bold", color=C_RESULT)
    cube(axes[1], 0, -1, 0.8, "#3498db", alpha=0.2)  # after rotation
    axes[1].text(0, -1.9, "After R", fontsize=9, ha="center", color=C_GRAY)
    cube(axes[1], 5, -1, 0.8, C_RESULT, "P'")  # after translation
    axes[1].annotate("", xy=(4.4, -1), xytext=(0.6, -1),
                     arrowprops=dict(arrowstyle="->", color=C_RESULT, lw=2.5))
    axes[1].text(2.5, -0.4, "T: +5 in x", fontsize=10, color=C_RESULT, fontweight="bold")
    axes[1].text(5, -2.2, "P' = (5, -1)", fontsize=10, ha="center",
                 color=C_RESULT, fontweight="bold")

    # (3) R*T*P: T first → then R.  T(+5,0) on (1,0,0) → (6,0,0)
    # Then Ry(90°) on (6,0,0) → (0,0,-6) → 2D: (0,-6) → clamped to ~(0, -3.5)
    axes[2].set_title("(3) R * T * P\nTranslate, then Rotate", fontsize=12,
                      fontweight="bold", color=C_AXIS_X)
    cube(axes[2], 6, 0, 0.8, "#3498db", alpha=0.2)  # after T
    axes[2].text(6, 0.8, "After T", fontsize=9, ha="center", color=C_GRAY)
    # R around origin → (6,0) goes to roughly (0, -6) in 2D y-axis
    # Clamp display
    cube(axes[2], 0, -3.5, 0.8, C_AXIS_X, "P'")
    axes[2].annotate("", xy=(0.2, -3.0), xytext=(5.5, -0.3),
                     arrowprops=dict(arrowstyle="->", color=C_AXIS_X, lw=1.5,
                                     connectionstyle="arc3,rad=-0.4"))
    axes[2].text(3, -2.8, "R around O\n(far away!)", fontsize=9, ha="center",
                 color=C_AXIS_X, fontweight="bold")
    axes[2].text(0, -3.5 - 1.0, "P' = (0, 0, -6)", fontsize=10, ha="center",
                 color=C_AXIS_X, fontweight="bold")

    fig.tight_layout(pad=2)
    fig.savefig(OUT / "trs_order.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 6: Normal Transform
# ──────────────────────────────────────────────
def fig_normal_transform():
    fig, axes = plt.subplots(1, 3, figsize=(15, 5), facecolor=C_BG)

    def draw(ax, title, e_t, n_t, correct=True):
        ax.set_xlim(-0.5, 3.5); ax.set_ylim(-0.3, 2.8)
        ax.set_aspect("equal"); ax.set_facecolor(C_BG)
        ax.set_title(title, fontsize=12, fontweight="bold",
                     color=C_RESULT if correct else C_AXIS_X)
        for sp in ax.spines.values(): sp.set_visible(False)
        ax.set_xticks([]); ax.set_yticks([])

        # Surface (thick line)
        mid = np.array([1.5, 1.0])
        p0, p1 = mid - e_t * 1.0, mid + e_t * 1.0
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=C_GRAY, lw=5,
                solid_capstyle="round", alpha=0.5)

        # Edge vector
        ax.annotate("", xy=mid + e_t * 0.7, xytext=mid,
                     arrowprops=dict(arrowstyle="-|>", color=C_VEC_A, lw=2.5))
        epos = mid + e_t * 0.75
        ax.text(epos[0] + 0.08, epos[1] + 0.1, "e'", fontsize=14,
                color=C_VEC_A, fontweight="bold")

        # Normal vector
        n_end = mid + n_t * 1.0
        ax.annotate("", xy=n_end, xytext=mid,
                     arrowprops=dict(arrowstyle="-|>", color=C_VEC_B, lw=2.5))
        ax.text(n_end[0] + 0.06, n_end[1] + 0.1, "n'", fontsize=14,
                color=C_VEC_B, fontweight="bold")

        # Perpendicularity check
        dot_val = np.dot(e_t, n_t)
        if abs(dot_val) < 0.02:
            # Draw right-angle symbol
            sym_s = 0.12
            p1_sym = mid + e_t * sym_s
            p2_sym = mid + n_t * sym_s
            p3_sym = mid + e_t * sym_s + n_t * sym_s
            ax.plot([p1_sym[0], p3_sym[0], p2_sym[0]], [p1_sym[1], p3_sym[1], p2_sym[1]],
                    color=C_RESULT, lw=1.5)
            result_text = f"n' . e' = {dot_val:.2f}  (perpendicular)"
            col = C_RESULT
        else:
            result_text = f"n' . e' = {dot_val:.2f}  (NOT perpendicular!)"
            col = C_AXIS_X
        ax.text(1.5, 2.5, result_text, fontsize=11, ha="center", color=col, fontweight="bold")

    e0 = np.array([1, 0])
    n0 = np.array([0, 1])
    draw(axes[0], "(1) Before transform\n(perpendicular)", e0, n0)

    # Diagonal surface: e = (1,1)/sqrt2, n = (-1,1)/sqrt2
    # After S(2,1):
    e2_t = np.array([2.0, 1.0]); e2_t = e2_t / np.linalg.norm(e2_t)
    # Wrong: M*n = S * (-1,1)/sqrt2 = (-2,1)/sqrt5
    n_wrong = np.array([-2.0, 1.0]); n_wrong = n_wrong / np.linalg.norm(n_wrong)
    # Correct: (M^-1)^T * n = S^-1 * (-1,1)/sqrt2 = (-0.5,1)/||...||
    n_correct = np.array([-0.5, 1.0]); n_correct = n_correct / np.linalg.norm(n_correct)

    draw(axes[1], "(2) Normal via M  (WRONG)\nS(2,1) applied directly",
         e2_t, n_wrong, correct=False)
    draw(axes[2], r"(3) Normal via $(M^{-1})^T$  (CORRECT)" + "\nPerpendicularity preserved",
         e2_t, n_correct, correct=True)

    fig.tight_layout(pad=2)
    fig.savefig(OUT / "normal_transform.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 7: Gimbal Lock (FIXED: bigger, clearer)
# ──────────────────────────────────────────────
def fig_gimbal_lock():
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), facecolor=C_BG)

    def draw_gimbal(ax, title, beta, locked=False):
        ax.set_xlim(-2.2, 2.2); ax.set_ylim(-2.2, 2.2)
        ax.set_aspect("equal"); ax.set_facecolor(C_BG)
        ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
        for sp in ax.spines.values(): sp.set_visible(False)
        ax.set_xticks([]); ax.set_yticks([])
        t = np.linspace(0, 2 * math.pi, 100)

        # Outer ring: Yaw (Y) - always horizontal ellipse
        ax.plot(1.6 * np.cos(t), 1.6 * np.sin(t) * 0.35, color=C_AXIS_X,
                lw=3.5, label="X ring (Yaw)")

        # Middle ring: Pitch - tilts with beta
        rad = math.radians(beta)
        ry_mid = 1.2 * 0.35 * math.cos(rad)
        ax.plot(1.2 * np.cos(t), 1.2 * np.sin(t) * max(abs(ry_mid) / (1.2 * 0.35), 0.05) * 0.35 * (1.2),
                color=C_AXIS_Y, lw=3.5, label="Y ring (Pitch)")

        # Inner ring: Roll - when locked, same shape as outer
        if locked:
            ax.plot(0.8 * np.cos(t), 0.8 * np.sin(t) * 0.35, color=C_AXIS_Z,
                    lw=3.5, ls="--", label="Z ring (Roll)")
        else:
            ry_inner = max(abs(0.8 * 0.35 * math.cos(rad)), 0.03)
            ax.plot(0.8 * np.cos(t) * math.cos(rad), 0.8 * np.sin(t),
                    color=C_AXIS_Z, lw=3.5, label="Z ring (Roll)")

        ax.legend(loc="upper right", fontsize=10, framealpha=0.9)

        if locked:
            ax.text(0, -1.85, "X and Z rings overlap!\n1 DOF lost", fontsize=12,
                    ha="center", color=C_AXIS_X, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.4", facecolor="#fff0f0",
                              edgecolor=C_AXIS_X, alpha=0.9))

    draw_gimbal(axes[0], f"Normal state (Pitch = 30\u00b0)\n3 degrees of freedom", 30)
    draw_gimbal(axes[1], f"Gimbal Lock (Pitch = 90\u00b0)\n2 degrees of freedom", 90, locked=True)
    fig.tight_layout(pad=2)
    fig.savefig(OUT / "gimbal_lock.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 8: Slerp vs Lerp
# ──────────────────────────────────────────────
def fig_slerp():
    fig = plt.figure(figsize=(7.5, 6), facecolor=C_BG)
    ax = fig.add_subplot(111, projection="3d")

    # Partial unit sphere
    u = np.linspace(0, math.pi / 2, 40)
    v = np.linspace(0, math.pi / 2, 40)
    U, V = np.meshgrid(u, v)
    ax.plot_surface(np.sin(U) * np.cos(V), np.sin(U) * np.sin(V), np.cos(U),
                    alpha=0.06, color=C_GRAY)

    q0, q1 = np.array([1, 0, 0]), np.array([0, 1, 0])
    ax.scatter(*q0, color=C_VEC_A, s=100, zorder=5, edgecolors="black", linewidths=0.5)
    ax.scatter(*q1, color=C_VEC_B, s=100, zorder=5, edgecolors="black", linewidths=0.5)
    ax.text(q0[0] + 0.06, q0[1] - 0.05, q0[2] + 0.05, "q0 (t=0)", fontsize=11,
            color=C_VEC_A, fontweight="bold")
    ax.text(q1[0] - 0.05, q1[1] + 0.06, q1[2] + 0.05, "q1 (t=1)", fontsize=11,
            color=C_VEC_B, fontweight="bold")

    # Slerp path (great circle)
    omega = math.pi / 2
    ts = np.linspace(0, 1, 60)
    path = np.array([
        math.sin((1 - t) * omega) / math.sin(omega) * q0 +
        math.sin(t * omega) / math.sin(omega) * q1
        for t in ts
    ])
    ax.plot(path[:, 0], path[:, 1], path[:, 2], color=C_RESULT, lw=3.5, label="slerp (great circle)")

    # Lerp path (straight chord)
    lerp_path = np.array([(1 - t) * q0 + t * q1 for t in ts])
    ax.plot(lerp_path[:, 0], lerp_path[:, 1], lerp_path[:, 2],
            "--", color=C_AXIS_X, lw=2.5, label="lerp (straight line)")

    # Intermediate points on slerp
    for t in [0.25, 0.5, 0.75]:
        pt = (math.sin((1 - t) * omega) / math.sin(omega) * q0 +
              math.sin(t * omega) / math.sin(omega) * q1)
        ax.scatter(*pt, color=C_RESULT, s=50, zorder=5)
        ax.text(pt[0] + 0.04, pt[1] + 0.04, pt[2] + 0.04, f"t={t}",
                fontsize=9, color=C_RESULT)

    ax.set_xlim(-0.1, 1.15); ax.set_ylim(-0.1, 1.15); ax.set_zlim(-0.1, 1.15)
    _style_3d(ax, "Slerp vs Lerp\nConstant-speed on sphere vs straight line", elev=25, azim=-48)
    ax.legend(loc="lower left", fontsize=10)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
    fig.tight_layout()
    fig.savefig(OUT / "slerp.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


if __name__ == "__main__":
    print("Generating Chapter 1 figures...")
    for name, fn in [
        ("coordinate_systems", fig_coordinate_systems),
        ("point_vs_vector", fig_point_vs_vector),
        ("dot_product", fig_dot_product),
        ("cross_product", fig_cross_product),
        ("trs_order", fig_trs_order),
        ("normal_transform", fig_normal_transform),
        ("gimbal_lock", fig_gimbal_lock),
        ("slerp", fig_slerp),
    ]:
        fn()
        print(f"  ok  {name}.png")
    print(f"Done! Saved to {OUT}")
