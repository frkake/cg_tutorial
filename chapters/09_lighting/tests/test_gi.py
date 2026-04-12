"""第09章: 大域照明 (IBL / AO / GI) のテスト."""
import torch

from cg_tutorial.loader import load_chapter_module

ibl = load_chapter_module("09_lighting", "pytorch", "ibl")
ao_mod = load_chapter_module("09_lighting", "pytorch", "ao")


def test_synthetic_env_map_shape_positive() -> None:
    env = ibl.make_synthetic_env_map(32, 64)
    assert env.shape == (32, 64, 3)
    assert (env >= 0).all()
    # 太陽があるので最大値は 1 より大きい
    assert env.max().item() > 1.0


def test_env_map_sampling_unit_dir() -> None:
    env = ibl.make_synthetic_env_map(32, 64)
    # 上向き (空) と下向き (地面) のサンプル
    up = torch.tensor([[0.0, 1.0, 0.0]])
    down = torch.tensor([[0.0, -1.0, 0.0]])
    up_rad = ibl.sample_env_map(env, up)
    down_rad = ibl.sample_env_map(env, down)
    assert up_rad.shape == (1, 3)
    # 空の青成分は地面より明るい
    assert up_rad[0, 2] > down_rad[0, 2]


def test_diffuse_ibl_output_range() -> None:
    env = ibl.make_synthetic_env_map(16, 32)
    normals = torch.tensor([[0.0, 1.0, 0.0], [0.0, -1.0, 0.0]])
    rad = ibl.diffuse_ibl(env, normals, samples=16, seed=0)
    assert rad.shape == (2, 3)
    assert (rad >= 0).all()
    assert torch.isfinite(rad).all()


def test_ao_value_range() -> None:
    H, W = 16, 16
    depth = torch.ones(H, W)
    normals = torch.zeros(H, W, 3)
    normals[..., 2] = 1.0
    ao = ao_mod.ssao(depth, normals, samples=8, radius=0.05, seed=0)
    assert ao.shape == (H, W)
    assert (ao >= 0).all() and (ao <= 1).all()


def test_cosine_hemisphere_ao_bounds() -> None:
    normals = torch.zeros(8, 8, 3)
    normals[..., 1] = 1.0
    ao = ao_mod.cosine_hemisphere_ao(normals, samples=8, seed=0)
    assert (ao >= 0).all() and (ao <= 1).all()
