"""第08章: BRDF ローブの可視化.

固定の入射方向 ``L`` に対し、上半球上の出射方向 ``V`` を変えながら
Cook-Torrance BRDF の値をサンプリングし、極座標プロットとして描画する.
roughness を変えたときのハイライトの広がりを直観的に観察するためのスクリプト.

完全なコード: chapters/08_shading/pytorch/brdf_visualize.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
from brdf import cook_torrance  # noqa: E402


def sample_lobe(
    roughness: float,
    metallic: float = 0.0,
    theta_l: float = math.radians(45.0),
    num_samples: int = 361,
) -> tuple[np.ndarray, np.ndarray]:
    """入射方向を固定し、出射方向の極角を -π/2..π/2 で掃引して BRDF 値を返す.

    戻り値: (theta_v, radiance) どちらも形状 (num_samples,).
    """
    n = torch.tensor([[0.0, 0.0, 1.0]])  # (1, 3)
    l = torch.tensor([[math.sin(theta_l), 0.0, math.cos(theta_l)]])  # (1, 3)
    albedo = torch.tensor([[0.9, 0.7, 0.3]])  # (1, 3)

    theta_v = torch.linspace(-math.pi / 2, math.pi / 2, num_samples)  # (N,)
    v = torch.stack(
        [torch.sin(theta_v), torch.zeros_like(theta_v), torch.cos(theta_v)], dim=-1
    )  # (N, 3)
    n_b = n.expand_as(v)
    l_b = l.expand_as(v)
    alb_b = albedo.expand_as(v)
    color = cook_torrance(n_b, v, l_b, alb_b, metallic=metallic, roughness=roughness)
    radiance = color.mean(dim=-1).clamp(min=0.0)  # (N,)
    return theta_v.numpy(), radiance.numpy()


def plot_lobes(out_path: Path, roughness_values: list[float]) -> None:
    fig = plt.figure(figsize=(8, 8))
    ax = fig.add_subplot(111, projection="polar")
    theta_l = math.radians(45.0)
    for r in roughness_values:
        theta_v, rad = sample_lobe(roughness=r, metallic=0.0, theta_l=theta_l)
        # 極座標プロットは [0, π] 側を描画 (反射半球)
        ax.plot(theta_v + math.pi / 2, rad, label=f"roughness={r:.2f}", linewidth=2)
    # 入射方向のマーカー
    ax.plot([math.pi / 2 - theta_l], [0.0], marker="o", color="red", markersize=8, label="L")
    ax.set_theta_zero_location("E")
    ax.set_theta_direction(1)
    ax.set_thetamin(0)
    ax.set_thetamax(180)
    ax.set_title("Cook-Torrance BRDF lobes (θ_L = 45°)", pad=20)
    ax.legend(loc="upper right", bbox_to_anchor=(1.25, 1.1))
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=120, bbox_inches="tight")
    plt.close(fig)


def plot_roughness_sweep(out_path: Path) -> None:
    """roughness を細かく掃引して n·v=1 方向の反射強度を可視化."""
    roughness = np.linspace(0.05, 1.0, 32)
    peak = []
    for r in roughness:
        _, rad = sample_lobe(roughness=float(r), metallic=0.0)
        peak.append(float(rad.max()))
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(roughness, peak, marker="o")
    ax.set_xlabel("roughness")
    ax.set_ylabel("peak BRDF (linear)")
    ax.set_title("Specular peak vs roughness (dielectric)")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def main() -> None:
    out_dir = _HERE.parent / "outputs"
    plot_lobes(out_dir / "brdf_lobes.png", roughness_values=[0.1, 0.3, 0.6, 0.9])
    plot_roughness_sweep(out_dir / "roughness_sweep.png")
    print(f"✓ saved {out_dir}/brdf_lobes.png")
    print(f"✓ saved {out_dir}/roughness_sweep.png")


if __name__ == "__main__":
    main()
