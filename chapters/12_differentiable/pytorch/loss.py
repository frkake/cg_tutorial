"""第12章: 微分可能レンダリングの損失関数 (PyTorch 版).

- MSE: 最も基本.
- L1: エッジに対してロバスト.
- LPIPS は外部重みが必要なため, ここでは概念スタブのみ提供する.

完全なコード: chapters/12_differentiable/pytorch/loss.py
"""
from __future__ import annotations

import torch


def mse_loss(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """画像 MSE. 形状任意, broadcast 可."""
    return ((pred - target) ** 2).mean()


def l1_loss(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    return (pred - target).abs().mean()


def perceptual_loss_stub(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """LPIPS 相当の概念スタブ.

    本家 LPIPS は VGG 特徴量の差を学習済み重みで混ぜるが, ここでは
    **平均プーリング後の MSE** で代用し, 低周波誤差を重視する.
    """
    k = 4
    pred_p = torch.nn.functional.avg_pool2d(pred.permute(2, 0, 1).unsqueeze(0), k)
    target_p = torch.nn.functional.avg_pool2d(target.permute(2, 0, 1).unsqueeze(0), k)
    return ((pred_p - target_p) ** 2).mean()
