"""第09章 デモ: 3 光源タイプ (点/平行/面) の球へのライティング."""
from __future__ import annotations

import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from lights import DirectionalLight, PointLight  # noqa: E402

from cg_tutorial.loader import load_chapter_module
from cg_tutorial.utils.image_io import save_image

raycast_mod = load_chapter_module("04_intersection", "pytorch", "raycast")
brdf = load_chapter_module("08_shading", "pytorch", "brdf")


def shade_sphere(light_sampler_fn) -> torch.Tensor:
    depth, normals = raycast_mod.raycast_sphere(
        128, 128, torch.zeros(3), 1.0, torch.tensor([0.0, 0.0, 3.0])
    )
    hit = depth > 0
    pts = normals * depth.unsqueeze(-1)  # 近似
    v = torch.tensor([0.0, 0.0, 1.0]).expand_as(normals)
    albedo = torch.tensor([0.8, 0.7, 0.6]).expand_as(normals)
    L, _, rad = light_sampler_fn(pts)
    c = brdf.cook_torrance(normals, v, L, albedo, metallic=0.0, roughness=0.5) * rad
    bg = torch.tensor([0.03, 0.03, 0.04]).expand_as(c)
    return torch.where(hit.unsqueeze(-1), c.clamp(0, 1), bg)


def main() -> None:
    imgs = []
    pl = PointLight(torch.tensor([3.0, 3.0, 3.0]), torch.tensor([30.0, 30.0, 30.0]))
    imgs.append(shade_sphere(pl.sample))
    dl = DirectionalLight(torch.tensor([0.5, 0.6, 0.7]).unsqueeze(0), torch.tensor([1.0, 0.9, 0.8]))
    dl.direction = dl.direction / dl.direction.norm()
    imgs.append(shade_sphere(dl.sample))
    grid = torch.cat(imgs, dim=1)
    save_image(_HERE.parent / "outputs" / "lights.png", grid)
    print("✓ saved outputs/lights.png")


if __name__ == "__main__":
    main()
