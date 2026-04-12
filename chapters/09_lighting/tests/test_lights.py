"""第09章: 光源のテスト."""
import math

import torch

from cg_tutorial.loader import load_chapter_module

lights = load_chapter_module("09_lighting", "pytorch", "lights")


def test_point_light_inverse_square() -> None:
    pl = lights.PointLight(torch.tensor([0.0, 0.0, 0.0]), torch.tensor([1.0, 1.0, 1.0]))
    p1 = torch.tensor([[1.0, 0.0, 0.0]])  # dist 1
    p2 = torch.tensor([[2.0, 0.0, 0.0]])  # dist 2
    _, d1, r1 = pl.sample(p1)
    _, d2, r2 = pl.sample(p2)
    assert torch.isclose(d1, torch.tensor([1.0]))
    assert torch.isclose(r2[0, 0], r1[0, 0] / 4.0, atol=1e-5)


def test_area_light_area_correct() -> None:
    a = lights.AreaLight(
        corner=torch.tensor([0.0, 0.0, 0.0]),
        u_axis=torch.tensor([2.0, 0.0, 0.0]),
        v_axis=torch.tensor([0.0, 3.0, 0.0]),
        radiance=torch.tensor([1.0, 1.0, 1.0]),
    )
    assert math.isclose(a.area(), 6.0, rel_tol=1e-6)


def test_area_light_sample_inside() -> None:
    a = lights.AreaLight(
        corner=torch.tensor([0.0, 0.0, 0.0]),
        u_axis=torch.tensor([1.0, 0.0, 0.0]),
        v_axis=torch.tensor([0.0, 1.0, 0.0]),
        radiance=torch.tensor([1.0, 1.0, 1.0]),
    )
    pos, pdf = a.sample(50)
    assert (pos[:, 0] >= 0).all() and (pos[:, 0] <= 1).all()
    assert math.isclose(pdf[0].item(), 1.0, rel_tol=1e-6)
