"""第06章: 反射レイの計算 (PyTorch 版).

鏡面反射の方向: ``r = d - 2 (d · n) n``. ``d`` は入射方向 (視線方向と同じ向き、
面に向かう単位ベクトル), ``n`` は面の外向き単位法線. 反射レイの原点は自己交差を
避けるため ``hit + n * eps`` とする.

完全なコード: chapters/06_ray_tracing/pytorch/reflection.py
"""
from __future__ import annotations

import torch


def reflect(direction: torch.Tensor, normal: torch.Tensor) -> torch.Tensor:
    """鏡面反射方向を計算する.

    Args:
        direction: (..., 3) 入射方向 (単位ベクトル, 面に向かう向き).
        normal:    (..., 3) 単位法線 (外向き).

    Returns:
        (..., 3) 反射方向 (単位ベクトル).
    """
    d_dot_n = (direction * normal).sum(dim=-1, keepdim=True)
    return direction - 2.0 * d_dot_n * normal


def offset_origin(
    hit_point: torch.Tensor, normal: torch.Tensor, eps: float = 1e-3
) -> torch.Tensor:
    """self-intersection 回避のため法線方向に微小オフセットした原点を返す."""
    return hit_point + normal * eps
