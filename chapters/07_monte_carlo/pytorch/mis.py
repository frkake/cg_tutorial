"""第07章: Multiple Importance Sampling (MIS) (PyTorch 版).

2 つのサンプラ (BRDF サンプリングと光源サンプリング) を組み合わせる際、
それぞれの pdf で重み付けして合成することで、単独ではうまく拾えない
シーン (小光源 + 鏡面に近い BRDF、大光源 + 鋭い BRDF の両方) で分散を
抑えられる。

- ``balance_heuristic``: w_a = p_a / (p_a + p_b)
- ``power_heuristic``:   w_a = p_a^β / (p_a^β + p_b^β)  (既定 β=2)
- ``mis_combine``:       各サンプラの推定値を重み付きで合成するヘルパ

完全なコード: chapters/07_monte_carlo/pytorch/mis.py
"""
from __future__ import annotations

import torch


def balance_heuristic(pdf_a: torch.Tensor, pdf_b: torch.Tensor) -> torch.Tensor:
    """balance heuristic の重み w_a = p_a / (p_a + p_b)."""
    denom = (pdf_a + pdf_b).clamp_min(1e-12)
    return pdf_a / denom


def power_heuristic(pdf_a: torch.Tensor, pdf_b: torch.Tensor, beta: float = 2.0) -> torch.Tensor:
    """power heuristic (既定 β=2) の重み w_a = p_a^β / (p_a^β + p_b^β).

    ``pdf_b == 0`` の場合は w_a = 1 を返すよう clamp する.
    """
    a = pdf_a.clamp_min(0.0) ** beta
    b = pdf_b.clamp_min(0.0) ** beta
    denom = (a + b).clamp_min(1e-12)
    return a / denom


def mis_combine(
    f_a: torch.Tensor,
    pdf_a: torch.Tensor,
    f_b: torch.Tensor,
    pdf_b: torch.Tensor,
    heuristic: str = "power",
) -> torch.Tensor:
    """2 つのサンプラの推定値を MIS で合成する.

    Args:
        f_a: サンプラ a の被積分関数値 (... , C)
        pdf_a: サンプラ a の pdf (...,)
        f_b: サンプラ b の被積分関数値 (... , C)
        pdf_b: サンプラ b の pdf (...,)
        heuristic: "power" or "balance"
    """
    if heuristic == "power":
        w_a = power_heuristic(pdf_a, pdf_b)
        w_b = power_heuristic(pdf_b, pdf_a)
    else:
        w_a = balance_heuristic(pdf_a, pdf_b)
        w_b = balance_heuristic(pdf_b, pdf_a)
    est_a = f_a / pdf_a.clamp_min(1e-12).unsqueeze(-1)
    est_b = f_b / pdf_b.clamp_min(1e-12).unsqueeze(-1)
    return w_a.unsqueeze(-1) * est_a + w_b.unsqueeze(-1) * est_b
