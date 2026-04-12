"""第01章: クォータニオン (PyTorch 版).

規約: q = (w, x, y, z), |q|=1. 完全なコード: chapters/01_math_basics/pytorch/quaternions.py
"""
from __future__ import annotations

import math

import torch


def _normalize(v: torch.Tensor, eps: float = 1e-8) -> torch.Tensor:
    return v / torch.linalg.norm(v, dim=-1, keepdim=True).clamp_min(eps)


def from_axis_angle(axis: torch.Tensor, angle: float) -> torch.Tensor:
    """軸角度から単位クォータニオンを作る. axis: (3,)."""
    axis = _normalize(axis.float())
    half = angle * 0.5
    s = math.sin(half)
    return torch.tensor([math.cos(half), axis[0] * s, axis[1] * s, axis[2] * s])


def identity() -> torch.Tensor:
    return torch.tensor([1.0, 0.0, 0.0, 0.0])


def multiply(q1: torch.Tensor, q2: torch.Tensor) -> torch.Tensor:
    """ハミルトン積 q1 ⊗ q2."""
    w1, x1, y1, z1 = q1.unbind(-1)
    w2, x2, y2, z2 = q2.unbind(-1)
    w = w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2
    x = w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2
    y = w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2
    z = w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2
    return torch.stack([w, x, y, z], dim=-1)


def conjugate(q: torch.Tensor) -> torch.Tensor:
    return torch.stack([q[..., 0], -q[..., 1], -q[..., 2], -q[..., 3]], dim=-1)


def to_matrix(q: torch.Tensor) -> torch.Tensor:
    """単位クォータニオンから 4×4 回転行列."""
    w, x, y, z = q.unbind(-1)
    M = torch.eye(4, dtype=q.dtype, device=q.device)
    M[0, 0] = 1 - 2 * (y * y + z * z)
    M[0, 1] = 2 * (x * y - z * w)
    M[0, 2] = 2 * (x * z + y * w)
    M[1, 0] = 2 * (x * y + z * w)
    M[1, 1] = 1 - 2 * (x * x + z * z)
    M[1, 2] = 2 * (y * z - x * w)
    M[2, 0] = 2 * (x * z - y * w)
    M[2, 1] = 2 * (y * z + x * w)
    M[2, 2] = 1 - 2 * (x * x + y * y)
    return M


def slerp(q0: torch.Tensor, q1: torch.Tensor, t: float) -> torch.Tensor:
    """球面線形補間. t ∈ [0, 1]."""
    dot = (q0 * q1).sum()
    if dot.item() < 0.0:
        q1 = -q1
        dot = -dot
    if dot.item() > 0.9995:
        # ほぼ同じ方向なら線形補間で十分
        out = q0 + t * (q1 - q0)
        return out / out.norm()
    theta_0 = torch.acos(dot.clamp(-1.0, 1.0))
    sin_theta_0 = torch.sin(theta_0)
    theta = theta_0 * t
    s0 = torch.sin(theta_0 - theta) / sin_theta_0
    s1 = torch.sin(theta) / sin_theta_0
    return s0 * q0 + s1 * q1
