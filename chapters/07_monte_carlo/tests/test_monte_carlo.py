"""第07章: モンテカルロのテスト."""
import math

from cg_tutorial.loader import load_chapter_module

mc = load_chapter_module("07_monte_carlo", "pytorch", "mc_integration")
sampling = load_chapter_module("07_monte_carlo", "pytorch", "sampling")


def test_pi_estimation_converges() -> None:
    estimate, stderr = mc.estimate_pi(20000, seed=42)
    assert abs(estimate - math.pi) < 0.05
    assert stderr < 0.05


def test_cosine_samples_on_hemisphere() -> None:
    samples, pdf = sampling.cosine_weighted_hemisphere(1000, seed=1)
    # z ≥ 0
    assert (samples[:, 2] >= -1e-6).all()
    # 単位球上
    norms = samples.norm(dim=-1)
    assert ((norms - 1.0).abs() < 1e-4).all()
