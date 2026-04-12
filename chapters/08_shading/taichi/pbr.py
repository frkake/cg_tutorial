"""第08章: PBR シェーディング (Taichi 版).

``taichi/brdf.py`` の Cook-Torrance カーネルを使って、複数の (roughness, metallic)
の組み合わせでマテリアル球をレンダリングし、グリッド画像としてまとめる.
PyTorch 版 ``pytorch/demo.py`` と対応する入力・出力にする.

完全なコード: chapters/08_shading/taichi/pbr.py
"""
import sys
from pathlib import Path

import numpy as np

from cg_tutorial.loader import load_chapter_module

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

# brdf 内で init_taichi() が呼ばれる.
from brdf import shade_np  # noqa: E402

ti_raycast = load_chapter_module("04_intersection", "taichi", "raycast")


def _sphere_normals(h: int, w: int):
    depth, normals = ti_raycast.raycast_sphere(
        h,
        w,
        center=np.array([0.0, 0.0, 0.0], dtype=np.float32),
        radius=1.0,
        eye=np.array([0.0, 0.0, 3.0], dtype=np.float32),
    )
    mask = (depth > 0).astype(np.int32)
    return normals.astype(np.float32), mask


def render_material(
    roughness: float,
    metallic: float,
    albedo=(0.9, 0.6, 0.2),
    size: int = 96,
):
    normals, mask = _sphere_normals(size, size)
    light = np.array([0.5, 0.5, 1.0], dtype=np.float32)
    light /= np.linalg.norm(light)
    view = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    alb = np.array(albedo, dtype=np.float32)
    out = shade_np(
        normals,
        mask,
        light,
        view,
        alb,
        roughness=float(roughness),
        metallic=float(metallic),
    )
    return np.clip(out, 0.0, 1.0)


def build_grid(size: int = 96) -> np.ndarray:
    """2 行 (dielectric/metallic) × 3 列 (roughness) のマテリアル球グリッド."""
    roughness_levels = [0.1, 0.4, 0.8]
    metallic_levels = [0.0, 1.0]
    rows = []
    for m in metallic_levels:
        cols = [render_material(r, m, size=size) for r in roughness_levels]
        rows.append(np.concatenate(cols, axis=1))
    return np.concatenate(rows, axis=0)


def build_roughness_sweep(size: int = 96, num: int = 6) -> np.ndarray:
    """roughness を 0.05..0.95 で掃引した 1 行グリッド."""
    roughness = np.linspace(0.05, 0.95, num)
    cols = [render_material(float(r), 0.0, size=size) for r in roughness]
    return np.concatenate(cols, axis=1)


def main() -> None:
    import torch

    from cg_tutorial.utils.image_io import save_image

    out_dir = _HERE.parent / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    grid = build_grid()
    save_image(out_dir / "pbr_grid_taichi.png", torch.from_numpy(grid))
    print(f"✓ saved {out_dir}/pbr_grid_taichi.png")

    sweep = build_roughness_sweep()
    save_image(out_dir / "roughness_sweep_taichi.png", torch.from_numpy(sweep))
    print(f"✓ saved {out_dir}/roughness_sweep_taichi.png")


if __name__ == "__main__":
    main()
