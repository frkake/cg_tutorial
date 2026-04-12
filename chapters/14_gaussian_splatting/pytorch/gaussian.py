"""第14章: 3D Gaussian のデータ構造 (PyTorch 版).

完全なコード: chapters/14_gaussian_splatting/pytorch/gaussian.py

学習可能パラメータ:
    - position  (N, 3)   : 中心 μ
    - log_scale (N, 3)   : スケール s  (exp をとって s>0 を担保)
    - quat      (N, 4)   : 回転 (wxyz) — 正規化して R を得る
    - logit_opacity (N,) : 不透明度 α = sigmoid(logit)
    - color     (N, 3)   : RGB (0..1 にクランプ)

3D 共分散は Σ = R S Sᵀ Rᵀ. S = diag(exp(log_scale)).
"""
from __future__ import annotations

import torch
import torch.nn as nn


def quaternion_to_rotation(quat: torch.Tensor) -> torch.Tensor:
    """(N, 4) wxyz クォータニオンを (N, 3, 3) 回転行列に変換."""
    q = quat / quat.norm(dim=-1, keepdim=True).clamp_min(1e-8)
    w, x, y, z = q.unbind(-1)
    N = q.shape[0]
    R = torch.empty(N, 3, 3, device=q.device, dtype=q.dtype)
    R[:, 0, 0] = 1 - 2 * (y * y + z * z)
    R[:, 0, 1] = 2 * (x * y - w * z)
    R[:, 0, 2] = 2 * (x * z + w * y)
    R[:, 1, 0] = 2 * (x * y + w * z)
    R[:, 1, 1] = 1 - 2 * (x * x + z * z)
    R[:, 1, 2] = 2 * (y * z - w * x)
    R[:, 2, 0] = 2 * (x * z - w * y)
    R[:, 2, 1] = 2 * (y * z + w * x)
    R[:, 2, 2] = 1 - 2 * (x * x + y * y)
    return R


def build_covariance_3d(log_scale: torch.Tensor, quat: torch.Tensor) -> torch.Tensor:
    """Σ = R S Sᵀ Rᵀ, S = diag(exp(log_scale)). 戻り値 (N, 3, 3)."""
    s = torch.exp(log_scale)                                  # (N, 3)
    R = quaternion_to_rotation(quat)                          # (N, 3, 3)
    S = torch.diag_embed(s)                                   # (N, 3, 3)
    M = R @ S                                                 # (N, 3, 3)
    return M @ M.transpose(-1, -2)


class GaussianModel(nn.Module):
    """3D Gaussian の集合. nn.Module を継承して optimizer に登録可能にする."""

    def __init__(
        self,
        position: torch.Tensor,
        log_scale: torch.Tensor,
        quat: torch.Tensor,
        logit_opacity: torch.Tensor,
        color: torch.Tensor,
    ) -> None:
        nn.Module.__init__(self)
        self.position = nn.Parameter(position)
        self.log_scale = nn.Parameter(log_scale)
        self.quat = nn.Parameter(quat)
        self.logit_opacity = nn.Parameter(logit_opacity)
        self.color = nn.Parameter(color)

    @classmethod
    def random_init(cls, num: int, bounds: float = 1.0, seed: int = 0) -> GaussianModel:
        g = torch.Generator().manual_seed(seed)
        position = (torch.rand(num, 3, generator=g) * 2 - 1) * bounds
        log_scale = torch.full((num, 3), -2.0)
        quat = torch.zeros(num, 4)
        quat[:, 0] = 1.0
        logit_opacity = torch.full((num,), 0.0)
        color = torch.rand(num, 3, generator=g)
        return cls(position, log_scale, quat, logit_opacity, color)

    @property
    def num_gaussians(self) -> int:
        return int(self.position.shape[0])

    def opacity(self) -> torch.Tensor:
        return torch.sigmoid(self.logit_opacity)

    def covariance_3d(self) -> torch.Tensor:
        return build_covariance_3d(self.log_scale, self.quat)
