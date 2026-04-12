"""第06章: Taichi 版の検証."""
import pytest

from cg_tutorial.loader import load_chapter_module


@pytest.mark.taichi
def test_taichi_render_sphere_produces_image() -> None:
    ti_w = load_chapter_module("06_ray_tracing", "taichi", "whitted")
    img = ti_w.render_sphere(32, 32)
    assert img.shape == (32, 32, 3)
    # 中央に球が見える
    assert img[16, 16, 0] > 0.1
