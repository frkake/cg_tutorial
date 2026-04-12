"""第08章 デモ: roughness/metallic を変えて球体マテリアルを 6 パターン出力."""
from __future__ import annotations

import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from brdf import cook_torrance  # noqa: E402

from cg_tutorial.loader import load_chapter_module
from cg_tutorial.utils.image_io import save_image

raycast_mod = load_chapter_module("04_intersection", "pytorch", "raycast")


def render_sphere(roughness: float, metallic: float) -> torch.Tensor:
    depth, normals = raycast_mod.raycast_sphere(
        128, 128, center=torch.zeros(3), radius=1.0, eye=torch.tensor([0.0, 0.0, 3.0])
    )
    hit_mask = depth > 0
    v = torch.tensor([0.0, 0.0, 1.0]).expand_as(normals)
    l = torch.tensor([0.5, 0.5, 1.0])
    l = (l / l.norm()).expand_as(normals)
    albedo = torch.tensor([0.9, 0.6, 0.2]).expand_as(normals)
    color = cook_torrance(normals, v, l, albedo, metallic=metallic, roughness=roughness)
    bg = torch.tensor([0.03, 0.03, 0.04]).expand_as(color)
    return torch.where(hit_mask.unsqueeze(-1), color.clamp(0, 1), bg)


def main() -> None:
    out_dir = _HERE.parent / "outputs"
    rows = []
    for metallic in [0.0, 1.0]:
        row = []
        for r in [0.1, 0.4, 0.8]:
            row.append(render_sphere(r, metallic))
        rows.append(torch.cat(row, dim=1))
    grid = torch.cat(rows, dim=0)
    save_image(out_dir / "pbr_grid.png", grid)
    print(f"✓ saved {out_dir}/pbr_grid.png")


if __name__ == "__main__":
    main()
