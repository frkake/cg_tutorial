"""Generate all figures for Chapter 8 (Shading / BRDFs).

Usage:
    uv run python docs/textbook/figures/ch08/generate_figures.py

Output: docs/textbook/figures/ch08/*.png
"""

import math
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
# Fig 1: BRDF Lobe Comparison (polar plots)
# ──────────────────────────────────────────────
def fig_brdf_lobe_comparison():
    fig, axes = plt.subplots(1, 3, figsize=(14, 5), subplot_kw={"projection": "polar"},
                              facecolor=C_BG)

    theta = np.linspace(-np.pi / 2, np.pi / 2, 300)

    # Incident direction (from upper-left, 45 degrees from normal)
    theta_i = np.radians(45)
    # Reflection direction
    theta_r = theta_i

    configs = [
        ("Lambert (Diffuse)", lambda t: np.maximum(np.cos(t), 0), C_B,
         "Uniform hemisphere\n(view-independent)"),
        ("Phong (Specular)", lambda t: np.maximum(np.cos(t - theta_r), 0) ** 16, C_R,
         "Elongated lobe\naround reflection dir"),
        ("GGX (Microfacet)", lambda t: 1.0 / (1 + 10 * (t - theta_r) ** 2) ** 1.5, C_T,
         "Sharp peak with\nlong tail"),
    ]

    for ax, (title, brdf_fn, color, desc) in zip(axes, configs):
        ax.set_facecolor(C_BG)
        ax.set_thetamin(-90)
        ax.set_thetamax(90)
        ax.set_theta_zero_location("N")
        ax.set_theta_direction(-1)

        # BRDF lobe
        r = brdf_fn(theta)
        r = r / np.max(r)  # normalize
        ax.fill(theta, r, color=color, alpha=0.2)
        ax.plot(theta, r, color=color, lw=2.5)

        # Normal direction
        ax.plot([0, 0], [0, 1.1], color=C_GRAY, lw=1.5, ls="--")
        ax.text(0, 1.2, "N", fontsize=11, color=C_GRAY, fontweight="bold",
                ha="center", va="bottom")

        # Incident direction
        ax.plot([np.pi / 2 + theta_i, np.pi / 2 + theta_i], [0, 0.8],
                color=C_A, lw=2, ls="--")

        # Reflection direction
        ax.plot([-(np.pi / 2 - theta_r), -(np.pi / 2 - theta_r)], [0, 0.8],
                color=C_G, lw=2, ls="--")

        ax.set_title(title, fontsize=12, fontweight="bold", pad=20)
        ax.set_rticks([])
        ax.set_xticks([])

        # Description below
        ax.text(0, -0.3, desc, fontsize=9, ha="center", va="top",
                color=color, fontweight="bold", transform=ax.transAxes)

    # Legend at bottom
    fig.text(0.5, 0.02,
             "Orange dashed = incident direction  |  Green dashed = reflection direction  |  Gray dashed = normal",
             ha="center", fontsize=10, color=C_GRAY)

    fig.suptitle("BRDF Lobe Shapes", fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout(pad=2)
    fig.savefig(OUT / "brdf_lobe_comparison.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


# ──────────────────────────────────────────────
# Fig 2: Fresnel Curve (Schlick approximation)
# ──────────────────────────────────────────────
def fig_fresnel_curve():
    fig, ax = plt.subplots(figsize=(8, 5.5), facecolor=C_BG)
    ax.set_facecolor(C_BG)

    theta = np.linspace(0, 90, 300)
    cos_theta = np.cos(np.radians(theta))

    def schlick(F0, cos_t):
        return F0 + (1 - F0) * (1 - cos_t) ** 5

    # Dielectric (glass)
    F0_glass = 0.04
    F_glass = schlick(F0_glass, cos_theta)

    # Conductor (gold)
    F0_gold = 0.95
    F_gold = schlick(F0_gold, cos_theta)

    # Water
    F0_water = 0.02
    F_water = schlick(F0_water, cos_theta)

    ax.plot(theta, F_glass, color=C_B, lw=3, label=f"Glass (F0 = {F0_glass})")
    ax.plot(theta, F_gold, color=C_A, lw=3, label=f"Gold (F0 = {F0_gold})")
    ax.plot(theta, F_water, color=C_T, lw=3, label=f"Water (F0 = {F0_water})")

    # Highlight key features
    ax.axhline(1.0, color=C_GRAY, lw=0.8, ls="--", alpha=0.5)
    ax.axhline(F0_glass, color=C_B, lw=0.8, ls=":", alpha=0.5)
    ax.axhline(F0_gold, color=C_A, lw=0.8, ls=":", alpha=0.5)

    # Annotate total internal reflection region
    ax.annotate("All materials approach\nF = 1.0 at grazing angle",
                xy=(85, 0.95), xytext=(55, 0.65),
                fontsize=10, color=C_R, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=C_R, lw=1.5),
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=C_R, alpha=0.8))

    ax.annotate("Conductors: high F0\n(always reflective)",
                xy=(10, F0_gold), xytext=(20, 0.75),
                fontsize=9, color=C_A,
                arrowprops=dict(arrowstyle="->", color=C_A, lw=1.2))

    ax.annotate("Dielectrics: low F0\n(mostly transmissive at normal incidence)",
                xy=(10, F0_glass), xytext=(20, 0.25),
                fontsize=9, color=C_B,
                arrowprops=dict(arrowstyle="->", color=C_B, lw=1.2))

    ax.set_xlabel("Angle from normal (degrees)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Fresnel reflectance F", fontsize=12, fontweight="bold")
    ax.set_title("Fresnel Reflectance (Schlick Approximation)\nF(theta) = F0 + (1 - F0)(1 - cos(theta))^5",
                 fontsize=12, fontweight="bold", pad=12)
    ax.set_xlim(0, 90)
    ax.set_ylim(0, 1.05)
    ax.legend(fontsize=11, framealpha=0.9, loc="upper left")
    ax.grid(True, alpha=0.3)

    fig.tight_layout(pad=2)
    fig.savefig(OUT / "fresnel_curve.png", dpi=DPI, bbox_inches="tight", facecolor=C_BG)
    plt.close(fig)


if __name__ == "__main__":
    print("Generating Chapter 8 figures...")
    for name, fn in [
        ("brdf_lobe_comparison", fig_brdf_lobe_comparison),
        ("fresnel_curve", fig_fresnel_curve),
    ]:
        fn()
        print(f"  ok  {name}.png")
    print(f"Done! Saved to {OUT}")
