"""第01章: ベクトル演算のテスト."""
import math

import torch

from cg_tutorial.loader import load_chapter_module

vectors = load_chapter_module("01_math_basics", "pytorch", "vectors")


def test_dot() -> None:
    a = torch.tensor([1.0, 2.0, 3.0])
    b = torch.tensor([4.0, -5.0, 6.0])
    assert torch.isclose(vectors.dot(a, b), torch.tensor(4.0 - 10.0 + 18.0))


def test_cross_is_perpendicular() -> None:
    a = torch.tensor([1.0, 0.0, 0.0])
    b = torch.tensor([0.0, 1.0, 0.0])
    c = vectors.cross(a, b)
    assert torch.allclose(c, torch.tensor([0.0, 0.0, 1.0]))
    assert torch.isclose(vectors.dot(c, a), torch.tensor(0.0))
    assert torch.isclose(vectors.dot(c, b), torch.tensor(0.0))


def test_normalize_is_unit() -> None:
    v = torch.tensor([3.0, 4.0, 0.0])
    n = vectors.normalize(v)
    assert math.isclose(vectors.length(n).item(), 1.0, rel_tol=1e-6)


def test_normalize_zero_vector_safe() -> None:
    n = vectors.normalize(torch.zeros(3))
    assert not torch.isnan(n).any()


def test_face_normal_ccw() -> None:
    v0 = torch.tensor([0.0, 0.0, 0.0])
    v1 = torch.tensor([1.0, 0.0, 0.0])
    v2 = torch.tensor([0.0, 1.0, 0.0])
    n = vectors.face_normal(v0, v1, v2)
    assert torch.allclose(n, torch.tensor([0.0, 0.0, 1.0]))


def test_reflect() -> None:
    v = torch.tensor([1.0, -1.0, 0.0])
    n = torch.tensor([0.0, 1.0, 0.0])
    r = vectors.reflect(v, n)
    assert torch.allclose(r, torch.tensor([1.0, 1.0, 0.0]))
