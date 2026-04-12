"""第02章: 色空間とトーンマッピング (PyTorch 版).

完全なコード: chapters/02_camera/pytorch/color.py
"""
from __future__ import annotations

import torch


def linear_to_srgb(linear: torch.Tensor, gamma: float = 2.2) -> torch.Tensor:
    """リニア色 → sRGB 色 (簡易ガンマ補正)."""
    return torch.clamp(linear, 0.0, 1.0) ** (1.0 / gamma)


def srgb_to_linear(srgb: torch.Tensor, gamma: float = 2.2) -> torch.Tensor:
    return torch.clamp(srgb, 0.0, 1.0) ** gamma


def reinhard(hdr: torch.Tensor) -> torch.Tensor:
    """Reinhard トーンマッピング: L' = L / (1 + L)."""
    return hdr / (1.0 + hdr)


def exposure(hdr: torch.Tensor, ev: float = 0.0) -> torch.Tensor:
    """露出補正. 2^ev 倍する."""
    return hdr * (2.0 ** ev)
