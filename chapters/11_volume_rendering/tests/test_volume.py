"""第11章: ボリュームレンダリングのテスト."""
import math

import torch

from cg_tutorial.loader import load_chapter_module

volume = load_chapter_module("11_volume_rendering", "pytorch", "volume")


def test_transmittance_decays() -> None:
    sigma = torch.tensor([[1.0, 1.0, 1.0, 1.0]])
    delta = torch.tensor([[1.0, 1.0, 1.0, 1.0]])
    T = volume.transmittance(sigma, delta)
    assert torch.isclose(T[0, 0], torch.tensor(1.0))
    assert torch.isclose(T[0, 1], torch.tensor(math.exp(-1.0)), atol=1e-5)
    assert torch.isclose(T[0, 3], torch.tensor(math.exp(-3.0)), atol=1e-5)


def test_volume_integral_energy_conservation() -> None:
    # 均一密度 σ=2, δ=1, 色=1 で累積 α < 1
    N = 10
    sigma = torch.full((1, N), 2.0)
    color = torch.ones(1, N, 3)
    delta = torch.full((1, N), 1.0)
    c, a = volume.volume_integral(sigma, color, delta)
    assert (a <= 1.0 + 1e-5).all()
    assert (c <= 1.0 + 1e-5).all()


def test_zero_density_yields_zero() -> None:
    sigma = torch.zeros(1, 5)
    color = torch.ones(1, 5, 3)
    delta = torch.ones(1, 5)
    c, a = volume.volume_integral(sigma, color, delta)
    assert torch.allclose(c, torch.zeros(1, 3))
    assert torch.allclose(a, torch.zeros(1))
