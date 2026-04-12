"""第07章: Taichi 版サンプラのテスト."""
import numpy as np
import pytest

from cg_tutorial.loader import load_chapter_module


@pytest.mark.taichi
def test_taichi_cos_hemi_on_hemisphere() -> None:
    ti_s = load_chapter_module("07_monte_carlo", "taichi", "sampling")
    samples = ti_s.sample_cosine_hemisphere(500, seed=42)
    # z >= 0
    assert (samples[:, 2] >= -1e-6).all()
    # 単位球面近傍
    norms = np.linalg.norm(samples, axis=-1)
    assert ((norms > 0.95) & (norms < 1.05)).mean() > 0.9


@pytest.mark.taichi
def test_taichi_pathtracer_runs() -> None:
    pt = load_chapter_module("07_monte_carlo", "taichi", "pathtracer")
    centers = np.array([[0.0, 5.0, 0.0], [0.0, -101.0, 0.0]], dtype=np.float32)
    radii = np.array([1.2, 100.0], dtype=np.float32)
    albedos = np.array([[0.0, 0.0, 0.0], [0.8, 0.8, 0.8]], dtype=np.float32)
    emissions = np.array([[4.0, 4.0, 4.0], [0.0, 0.0, 0.0]], dtype=np.float32)
    img = pt.render(
        16,
        16,
        centers,
        radii,
        albedos,
        emissions,
        eye=np.array([0.0, 0.5, 4.0], dtype=np.float32),
        samples=2,
        max_depth=3,
    )
    assert img.shape == (16, 16, 3)
    assert np.isfinite(img).all()
    assert img.max() > 0.0


def test_pytorch3d_conceptual_sphere() -> None:
    import torch

    mod = load_chapter_module("07_monte_carlo", "pytorch3d", "pathtracer")
    img = mod.render_sphere_density(
        16,
        16,
        sphere_center=torch.tensor([0.0, 0.0, 0.0]),
        sphere_radius=0.6,
        albedo=torch.tensor([0.8, 0.2, 0.2]),
        n_samples=24,
    )
    assert img.shape == (16, 16, 3)
    # 中央ピクセルは球に当たっていて赤が支配的
    center = img[8, 8]
    assert center[0] > center[1]
