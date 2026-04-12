"""第04章 デモ: 単一球の深度 / 法線画像 (Taichi 版).

PyTorch 版 ``pytorch/demo.py`` と同じパラメータで実行し、出力画像を
``outputs/depth_taichi.png`` / ``outputs/normal_taichi.png`` に保存する.
"""
import sys
from pathlib import Path

import numpy as np
import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from raycast import raycast_sphere  # noqa: E402

from cg_tutorial.utils.image_io import save_image  # noqa: E402


def main() -> None:
    depth, normal = raycast_sphere(
        256,
        256,
        center=np.zeros(3, dtype=np.float32),
        radius=1.0,
        eye=np.array([0.0, 0.0, 3.0], dtype=np.float32),
    )
    out_dir = _HERE.parent / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    mask = depth > 0
    if mask.any():
        d_min = float(depth[mask].min())
        d_max = float(depth.max())
        norm = (depth - d_min) / max(d_max - d_min, 1e-8)
        depth_vis = np.where(mask, 1.0 - norm, 0.0).astype(np.float32)
    else:
        depth_vis = depth
    save_image(
        out_dir / "depth_taichi.png",
        torch.from_numpy(depth_vis).unsqueeze(-1).repeat(1, 1, 3),
        gamma=None,
    )
    normal_vis = (normal * 0.5 + 0.5).astype(np.float32)
    save_image(out_dir / "normal_taichi.png", torch.from_numpy(normal_vis), gamma=None)
    print(f"✓ saved {out_dir}/depth_taichi.png and normal_taichi.png")


if __name__ == "__main__":
    main()
