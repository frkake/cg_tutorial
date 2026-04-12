"""第03章: メッシュ / 表現のテスト."""
from pathlib import Path

import torch

from cg_tutorial.loader import load_chapter_module

mesh_mod = load_chapter_module("03_scene_representation", "pytorch", "mesh")
pc_mod = load_chapter_module("03_scene_representation", "pytorch", "point_cloud")
sdf_mod = load_chapter_module("03_scene_representation", "pytorch", "sdf")
voxel_mod = load_chapter_module("03_scene_representation", "pytorch", "voxel")

ROOT = Path(__file__).resolve().parents[3]


def test_load_cube_obj() -> None:
    m = mesh_mod.load_obj(ROOT / "assets" / "meshes" / "cube.obj")
    assert m.num_vertices == 8
    assert m.num_faces == 12


def test_face_normals_cube_outward() -> None:
    m = mesh_mod.load_obj(ROOT / "assets" / "meshes" / "cube.obj")
    n = m.face_normals()
    assert n.shape == (12, 3)
    # 全ての法線は単位ベクトル
    assert torch.allclose(n.norm(dim=-1), torch.ones(12), atol=1e-5)


def test_sdf_sphere_signs() -> None:
    p = torch.tensor([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]])
    d = sdf_mod.sphere(p, torch.zeros(3), 1.0)
    assert d[0].item() < 0  # 中心は内側
    assert d[1].item() > 0  # 2 unit 離れた点は外側


def test_mesh_to_point_cloud_shape() -> None:
    m = mesh_mod.load_obj(ROOT / "assets" / "meshes" / "sphere.obj")
    pc = pc_mod.mesh_to_point_cloud(m.vertices, m.faces, n=500)
    assert pc.points.shape == (500, 3)
    # 球なので全点の距離はほぼ 1 (誤差あり)
    d = pc.points.norm(dim=-1)
    assert (d > 0.5).all() and (d < 1.5).all()


def test_voxelize_sphere_has_filled_cells() -> None:
    origin = torch.tensor([-1.5, -1.5, -1.5])
    grid = voxel_mod.voxelize_sdf(
        lambda p: sdf_mod.sphere(p, torch.zeros(3), 1.0),
        origin=origin,
        resolution=16,
        voxel_size=3.0 / 16,
    )
    filled = grid.occupancy.sum().item()
    assert 0 < filled < 16 ** 3
