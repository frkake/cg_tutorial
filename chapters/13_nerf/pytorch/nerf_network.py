"""第13章: NeRF の MLP ネットワーク (教育用の小さい版).

オリジナル NeRF は 8 層 256 幅だが、本章では 4 層 64 幅まで縮小して
CPU でも数秒で回るようにする. 入力は位置の位置エンコーディングのみで、
view direction は使わない (最小構成).

完全なコード: chapters/13_nerf/pytorch/nerf_network.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from positional_encoding import PositionalEncoding  # noqa: E402


class NeRFNetwork(nn.Module):
    """座標 -> (密度 σ, 色 RGB) を返す小さな MLP."""

    def __init__(
        self,
        num_freqs: int = 6,
        hidden_dim: int = 64,
        num_layers: int = 4,
    ) -> None:
        super().__init__()
        self.encoding = PositionalEncoding(in_dim=3, num_freqs=num_freqs, include_input=True)

        layers: list[nn.Module] = []
        in_dim = self.encoding.out_dim
        for _ in range(num_layers):
            layers.append(nn.Linear(in_dim, hidden_dim))
            layers.append(nn.ReLU(inplace=True))
            in_dim = hidden_dim
        self.backbone = nn.Sequential(*layers)
        self.sigma_head = nn.Linear(hidden_dim, 1)
        self.color_head = nn.Linear(hidden_dim, 3)

    def forward(self, points: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """(..., 3) -> (sigma (...,), color (..., 3)).

        密度は softplus で非負に、色は sigmoid で [0,1] に写像する.
        """
        enc = self.encoding(points)
        h = self.backbone(enc)
        sigma = F.softplus(self.sigma_head(h)).squeeze(-1)
        color = torch.sigmoid(self.color_head(h))
        return sigma, color
