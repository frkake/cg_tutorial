"""第07章: 出力画像・収束グラフの生成スクリプト.

- Cornell Box の spp=1/4/16/64 比較グリッド → outputs/cornell_spp_grid.png
- 収束グラフ (spp vs 中心パッチの標準偏差) → outputs/convergence.png
- 単独 Cornell Box (spp=64) → outputs/cornell_box.png
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from pathtracer import Sphere, render  # noqa: E402

from cg_tutorial.utils.image_io import save_image  # noqa: E402


def cornell_scene() -> list[Sphere]:
    return [
        Sphere(torch.tensor([0.0, 5.0, 0.0]), 1.2, torch.zeros(3), emission=torch.tensor([6.0, 6.0, 6.0])),
        Sphere(torch.tensor([0.0, -101.0, 0.0]), 100.0, torch.tensor([0.7, 0.7, 0.7]), emission=torch.zeros(3)),
        Sphere(torch.tensor([-102.0, 0.0, 0.0]), 100.0, torch.tensor([0.9, 0.1, 0.1]), emission=torch.zeros(3)),
        Sphere(torch.tensor([102.0, 0.0, 0.0]), 100.0, torch.tensor([0.1, 0.9, 0.1]), emission=torch.zeros(3)),
        Sphere(torch.tensor([0.0, 0.0, -102.0]), 100.0, torch.tensor([0.7, 0.7, 0.7]), emission=torch.zeros(3)),
        Sphere(torch.tensor([-0.8, -0.5, -0.5]), 0.6, torch.tensor([0.8, 0.8, 0.8]), emission=torch.zeros(3)),
        Sphere(torch.tensor([0.8, -0.3, 0.3]), 0.7, torch.tensor([0.8, 0.8, 0.8]), emission=torch.zeros(3)),
    ]


def main() -> None:
    out_dir = _HERE.parent / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    scene = cornell_scene()
    eye = torch.tensor([0.0, 0.0, 4.0])

    # 1) 単独 Cornell Box (spp=64)
    hero = render(96, 96, scene, eye=eye, samples=64, max_depth=4, seed=7)
    save_image(out_dir / "cornell_box.png", hero.clamp(0, 1))

    # 2) spp 比較グリッド
    spps = [1, 4, 16, 64]
    fig, axes = plt.subplots(1, len(spps), figsize=(12, 3.2))
    for ax, spp in zip(axes, spps, strict=False):
        img = render(64, 64, scene, eye=eye, samples=spp, max_depth=4, seed=spp)
        ax.imshow(img.clamp(0, 1).numpy() ** (1 / 2.2))
        ax.set_title(f"{spp} spp")
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(out_dir / "cornell_spp_grid.png", dpi=120)
    plt.close(fig)

    # 3) 収束グラフ
    ns = [1, 2, 4, 8, 16, 32, 64]
    stds: list[float] = []
    for n in ns:
        img = render(48, 48, scene, eye=eye, samples=n, max_depth=3, seed=1234)
        patch = img[12:36, 12:36]
        stds.append(float(patch.std().item()))
    fig2, ax = plt.subplots(figsize=(4.5, 3.2))
    ax.loglog(ns, stds, "o-", label="measured")
    ref = [stds[0] / np.sqrt(n / ns[0]) for n in ns]
    ax.loglog(ns, ref, "--", label=r"$1/\sqrt{N}$")
    ax.set_xlabel("samples per pixel")
    ax.set_ylabel("center-patch std")
    ax.set_title("Monte Carlo convergence")
    ax.legend()
    fig2.tight_layout()
    fig2.savefig(out_dir / "convergence.png", dpi=120)
    plt.close(fig2)

    print("✓ wrote outputs to", out_dir)


if __name__ == "__main__":
    main()
