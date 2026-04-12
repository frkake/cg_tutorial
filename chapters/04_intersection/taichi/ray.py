"""第04章: レイ (Taichi 版).

Taichi カーネルでは Python dataclass をそのまま渡せないため、本モジュールでは
``numpy.ndarray`` を入出力とするユーティリティ関数を提供する. PyTorch 版
``Rays`` と同じインタフェース (origin, direction, at) を持つ dataclass も
Python レベルで提供し、ノートブック・テストからの利用を容易にする.

完全なコード: chapters/04_intersection/taichi/ray.py
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Rays:
    """バッチレイ (numpy). origin, direction いずれも shape (..., 3), float32."""

    origin: np.ndarray
    direction: np.ndarray

    def at(self, t: np.ndarray) -> np.ndarray:
        """レイ上 t 位置の点. t: (...,) -> (..., 3)."""
        return self.origin + t[..., None] * self.direction


def make_pinhole_rays(
    width: int,
    height: int,
    fov_y: float,
    eye: np.ndarray,
    target: np.ndarray,
    up: np.ndarray,
) -> Rays:
    """ピンホールカメラから (H, W) 本のレイを生成 (numpy 実装).

    PyTorch 版 ``pytorch/raycast.py::generate_rays`` と同じ基底を構築する.
    戻り値 origin/direction の形状は (H, W, 3), dtype は float32.
    """
    import math

    aspect = width / height
    f = math.tan(fov_y * 0.5)
    forward = target - eye
    forward = forward / max(float(np.linalg.norm(forward)), 1e-8)
    right = np.cross(forward, up / max(float(np.linalg.norm(up)), 1e-8))
    right = right / max(float(np.linalg.norm(right)), 1e-8)
    true_up = np.cross(right, forward)

    ys = np.linspace(1.0 - 1.0 / height, -1.0 + 1.0 / height, height, dtype=np.float32)
    xs = np.linspace(-1.0 + 1.0 / width, 1.0 - 1.0 / width, width, dtype=np.float32)
    yy, xx = np.meshgrid(ys, xs, indexing="ij")
    dirs = (
        xx[..., None] * (aspect * f) * right.astype(np.float32)
        + yy[..., None] * f * true_up.astype(np.float32)
        + forward.astype(np.float32)
    )
    norms = np.linalg.norm(dirs, axis=-1, keepdims=True)
    dirs = dirs / np.clip(norms, 1e-8, None)
    origins = np.broadcast_to(eye.astype(np.float32), dirs.shape).copy()
    return Rays(origin=origins.astype(np.float32), direction=dirs.astype(np.float32))
