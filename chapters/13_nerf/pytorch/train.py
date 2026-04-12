"""第13章: 小さな学習ループ.

小さな合成データセットで NeRF を数百〜数千イテレーション学習する教育用スクリプト.
既定値は極小 (iters=200, 画像 32x32) なので CPU でも数十秒で動く.

完全なコード: chapters/13_nerf/pytorch/train.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import torch
import torch.nn.functional as F

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from dataset import SyntheticView, generate_rays, make_synthetic_dataset  # noqa: E402
from nerf_network import NeRFNetwork  # noqa: E402
from volume_rendering import sample_along_rays, volume_render  # noqa: E402


def render_rays(
    model: NeRFNetwork,
    origins: torch.Tensor,
    dirs: torch.Tensor,
    t_near: float,
    t_far: float,
    num_samples: int,
    perturb: bool = True,
) -> tuple[torch.Tensor, torch.Tensor]:
    points, t_vals = sample_along_rays(origins, dirs, t_near, t_far, num_samples, perturb=perturb)
    sigma, color = model(points)
    rgb, weights, acc = volume_render(sigma, color, t_vals)
    rgb = rgb + (1.0 - acc.unsqueeze(-1))  # 白背景合成
    return rgb, weights


def train(
    views: list[SyntheticView] | None = None,
    iters: int = 1000,
    rays_per_batch: int = 512,
    num_samples: int = 32,
    lr: float = 5e-3,
    t_near: float = 1.0,
    t_far: float = 4.0,
    seed: int = 0,
) -> tuple[NeRFNetwork, list[float]]:
    torch.manual_seed(seed)
    if views is None:
        views = make_synthetic_dataset(num_views=6, image_size=32)

    model = NeRFNetwork()
    opt = torch.optim.Adam(model.parameters(), lr=lr)

    # すべてのビューを一度にレイへ展開して indexing しやすくする
    all_origins: list[torch.Tensor] = []
    all_dirs: list[torch.Tensor] = []
    all_targets: list[torch.Tensor] = []
    for v in views:
        o, d = generate_rays(v.pose, v.focal, v.height, v.width)
        all_origins.append(o.reshape(-1, 3))
        all_dirs.append(d.reshape(-1, 3))
        all_targets.append(v.image.reshape(-1, 3))
    origins = torch.cat(all_origins, dim=0)
    dirs = torch.cat(all_dirs, dim=0)
    targets = torch.cat(all_targets, dim=0)
    num_rays = origins.shape[0]

    losses: list[float] = []
    for _it in range(iters):
        idx = torch.randint(0, num_rays, (rays_per_batch,))
        o = origins[idx]
        d = dirs[idx]
        t = targets[idx]
        rgb, _ = render_rays(model, o, d, t_near, t_far, num_samples, perturb=True)
        loss = F.mse_loss(rgb, t)
        opt.zero_grad()
        loss.backward()
        opt.step()
        losses.append(float(loss.item()))
    return model, losses


if __name__ == "__main__":
    _, losses = train(iters=100)
    print(f"final loss: {losses[-1]:.4f}")
