"""第07章: サンプリング手法 (PyTorch 版).

完全なコード: chapters/07_monte_carlo/pytorch/sampling.py

- uniform_hemisphere: 一様半球サンプリング, pdf = 1/(2π)
- cosine_weighted_hemisphere: コサイン重み付きサンプリング, pdf = cosθ/π
"""
from __future__ import annotations

import math

import torch


def uniform_hemisphere(n: int, seed: int = 0) -> tuple[torch.Tensor, torch.Tensor]:
    """z 軸周りの一様半球分布. 戻り値: (samples (N, 3), pdf (N,))."""
    g = torch.Generator().manual_seed(seed)
    u1 = torch.rand(n, generator=g)
    u2 = torch.rand(n, generator=g)
    z = u1
    r = torch.sqrt(1.0 - z * z)
    phi = 2.0 * math.pi * u2
    x = r * torch.cos(phi)
    y = r * torch.sin(phi)
    pdf = torch.full((n,), 1.0 / (2.0 * math.pi))
    return torch.stack([x, y, z], dim=-1), pdf


def cosine_weighted_hemisphere(n: int, seed: int = 0) -> tuple[torch.Tensor, torch.Tensor]:
    """コサイン重み付き半球分布. pdf(ω) = cosθ/π."""
    g = torch.Generator().manual_seed(seed)
    u1 = torch.rand(n, generator=g)
    u2 = torch.rand(n, generator=g)
    r = torch.sqrt(u1)
    phi = 2.0 * math.pi * u2
    x = r * torch.cos(phi)
    y = r * torch.sin(phi)
    z = torch.sqrt(torch.clamp(1.0 - u1, min=0.0))  # cosθ
    pdf = z / math.pi
    return torch.stack([x, y, z], dim=-1), pdf


def monte_carlo_integral(f_values: torch.Tensor, pdf: torch.Tensor) -> torch.Tensor:
    """E[f/pdf] をサンプル平均で推定."""
    return (f_values / pdf).mean()
