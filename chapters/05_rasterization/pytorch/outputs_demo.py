"""第05章 拡張デモ: フラット / テクスチャ / 深度の 3 出力を生成.

`outputs/` にそれぞれ `flat.png`, `textured.png`, `depth.png` を保存する.
完全なコード: chapters/05_rasterization/pytorch/outputs_demo.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from cg_tutorial.loader import load_chapter_module
from cg_tutorial.utils.image_io import load_image, save_image

camera_mod = load_chapter_module("02_camera", "pytorch", "camera")
mesh_mod = load_chapter_module("03_scene_representation", "pytorch", "mesh")
render_mod = load_chapter_module("05_rasterization", "pytorch", "render")

ROOT = _HERE.parents[2]


def _cam(W: int = 256, H: int = 256):
    return camera_mod.Camera(
        eye=torch.tensor([3.0, 2.5, 4.0]),
        target=torch.tensor([0.0, 0.0, 0.0]),
        up=torch.tensor([0.0, 1.0, 0.0]),
        fov_y=math.radians(45),
        aspect=1.0,
        near=0.1,
        far=100.0,
        width=W,
        height=H,
    )


def main() -> None:
    out = _HERE.parent / "outputs"
    out.mkdir(exist_ok=True)

    m = mesh_mod.load_obj(ROOT / "assets" / "meshes" / "cube.obj")
    cam = _cam()
    res = render_mod.render_mesh_flat(m.vertices, m.faces, cam)
    save_image(out / "flat.png", res.color, gamma=None)

    # 深度は [min, max] を [0, 1] にマップ (未描画は 1.0)
    d = res.depth.clone()
    mask = torch.isfinite(d)
    if mask.any():
        lo = d[mask].min()
        hi = d[mask].max()
        d_norm = torch.where(mask, (d - lo) / (hi - lo + 1e-8), torch.ones_like(d))
    else:
        d_norm = torch.ones_like(d)
    save_image(out / "depth.png", d_norm.unsqueeze(-1).expand(-1, -1, 3), gamma=None)

    # テクスチャ付きクアッド (XY 平面) をレンダ
    tex_np = load_image(ROOT / "assets" / "textures" / "checkerboard.png")
    tex = torch.tensor(tex_np[..., :3], dtype=torch.float32)
    verts = torch.tensor(
        [[-1.0, -1.0, 0.0], [1.0, -1.0, 0.0], [1.0, 1.0, 0.0], [-1.0, 1.0, 0.0]]
    )
    faces = torch.tensor([[0, 1, 2], [0, 2, 3]], dtype=torch.int64)
    uvs = torch.tensor([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    res_t = render_mod.render_mesh_textured(verts, faces, uvs, tex, cam)
    save_image(out / "textured.png", res_t.color, gamma=None)

    print(f"saved to {out}")


if __name__ == "__main__":
    main()
