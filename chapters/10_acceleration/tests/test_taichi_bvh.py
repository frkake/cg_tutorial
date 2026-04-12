"""Taichi 版 BVH のテスト."""
import numpy as np
import pytest

from cg_tutorial.loader import load_chapter_module

pytestmark = pytest.mark.taichi


def test_ray_aabb_taichi_matches_pytorch() -> None:
    ti_bvh = load_chapter_module("10_acceleration", "taichi", "bvh")
    origins = np.array([[-3.0, 0.0, 0.0], [10.0, 0.0, 0.0]], dtype=np.float32)
    dirs = np.array([[1.0, 0.0, 0.0], [1.0, 0.0, 0.0]], dtype=np.float32)
    lo = np.array([-1.0, -1.0, -1.0], dtype=np.float32)
    hi = np.array([1.0, 1.0, 1.0], dtype=np.float32)
    hits = ti_bvh.numpy_ray_aabb(origins, dirs, lo, hi)
    assert bool(hits[0]) is True
    assert bool(hits[1]) is False
