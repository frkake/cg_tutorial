"""第11章: 他バックエンドのボリュームレンダラのテスト."""
import numpy as np
import pytest
import torch

from cg_tutorial.loader import load_chapter_module


@pytest.mark.taichi
def test_taichi_volume_renders_nonzero() -> None:
    ti_rm = load_chapter_module("11_volume_rendering", "taichi", "ray_marching")
    img = ti_rm.render_volume(32, 32, samples=16)
    assert img.shape == (32, 32, 3)
    assert img.sum() > 0.0


@pytest.mark.taichi
def test_taichi_volume_renderer_class() -> None:
    vr_mod = load_chapter_module("11_volume_rendering", "taichi", "volume_renderer")
    renderer = vr_mod.VolumeRenderer(samples=16)
    img, acc = renderer.render(24, 24, eye=np.array([0.0, 0.0, 4.0], dtype=np.float32))
    assert img.shape == (24, 24, 3)
    assert acc.shape == (24, 24)
    assert img.sum() > 0.0
    slice_ = renderer.density_slice(resolution=16)
    assert slice_.shape == (16, 16)
    assert slice_.max() > 0.0


def test_pytorch_volume_renderer_class() -> None:
    vr_mod = load_chapter_module("11_volume_rendering", "pytorch", "volume_renderer")
    renderer = vr_mod.VolumeRenderer(samples=16)
    img, acc = renderer.render(24, 24, eye=torch.tensor([0.0, 0.0, 4.0]))
    assert img.shape == (24, 24, 3)
    assert acc.shape == (24, 24)
    assert img.sum() > 0.0
    slice_ = renderer.density_slice(resolution=16)
    assert slice_.shape == (16, 16)
    assert slice_.max() > 0.0


def test_pytorch3d_volume_renderer_available_or_skip() -> None:
    vr_mod = load_chapter_module("11_volume_rendering", "pytorch3d", "volume_renderer")
    if not vr_mod.AVAILABLE:
        pytest.skip("pytorch3d unavailable")
    img = vr_mod.render_blob(image_size=32, grid_size=24)
    assert img.shape[-1] == 4
    assert float(img.sum()) > 0.0
