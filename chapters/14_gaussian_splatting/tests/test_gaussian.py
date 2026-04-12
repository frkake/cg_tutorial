"""第14章: 3D Gaussian Splatting テスト."""

import pytest
import torch

from cg_tutorial.loader import load_chapter_module

_g = load_chapter_module("14_gaussian_splatting", "pytorch", "gaussian")
_proj = load_chapter_module("14_gaussian_splatting", "pytorch", "projection")
_spl = load_chapter_module("14_gaussian_splatting", "pytorch", "splatting")
_render = load_chapter_module("14_gaussian_splatting", "pytorch", "render")
_dens = load_chapter_module("14_gaussian_splatting", "pytorch", "densification")
_train = load_chapter_module("14_gaussian_splatting", "pytorch", "train")


def test_quaternion_identity_is_identity() -> None:
    q = torch.tensor([[1.0, 0.0, 0.0, 0.0]])
    R = _g.quaternion_to_rotation(q)
    assert torch.allclose(R[0], torch.eye(3), atol=1e-6)


def test_covariance_isotropic_scale() -> None:
    log_scale = torch.log(torch.tensor([[0.2, 0.2, 0.2]]))
    quat = torch.tensor([[1.0, 0.0, 0.0, 0.0]])
    C = _g.build_covariance_3d(log_scale, quat)
    expected = (0.2 ** 2) * torch.eye(3)
    assert torch.allclose(C[0], expected, atol=1e-6)


def test_gaussian_model_params_register() -> None:
    m = _g.GaussianModel.random_init(10)
    params = list(m.parameters())
    assert len(params) == 5
    assert m.num_gaussians == 10
    assert m.opacity().shape == (10,)


def test_project_point_at_origin_hits_principal_point() -> None:
    cam = _train.default_camera(64)  # f=64, cx=cy=32, looks at +Z from (0,0,3)
    # 注意: カメラは t=[0,0,3] なので world の原点は camera 座標で z=3 に来る
    means = torch.tensor([[0.0, 0.0, 0.0]])
    cov3d = torch.eye(3).unsqueeze(0) * 0.01
    uv, cov2d, depth = _proj.project_gaussians(means, cov3d, cam)
    assert torch.allclose(uv[0], torch.tensor([32.0, 32.0]), atol=1e-4)
    assert depth[0].item() == pytest.approx(3.0, abs=1e-5)
    # 共分散は対称かつ正定値
    assert torch.allclose(cov2d[0], cov2d[0].T, atol=1e-5)
    eig = torch.linalg.eigvalsh(cov2d[0])
    assert (eig > 0).all()


def test_project_offset_point_moves_uv() -> None:
    cam = _train.default_camera(64)
    means = torch.tensor([[0.3, 0.0, 0.0]])          # +x 方向へ
    cov3d = torch.eye(3).unsqueeze(0) * 0.001
    uv, _, _ = _proj.project_gaussians(means, cov3d, cam)
    assert uv[0, 0].item() > 32.0                    # u は右に動く
    assert uv[0, 1].item() == pytest.approx(32.0, abs=1e-3)


def test_splat_composite_two_gaussians() -> None:
    """近い赤 (opacity≈1) が遠い青を覆う. 中心画素が赤くなることを確認."""
    uv = torch.tensor([[4.0, 4.0], [4.0, 4.0]])
    cov2d = torch.eye(2).unsqueeze(0).repeat(2, 1, 1) * 1.0
    depth = torch.tensor([1.0, 2.0])                 # index 0 が近い
    opacity = torch.tensor([0.95, 0.95])
    color = torch.tensor([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    img = _spl.rasterize(uv, cov2d, depth, opacity, color, 8, 8)
    center = img[4, 4]
    assert center[0] > center[2]                     # red > blue
    assert center[0] > 0.5


def test_splat_sort_order_matters() -> None:
    """深度順を入れ替えると出力が変わる."""
    uv = torch.tensor([[4.0, 4.0], [4.0, 4.0]])
    cov2d = torch.eye(2).unsqueeze(0).repeat(2, 1, 1)
    opacity = torch.tensor([0.9, 0.9])
    color = torch.tensor([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    img_a = _spl.rasterize(uv, cov2d, torch.tensor([1.0, 2.0]), opacity, color, 8, 8)
    img_b = _spl.rasterize(uv, cov2d, torch.tensor([2.0, 1.0]), opacity, color, 8, 8)
    assert not torch.allclose(img_a, img_b)


def test_render_backprop_flows() -> None:
    model = _g.GaussianModel.random_init(8)
    cam = _train.default_camera(16)
    img = _render.render(model, cam)
    loss = (img ** 2).mean()
    loss.backward()
    assert model.position.grad is not None
    assert torch.isfinite(model.position.grad).all()


def test_training_loss_decreases() -> None:
    cfg = _train.TrainConfig(num_gaussians=60, num_iters=30, image_size=32, lr=5e-2)
    res = _train.train(cfg)
    losses = res["losses"]
    assert losses[-1] < losses[0]


def test_prune_removes_low_opacity() -> None:
    m = _g.GaussianModel.random_init(10)
    with torch.no_grad():
        m.logit_opacity[:5] = -10.0                  # ≈ sigmoid(-10) ~ 0
    pruned = _dens.prune(m, opacity_threshold=0.01)
    assert pruned.num_gaussians == 5


def test_densify_clones_high_grad() -> None:
    m = _g.GaussianModel.random_init(4)
    grad = torch.tensor([1.0, 0.0, 0.0, 0.0])
    out = _dens.densify(m, grad, grad_threshold=0.5, split_scale_threshold=10.0)
    assert out.num_gaussians == 5
