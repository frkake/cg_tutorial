"""第14章: 単一画像オーバーフィッティング学習ループ (PyTorch 版).

完全なコード: chapters/14_gaussian_splatting/pytorch/train.py

小規模スモークテスト:
    - 200 個の Gaussian をランダム初期化
    - 64x64 合成ターゲット画像 (2D カラーグラデーション) にフィット
    - 80 イテレーションで loss が単調に減ることを確認

本スクリプトを `python -m ...` で直接呼ぶと outputs/ にロス曲線・レンダリング・
FPS ログを保存する.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import torch

from cg_tutorial.loader import load_chapter_module

_g = load_chapter_module("14_gaussian_splatting", "pytorch", "gaussian")
_proj = load_chapter_module("14_gaussian_splatting", "pytorch", "projection")
_render = load_chapter_module("14_gaussian_splatting", "pytorch", "render")


@dataclass
class TrainConfig:
    num_gaussians: int = 200
    num_iters: int = 100
    image_size: int = 64
    lr: float = 5e-2
    seed: int = 0


def make_target_image(size: int) -> torch.Tensor:
    """シンプルな水平/垂直グラデーション画像を (H, W, 3) で返す."""
    ys = torch.linspace(0, 1, size).unsqueeze(-1).expand(size, size)
    xs = torch.linspace(0, 1, size).unsqueeze(0).expand(size, size)
    r = xs
    g = ys
    b = 1.0 - xs
    return torch.stack([r, g, b], dim=-1)


def default_camera(size: int) -> _proj.PinholeCamera:
    """像面 `size x size` で z=3 から原点を見るカメラ."""
    R = torch.eye(3)
    t = torch.tensor([0.0, 0.0, 3.0])
    f = float(size)                          # fov ≈ 2 atan(size/(2f)) ≈ 53°
    return _proj.PinholeCamera(
        R=R, t=t, fx=f, fy=f, cx=size / 2.0, cy=size / 2.0, width=size, height=size
    )


def train(cfg: TrainConfig | None = None) -> dict[str, object]:
    cfg = cfg or TrainConfig()
    torch.manual_seed(cfg.seed)
    model = _g.GaussianModel.random_init(cfg.num_gaussians, bounds=0.6, seed=cfg.seed)
    cam = default_camera(cfg.image_size)
    target = make_target_image(cfg.image_size)

    opt = torch.optim.Adam(model.parameters(), lr=cfg.lr)
    losses: list[float] = []
    t0 = time.time()
    for _ in range(cfg.num_iters):
        opt.zero_grad()
        img = _render.render(model, cam)
        loss = torch.mean((img - target) ** 2)
        loss.backward()
        opt.step()
        losses.append(float(loss.detach()))
    elapsed = time.time() - t0
    fps = cfg.num_iters / max(elapsed, 1e-6)

    with torch.no_grad():
        final = _render.render(model, cam).clamp(0, 1)

    return {
        "losses": losses,
        "final_image": final,
        "target": target,
        "fps": fps,
        "elapsed": elapsed,
    }


def _save_outputs(result: dict[str, object]) -> None:
    out = Path(__file__).resolve().parents[1] / "outputs"
    out.mkdir(exist_ok=True)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return

    losses = result["losses"]
    fps = float(result["fps"])  # type: ignore[arg-type]

    fig, ax = plt.subplots(figsize=(4, 3))
    ax.plot(losses)
    ax.set_xlabel("iter")
    ax.set_ylabel("MSE")
    ax.set_title("3DGS overfit loss")
    fig.tight_layout()
    fig.savefig(out / "loss_curve.png", dpi=120)
    plt.close(fig)

    img = result["final_image"].cpu().numpy()    # type: ignore[union-attr]
    target = result["target"].cpu().numpy()      # type: ignore[union-attr]
    fig, axes = plt.subplots(1, 2, figsize=(6, 3))
    axes[0].imshow(target)
    axes[0].set_title("target")
    axes[0].axis("off")
    axes[1].imshow(img)
    axes[1].set_title("3DGS")
    axes[1].axis("off")
    fig.tight_layout()
    fig.savefig(out / "render.png", dpi=120)
    plt.close(fig)

    (out / "fps.txt").write_text(
        f"iters={len(losses)} elapsed={float(result['elapsed']):.3f}s fps={fps:.2f}\n"
    )


if __name__ == "__main__":
    res = train()
    _save_outputs(res)
    print(f"final loss = {res['losses'][-1]:.4f}, fps = {float(res['fps']):.2f}")
