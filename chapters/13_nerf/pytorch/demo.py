"""第13章: NeRF エンドツーエンドデモ.

合成データで極小 NeRF を学習し、学習曲線とノベルビューを ``outputs/`` に書き出す.
実行コスト: CPU で ~90 秒 (iters=2000, 32x32, 12 views).

完全なコード: chapters/13_nerf/pytorch/demo.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from dataset import make_synthetic_dataset  # noqa: E402
from render import render_novel_view  # noqa: E402
from train import train  # noqa: E402

_OUT = _HERE.parent / "outputs"


def main() -> None:
    _OUT.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(0)
    views = make_synthetic_dataset(num_views=12, image_size=32)
    model, losses = train(views=views, iters=2000, rays_per_batch=512, num_samples=48, lr=3e-3)

    # 学習曲線
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.plot(losses)
    ax.set_yscale("log")
    ax.set_xlabel("iteration")
    ax.set_ylabel("MSE loss")
    ax.set_title("NeRF training loss")
    fig.tight_layout()
    fig.savefig(_OUT / "loss_curve.png", dpi=120)
    plt.close(fig)

    # ノベルビュー
    img = render_novel_view(model, angle_rad=0.5, num_samples=64, image_size=64)
    fig2, ax2 = plt.subplots(figsize=(3, 3))
    ax2.imshow(img.numpy())
    ax2.set_axis_off()
    ax2.set_title("novel view")
    fig2.tight_layout()
    fig2.savefig(_OUT / "novel_view.png", dpi=120)
    plt.close(fig2)

    print(f"saved outputs to {_OUT}")
    print(f"final loss: {losses[-1]:.4f}")


if __name__ == "__main__":
    main()
