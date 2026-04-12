"""第09章 出力生成: 各光源 / IBL / 影 / AO / GI の代表画像を保存する.

実行: uv run python chapters/09_lighting/pytorch/render_outputs.py
完全なコード: chapters/09_lighting/pytorch/render_outputs.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
_OUT = _HERE.parent / "outputs"
sys.path.insert(0, str(_HERE))

from ao import ssao  # noqa: E402
from gi_pathtracer import GIScene, render_gi  # noqa: E402
from ibl import diffuse_ibl, make_synthetic_env_map, sample_env_map  # noqa: E402
from lights import AreaLight, DirectionalLight, PointLight  # noqa: E402
from shadow_map import render_shadow_map  # noqa: E402

from cg_tutorial.loader import load_chapter_module
from cg_tutorial.utils.image_io import save_image

raycast_mod = load_chapter_module("04_intersection", "pytorch", "raycast")
brdf = load_chapter_module("08_shading", "pytorch", "brdf")
pt_mod = load_chapter_module("07_monte_carlo", "pytorch", "pathtracer")


def _shade_sphere(light_fn, res: int = 96) -> torch.Tensor:
    depth, normals = raycast_mod.raycast_sphere(
        res, res, torch.zeros(3), 1.0, torch.tensor([0.0, 0.0, 3.0])
    )
    hit = depth > 0
    pts = normals * depth.unsqueeze(-1)
    v = torch.tensor([0.0, 0.0, 1.0]).expand_as(normals)
    albedo = torch.tensor([0.8, 0.7, 0.6]).expand_as(normals)
    L, _, rad = light_fn(pts)
    shaded = brdf.cook_torrance(
        normals, v, L, albedo, metallic=0.0, roughness=0.5
    ) * rad
    bg = torch.tensor([0.03, 0.03, 0.04]).expand_as(shaded)
    return torch.where(hit.unsqueeze(-1), shaded.clamp(0, 1), bg)


def _render_point_dir_area() -> None:
    pl = PointLight(torch.tensor([3.0, 3.0, 3.0]), torch.tensor([30.0, 30.0, 30.0]))
    save_image(_OUT / "point_light.png", _shade_sphere(pl.sample))

    dir_vec = torch.tensor([0.5, 0.6, 0.7])
    dir_vec = dir_vec / dir_vec.norm()
    dl = DirectionalLight(dir_vec, torch.tensor([1.0, 0.9, 0.8]))
    save_image(_OUT / "directional_light.png", _shade_sphere(dl.sample))

    al = AreaLight(
        corner=torch.tensor([1.0, 2.0, 2.0]),
        u_axis=torch.tensor([1.0, 0.0, 0.0]),
        v_axis=torch.tensor([0.0, 1.0, 0.0]),
        radiance=torch.tensor([15.0, 15.0, 15.0]),
    )

    def area_fn(pts):
        pos, _ = al.sample(1, seed=0)
        pl2 = PointLight(pos.squeeze(0), al.radiance * al.area())
        return pl2.sample(pts)

    save_image(_OUT / "area_light.png", _shade_sphere(area_fn))


def _render_ibl() -> None:
    env = make_synthetic_env_map(64, 128)
    save_image(_OUT / "env_map.png", (env / env.max()).clamp(0, 1))
    depth, normals = raycast_mod.raycast_sphere(
        64, 64, torch.zeros(3), 1.0, torch.tensor([0.0, 0.0, 3.0])
    )
    hit = depth > 0
    rad = diffuse_ibl(env, normals, samples=16, seed=0) / math.pi
    albedo = torch.tensor([0.9, 0.85, 0.8]).expand_as(rad)
    shaded = (rad * albedo).clamp(0, 1)
    bg = sample_env_map(env, _view_dirs_for_bg(depth.shape[0])).clamp(0, 1) * 0.2
    img = torch.where(hit.unsqueeze(-1), shaded, bg)
    save_image(_OUT / "ibl.png", img)


def _view_dirs_for_bg(res: int) -> torch.Tensor:
    _, dirs = raycast_mod.generate_rays(
        res, res, math.radians(45),
        torch.tensor([0.0, 0.0, 3.0]), torch.zeros(3), torch.tensor([0.0, 1.0, 0.0]),
    )
    return dirs


def _render_shadow() -> None:
    sm = render_shadow_map(
        light_pos=torch.tensor([0.0, 0.0, 3.0]),
        sphere_center=torch.zeros(3),
        sphere_radius=1.0,
        resolution=96,
    )
    d = sm.depth.clone()
    d[~torch.isfinite(d)] = 0.0
    d = d / max(d.max().item(), 1e-6)
    save_image(_OUT / "shadow_map.png", d)


def _render_ao() -> None:
    res = 96
    depth, normals = raycast_mod.raycast_sphere(
        res, res, torch.zeros(3), 1.0, torch.tensor([0.0, 0.0, 3.0])
    )
    ao = ssao(depth, normals, samples=16, radius=0.1, seed=0)
    save_image(_OUT / "ao.png", ao)


def _render_gi() -> None:
    spheres = [
        pt_mod.Sphere(torch.tensor([0.0, 0.0, 0.0]), 1.0,
                      torch.tensor([0.8, 0.8, 0.8]), torch.zeros(3)),
        pt_mod.Sphere(torch.tensor([0.0, -1001.0, 0.0]), 1000.0,
                      torch.tensor([0.6, 0.5, 0.4]), torch.zeros(3)),
    ]
    env = make_synthetic_env_map(32, 64)
    img = render_gi(GIScene(spheres=spheres, env=env),
                    width=64, height=64,
                    eye=torch.tensor([2.0, 1.0, 3.0]),
                    samples=4, max_depth=2, seed=0)
    save_image(_OUT / "gi.png", img / img.max().clamp(min=1e-6))


def main() -> None:
    _render_point_dir_area()
    _render_ibl()
    _render_shadow()
    _render_ao()
    _render_gi()
    print("✓ saved chapter 09 outputs")


if __name__ == "__main__":
    main()
