"""第07章 デモ: 簡易 Cornell Box 風シーン."""
from __future__ import annotations

import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from pathtracer import Sphere, render  # noqa: E402

from cg_tutorial.utils.image_io import save_image  # noqa: E402


def main() -> None:
    spheres = [
        # 天井光源 (放射球)
        Sphere(torch.tensor([0.0, 5.0, 0.0]), 1.2, torch.zeros(3), emission=torch.tensor([6.0, 6.0, 6.0])),
        # 床
        Sphere(torch.tensor([0.0, -101.0, 0.0]), 100.0, torch.tensor([0.7, 0.7, 0.7]), emission=torch.zeros(3)),
        # 壁
        Sphere(torch.tensor([-102.0, 0.0, 0.0]), 100.0, torch.tensor([0.9, 0.2, 0.2]), emission=torch.zeros(3)),
        Sphere(torch.tensor([102.0, 0.0, 0.0]), 100.0, torch.tensor([0.2, 0.9, 0.2]), emission=torch.zeros(3)),
        Sphere(torch.tensor([0.0, 0.0, -102.0]), 100.0, torch.tensor([0.7, 0.7, 0.7]), emission=torch.zeros(3)),
        # 球体
        Sphere(torch.tensor([-0.8, -0.5, -0.5]), 0.6, torch.tensor([0.8, 0.8, 0.8]), emission=torch.zeros(3)),
        Sphere(torch.tensor([0.8, -0.3, 0.3]), 0.7, torch.tensor([0.8, 0.8, 0.8]), emission=torch.zeros(3)),
    ]
    img = render(128, 128, spheres, eye=torch.tensor([0.0, 0.5, 4.0]), samples=32, max_depth=4)
    out = _HERE.parent / "outputs" / "pathtrace.png"
    save_image(out, img.clamp(0, 1))
    print(f"✓ saved {out}")


if __name__ == "__main__":
    main()
