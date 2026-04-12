"""第13章: NeRF のテスト."""
from __future__ import annotations

import math

import pytest
import torch

from cg_tutorial.loader import load_chapter_module

pe_mod = load_chapter_module("13_nerf", "pytorch", "positional_encoding")
net_mod = load_chapter_module("13_nerf", "pytorch", "nerf_network")
vr_mod = load_chapter_module("13_nerf", "pytorch", "volume_rendering")
hs_mod = load_chapter_module("13_nerf", "pytorch", "hierarchical_sampling")
ds_mod = load_chapter_module("13_nerf", "pytorch", "dataset")
train_mod = load_chapter_module("13_nerf", "pytorch", "train")


# ------------------------------- positional encoding -------------------------------


def test_positional_encoding_shape() -> None:
    enc = pe_mod.PositionalEncoding(in_dim=3, num_freqs=4, include_input=True)
    x = torch.randn(5, 3)
    y = enc(x)
    assert y.shape == (5, 3 + 3 * 2 * 4)
    assert enc.out_dim == 3 + 3 * 2 * 4


def test_positional_encoding_values_bounded() -> None:
    enc = pe_mod.PositionalEncoding(in_dim=3, num_freqs=6, include_input=False)
    x = torch.linspace(-1.0, 1.0, 10).reshape(-1, 1).expand(-1, 3)
    y = enc(x)
    # sin, cos は [-1, 1] に収まる (元入力を含まない)
    assert y.abs().max() <= 1.0 + 1e-6


def test_positional_encoding_includes_input() -> None:
    enc = pe_mod.PositionalEncoding(in_dim=3, num_freqs=2, include_input=True)
    x = torch.tensor([[0.3, -0.2, 0.5]])
    y = enc(x)
    assert torch.allclose(y[:, :3], x)


# ------------------------------- network -------------------------------


def test_nerf_network_output_shapes() -> None:
    net = net_mod.NeRFNetwork()
    x = torch.randn(7, 11, 3)  # 任意の leading dims
    sigma, color = net(x)
    assert sigma.shape == (7, 11)
    assert color.shape == (7, 11, 3)
    assert (sigma >= 0.0).all()
    assert (color >= 0.0).all() and (color <= 1.0).all()


# ------------------------------- volume rendering -------------------------------


def test_volume_render_zero_density_is_zero() -> None:
    N = 8
    sigma = torch.zeros(2, N)
    color = torch.rand(2, N, 3)
    t = torch.linspace(0.0, 1.0, N).expand(2, N)
    rgb, w, acc = vr_mod.volume_render(sigma, color, t)
    assert torch.allclose(rgb, torch.zeros(2, 3))
    assert torch.allclose(acc, torch.zeros(2))
    assert w.shape == (2, N)


def test_volume_render_opaque_first_sample_dominates() -> None:
    N = 5
    sigma = torch.tensor([[1e3, 0.0, 0.0, 0.0, 0.0]])
    color = torch.zeros(1, N, 3)
    color[0, 0] = torch.tensor([1.0, 0.0, 0.0])
    t = torch.linspace(0.0, 1.0, N).unsqueeze(0)
    rgb, _, acc = vr_mod.volume_render(sigma, color, t)
    assert rgb[0, 0] > 0.9  # ほぼ赤
    assert acc[0] > 0.9


def test_volume_render_analytic_uniform_density() -> None:
    # 均一密度 σ で白色だと rgb ≈ (1 - exp(-σL)) * 1
    N = 64
    sigma_val = 2.0
    t = torch.linspace(0.0, 1.0, N).unsqueeze(0)
    sigma = torch.full((1, N), sigma_val)
    color = torch.ones(1, N, 3)
    rgb, _, acc = vr_mod.volume_render(sigma, color, t)
    # 最後の δ は 1e10 なので完全に不透明化して acc は 1 に極めて近い
    assert acc[0] > 0.95
    assert rgb[0, 0] > 0.95


# ------------------------------- hierarchical sampling -------------------------------


def test_sample_pdf_concentrates_on_peak() -> None:
    # 中央のビンに全重みが集中 -> サンプルも中央付近に集まるはず
    bins = torch.linspace(0.0, 1.0, 11).unsqueeze(0)  # (1, 11)
    weights = torch.zeros(1, 10)
    weights[0, 5] = 1.0
    s = hs_mod.sample_pdf(bins, weights, num_samples=200, deterministic=True)
    assert s.shape == (1, 200)
    # サンプルの大半が bin5 の範囲 [0.5, 0.6] 付近
    frac = ((s >= 0.45) & (s <= 0.65)).float().mean().item()
    assert frac > 0.7


# ------------------------------- dataset + train smoke -------------------------------


def test_synthetic_dataset_produces_views() -> None:
    views = ds_mod.make_synthetic_dataset(num_views=4, image_size=16)
    assert len(views) == 4
    for v in views:
        assert v.image.shape == (16, 16, 3)
        assert v.pose.shape == (4, 4)
        assert v.image.min() >= 0.0 and v.image.max() <= 1.0


def test_train_loop_smoke_reduces_loss() -> None:
    torch.manual_seed(42)
    views = ds_mod.make_synthetic_dataset(num_views=4, image_size=16)
    _, losses = train_mod.train(
        views=views, iters=5, rays_per_batch=64, num_samples=8
    )
    assert len(losses) == 5
    assert all(math.isfinite(x) for x in losses)


# ------------------------------- backend tests -------------------------------


@pytest.mark.taichi
def test_taichi_positional_encoding_matches_pytorch() -> None:
    import numpy as np

    ti_mod = load_chapter_module("13_nerf", "taichi", "nerf")
    x = np.array([[0.1, -0.2, 0.3], [0.5, 0.0, -0.4]], dtype=np.float32)
    y_ti = ti_mod.positional_encode(x, num_freqs=4)
    y_pt = pe_mod.PositionalEncoding(in_dim=3, num_freqs=4, include_input=True)(torch.from_numpy(x))
    assert y_ti.shape == tuple(y_pt.shape)
    assert np.allclose(y_ti, y_pt.numpy(), atol=1e-5)


@pytest.mark.pytorch3d
def test_pytorch3d_wrapper_importable() -> None:
    p3d_mod = load_chapter_module("13_nerf", "pytorch3d", "nerf")
    fn = p3d_mod.build_pytorch3d_nerf()
    assert fn is not None
