"""最適化プロセスの中間フレームを生成するスクリプト.

章 12 (微分可能レンダリング), 13 (NeRF), 14 (3D Gaussian Splatting) の
学習ループを実行し、N イテレーションごとにレンダリング結果を PNG 保存する。
Web ページの最適化進行ビューアで使用する素材を生成する。

使い方:
    uv run python scripts/generate_optim_progress.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib
import torch

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NUM_FRAMES = 30


def _save_tensor_as_png(tensor: torch.Tensor, path: Path) -> None:
    """(H, W, 3) float tensor を PNG に保存."""
    arr = tensor.detach().clamp(0, 1).cpu().numpy()
    plt.imsave(path, arr)


def _write_manifest(out_dir: Path, data: dict) -> None:
    (out_dir / "progress.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))


# ---------------------------------------------------------------------------
# 第12章: 微分可能レンダリング — ソフト球の最適化
# ---------------------------------------------------------------------------

def generate_ch12() -> None:
    print("=== Ch12: Differentiable Rendering ===")
    sys.path.insert(0, str(ROOT / "chapters" / "12_differentiable" / "pytorch"))
    from diff_sphere import DiffSphereRenderer, render_soft_sphere  # noqa: E402

    H = W = 64
    out_dir = ROOT / "chapters" / "12_differentiable" / "outputs" / "progress"
    out_dir.mkdir(parents=True, exist_ok=True)

    # ターゲット (demo.py と同じ)
    target = render_soft_sphere(
        center=torch.tensor([0.3, 0.2]),
        radius=torch.tensor(0.35),
        color=torch.tensor([0.95, 0.4, 0.2]),
        height=H, width=W, sharpness=200.0,
    )
    _save_tensor_as_png(target, out_dir / "target.png")

    # 最適化ループ (optimize_to_target と同等だがフレーム保存付き)
    total_iters = 120
    save_interval = max(1, total_iters // NUM_FRAMES)
    model = DiffSphereRenderer(
        init_center=(-0.4, -0.3), init_radius=0.15,
        init_color=(0.2, 0.2, 0.6), height=H, width=W, sharpness=20.0,
    )
    opt = torch.optim.Adam(model.parameters(), lr=0.05)
    frames: list[dict] = []

    for i in range(total_iters):
        opt.zero_grad()
        img = model()
        loss = ((img - target) ** 2).mean()
        loss.backward()
        opt.step()

        if i % save_interval == 0 or i == total_iters - 1:
            idx = len(frames)
            fname = f"frame_{idx:03d}.png"
            with torch.no_grad():
                _save_tensor_as_png(model(), out_dir / fname)
            frames.append({"iter": i, "loss": float(loss.detach()), "file": fname})

    _write_manifest(out_dir, {
        "chapter": "12_differentiable",
        "title": "ソフト球の最適化",
        "total_iters": total_iters,
        "image_size": [H, W],
        "frames": frames,
        "target": "target.png",
    })
    print(f"  saved {len(frames)} frames to {out_dir}")


# ---------------------------------------------------------------------------
# 第13章: NeRF — ニューラル輝度場の学習
# ---------------------------------------------------------------------------

def generate_ch13() -> None:
    print("=== Ch13: NeRF ===")
    sys.path.insert(0, str(ROOT / "chapters" / "13_nerf" / "pytorch"))
    from dataset import generate_rays, make_synthetic_dataset  # noqa: E402
    from nerf_network import NeRFNetwork  # noqa: E402
    from render import render_novel_view  # noqa: E402
    from train import render_rays  # noqa: E402
    import torch.nn.functional as F  # noqa: E402

    out_dir = ROOT / "chapters" / "13_nerf" / "outputs" / "progress"
    out_dir.mkdir(parents=True, exist_ok=True)

    torch.manual_seed(0)
    views = make_synthetic_dataset(num_views=12, image_size=32)
    total_iters = 2000
    save_interval = max(1, total_iters // NUM_FRAMES)
    rays_per_batch = 512
    num_samples = 48
    t_near, t_far = 1.0, 4.0

    model = NeRFNetwork()
    opt = torch.optim.Adam(model.parameters(), lr=3e-3)

    # 全ビューをレイに展開
    all_origins, all_dirs, all_targets = [], [], []
    for v in views:
        o, d = generate_rays(v.pose, v.focal, v.height, v.width)
        all_origins.append(o.reshape(-1, 3))
        all_dirs.append(d.reshape(-1, 3))
        all_targets.append(v.image.reshape(-1, 3))
    origins = torch.cat(all_origins, dim=0)
    dirs = torch.cat(all_dirs, dim=0)
    targets = torch.cat(all_targets, dim=0)
    num_rays = origins.shape[0]

    # ターゲット: 固定ノベルビューの正解画像
    from dataset import _look_at, _render_analytic_sphere  # noqa: E402
    novel_eye = torch.tensor([2.5 * math.sin(0.5), 0.3, 2.5 * math.cos(0.5)])
    novel_pose = _look_at(novel_eye, torch.zeros(3), torch.tensor([0.0, 1.0, 0.0]))
    novel_o, novel_d = generate_rays(novel_pose, 32 * 1.2, 32, 32)
    target_img = _render_analytic_sphere(novel_o, novel_d)
    _save_tensor_as_png(target_img, out_dir / "target.png")

    frames: list[dict] = []
    for it in range(total_iters):
        idx_batch = torch.randint(0, num_rays, (rays_per_batch,))
        o = origins[idx_batch]
        d = dirs[idx_batch]
        t = targets[idx_batch]
        rgb, _ = render_rays(model, o, d, t_near, t_far, num_samples, perturb=True)
        loss = F.mse_loss(rgb, t)
        opt.zero_grad()
        loss.backward()
        opt.step()

        if it % save_interval == 0 or it == total_iters - 1:
            fidx = len(frames)
            fname = f"frame_{fidx:03d}.png"
            with torch.no_grad():
                novel = render_novel_view(model, angle_rad=0.5, num_samples=48, image_size=32)
                _save_tensor_as_png(novel, out_dir / fname)
            frames.append({"iter": it, "loss": float(loss.detach()), "file": fname})
            print(f"  iter {it}/{total_iters} loss={float(loss.detach()):.4f}")

    _write_manifest(out_dir, {
        "chapter": "13_nerf",
        "title": "NeRF 学習 (合成球シーン)",
        "total_iters": total_iters,
        "image_size": [32, 32],
        "frames": frames,
        "target": "target.png",
    })
    print(f"  saved {len(frames)} frames to {out_dir}")


# ---------------------------------------------------------------------------
# 第14章: 3D Gaussian Splatting — 多視点学習
# ---------------------------------------------------------------------------

def generate_ch14() -> None:
    print("=== Ch14: 3D Gaussian Splatting ===")
    from cg_tutorial.loader import load_chapter_module

    _g = load_chapter_module("14_gaussian_splatting", "pytorch", "gaussian")
    _proj = load_chapter_module("14_gaussian_splatting", "pytorch", "projection")
    _render_mod = load_chapter_module("14_gaussian_splatting", "pytorch", "render")
    _dens = load_chapter_module("14_gaussian_splatting", "pytorch", "densification")

    # demo.py の関数を再利用
    sys.path.insert(0, str(ROOT / "chapters" / "14_gaussian_splatting" / "pytorch"))
    from demo import _init_on_sphere, orbit_camera, render_sphere  # noqa: E402

    out_dir = ROOT / "chapters" / "14_gaussian_splatting" / "outputs" / "progress"
    out_dir.mkdir(parents=True, exist_ok=True)

    torch.manual_seed(0)
    image_size = 64
    num_views = 8
    total_iters = 800
    save_interval = max(1, total_iters // NUM_FRAMES)
    lr = 5e-2

    cameras = []
    targets = []
    for k in range(num_views):
        angle = 2.0 * math.pi * k / num_views
        cam = orbit_camera(angle, 0.3, 2.5, image_size)
        cameras.append(cam)
        targets.append(render_sphere(cam))

    # 固定ノベルビューカメラ (ターゲット用)
    novel_cam = orbit_camera(math.pi / 7, 0.2, 2.5, image_size)
    target_img = render_sphere(novel_cam)
    _save_tensor_as_png(target_img, out_dir / "target.png")

    model = _init_on_sphere(500, seed=0)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    frames: list[dict] = []

    for i in range(total_iters):
        opt.zero_grad()
        idx = i % num_views
        img = _render_mod.render(model, cameras[idx], bg=(1.0, 1.0, 1.0))
        loss = torch.mean((img - targets[idx]) ** 2)
        loss.backward()
        opt.step()

        if i % save_interval == 0 or i == total_iters - 1:
            fidx = len(frames)
            fname = f"frame_{fidx:03d}.png"
            with torch.no_grad():
                novel_img = _render_mod.render(model, novel_cam, bg=(1.0, 1.0, 1.0)).clamp(0, 1)
                _save_tensor_as_png(novel_img, out_dir / fname)
            frames.append({"iter": i, "loss": float(loss.detach()), "file": fname})
            print(f"  iter {i}/{total_iters} loss={float(loss.detach()):.4f}")

        # Densification (demo.py と同じ)
        if (i + 1) % 100 == 0 and model.num_gaussians < 2000:
            grad = model.position.grad
            grad_norm = grad.norm(dim=-1) if grad is not None else torch.zeros(model.num_gaussians)
            model = _dens.densify(model, grad_norm, grad_threshold=0.01)
            model = _dens.prune(model, opacity_threshold=0.005)
            opt = torch.optim.Adam(model.parameters(), lr=lr)

    _write_manifest(out_dir, {
        "chapter": "14_gaussian_splatting",
        "title": "3D Gaussian Splatting 学習",
        "total_iters": total_iters,
        "image_size": [image_size, image_size],
        "frames": frames,
        "target": "target.png",
    })
    print(f"  saved {len(frames)} frames to {out_dir}")


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    generate_ch12()
    generate_ch13()
    generate_ch14()
    print("\nDone! Run build_site.py to copy outputs to web/assets/outputs/")
