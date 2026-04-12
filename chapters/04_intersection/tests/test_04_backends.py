"""第04章: Taichi / PyTorch3D 版の整合性テスト."""
from pathlib import Path

import numpy as np
import pytest
import torch

from cg_tutorial.loader import load_chapter_module

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.taichi
def test_taichi_sphere_matches_pytorch() -> None:
    pt_sph = load_chapter_module("04_intersection", "pytorch", "sphere")
    ti_sph = load_chapter_module("04_intersection", "taichi", "intersection")

    origins = torch.tensor([[0.0, 0.0, 5.0], [5.0, 5.0, 5.0]], dtype=torch.float32)
    dirs = torch.tensor([[0.0, 0.0, -1.0], [0.0, 0.0, -1.0]], dtype=torch.float32)
    ref_t, ref_hit = pt_sph.intersect_sphere(origins, dirs, torch.zeros(3), 1.0)

    t, hit = ti_sph.intersect_sphere_np(origins.numpy(), dirs.numpy(), np.zeros(3, dtype=np.float32), 1.0)
    # 最初のレイ: hit, 距離 4.0; 2 つ目: miss
    assert hit[0] and not hit[1]
    assert abs(float(t[0]) - 4.0) < 1e-4


@pytest.mark.taichi
def test_taichi_raycast_matches_pytorch() -> None:
    """Taichi 版 raycast_sphere が PyTorch 版と画素単位で一致することを確認."""
    pt_rc = load_chapter_module("04_intersection", "pytorch", "raycast")
    ti_rc = load_chapter_module("04_intersection", "taichi", "raycast")

    W, H = 32, 32
    center_t = torch.zeros(3)
    eye_t = torch.tensor([0.0, 0.0, 3.0])
    depth_pt, normal_pt = pt_rc.raycast_sphere(W, H, center_t, 1.0, eye_t)

    depth_ti, normal_ti = ti_rc.raycast_sphere(
        W, H, np.zeros(3, dtype=np.float32), 1.0, np.array([0.0, 0.0, 3.0], dtype=np.float32)
    )

    # ヒットマスクが一致
    mask_pt = depth_pt.numpy() > 0
    mask_ti = depth_ti > 0
    assert mask_pt.sum() == mask_ti.sum()
    np.testing.assert_array_equal(mask_pt, mask_ti)
    # ヒット画素の深度・法線が数値一致
    np.testing.assert_allclose(depth_pt.numpy()[mask_pt], depth_ti[mask_ti], atol=1e-4)
    np.testing.assert_allclose(
        normal_pt.numpy()[mask_pt], normal_ti[mask_ti], atol=1e-4
    )


@pytest.mark.pytorch3d
def test_pytorch3d_rasterize_sphere() -> None:
    p3d_int = load_chapter_module("04_intersection", "pytorch3d", "intersection")
    zbuf = p3d_int.rasterize_sphere_depth(str(ROOT / "assets" / "meshes" / "sphere.obj"), image_size=64)
    # 中央 (32,32) は球の内部にあるはず → zbuf > 0
    center_depth = zbuf[32, 32].item()
    assert center_depth > 0, f"expected center to hit sphere, got {center_depth}"
