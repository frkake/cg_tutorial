"""第05章: Taichi / PyTorch3D 版の検証."""
from pathlib import Path

import numpy as np
import pytest

from cg_tutorial.loader import load_chapter_module

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.taichi
def test_taichi_rasterize_single_triangle() -> None:
    ti_r = load_chapter_module("05_rasterization", "taichi", "rasterizer")
    tris = np.array([[[2.0, 2.0], [14.0, 2.0], [8.0, 14.0]]], dtype=np.float32)
    depth = np.zeros((1, 3), dtype=np.float32)
    color = np.array([[[1.0, 0.0, 0.0]] * 3], dtype=np.float32)
    img, z = ti_r.rasterize_np(tris, depth, color, 16, 16)
    assert img[8, 8, 0] > 0.9
    assert img[0, 0, 0] < 0.1


@pytest.mark.pytorch3d
def test_pytorch3d_rasterize_cube() -> None:
    p3d_r = load_chapter_module("05_rasterization", "pytorch3d", "rasterizer")
    mesh_mod = load_chapter_module("03_scene_representation", "pytorch", "mesh")
    m = mesh_mod.load_obj(ROOT / "assets" / "meshes" / "cube.obj")
    fragments = p3d_r.rasterize_mesh(m.vertices, m.faces, image_size=64)
    # 中央付近にはキューブがヒットしているはず
    zbuf = fragments.zbuf[0, :, :, 0]
    assert (zbuf > 0).any()
