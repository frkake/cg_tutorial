"""第01章: ベクトル演算 (PyTorch 版).

完全なコード: chapters/01_math_basics/pytorch/vectors.py

全関数は任意のバッチ形状 `(..., 3)` を受け付ける。
"""
from __future__ import annotations

import torch

EPS = 1e-8


def dot(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
    """内積. 形状: (..., 3) × (..., 3) -> (...,).

    数式: a · b = Σ a_i b_i
    """
    return (a * b).sum(dim=-1)


def cross(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
    """外積. 形状: (..., 3) × (..., 3) -> (..., 3)."""
    return torch.cross(a, b, dim=-1)


def length(v: torch.Tensor) -> torch.Tensor:
    """L2 ノルム. (..., 3) -> (...,)."""
    return torch.linalg.norm(v, dim=-1)


def normalize(v: torch.Tensor, eps: float = EPS) -> torch.Tensor:
    """単位ベクトル化. ゼロ割りを避けるため分母をクランプする. (..., 3) -> (..., 3)."""
    n = length(v).clamp_min(eps).unsqueeze(-1)
    return v / n


def face_normal(v0: torch.Tensor, v1: torch.Tensor, v2: torch.Tensor) -> torch.Tensor:
    """三角形の法線 (CCW).

    入力各 (..., 3) の三頂点から正規化された法線 (..., 3) を返す.
    """
    return normalize(cross(v1 - v0, v2 - v0))


def reflect(v: torch.Tensor, n: torch.Tensor) -> torch.Tensor:
    """反射ベクトル. v, n は単位ベクトル想定. (..., 3)."""
    return v - 2.0 * dot(v, n).unsqueeze(-1) * n
