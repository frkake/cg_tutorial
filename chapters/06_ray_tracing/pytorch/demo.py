"""第06章 デモ: 3 球 + 反射付き."""
from __future__ import annotations

import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from whitted import PointLight, SphereObj, render  # noqa: E402

from cg_tutorial.utils.image_io import save_image  # noqa: E402


def main() -> None:
    spheres = [
        SphereObj(torch.tensor([0.0, 0.0, 0.0]), 1.0, torch.tensor([0.9, 0.3, 0.3]), reflectivity=0.3),
        SphereObj(torch.tensor([-1.2, -0.2, 1.5]), 0.6, torch.tensor([0.3, 0.9, 0.3]), reflectivity=0.0),
        SphereObj(torch.tensor([1.3, 0.3, -0.5]), 0.7, torch.tensor([0.3, 0.3, 0.9]), reflectivity=0.6),
        SphereObj(torch.tensor([0.0, -101.0, 0.0]), 100.0, torch.tensor([0.6, 0.6, 0.6]), reflectivity=0.1),
    ]
    light = PointLight(torch.tensor([4.0, 6.0, 5.0]), torch.tensor([1.0, 1.0, 1.0]))
    img = render(256, 256, spheres, light, eye=torch.tensor([0.0, 2.0, 5.0]))
    out = _HERE.parent / "outputs" / "whitted.png"
    save_image(out, img.clamp(0, 1))
    print(f"✓ saved {out}")


if __name__ == "__main__":
    main()
