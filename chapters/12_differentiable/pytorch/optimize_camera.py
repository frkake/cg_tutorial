"""第12章: カメラパラメータの最適化 (PyTorch 版).

球を**円として**スクリーンに投影する簡易モデルで, カメラの
水平回転角 θ を勾配降下で推定する. 球はワールド原点を中心とする
半径 1 の単位球, カメラは `eye = (R sinθ, 0, R cosθ)` で原点を見る.

スクリーン中心への投影は x' = -sinθ, y' = 0 とし, 半径は固定とする.
(十分単純だが、autograd が θ → 画素差へ伝わることを確認できる.)

完全なコード: chapters/12_differentiable/pytorch/optimize_camera.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from diff_sphere import render_soft_sphere  # noqa: E402


def render_with_theta(theta: torch.Tensor, height: int, width: int, radius: float = 0.3) -> torch.Tensor:
    """θ を入力にソフト球をレンダリング. θ は微分可能."""
    cx = -torch.sin(theta)  # スクリーン上の x 位置 (-1..1)
    cy = torch.zeros_like(theta)
    center = torch.stack([cx, cy])
    color = torch.tensor([1.0, 0.6, 0.2], device=theta.device)
    return render_soft_sphere(center, torch.tensor(radius), color, height, width, sharpness=120.0)


def optimize_theta(
    target: torch.Tensor,
    init_theta: float = 0.8,
    iters: int = 60,
    lr: float = 0.05,
) -> tuple[torch.Tensor, list[float]]:
    """ターゲット画像にマッチするカメラ θ を求める."""
    H, W, _ = target.shape
    theta = torch.nn.Parameter(torch.tensor(init_theta, dtype=torch.float32))
    opt = torch.optim.Adam([theta], lr=lr)
    losses: list[float] = []
    for _ in range(iters):
        opt.zero_grad()
        img = render_with_theta(theta, H, W)
        loss = ((img - target) ** 2).mean()
        loss.backward()
        opt.step()
        losses.append(float(loss.detach()))
    return theta.detach(), losses
