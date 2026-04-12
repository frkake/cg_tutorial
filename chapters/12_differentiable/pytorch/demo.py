"""第12章: 微分可能レンダリングのデモ (PyTorch 版).

`uv run python chapters/12_differentiable/pytorch/demo.py` を走らせると
`outputs/` に以下を書き出す:

- target.png          ターゲット画像
- before.png          最適化前の描画
- after.png           最適化後の描画
- loss_curve.png      収束曲線

完全なコード: chapters/12_differentiable/pytorch/demo.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from diff_sphere import DiffSphereRenderer, optimize_to_target, render_soft_sphere  # noqa: E402


def _save(img: torch.Tensor, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = img.detach().clamp(0, 1).cpu().numpy()
    plt.imsave(path, arr)


def main() -> None:
    H = W = 64
    out_dir = _HERE.parent / "outputs"

    # ターゲット: 右上に赤橙色の球
    target = render_soft_sphere(
        center=torch.tensor([0.3, 0.2]),
        radius=torch.tensor(0.35),
        color=torch.tensor([0.95, 0.4, 0.2]),
        height=H,
        width=W,
        sharpness=200.0,
    )
    _save(target, out_dir / "target.png")

    # 最適化前
    model = DiffSphereRenderer(init_center=(-0.4, -0.3), init_radius=0.15, init_color=(0.2, 0.2, 0.6), height=H, width=W)
    _save(model(), out_dir / "before.png")

    # 最適化
    fitted, losses = optimize_to_target(target, iters=120, lr=0.05)
    _save(fitted(), out_dir / "after.png")

    plt.figure()
    plt.plot(losses)
    plt.xlabel("iteration")
    plt.ylabel("MSE")
    plt.title("Convergence")
    plt.savefig(out_dir / "loss_curve.png", dpi=100)
    plt.close()
    print(f"final loss = {losses[-1]:.6f}")


if __name__ == "__main__":
    main()
