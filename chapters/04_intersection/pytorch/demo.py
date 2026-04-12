"""第04章 デモ: 単一球の深度 / 法線画像."""
from __future__ import annotations

import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from raycast import raycast_sphere  # noqa: E402

from cg_tutorial.utils.image_io import save_image  # noqa: E402


def main() -> None:
    depth, normals = raycast_sphere(
        256, 256, center=torch.zeros(3), radius=1.0, eye=torch.tensor([0.0, 0.0, 3.0])
    )
    out_dir = _HERE.parent / "outputs"
    # 深度を [0,1] 正規化
    depth_vis = (depth - depth[depth > 0].min()) / (depth.max() - depth[depth > 0].min() + 1e-8)
    depth_vis = torch.where(depth > 0, 1.0 - depth_vis, torch.zeros_like(depth_vis))
    save_image(out_dir / "depth.png", depth_vis.unsqueeze(-1).repeat(1, 1, 3), gamma=None)
    # 法線を [-1,1] -> [0,1]
    normal_vis = normals * 0.5 + 0.5
    save_image(out_dir / "normal.png", normal_vis, gamma=None)
    print(f"✓ saved {out_dir}/depth.png and normal.png")


if __name__ == "__main__":
    main()
