"""第03章: 表現間の整合性と 3 系統バックエンドの数値一致テスト."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import torch

from cg_tutorial.loader import load_chapter_module

mesh_mod = load_chapter_module("03_scene_representation", "pytorch", "mesh")
pc_mod = load_chapter_module("03_scene_representation", "pytorch", "point_cloud")
sdf_mod = load_chapter_module("03_scene_representation", "pytorch", "sdf")
voxel_mod = load_chapter_module("03_scene_representation", "pytorch", "voxel")

ROOT = Path(__file__).resolve().parents[3]


# --------------- representation consistency ---------------


def test_point_cloud_on_sphere_surface() -> None:
    m = mesh_mod.load_obj(ROOT / "assets" / "meshes" / "sphere.obj")
    pc = pc_mod.mesh_to_point_cloud(m.vertices, m.faces, n=2000, seed=0)
    # sphere.obj は単位球なので距離は 1 前後.
    d = pc.points.norm(dim=-1)
    assert torch.all(d < 1.05)
    assert torch.all(d > 0.80)
    # 平均 1 に収束することも確認.
    assert abs(float(d.mean()) - 1.0) < 0.05


def test_sdf_sign_consistency() -> None:
    # 球面上の点はほぼ 0、内側は負、外側は正.
    rng = torch.Generator().manual_seed(42)
    n = 50
    inside = torch.rand((n, 3), generator=rng) * 0.5 - 0.25  # r < 0.25
    outside = (torch.rand((n, 3), generator=rng) * 0.5 + 1.5) * torch.tensor([1.0, 1.0, 1.0])
    d_in = sdf_mod.sphere(inside, torch.zeros(3), 1.0)
    d_out = sdf_mod.sphere(outside, torch.zeros(3), 1.0)
    assert torch.all(d_in < 0)
    assert torch.all(d_out > 0)


def test_voxel_grid_encloses_sphere() -> None:
    res = 24
    origin = torch.tensor([-1.1, -1.1, -1.1])
    grid = voxel_mod.voxelize_sdf(
        lambda p: sdf_mod.sphere(p, torch.zeros(3), 1.0),
        origin=origin,
        resolution=res,
        voxel_size=2.2 / res,
    )
    # 充填セルが球体積 (4/3 π r^3) の ±15% 以内 (離散化誤差).
    filled = int(grid.occupancy.sum())
    voxel_vol = (2.2 / res) ** 3
    filled_vol = filled * voxel_vol
    sphere_vol = (4.0 / 3.0) * torch.pi * 1.0 ** 3
    assert abs(filled_vol - sphere_vol) / sphere_vol < 0.15


def test_pytorch_face_normals_are_unit() -> None:
    # cube.obj は縮退三角形を含まないので厳密に単位長が検証できる.
    m = mesh_mod.load_obj(ROOT / "assets" / "meshes" / "cube.obj")
    n = m.face_normals()
    assert torch.allclose(n.norm(dim=-1), torch.ones(n.shape[0]), atol=1e-5)


# --------------- taichi backend parity ---------------


@pytest.mark.taichi
def test_taichi_sphere_sdf_matches_pytorch() -> None:
    ti_sdf = load_chapter_module("03_scene_representation", "taichi", "sdf")
    rng = np.random.default_rng(0)
    pts = rng.standard_normal((500, 3)).astype(np.float32) * 1.5
    center = np.array([0.1, -0.2, 0.3], dtype=np.float32)
    ref = sdf_mod.sphere(torch.from_numpy(pts), torch.from_numpy(center), 0.8).cpu().numpy()
    got = ti_sdf.sphere(pts, center, 0.8)
    assert np.allclose(got, ref, atol=1e-5)


@pytest.mark.taichi
def test_taichi_box_sdf_matches_pytorch() -> None:
    ti_sdf = load_chapter_module("03_scene_representation", "taichi", "sdf")
    rng = np.random.default_rng(1)
    pts = rng.standard_normal((500, 3)).astype(np.float32)
    c = np.array([0.0, 0.0, 0.0], dtype=np.float32)
    h = np.array([0.5, 0.4, 0.3], dtype=np.float32)
    ref = sdf_mod.box(torch.from_numpy(pts), torch.from_numpy(c), torch.from_numpy(h)).cpu().numpy()
    got = ti_sdf.box(pts, c, h)
    assert np.allclose(got, ref, atol=1e-5)


@pytest.mark.taichi
def test_taichi_torus_sdf_matches_pytorch() -> None:
    ti_sdf = load_chapter_module("03_scene_representation", "taichi", "sdf")
    rng = np.random.default_rng(2)
    pts = rng.standard_normal((400, 3)).astype(np.float32)
    c = np.zeros(3, dtype=np.float32)
    ref = sdf_mod.torus(torch.from_numpy(pts), torch.from_numpy(c), 0.7, 0.25).cpu().numpy()
    got = ti_sdf.torus(pts, c, 0.7, 0.25)
    assert np.allclose(got, ref, atol=1e-5)


@pytest.mark.taichi
def test_taichi_face_normals_match_pytorch() -> None:
    ti_mesh = load_chapter_module("03_scene_representation", "taichi", "mesh")
    # cube.obj は縮退三角形を含まない. sphere.obj は極点近傍に縮退面があり、
    # torch.cross が float 演算順序由来で微小非零を返すのに対し Taichi の手書き
    # クロス積は厳密に 0 を返すため、比較が数値ノイズに敏感になる.
    m = mesh_mod.load_obj(ROOT / "assets" / "meshes" / "cube.obj")
    ref = m.face_normals().cpu().numpy()
    got = ti_mesh.compute_face_normals(m.vertices.cpu().numpy(), m.faces.cpu().numpy())
    assert np.allclose(got, ref, atol=1e-5)


@pytest.mark.taichi
def test_taichi_vertex_normals_match_pytorch() -> None:
    ti_mesh = load_chapter_module("03_scene_representation", "taichi", "mesh")
    m = mesh_mod.load_obj(ROOT / "assets" / "meshes" / "cube.obj")
    ref = m.vertex_normals().cpu().numpy()
    got = ti_mesh.compute_vertex_normals(m.vertices.cpu().numpy(), m.faces.cpu().numpy())
    assert np.allclose(got, ref, atol=1e-5)


@pytest.mark.taichi
def test_taichi_voxelize_sphere_matches_pytorch() -> None:
    ti_voxel = load_chapter_module("03_scene_representation", "taichi", "voxel")
    res = 16
    origin = torch.tensor([-1.1, -1.1, -1.1])
    ref = voxel_mod.voxelize_sdf(
        lambda p: sdf_mod.sphere(p, torch.zeros(3), 1.0),
        origin=origin,
        resolution=res,
        voxel_size=2.2 / res,
    ).occupancy.cpu().numpy().astype(bool)
    got = ti_voxel.voxelize_sphere(
        origin=np.array([-1.1, -1.1, -1.1], dtype=np.float32),
        resolution=res,
        voxel_size=2.2 / res,
        center=np.zeros(3, dtype=np.float32),
        radius=1.0,
    )
    # 充填セル数の差が 2% 未満 (境界セルの扱いのみ差が出る可能性).
    diff = np.sum(ref != got)
    assert diff / ref.size < 0.02


# --------------- pytorch3d backend ---------------


@pytest.mark.pytorch3d
def test_pytorch3d_point_cloud_from_mesh() -> None:
    p3d_mesh = load_chapter_module("03_scene_representation", "pytorch3d", "mesh")
    p3d_pc = load_chapter_module("03_scene_representation", "pytorch3d", "point_cloud")
    meshes = p3d_mesh.load_mesh(ROOT / "assets" / "meshes" / "sphere.obj")
    clouds = p3d_pc.from_mesh(meshes, n=800)
    pts = p3d_pc.get_points(clouds)
    assert pts.shape == (800, 3)
    assert torch.isfinite(pts).all()
    # 単位球面なので距離はほぼ 1.
    d = pts.norm(dim=-1)
    assert torch.all(d > 0.85) and torch.all(d < 1.05)
