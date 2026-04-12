"""第02章 デモ: キューブのワイヤーフレーム投影.

出力: chapters/02_camera/outputs/wireframe.png
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from camera import Camera  # noqa: E402
from color import exposure, linear_to_srgb, reinhard  # noqa: E402
from wireframe import render_wireframe  # noqa: E402

from cg_tutorial.utils.image_io import save_image  # noqa: E402

CUBE = torch.tensor(
    [
        [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
        [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1],
    ],
    dtype=torch.float32,
)
EDGES = [
    (0, 1), (1, 2), (2, 3), (3, 0),
    (4, 5), (5, 6), (6, 7), (7, 4),
    (0, 4), (1, 5), (2, 6), (3, 7),
]


def main() -> None:
    cam = Camera(
        eye=torch.tensor([3.0, 3.0, 5.0]),
        target=torch.tensor([0.0, 0.0, 0.0]),
        up=torch.tensor([0.0, 1.0, 0.0]),
        fov_y=math.radians(45),
        aspect=1.0,
        near=0.1,
        far=100.0,
        width=256,
        height=256,
    )
    img = render_wireframe(cam, CUBE, EDGES)
    outdir = _HERE.parent / "outputs"
    save_image(outdir / "wireframe.png", img, gamma=None)
    print(f"✓ saved {outdir / 'wireframe.png'}")

    # 色空間: 横軸リニア輝度, 上段 sRGB ガンマ補正, 中段 Reinhard, 下段 +1EV → Reinhard
    H, W = 96, 512
    linear = torch.linspace(0.0, 4.0, W).view(1, W, 1).expand(H, W, 3)
    rows = [
        linear_to_srgb(torch.clamp(linear, 0.0, 1.0)),
        linear_to_srgb(reinhard(linear)),
        linear_to_srgb(reinhard(exposure(linear, 1.0))),
    ]
    ramp = torch.cat(rows, dim=0)
    save_image(outdir / "color_ramp.png", ramp, gamma=None)
    print(f"✓ saved {outdir / 'color_ramp.png'}")


if __name__ == "__main__":
    main()
