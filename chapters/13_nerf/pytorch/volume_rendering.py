"""第13章: NeRF のボリュームレンダリング方程式.

第11章のボリューム積分とほぼ同じだが、NeRF ではサンプル間距離 δ_i を
レイ上の t_{i+1}-t_i から計算する点が異なる. 最後のサンプルは +∞ とみなす慣習.

完全なコード: chapters/13_nerf/pytorch/volume_rendering.py

    δ_i  = t_{i+1} - t_i  (last = 1e10)
    α_i  = 1 - exp(-σ_i δ_i)
    T_i  = Π_{j<i} (1 - α_j)
    w_i  = T_i α_i
    C    = Σ w_i c_i
"""
from __future__ import annotations

import torch


def compute_deltas(t_vals: torch.Tensor, infinity: float = 1e10) -> torch.Tensor:
    """サンプル位置 t から区間長 δ を作る. (..., N) -> (..., N)."""
    delta = t_vals[..., 1:] - t_vals[..., :-1]
    last = torch.full_like(delta[..., :1], infinity)
    return torch.cat([delta, last], dim=-1)


def volume_render(
    sigma: torch.Tensor,  # (..., N)
    color: torch.Tensor,  # (..., N, 3)
    t_vals: torch.Tensor,  # (..., N)
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """離散ボリューム積分.

    Returns:
        rgb:      (..., 3)    合成色
        weights:  (..., N)    各サンプルの寄与 w_i = T_i α_i
        acc:      (...,)      累積 α
    """
    delta = compute_deltas(t_vals)
    alpha = 1.0 - torch.exp(-sigma * delta)  # (..., N)

    # T_i = Π_{j<i} (1 - α_j) を exclusive cumprod で作る
    ones = torch.ones_like(alpha[..., :1])
    trans = torch.cumprod(torch.cat([ones, 1.0 - alpha + 1e-10], dim=-1), dim=-1)[..., :-1]

    weights = trans * alpha  # (..., N)
    rgb = (weights.unsqueeze(-1) * color).sum(dim=-2)  # (..., 3)
    acc = weights.sum(dim=-1)  # (...,)
    return rgb, weights, acc


def sample_along_rays(
    origins: torch.Tensor,  # (..., 3)
    dirs: torch.Tensor,  # (..., 3)
    t_near: float,
    t_far: float,
    num_samples: int,
    perturb: bool = False,
) -> tuple[torch.Tensor, torch.Tensor]:
    """レイ上に等間隔サンプルを生成 (option で stratified jitter).

    Returns:
        points: (..., N, 3)
        t_vals: (..., N)
    """
    device = origins.device
    t = torch.linspace(t_near, t_far, num_samples, device=device)
    t = t.expand(*origins.shape[:-1], num_samples).clone()
    if perturb:
        mids = 0.5 * (t[..., 1:] + t[..., :-1])
        upper = torch.cat([mids, t[..., -1:]], dim=-1)
        lower = torch.cat([t[..., :1], mids], dim=-1)
        t = lower + (upper - lower) * torch.rand_like(t)
    points = origins.unsqueeze(-2) + t.unsqueeze(-1) * dirs.unsqueeze(-2)
    return points, t
