"""第02章 デモ (Taichi 版): キューブのワイヤーフレーム投影.

出力: chapters/02_camera/outputs/wireframe_taichi.png
完全なコード: chapters/02_camera/taichi/wireframe.py
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import torch

from cg_tutorial.loader import load_chapter_module
from cg_tutorial.utils.image_io import save_image

_HERE = Path(__file__).resolve().parent

CUBE = np.array(
    [
        [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
        [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1],
    ],
    dtype=np.float32,
)
EDGES = np.array(
    [
        [0, 1], [1, 2], [2, 3], [3, 0],
        [4, 5], [5, 6], [6, 7], [7, 4],
        [0, 4], [1, 5], [2, 6], [3, 7],
    ],
    dtype=np.int32,
)


def main() -> None:
    camera_pt = load_chapter_module("02_camera", "pytorch", "camera")
    wireframe_ti = load_chapter_module("02_camera", "taichi", "wireframe")

    eye = torch.tensor([3.0, 3.0, 5.0])
    target = torch.tensor([0.0, 0.0, 0.0])
    up = torch.tensor([0.0, 1.0, 0.0])
    V = camera_pt.look_at(eye, target, up)
    P = camera_pt.perspective(math.radians(45), 1.0, 0.1, 100.0)
    mvp = (P @ V).numpy()

    img = wireframe_ti.render_wireframe(CUBE, EDGES, mvp, 256, 256)
    out = _HERE.parent / "outputs" / "wireframe_taichi.png"
    save_image(out, img, gamma=None)
    print(f"✓ saved {out}")


if __name__ == "__main__":
    main()
