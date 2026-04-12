"""第01章: 変換行列 (PyTorch3D 版).

`pytorch3d.transforms.Transform3d` を使うとチェーンで変換を組み立てられます.
完全なコード: chapters/01_math_basics/pytorch3d/transforms.py

注意: PyTorch3D は (行) ベクトルを前から掛ける慣習 (`p @ M`) です. 本リポジトリの
PyTorch 版 (`M @ p`) と順序が逆である点に注意してください.
"""
from __future__ import annotations

import torch

try:
    from pytorch3d.transforms import Rotate, Scale, Transform3d, Translate, axis_angle_to_matrix

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


def translate(t: tuple[float, float, float]) -> Transform3d:
    if not AVAILABLE:
        raise ImportError("pytorch3d is required for this module")
    return Translate(torch.tensor([list(t)], dtype=torch.float32))


def rotate_y(theta: float) -> Transform3d:
    if not AVAILABLE:
        raise ImportError("pytorch3d is required for this module")
    axis_angle = torch.tensor([[0.0, theta, 0.0]])
    R = axis_angle_to_matrix(axis_angle)
    return Rotate(R)


def scale_uniform(s: float) -> Transform3d:
    if not AVAILABLE:
        raise ImportError("pytorch3d is required for this module")
    return Scale(s)


def compose(*ts: Transform3d) -> Transform3d:
    if not AVAILABLE:
        raise ImportError("pytorch3d is required for this module")
    out = Transform3d()
    for t in ts:
        out = out.compose(t)
    return out


def apply_to_points(transform: Transform3d, points: torch.Tensor) -> torch.Tensor:
    """(N, 3) の点群に変換を適用して (N, 3) を返す."""
    if not AVAILABLE:
        raise ImportError("pytorch3d is required for this module")
    if points.ndim == 1:
        points = points.unsqueeze(0)
    return transform.transform_points(points)
