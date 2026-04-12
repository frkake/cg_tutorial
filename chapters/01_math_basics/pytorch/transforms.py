"""第01章: 変換行列 (PyTorch 版, 4×4 同次座標).

慣習: 列ベクトルに行列を左から掛ける `p' = M @ p`. 合成は `T · R · S` (スケール → 回転 → 平行移動の順に効く).
完全なコード: chapters/01_math_basics/pytorch/transforms.py
"""
from __future__ import annotations

import math

import torch


def identity() -> torch.Tensor:
    return torch.eye(4, dtype=torch.float32)


def translate(t: torch.Tensor | tuple[float, float, float]) -> torch.Tensor:
    """平行移動. `t` は (3,) または長さ 3 のシーケンス."""
    if not isinstance(t, torch.Tensor):
        t = torch.tensor(t, dtype=torch.float32)
    M = torch.eye(4, dtype=torch.float32)
    M[:3, 3] = t
    return M


def scale(s: torch.Tensor | tuple[float, float, float] | float) -> torch.Tensor:
    if isinstance(s, (int, float)):
        s = (float(s), float(s), float(s))
    if not isinstance(s, torch.Tensor):
        s = torch.tensor(s, dtype=torch.float32)
    M = torch.eye(4, dtype=torch.float32)
    M[0, 0], M[1, 1], M[2, 2] = s[0], s[1], s[2]
    return M


def rotate_x(theta: float) -> torch.Tensor:
    c, s = math.cos(theta), math.sin(theta)
    return torch.tensor(
        [[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]], dtype=torch.float32
    )


def rotate_y(theta: float) -> torch.Tensor:
    c, s = math.cos(theta), math.sin(theta)
    return torch.tensor(
        [[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], dtype=torch.float32
    )


def rotate_z(theta: float) -> torch.Tensor:
    c, s = math.cos(theta), math.sin(theta)
    return torch.tensor(
        [[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=torch.float32
    )


def compose(*mats: torch.Tensor) -> torch.Tensor:
    """左から順に掛け合わせる: `compose(T, R, S) = T @ R @ S`."""
    result = torch.eye(4, dtype=torch.float32)
    for m in mats:
        result = result @ m
    return result


def apply_to_points(M: torch.Tensor, points: torch.Tensor) -> torch.Tensor:
    """(4, 4) 行列を (..., 3) 点群に適用して (..., 3) を返す (w=1)."""
    shape = points.shape
    flat = points.reshape(-1, 3)
    ones = torch.ones(flat.shape[0], 1, dtype=flat.dtype, device=flat.device)
    hom = torch.cat([flat, ones], dim=1)  # (N, 4)
    out = hom @ M.T  # (N, 4)
    out3 = out[:, :3] / out[:, 3:4].clamp_min(1e-12)
    return out3.reshape(shape)


def apply_to_vectors(M: torch.Tensor, vectors: torch.Tensor) -> torch.Tensor:
    """(4, 4) 行列を方向ベクトル (..., 3) に適用 (w=0, 平行移動は無視)."""
    R = M[:3, :3]
    return vectors @ R.T


def invert_rigid(M: torch.Tensor) -> torch.Tensor:
    """剛体変換 (回転 + 平行移動) の逆行列. 一般逆行列より高速で数値的にも安定."""
    R = M[:3, :3]
    t = M[:3, 3]
    inv = torch.eye(4, dtype=M.dtype, device=M.device)
    inv[:3, :3] = R.T
    inv[:3, 3] = -R.T @ t
    return inv
