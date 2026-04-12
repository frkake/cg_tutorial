"""第12章: PyTorch3D によるメッシュ頂点最適化のデモ.

正方形ポリゴン 1 枚を初期形状として, 2 枚目の目標ポリゴンに
シルエットが一致するよう頂点座標を勾配降下で動かす.

これは pytorch3d の微分可能パイプラインが autograd と
シームレスに噛み合うことを確認するためのミニマムサンプル.

完全なコード: chapters/12_differentiable/pytorch3d/optimize.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from diff_render import AVAILABLE, render_silhouette  # noqa: E402


def _square_verts(cx: float, cy: float, size: float = 0.5) -> torch.Tensor:
    s = size
    return torch.tensor(
        [
            [cx - s, cy - s, 0.0],
            [cx + s, cy - s, 0.0],
            [cx + s, cy + s, 0.0],
            [cx - s, cy + s, 0.0],
        ],
        dtype=torch.float32,
    )


_FACES = torch.tensor([[0, 1, 2], [0, 2, 3]], dtype=torch.int64)


def optimize_square(iters: int = 30, lr: float = 0.05) -> list[float]:
    """初期四角形を目標四角形へ合わせる."""
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    target_verts = _square_verts(0.3, 0.2)
    target = render_silhouette(target_verts, _FACES)[..., 3].detach()

    verts = _square_verts(-0.2, -0.2).requires_grad_()
    opt = torch.optim.Adam([verts], lr=lr)
    losses: list[float] = []
    for _ in range(iters):
        opt.zero_grad()
        img = render_silhouette(verts, _FACES)[..., 3]
        loss = ((img - target) ** 2).mean()
        loss.backward()
        opt.step()
        losses.append(float(loss.detach()))
    return losses
