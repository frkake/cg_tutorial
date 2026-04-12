"""第07章: モンテカルロ積分の教材例題 (PyTorch 版).

完全なコード: chapters/07_monte_carlo/pytorch/mc_integration.py

例: ∫₀¹ 4/(1+x²) dx = π の推定.
"""
from __future__ import annotations

import torch


def estimate_pi(n: int, seed: int = 0) -> tuple[float, float]:
    """モンテカルロで π を推定. 戻り値: (推定値, 標準誤差)."""
    g = torch.Generator().manual_seed(seed)
    x = torch.rand(n, generator=g)
    values = 4.0 / (1.0 + x * x)
    mean = values.mean().item()
    stderr = values.std().item() / (n ** 0.5)
    return mean, stderr
