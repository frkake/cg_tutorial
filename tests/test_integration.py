"""Phase 7: 全章統合テスト.

各章の代表的なエントリを極小入力 (16x16 前後, few iterations) で実行し、
チェーン全体が壊れていないことを確認する.

併せて 3 バックエンド (pytorch / taichi / pytorch3d) の出力整合を
ch01 / ch04 / ch11 について最低限チェックする.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest
import torch

from cg_tutorial.loader import load_chapter_module

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


# ---------------------------------------------------------------------------
# Chapter 01: math basics
# ---------------------------------------------------------------------------
def test_ch01_math_basics_demo_entries() -> None:
    vectors = load_chapter_module("01_math_basics", "pytorch", "vectors")
    transforms = load_chapter_module("01_math_basics", "pytorch", "transforms")
    quats = load_chapter_module("01_math_basics", "pytorch", "quaternions")

    a = torch.tensor([1.0, 0.0, 0.0])
    b = torch.tensor([0.0, 1.0, 0.0])
    assert torch.allclose(vectors.cross(a, b), torch.tensor([0.0, 0.0, 1.0]))

    R = transforms.rotate_y(math.pi / 2)
    assert R.shape == (4, 4)

    q = quats.identity()
    Rq = quats.to_matrix(q)
    assert torch.allclose(Rq, torch.eye(4), atol=1e-6)


# ---------------------------------------------------------------------------
# Chapter 02: camera
# ---------------------------------------------------------------------------
def test_ch02_camera_projection_entry() -> None:
    cam_mod = load_chapter_module("02_camera", "pytorch", "camera")
    wire = load_chapter_module("02_camera", "pytorch", "wireframe")

    cam = cam_mod.Camera(
        eye=torch.tensor([2.0, 2.0, 3.0]),
        target=torch.zeros(3),
        up=torch.tensor([0.0, 1.0, 0.0]),
        fov_y=math.radians(45),
        aspect=1.0,
        near=0.1,
        far=100.0,
        width=16,
        height=16,
    )
    verts = torch.tensor(
        [[-1.0, -1.0, -1.0], [1.0, -1.0, -1.0], [0.0, 1.0, 0.0]]
    )
    pix, depth = cam.project_points(verts)
    assert pix.shape == (3, 2)
    assert depth.shape == (3,)

    img = wire.render_wireframe(cam, verts, [(0, 1), (1, 2), (2, 0)])
    assert img.shape == (16, 16, 3)
    assert img.sum() > 0.0


# ---------------------------------------------------------------------------
# Chapter 03: scene representation
# ---------------------------------------------------------------------------
def test_ch03_scene_representations_entry() -> None:
    mesh_mod = load_chapter_module("03_scene_representation", "pytorch", "mesh")
    sdf_mod = load_chapter_module("03_scene_representation", "pytorch", "sdf")
    pc_mod = load_chapter_module("03_scene_representation", "pytorch", "point_cloud")
    voxel_mod = load_chapter_module("03_scene_representation", "pytorch", "voxel")

    m = mesh_mod.load_obj(ASSETS / "meshes" / "cube.obj")
    assert m.vertices.shape[1] == 3
    assert m.faces.shape[1] == 3

    p = torch.tensor([0.5, 0.0, 0.0])
    d = sdf_mod.sphere(p, torch.zeros(3), 1.0)
    assert d.item() == pytest.approx(-0.5, abs=1e-5)

    cloud = pc_mod.mesh_to_point_cloud(m.vertices, m.faces, n=32)
    assert cloud.points.shape == (32, 3)

    def _sphere_sdf(p: torch.Tensor) -> torch.Tensor:
        return sdf_mod.sphere(p, torch.zeros(3), 0.5)

    grid = voxel_mod.voxelize_sdf(
        _sphere_sdf, origin=torch.tensor([-1.0, -1.0, -1.0]), resolution=8, voxel_size=0.25
    )
    assert grid.shape == (8, 8, 8)
    assert bool(grid.occupancy.any())


# ---------------------------------------------------------------------------
# Chapter 04: intersection
# ---------------------------------------------------------------------------
def test_ch04_intersection_raycast_entry() -> None:
    raycast_mod = load_chapter_module("04_intersection", "pytorch", "raycast")
    depth, normals = raycast_mod.raycast_sphere(
        16, 16, center=torch.zeros(3), radius=1.0, eye=torch.tensor([0.0, 0.0, 3.0])
    )
    assert depth.shape == (16, 16)
    assert normals.shape == (16, 16, 3)
    assert (depth > 0).any()


# ---------------------------------------------------------------------------
# Chapter 05: rasterization
# ---------------------------------------------------------------------------
def test_ch05_rasterization_render_entry() -> None:
    cam_mod = load_chapter_module("02_camera", "pytorch", "camera")
    mesh_mod = load_chapter_module("03_scene_representation", "pytorch", "mesh")
    render_mod = load_chapter_module("05_rasterization", "pytorch", "render")

    m = mesh_mod.load_obj(ASSETS / "meshes" / "cube.obj")
    cam = cam_mod.Camera(
        eye=torch.tensor([3.0, 2.5, 4.0]),
        target=torch.zeros(3),
        up=torch.tensor([0.0, 1.0, 0.0]),
        fov_y=math.radians(45),
        aspect=1.0,
        near=0.1,
        far=100.0,
        width=16,
        height=16,
    )
    res = render_mod.render_mesh_flat(m.vertices, m.faces, cam)
    assert res.color.shape == (16, 16, 3)
    assert res.color.sum() > 0.0


# ---------------------------------------------------------------------------
# Chapter 06: ray tracing
# ---------------------------------------------------------------------------
def test_ch06_ray_tracing_render_entry() -> None:
    whitted = load_chapter_module("06_ray_tracing", "pytorch", "whitted")
    spheres = [
        whitted.SphereObj(
            torch.zeros(3), 1.0, torch.tensor([0.8, 0.3, 0.3]), reflectivity=0.2
        ),
        whitted.SphereObj(
            torch.tensor([0.0, -101.0, 0.0]),
            100.0,
            torch.tensor([0.6, 0.6, 0.6]),
            reflectivity=0.0,
        ),
    ]
    light = whitted.PointLight(
        torch.tensor([3.0, 5.0, 4.0]), torch.tensor([1.0, 1.0, 1.0])
    )
    img = whitted.render(16, 16, spheres, light, eye=torch.tensor([0.0, 1.0, 5.0]))
    assert img.shape == (16, 16, 3)
    assert img.sum() > 0.0


# ---------------------------------------------------------------------------
# Chapter 07: Monte Carlo path tracing
# ---------------------------------------------------------------------------
def test_ch07_monte_carlo_pathtrace_entry() -> None:
    pt = load_chapter_module("07_monte_carlo", "pytorch", "pathtracer")
    spheres = [
        pt.Sphere(
            torch.tensor([0.0, 5.0, 0.0]),
            1.0,
            torch.zeros(3),
            emission=torch.tensor([4.0, 4.0, 4.0]),
        ),
        pt.Sphere(
            torch.tensor([0.0, -101.0, 0.0]),
            100.0,
            torch.tensor([0.7, 0.7, 0.7]),
            emission=torch.zeros(3),
        ),
    ]
    img = pt.render(
        16, 16, spheres, eye=torch.tensor([0.0, 0.5, 4.0]), samples=2, max_depth=2
    )
    assert img.shape == (16, 16, 3)
    assert torch.isfinite(img).all()


# ---------------------------------------------------------------------------
# Chapter 08: shading (BRDF)
# ---------------------------------------------------------------------------
def test_ch08_shading_brdf_entry() -> None:
    brdf = load_chapter_module("08_shading", "pytorch", "brdf")
    n = torch.tensor([[0.0, 0.0, 1.0]]).expand(4, 3)
    v = torch.tensor([[0.0, 0.0, 1.0]]).expand(4, 3)
    light_dir = torch.tensor([[0.0, 0.0, 1.0]]).expand(4, 3)
    albedo = torch.tensor([[0.8, 0.6, 0.2]]).expand(4, 3)
    c = brdf.cook_torrance(n, v, light_dir, albedo, metallic=0.0, roughness=0.4)
    assert c.shape == (4, 3)
    assert torch.isfinite(c).all()
    assert (c >= 0).all()


# ---------------------------------------------------------------------------
# Chapter 09: lighting
# ---------------------------------------------------------------------------
def test_ch09_lighting_entry() -> None:
    lights = load_chapter_module("09_lighting", "pytorch", "lights")
    pl = lights.PointLight(
        position=torch.tensor([0.0, 2.0, 0.0]),
        intensity=torch.tensor([1.0, 1.0, 1.0]),
    )
    pts = torch.zeros(4, 3)
    L, dist, rad = pl.sample(pts)
    assert L.shape == (4, 3)
    assert rad.shape == (4, 3)
    assert (rad > 0).all()


# ---------------------------------------------------------------------------
# Chapter 10: acceleration (BVH)
# ---------------------------------------------------------------------------
def test_ch10_acceleration_bvh_entry() -> None:
    bvh_mod = load_chapter_module("10_acceleration", "pytorch", "bvh")
    torch.manual_seed(0)
    pts = torch.rand(32, 3)
    bvh = bvh_mod.build_bvh(pts, leaf_size=4)
    hits = bvh_mod.traverse_bvh(
        bvh,
        torch.tensor([-1.0, 0.5, 0.5]),
        torch.tensor([1.0, 0.0, 0.0]),
    )
    assert isinstance(hits, list)


# ---------------------------------------------------------------------------
# Chapter 11: volume rendering
# ---------------------------------------------------------------------------
def test_ch11_volume_rendering_entry() -> None:
    vr_mod = load_chapter_module("11_volume_rendering", "pytorch", "volume_renderer")
    renderer = vr_mod.VolumeRenderer(samples=16)
    img, acc = renderer.render(16, 16, eye=torch.tensor([0.0, 0.0, 4.0]))
    assert img.shape == (16, 16, 3)
    assert acc.shape == (16, 16)
    assert float(img.sum()) > 0.0


# ---------------------------------------------------------------------------
# Chapter 12: differentiable rendering
# ---------------------------------------------------------------------------
def test_ch12_differentiable_render_entry() -> None:
    diff = load_chapter_module("12_differentiable", "pytorch", "diff_sphere")
    center = torch.tensor([0.0, 0.0], requires_grad=True)
    radius = torch.tensor(0.4, requires_grad=True)
    color = torch.tensor([0.8, 0.2, 0.2])
    img = diff.render_soft_sphere(center, radius, color, height=16, width=16, sharpness=30.0)
    assert img.shape == (16, 16, 3)
    loss = img.sum()
    loss.backward()
    assert center.grad is not None
    assert torch.isfinite(center.grad).all()


# ---------------------------------------------------------------------------
# Chapter 13: NeRF
# ---------------------------------------------------------------------------
def test_ch13_nerf_train_smoke() -> None:
    dataset = load_chapter_module("13_nerf", "pytorch", "dataset")
    train_mod = load_chapter_module("13_nerf", "pytorch", "train")
    torch.manual_seed(0)
    views = dataset.make_synthetic_dataset(num_views=2, image_size=16)
    model, losses = train_mod.train(
        views=views, iters=5, rays_per_batch=64, num_samples=8
    )
    assert model is not None
    assert len(losses) == 5
    assert all(np.isfinite(losses))


# ---------------------------------------------------------------------------
# Chapter 14: Gaussian splatting
# ---------------------------------------------------------------------------
def test_ch14_gaussian_splatting_render_entry() -> None:
    g_mod = load_chapter_module("14_gaussian_splatting", "pytorch", "gaussian")
    render_mod = load_chapter_module("14_gaussian_splatting", "pytorch", "render")
    train_mod = load_chapter_module("14_gaussian_splatting", "pytorch", "train")

    torch.manual_seed(0)
    model = g_mod.GaussianModel.random_init(num=16, bounds=0.5)
    cam = train_mod.default_camera(16)
    img = render_mod.render(model, cam)
    assert img.shape == (16, 16, 3)
    assert torch.isfinite(img).all()


# ---------------------------------------------------------------------------
# 3-backend consistency: ch01 (math basics)
# ---------------------------------------------------------------------------
@pytest.mark.taichi
def test_ch01_backend_consistency_taichi_matches_pytorch() -> None:
    pt_vec = load_chapter_module("01_math_basics", "pytorch", "vectors")
    ti_vec = load_chapter_module("01_math_basics", "taichi", "vectors")

    raw = np.array(
        [[3.0, 4.0, 0.0], [1.0, 2.0, 2.0], [0.5, -0.5, 0.5]], dtype=np.float32
    )
    pt_norm = pt_vec.normalize(torch.from_numpy(raw)).numpy()
    ti_norm = ti_vec.normalize_numpy(raw)
    np.testing.assert_allclose(pt_norm, ti_norm, atol=1e-4)


# ---------------------------------------------------------------------------
# 3-backend consistency: ch04 (intersection) — reuse existing known pattern.
# ---------------------------------------------------------------------------
@pytest.mark.taichi
def test_ch04_backend_consistency_taichi_matches_pytorch() -> None:
    pt_rc = load_chapter_module("04_intersection", "pytorch", "raycast")
    ti_rc = load_chapter_module("04_intersection", "taichi", "raycast")

    W, H = 16, 16
    center = np.zeros(3, dtype=np.float32)
    eye = np.array([0.0, 0.0, 3.0], dtype=np.float32)
    depth_pt, normal_pt = pt_rc.raycast_sphere(
        W, H, torch.from_numpy(center), 1.0, torch.from_numpy(eye)
    )
    depth_ti, normal_ti = ti_rc.raycast_sphere(W, H, center, 1.0, eye)
    mask_pt = depth_pt.numpy() > 0
    mask_ti = depth_ti > 0
    np.testing.assert_array_equal(mask_pt, mask_ti)
    np.testing.assert_allclose(
        depth_pt.numpy()[mask_pt], depth_ti[mask_ti], atol=1e-4
    )


@pytest.mark.pytorch3d
def test_ch04_backend_consistency_pytorch3d_hits_center() -> None:
    p3d_int = load_chapter_module("04_intersection", "pytorch3d", "intersection")
    zbuf = p3d_int.rasterize_sphere_depth(
        str(ASSETS / "meshes" / "sphere.obj"), image_size=16
    )
    # center pixel must hit sphere — same invariant as existing ch04 test
    center_depth = zbuf[8, 8].item()
    assert center_depth > 0


# ---------------------------------------------------------------------------
# 3-backend consistency: ch11 (volume rendering)
# ---------------------------------------------------------------------------
def test_ch11_backend_consistency_pytorch_nonzero() -> None:
    vr_mod = load_chapter_module("11_volume_rendering", "pytorch", "volume_renderer")
    renderer = vr_mod.VolumeRenderer(samples=16)
    img, _ = renderer.render(16, 16, eye=torch.tensor([0.0, 0.0, 4.0]))
    assert float(img.sum()) > 0.0


@pytest.mark.taichi
def test_ch11_backend_consistency_taichi_nonzero_matches_shape() -> None:
    ti_vr = load_chapter_module("11_volume_rendering", "taichi", "volume_renderer")
    renderer = ti_vr.VolumeRenderer(samples=16)
    img, acc = renderer.render(16, 16, eye=np.array([0.0, 0.0, 4.0], dtype=np.float32))
    assert img.shape == (16, 16, 3)
    assert acc.shape == (16, 16)
    assert float(img.sum()) > 0.0


@pytest.mark.pytorch3d
def test_ch11_backend_consistency_pytorch3d_available_or_skip() -> None:
    p3d_vr = load_chapter_module("11_volume_rendering", "pytorch3d", "volume_renderer")
    if not getattr(p3d_vr, "AVAILABLE", False):
        pytest.skip("pytorch3d volume renderer unavailable")
    img = p3d_vr.render_blob(image_size=16, grid_size=16)
    assert img.shape[-1] == 4
    assert float(img.sum()) > 0.0
