"""第14章: 3D Gaussian Splatting エンドツーエンドデモ.

合成球シーンを 3DGS でフィッティングし、学習曲線と比較画像を ``outputs/`` に書き出す.
実行コスト: CPU で ~10 秒.

完全なコード: chapters/14_gaussian_splatting/pytorch/demo.py
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib
import torch

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from cg_tutorial.loader import load_chapter_module

_g = load_chapter_module("14_gaussian_splatting", "pytorch", "gaussian")
_proj = load_chapter_module("14_gaussian_splatting", "pytorch", "projection")
_render_mod = load_chapter_module("14_gaussian_splatting", "pytorch", "render")

_OUT = Path(__file__).resolve().parents[1] / "outputs"


# ---------- カメラ・シーン生成 ----------


def orbit_camera(
    angle: float, y_offset: float, distance: float, image_size: int
) -> _proj.PinholeCamera:
    """原点を見下ろす軌道カメラを返す (+z forward 規約)."""
    eye = torch.tensor(
        [distance * math.sin(angle), y_offset, distance * math.cos(angle)]
    )
    target = torch.zeros(3)
    up = torch.tensor([0.0, 1.0, 0.0])
    f = target - eye
    f = f / torch.linalg.norm(f)
    r = torch.linalg.cross(up, f)
    r = r / torch.linalg.norm(r)
    u = torch.linalg.cross(f, r)
    R = torch.stack([r, u, f], dim=0)
    t = -(R @ eye)
    focal = float(image_size) * 1.2
    return _proj.PinholeCamera(
        R=R, t=t, fx=focal, fy=focal,
        cx=image_size / 2.0, cy=image_size / 2.0,
        width=image_size, height=image_size,
    )


def render_sphere(cam: _proj.PinholeCamera, radius: float = 0.6) -> torch.Tensor:
    """解析的にシェーディングした球画像 (H, W, 3) を返す."""
    H, W = cam.height, cam.width
    eye = cam.R.T @ (-cam.t)

    ys = torch.arange(H, dtype=torch.float32) + 0.5
    xs = torch.arange(W, dtype=torch.float32) + 0.5
    vv, uu = torch.meshgrid(ys, xs, indexing="ij")
    dx = (uu - cam.cx) / cam.fx
    dy = (vv - cam.cy) / cam.fy
    dirs_cam = torch.stack([dx, dy, torch.ones_like(dx)], dim=-1)
    dirs_world = dirs_cam @ cam.R
    dirs_world = dirs_world / torch.linalg.norm(dirs_world, dim=-1, keepdim=True)
    origins = eye.expand_as(dirs_world)

    b = (origins * dirs_world).sum(dim=-1)
    c = (origins * origins).sum(dim=-1) - radius**2
    disc = b * b - c
    hit = disc > 0.0
    t_hit = -b - torch.sqrt(torch.clamp(disc, min=0.0))
    hit = hit & (t_hit > 0.0)

    p = origins + t_hit.unsqueeze(-1) * dirs_world
    n = p / (torch.linalg.norm(p, dim=-1, keepdim=True) + 1e-8)
    light = torch.tensor([0.6, 0.8, 0.5])
    light = light / torch.linalg.norm(light)
    diffuse = torch.clamp((n * light).sum(dim=-1), min=0.0)
    base_color = 0.5 + 0.5 * n
    shaded = base_color * diffuse.unsqueeze(-1) + 0.1

    bg = torch.ones_like(shaded)
    img = torch.where(hit.unsqueeze(-1), shaded, bg)
    return torch.clamp(img, 0.0, 1.0)


# ---------- 学習 ----------


def _init_on_sphere(
    num: int, radius: float = 0.6, spread: float = 0.15, seed: int = 0
) -> _g.GaussianModel:
    """球面付近にガウシアンを初期化."""
    g = torch.Generator().manual_seed(seed)
    z = torch.rand(num, generator=g) * 2 - 1
    phi = torch.rand(num, generator=g) * 2 * math.pi
    r_xy = torch.sqrt(1 - z**2)
    pos = torch.stack([r_xy * torch.cos(phi), r_xy * torch.sin(phi), z], dim=-1)
    pos = pos * (radius + (torch.rand(num, 1, generator=g) - 0.5) * spread)
    log_scale = torch.full((num, 3), -2.5)
    quat = torch.zeros(num, 4)
    quat[:, 0] = 1.0
    logit_opacity = torch.full((num,), 2.0)
    color = 0.5 + 0.5 * pos / (pos.norm(dim=-1, keepdim=True) + 1e-8)
    return _g.GaussianModel(pos, log_scale, quat, logit_opacity, color)


def train(
    target: torch.Tensor,
    cam: _proj.PinholeCamera,
    num_gaussians: int = 500,
    num_iters: int = 200,
    lr: float = 5e-2,
    seed: int = 0,
) -> tuple[_g.GaussianModel, list[float]]:
    torch.manual_seed(seed)
    model = _init_on_sphere(num_gaussians, seed=seed)
    opt = torch.optim.Adam(model.parameters(), lr=lr)

    losses: list[float] = []
    for _ in range(num_iters):
        opt.zero_grad()
        img = _render_mod.render(model, cam, bg=(1.0, 1.0, 1.0))
        loss = torch.mean((img - target) ** 2)
        loss.backward()
        opt.step()
        losses.append(float(loss.detach()))
    return model, losses


# ---------- メイン ----------


def main() -> None:
    _OUT.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(0)

    image_size = 64
    cam = orbit_camera(angle=0.5, y_offset=0.3, distance=2.5, image_size=image_size)
    target = render_sphere(cam)

    model, losses = train(target, cam)

    # 学習曲線
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.plot(losses)
    ax.set_xlabel("iter")
    ax.set_ylabel("MSE")
    ax.set_title("3DGS training loss")
    fig.tight_layout()
    fig.savefig(_OUT / "loss_curve.png", dpi=120)
    plt.close(fig)

    # ターゲット vs 3DGS 比較
    with torch.no_grad():
        final = _render_mod.render(model, cam, bg=(1.0, 1.0, 1.0)).clamp(0, 1)

    fig2, axes = plt.subplots(1, 2, figsize=(6, 3))
    axes[0].imshow(target.numpy())
    axes[0].set_title("target")
    axes[0].axis("off")
    axes[1].imshow(final.numpy())
    axes[1].set_title("3DGS")
    axes[1].axis("off")
    fig2.tight_layout()
    fig2.savefig(_OUT / "render.png", dpi=120)
    plt.close(fig2)

    print(f"saved outputs to {_OUT}")
    print(f"final loss: {losses[-1]:.4f}")


if __name__ == "__main__":
    main()
