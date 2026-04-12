"""第05章 デモ: キューブをラスタライズ."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from rasterizer import rasterize  # noqa: E402

from cg_tutorial.loader import load_chapter_module
from cg_tutorial.utils.image_io import save_image

camera_mod = load_chapter_module("02_camera", "pytorch", "camera")
mesh_mod = load_chapter_module("03_scene_representation", "pytorch", "mesh")

ROOT = _HERE.parents[2]


def main() -> None:
    m = mesh_mod.load_obj(ROOT / "assets" / "meshes" / "cube.obj")
    cam = camera_mod.Camera(
        eye=torch.tensor([3.0, 2.5, 4.0]),
        target=torch.tensor([0.0, 0.0, 0.0]),
        up=torch.tensor([0.0, 1.0, 0.0]),
        fov_y=math.radians(45),
        aspect=1.0,
        near=0.1,
        far=100.0,
        width=256,
        height=256,
    )
    pix, z = cam.project_points(m.vertices)  # (V, 2), (V,)

    tris_2d = pix[m.faces]  # (F, 3, 2)
    tris_z = z[m.faces]
    # 面ごとにベースカラー (法線 → RGB)
    normals = m.face_normals()
    base_color = normals * 0.5 + 0.5  # (F, 3)
    tris_color = base_color.unsqueeze(1).expand(-1, 3, -1).contiguous()

    img, _ = rasterize(tris_2d, tris_z, tris_color, 256, 256)
    out = _HERE.parent / "outputs" / "rasterize_cube.png"
    save_image(out, img, gamma=None)
    print(f"✓ saved {out}")


if __name__ == "__main__":
    main()
