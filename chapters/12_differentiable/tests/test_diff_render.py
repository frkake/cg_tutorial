"""第12章: 微分可能レンダリングのテスト.

短い最適化ループを走らせて **損失が単調減少傾向** にあることを確認する.
各テストは数秒で終わるよう 64×64 以下, 60 iter 以下に抑える.
"""
import pytest
import torch

from cg_tutorial.loader import load_chapter_module

diff_sphere = load_chapter_module("12_differentiable", "pytorch", "diff_sphere")
diff_rast = load_chapter_module("12_differentiable", "pytorch", "diff_rasterizer")
loss_mod = load_chapter_module("12_differentiable", "pytorch", "loss")
opt_cam = load_chapter_module("12_differentiable", "pytorch", "optimize_camera")
opt_tex = load_chapter_module("12_differentiable", "pytorch", "optimize_texture")


def test_soft_sphere_image_shape_and_range() -> None:
    img = diff_sphere.render_soft_sphere(
        center=torch.tensor([0.0, 0.0]),
        radius=torch.tensor(0.3),
        color=torch.tensor([1.0, 0.0, 0.0]),
        height=16,
        width=16,
    )
    assert img.shape == (16, 16, 3)
    assert img.min() >= 0.0 - 1e-5 and img.max() <= 1.0 + 1e-5


def test_soft_sphere_has_gradients() -> None:
    center = torch.tensor([0.1, 0.0], requires_grad=True)
    radius = torch.tensor(0.25, requires_grad=True)
    color = torch.tensor([0.5, 0.5, 0.5], requires_grad=True)
    img = diff_sphere.render_soft_sphere(center, radius, color, 16, 16)
    img.sum().backward()
    assert center.grad is not None
    assert radius.grad is not None
    assert color.grad is not None
    # 勾配が有限
    assert torch.isfinite(center.grad).all()


def test_diff_sphere_optimization_decreases_loss() -> None:
    target = diff_sphere.render_soft_sphere(
        center=torch.tensor([0.25, 0.15]),
        radius=torch.tensor(0.3),
        color=torch.tensor([0.9, 0.3, 0.2]),
        height=32,
        width=32,
        sharpness=20.0,
    )
    _, losses = diff_sphere.optimize_to_target(target, iters=120, lr=0.1, sharpness=20.0)
    assert losses[-1] < losses[0] * 0.4, f"loss did not decrease enough: {losses[0]} -> {losses[-1]}"


def test_soft_triangle_is_differentiable() -> None:
    v0 = torch.tensor([-0.5, -0.5], requires_grad=True)
    v1 = torch.tensor([0.5, -0.5], requires_grad=True)
    v2 = torch.tensor([0.0, 0.5], requires_grad=True)
    color = torch.tensor([1.0, 1.0, 1.0])
    img = diff_rast.soft_triangle(v0, v1, v2, color, 16, 16)
    img.sum().backward()
    assert v0.grad is not None and torch.isfinite(v0.grad).all()


def test_loss_functions_positive() -> None:
    a = torch.zeros(8, 8, 3)
    b = torch.ones(8, 8, 3) * 0.5
    assert loss_mod.mse_loss(a, b) > 0
    assert loss_mod.l1_loss(a, b) > 0
    assert loss_mod.perceptual_loss_stub(a, b) > 0


def test_optimize_camera_theta_converges() -> None:
    target = opt_cam.render_with_theta(torch.tensor(0.1), 32, 32)
    theta, losses = opt_cam.optimize_theta(target.detach(), init_theta=0.7, iters=60, lr=0.05)
    assert losses[-1] < losses[0] * 0.5
    assert abs(float(theta) - 0.1) < 0.2


def test_optimize_texture_converges() -> None:
    torch.manual_seed(0)
    target = torch.rand(8, 8, 3)
    tex, losses = opt_tex.optimize_texture(target, iters=40, lr=0.2)
    assert losses[-1] < losses[0] * 0.1
    assert tex.shape == target.shape


@pytest.mark.taichi
def test_taichi_diff_render_optimizes_center() -> None:
    ti_diff = load_chapter_module("12_differentiable", "taichi", "diff_render")
    # target: 中心 (0.2, 0.1) のディスク
    import numpy as np
    H, W = ti_diff.H, ti_diff.W
    target = np.zeros((H, W), dtype=np.float32)
    cx_t, cy_t = 0.2, 0.1
    for i in range(H):
        for j in range(W):
            x = 2.0 * j / W - 1.0
            y = 2.0 * i / H - 1.0
            d2 = (x - cx_t) ** 2 + (y - cy_t) ** 2
            target[i, j] = 1.0 / (1.0 + np.exp(20.0 * (d2 - 0.09)))
    result, history = ti_diff.optimize_disk_center(target, init_center=(-0.1, -0.1), iters=60, lr=0.1)
    import math
    assert not math.isnan(history[-1])
    assert history[-1] < history[0] * 0.8


@pytest.mark.pytorch3d
def test_pytorch3d_silhouette_optimization_decreases() -> None:
    p3d_opt = load_chapter_module("12_differentiable", "pytorch3d", "optimize")
    losses = p3d_opt.optimize_square(iters=15, lr=0.05)
    assert losses[-1] < losses[0]
