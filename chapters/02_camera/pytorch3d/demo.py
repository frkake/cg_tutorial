"""第02章 デモ (PyTorch3D 版): 立方体の投影位置を PyTorch 版ワイヤーフレームで描画.

PyTorch3D で計算した画素座標を、PyTorch 版の Bresenham ラインで描く.
3 系統の出力が同じ見た目になることを視覚確認するための補助デモ.

出力: chapters/02_camera/outputs/wireframe_pytorch3d.png
"""

from pathlib import Path

import torch

from cg_tutorial.loader import load_chapter_module
from cg_tutorial.utils.image_io import save_image

_HERE = Path(__file__).resolve().parent


def main() -> None:
    proj = load_chapter_module("02_camera", "pytorch3d", "projection")
    wire = load_chapter_module("02_camera", "pytorch", "wireframe")

    cube = torch.tensor(
        [
            [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
            [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1],
        ],
        dtype=torch.float32,
    )
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    pix, depth = proj.project_points(
        cube,
        eye=torch.tensor([3.0, 3.0, 5.0]),
        target=torch.tensor([0.0, 0.0, 0.0]),
        up=torch.tensor([0.0, 1.0, 0.0]),
        fov_y_deg=45.0,
        width=256,
        height=256,
    )
    img = torch.zeros(256, 256, 3, dtype=torch.float32)
    for a, b in edges:
        if -1.0 <= depth[a].item() <= 1.0 and -1.0 <= depth[b].item() <= 1.0:
            wire.rasterize_line(img, pix[a].tolist(), pix[b].tolist())
    out = _HERE.parent / "outputs" / "wireframe_pytorch3d.png"
    save_image(out, img, gamma=None)
    print(f"✓ saved {out}")


if __name__ == "__main__":
    main()
