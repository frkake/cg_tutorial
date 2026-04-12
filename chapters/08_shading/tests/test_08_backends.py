"""第08章: Taichi / PyTorch3D 版の検証."""
from pathlib import Path

import numpy as np
import pytest

from cg_tutorial.loader import load_chapter_module

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.taichi
def test_taichi_shade_positive() -> None:
    ti_brdf = load_chapter_module("08_shading", "taichi", "brdf")
    normals = np.zeros((4, 4, 3), dtype=np.float32)
    normals[..., 2] = 1.0
    mask = np.ones((4, 4), dtype=np.int32)
    L = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    V = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    alb = np.array([0.8, 0.6, 0.4], dtype=np.float32)
    out = ti_brdf.shade_np(normals, mask, L, V, alb, roughness=0.4, metallic=0.0)
    assert (out > 0).all()


@pytest.mark.pytorch3d
def test_pytorch3d_phong_render() -> None:
    p3d_shade = load_chapter_module("08_shading", "pytorch3d", "shading")
    mesh_mod = load_chapter_module("03_scene_representation", "pytorch", "mesh")
    m = mesh_mod.load_obj(ROOT / "assets" / "meshes" / "sphere.obj")
    img = p3d_shade.render_phong(m.vertices, m.faces, image_size=64)
    assert img.shape == (64, 64, 3)
    assert img.max().item() > 0.1
