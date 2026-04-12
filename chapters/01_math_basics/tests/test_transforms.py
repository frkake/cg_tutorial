"""第01章: 変換行列のテスト."""
import math

import torch

from cg_tutorial.loader import load_chapter_module

transforms = load_chapter_module("01_math_basics", "pytorch", "transforms")


def test_identity() -> None:
    M = transforms.identity()
    p = torch.tensor([1.0, 2.0, 3.0])
    out = transforms.apply_to_points(M, p)
    assert torch.allclose(out, p)


def test_translate() -> None:
    M = transforms.translate((1.0, 2.0, 3.0))
    p = torch.tensor([0.0, 0.0, 0.0])
    out = transforms.apply_to_points(M, p)
    assert torch.allclose(out, torch.tensor([1.0, 2.0, 3.0]))


def test_rotate_y_90deg() -> None:
    M = transforms.rotate_y(math.pi / 2)
    p = torch.tensor([1.0, 0.0, 0.0])
    out = transforms.apply_to_points(M, p)
    assert torch.allclose(out, torch.tensor([0.0, 0.0, -1.0]), atol=1e-6)


def test_compose_is_left_multiplied() -> None:
    T = transforms.translate((1.0, 0.0, 0.0))
    R = transforms.rotate_z(math.pi / 2)
    M = transforms.compose(T, R)  # apply R then T
    p = torch.tensor([1.0, 0.0, 0.0])
    out = transforms.apply_to_points(M, p)
    assert torch.allclose(out, torch.tensor([1.0, 1.0, 0.0]), atol=1e-6)


def test_scale() -> None:
    M = transforms.scale(2.0)
    p = torch.tensor([1.0, 1.0, 1.0])
    out = transforms.apply_to_points(M, p)
    assert torch.allclose(out, torch.tensor([2.0, 2.0, 2.0]))


def test_invert_rigid() -> None:
    M = transforms.compose(
        transforms.translate((3.0, -1.0, 2.0)), transforms.rotate_y(0.7)
    )
    Minv = transforms.invert_rigid(M)
    p = torch.tensor([0.5, 1.0, -2.0])
    back = transforms.apply_to_points(Minv, transforms.apply_to_points(M, p))
    assert torch.allclose(back, p, atol=1e-5)


def test_apply_to_vectors_ignores_translation() -> None:
    M = transforms.compose(
        transforms.translate((10.0, 20.0, 30.0)), transforms.rotate_x(math.pi / 2)
    )
    v = torch.tensor([0.0, 1.0, 0.0])
    out = transforms.apply_to_vectors(M, v)
    assert torch.allclose(out, torch.tensor([0.0, 0.0, 1.0]), atol=1e-6)
