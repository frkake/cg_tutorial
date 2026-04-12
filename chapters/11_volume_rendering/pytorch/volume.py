"""第11章: ボリュームレンダリング (PyTorch 版).

Beer-Lambert 則、離散体積積分、ray marching を最小限で実装する.
完全なコード: chapters/11_volume_rendering/pytorch/volume.py

量子化された密度 σ(t) とカラー c(t) に対する体積積分:
    T(t) = exp(-∫₀ᵗ σ(s) ds)          # 透過率
    C = ∫ T(t) σ(t) c(t) dt + T(∞) c_bg

離散版:
    T_i = ∏_{j<i} exp(-σ_j Δ_j)
    α_i = 1 - exp(-σ_i Δ_i)
    C   = Σ T_i α_i c_i
"""
from __future__ import annotations

import torch


def transmittance(sigma: torch.Tensor, delta: torch.Tensor) -> torch.Tensor:
    """累積透過率 (..., N). T_i = Π_{j<i} exp(-σ_j δ_j)."""
    tau = sigma * delta
    # 前方累積 (i 番目までの合計は含めない: exclusive cumsum)
    cum = torch.cumsum(tau, dim=-1)
    cum = torch.cat([torch.zeros_like(cum[..., :1]), cum[..., :-1]], dim=-1)
    return torch.exp(-cum)


def volume_integral(
    sigma: torch.Tensor, color: torch.Tensor, delta: torch.Tensor
) -> tuple[torch.Tensor, torch.Tensor]:
    """離散体積積分.

    Args:
        sigma: (..., N) 密度
        color: (..., N, 3) 色
        delta: (..., N) サンプル間距離
    Returns:
        (composited_color (..., 3), accumulated_alpha (...,))
    """
    T = transmittance(sigma, delta)  # (..., N)
    alpha = 1.0 - torch.exp(-sigma * delta)
    w = T * alpha  # (..., N)
    composite = (w.unsqueeze(-1) * color).sum(dim=-2)
    acc_alpha = w.sum(dim=-1)
    return composite, acc_alpha


def sample_ray(o: torch.Tensor, d: torch.Tensor, t_near: float, t_far: float, n: int) -> torch.Tensor:
    """レイ上に等間隔サンプル点を生成. (..., n, 3)."""
    ts = torch.linspace(t_near, t_far, n)
    return o.unsqueeze(-2) + ts[..., None] * d.unsqueeze(-2), ts
