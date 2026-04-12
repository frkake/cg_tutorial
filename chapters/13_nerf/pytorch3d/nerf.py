"""第13章: PyTorch3D の ImplicitRenderer を使った NeRF の最小ラッパ.

PyTorch3D は NeRF の各構成要素 (レイサンプラ・インプリシットレンダラ) を用意しており、
ユーザは密度+色を返す関数 (nn.Module) だけ書けばよい. ここでは薄いラッパとして
本章 PyTorch 実装の NeRFNetwork を組み合わせる.

PyTorch3D が未導入の環境では import 時に ImportError が出るため、上位テストは
@pytest.mark.pytorch3d でスキップされる前提.

完全なコード: chapters/13_nerf/pytorch3d/nerf.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import torch
import torch.nn as nn

_PYTORCH = Path(__file__).resolve().parents[1] / "pytorch"
sys.path.insert(0, str(_PYTORCH))
from nerf_network import NeRFNetwork  # noqa: E402


class NeRFImplicitFunction(nn.Module):
    """PyTorch3D ImplicitRenderer が期待する ``(ray_bundle) -> (densities, features)`` 形式のラッパ."""

    def __init__(self, inner: NeRFNetwork | None = None) -> None:
        super().__init__()
        self.inner = inner if inner is not None else NeRFNetwork()

    def forward(self, ray_bundle, **kwargs) -> tuple[torch.Tensor, torch.Tensor]:
        # ray_bundle.origins / directions / lengths から (R, N, 3) 点を作る
        origins = ray_bundle.origins  # (..., 3)
        dirs = ray_bundle.directions  # (..., 3)
        lengths = ray_bundle.lengths  # (..., N)
        points = origins.unsqueeze(-2) + lengths.unsqueeze(-1) * dirs.unsqueeze(-2)
        sigma, color = self.inner(points)
        # PyTorch3D の期待形状: densities (..., N, 1), features (..., N, 3)
        return sigma.unsqueeze(-1), color


def build_pytorch3d_nerf() -> NeRFImplicitFunction:
    """ImplicitRenderer と組み合わせて使う関数を返すだけの薄い helper."""
    return NeRFImplicitFunction()
