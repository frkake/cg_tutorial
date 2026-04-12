"""第09章: Image-Based Lighting (PyTorch 版).

HDR 環境マップを前提とした IBL の簡易実装. アセットがない環境でも動くよう、
合成 (procedural) な環境マップを生成する API も提供する. 拡散項は
Lambert IBL の Monte Carlo 積分で評価する.

完全なコード: chapters/09_lighting/pytorch/ibl.py
"""
from __future__ import annotations

import math

import torch


def make_synthetic_env_map(height: int = 64, width: int = 128) -> torch.Tensor:
    """合成環境マップ (equirectangular, H, W, 3) を生成する.

    上半球: 青空のグラデーション. 水平線付近: 暖色. 下半球: 地面色.
    戻り値は float32, 値域 [0, inf) の線形 HDR.
    """
    v = torch.linspace(0.0, 1.0, height).unsqueeze(1).expand(height, width)  # (H, W)
    u = torch.linspace(0.0, 1.0, width).unsqueeze(0).expand(height, width)
    theta = v * math.pi  # 0 = 天頂, pi = 地面
    # 天頂からの cos
    cz = torch.cos(theta)
    sky = torch.stack(
        [0.3 + 0.2 * cz, 0.5 + 0.3 * cz, 0.9 + 0.1 * cz], dim=-1
    ).clamp_min(0.0)
    ground = torch.tensor([0.15, 0.12, 0.10]).expand(height, width, 3)
    horizon = torch.tensor([1.2, 0.7, 0.3]).expand(height, width, 3)
    hband = torch.exp(-((theta - math.pi / 2) ** 2) * 30.0).unsqueeze(-1)
    upper = (cz > 0).unsqueeze(-1)
    env = torch.where(upper, sky, ground) + horizon * hband
    # 小さな太陽
    sun_u, sun_v = 0.25, 0.3
    du = (u - sun_u)
    dv = (v - sun_v)
    sun = torch.exp(-((du * du + dv * dv) * 900.0)).unsqueeze(-1)
    env = env + sun * torch.tensor([8.0, 6.0, 4.0])
    return env.float()


def sample_env_map(env: torch.Tensor, directions: torch.Tensor) -> torch.Tensor:
    """方向ベクトル (..., 3) を等長方形環境マップでサンプリング.

    戻り値: (..., 3) のラジアンス.
    """
    d = directions / directions.norm(dim=-1, keepdim=True).clamp_min(1e-8)
    x, y, z = d[..., 0], d[..., 1], d[..., 2]
    theta = torch.acos(y.clamp(-1.0, 1.0))  # [0, pi]
    phi = torch.atan2(z, x)  # [-pi, pi]
    u = (phi / (2 * math.pi) + 0.5).clamp(0.0, 1.0 - 1e-6)
    v = (theta / math.pi).clamp(0.0, 1.0 - 1e-6)
    H, W = env.shape[:2]
    ix = (u * W).long()
    iy = (v * H).long()
    return env[iy, ix]


def diffuse_ibl(
    env: torch.Tensor, normals: torch.Tensor, samples: int = 64, seed: int = 0
) -> torch.Tensor:
    """Lambert IBL: 半球積分を MC で近似. 入力 (..., 3) -> (..., 3)."""
    g = torch.Generator().manual_seed(seed)
    shape = normals.shape[:-1]
    accum = torch.zeros(*shape, 3)
    # 法線に沿った接空間基底
    up = torch.where(
        normals[..., 1:2].abs() < 0.999,
        torch.tensor([0.0, 1.0, 0.0]).expand_as(normals),
        torch.tensor([1.0, 0.0, 0.0]).expand_as(normals),
    )
    tangent = torch.cross(up, normals, dim=-1)
    tangent = tangent / tangent.norm(dim=-1, keepdim=True).clamp_min(1e-8)
    bitangent = torch.cross(normals, tangent, dim=-1)
    for _ in range(samples):
        u1 = torch.rand(shape, generator=g)
        u2 = torch.rand(shape, generator=g)
        r = torch.sqrt(u1)
        phi = 2 * math.pi * u2
        lx = r * torch.cos(phi)
        ly = r * torch.sin(phi)
        lz = torch.sqrt((1 - u1).clamp_min(0.0))
        dirs = (
            lx.unsqueeze(-1) * tangent
            + ly.unsqueeze(-1) * bitangent
            + lz.unsqueeze(-1) * normals
        )
        accum = accum + sample_env_map(env, dirs)
    # コサイン重み付きサンプリングなので BRDF*cos/pdf = albedo (albedo は呼び出し側で乗算)
    return accum / samples
