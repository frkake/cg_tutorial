"""第12章: テクスチャの最適化 (PyTorch 版).

小さな (H, W, 3) テクスチャを `torch.nn.Parameter` として持ち,
ターゲット画像に一致するよう MSE を下げる. もっとも素朴な
逆レンダリング問題 (レンダリング式は恒等関数).

これ自体は面白くないが, **微分可能パイプラインで
学習対象を自由に差し替えられる** ことを体感する入口として有用.

完全なコード: chapters/12_differentiable/pytorch/optimize_texture.py
"""
from __future__ import annotations

import torch


def optimize_texture(
    target: torch.Tensor,
    iters: int = 50,
    lr: float = 0.1,
) -> tuple[torch.Tensor, list[float]]:
    H, W, C = target.shape
    tex = torch.nn.Parameter(torch.full((H, W, C), 0.5))
    opt = torch.optim.Adam([tex], lr=lr)
    losses: list[float] = []
    for _ in range(iters):
        opt.zero_grad()
        loss = ((tex - target) ** 2).mean()
        loss.backward()
        opt.step()
        losses.append(float(loss.detach()))
    return tex.detach(), losses
