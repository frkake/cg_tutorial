"""第08章: BRDF のテスト."""
import math

import torch

from cg_tutorial.loader import load_chapter_module

brdf = load_chapter_module("08_shading", "pytorch", "brdf")


def test_lambert_value() -> None:
    a = torch.tensor([1.0, 0.5, 0.2])
    out = brdf.lambert(a)
    assert torch.allclose(out, a / math.pi, atol=1e-6)


def test_fresnel_at_normal_incidence() -> None:
    f0 = torch.tensor([0.04, 0.04, 0.04])
    f = brdf.fresnel_schlick(torch.tensor(1.0), f0)
    assert torch.allclose(f, f0, atol=1e-6)


def test_fresnel_at_grazing_angle() -> None:
    f0 = torch.tensor([0.04, 0.04, 0.04])
    f = brdf.fresnel_schlick(torch.tensor(0.0), f0)
    assert (f > 0.9).all()


def test_ggx_integrates_to_finite_value() -> None:
    # n_dot_h の一様サンプルで D の上限が爆発しないことだけ確認
    n_dot_h = torch.linspace(0.01, 1.0, 100)
    D = brdf.ndf_ggx(n_dot_h, alpha=0.3)
    assert torch.isfinite(D).all()


def test_cook_torrance_has_energy() -> None:
    n = torch.tensor([[0.0, 0.0, 1.0]])
    v = torch.tensor([[0.0, 0.0, 1.0]])
    l = torch.tensor([[0.0, 0.0, 1.0]])
    albedo = torch.tensor([[0.8, 0.6, 0.4]])
    out = brdf.cook_torrance(n, v, l, albedo, metallic=0.0, roughness=0.4)
    assert (out > 0).all()
