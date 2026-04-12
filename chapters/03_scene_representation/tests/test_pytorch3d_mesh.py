"""PyTorch3D 版メッシュのテスト (pytorch3d が利用可能な場合のみ実行)."""
from pathlib import Path

import pytest

from cg_tutorial.loader import load_chapter_module

pytestmark = pytest.mark.pytorch3d

ROOT = Path(__file__).resolve().parents[3]


def test_pytorch3d_load_sphere() -> None:
    p3d_mesh = load_chapter_module("03_scene_representation", "pytorch3d", "mesh")
    m = p3d_mesh.load_mesh(ROOT / "assets" / "meshes" / "sphere.obj")
    assert m.num_verts_per_mesh().item() > 0
    n = p3d_mesh.vertex_normals(m)
    # 球なので法線は単位ベクトル
    assert n.shape[-1] == 3
