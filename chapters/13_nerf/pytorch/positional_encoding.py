"""第13章: 位置エンコーディング (Fourier features).

NeRF は座標 x (または方向 d) をそのまま MLP に渡すと高周波成分を学習できない.
sin/cos を複数の周波数で並べることで高周波な関数を表現できるようにする.

完全なコード: chapters/13_nerf/pytorch/positional_encoding.py

    γ(p) = (p, sin(2^0 π p), cos(2^0 π p), ..., sin(2^(L-1) π p), cos(2^(L-1) π p))
"""
from __future__ import annotations

import math

import torch
import torch.nn as nn


class PositionalEncoding(nn.Module):
    """Fourier 位置エンコーディング.

    入力次元 ``in_dim`` を ``in_dim * (1 + 2 * num_freqs)`` に写像する.
    ``include_input`` が True のとき元の座標も連結する.
    """

    def __init__(self, in_dim: int = 3, num_freqs: int = 6, include_input: bool = True) -> None:
        super().__init__()
        self.in_dim = in_dim
        self.num_freqs = num_freqs
        self.include_input = include_input
        # 2^0, 2^1, ..., 2^(L-1) を用意 (log-linear spacing)
        freqs = 2.0 ** torch.arange(num_freqs, dtype=torch.float32) * math.pi
        self.register_buffer("freqs", freqs)

    @property
    def out_dim(self) -> int:
        base = self.in_dim if self.include_input else 0
        return base + self.in_dim * 2 * self.num_freqs

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """(..., in_dim) -> (..., out_dim)."""
        # (..., in_dim, 1) * (num_freqs,) -> (..., in_dim, num_freqs)
        scaled = x.unsqueeze(-1) * self.freqs
        sins = torch.sin(scaled)
        coss = torch.cos(scaled)
        # (..., in_dim, 2 * num_freqs) を flatten
        enc = torch.stack([sins, coss], dim=-1).flatten(-3)
        if self.include_input:
            enc = torch.cat([x, enc], dim=-1)
        return enc
