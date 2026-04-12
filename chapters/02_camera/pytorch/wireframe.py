"""第02章: ワイヤーフレームレンダラ (PyTorch 版).

メッシュを与えると、カメラから見た 2D 画像にエッジを描画する.
完全なコード: chapters/02_camera/pytorch/wireframe.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from camera import Camera  # noqa: E402


def rasterize_line(img: torch.Tensor, p0: tuple[float, float], p1: tuple[float, float], color=(1.0, 1.0, 1.0)) -> None:
    """Bresenham の直線描画 (in-place). img: (H, W, 3)."""
    H, W, _ = img.shape
    x0, y0 = int(p0[0]), int(p0[1])
    x1, y1 = int(p1[0]), int(p1[1])
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    c = torch.tensor(color, dtype=img.dtype)
    while True:
        if 0 <= x0 < W and 0 <= y0 < H:
            img[y0, x0] = c
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def render_wireframe(camera: Camera, vertices: torch.Tensor, edges: list[tuple[int, int]]) -> torch.Tensor:
    """(H, W, 3) の画像テンソルにワイヤーフレームを描画して返す."""
    img = torch.zeros(camera.height, camera.width, 3, dtype=torch.float32)
    pix, depth = camera.project_points(vertices)
    for a, b in edges:
        if -1.0 <= depth[a].item() <= 1.0 and -1.0 <= depth[b].item() <= 1.0:
            rasterize_line(img, pix[a].tolist(), pix[b].tolist())
    return img
