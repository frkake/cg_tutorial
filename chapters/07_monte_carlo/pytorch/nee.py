"""第07章: Next Event Estimation (直接光サンプリング) (PyTorch 版).

BRDF サンプリング (半球を一様/余弦でサンプル) では、点光源や小さな光源を
ほとんど外してしまい分散が大きくなる。NEE は各バウンスで光源そのものを
明示的にサンプルして直接光寄与を評価する。

- ``sample_sphere_light``: 球光源の表面を一様にサンプル (solid angle 換算は外で行う)
- ``estimate_direct``: 点 ``x`` で光源を N 本サンプルし直接光寄与の期待値を返す
  (遮蔽は NEE 内で評価; ここではシーンが球の集合であることを仮定する)

完全なコード: chapters/07_monte_carlo/pytorch/nee.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from cg_tutorial.loader import load_chapter_module

sphere_mod = load_chapter_module("04_intersection", "pytorch", "sphere")


def sample_sphere_light(
    center: torch.Tensor, radius: float, n: int, seed: int = 0
) -> tuple[torch.Tensor, torch.Tensor]:
    """球表面から一様サンプル. 戻り値 (points (N, 3), normals (N, 3))."""
    g = torch.Generator().manual_seed(seed)
    u1 = torch.rand(n, generator=g)
    u2 = torch.rand(n, generator=g)
    z = 1.0 - 2.0 * u1
    r = torch.sqrt((1.0 - z * z).clamp_min(0.0))
    phi = 2.0 * math.pi * u2
    normals = torch.stack([r * torch.cos(phi), r * torch.sin(phi), z], dim=-1)
    points = center + radius * normals
    return points, normals


def _occluded(
    origin: torch.Tensor,
    direction: torch.Tensor,
    max_t: torch.Tensor,
    spheres: list,
    skip_index: int,
) -> torch.Tensor:
    """origin → direction 方向に max_t 以内で遮蔽があるか (N,) bool."""
    shape = origin.shape[:-1]
    blocked = torch.zeros(shape, dtype=torch.bool)
    for i, s in enumerate(spheres):
        if i == skip_index:
            continue
        t, hit = sphere_mod.intersect_sphere(origin, direction, s.center, s.radius)
        blocked = blocked | (hit & (t < max_t - 1e-3) & (t > 1e-3))
    return blocked


def estimate_direct(
    point: torch.Tensor,
    normal: torch.Tensor,
    spheres: list,
    light_index: int,
    n_samples: int = 16,
    seed: int = 0,
) -> torch.Tensor:
    """点 ``point`` 法線 ``normal`` における光源 ``light_index`` の直接光寄与.

    Lambert BRDF (albedo=1/π を外で乗じる前提で emission のみ蓄積).
    戻り値: (3,) の推定値.
    """
    light = spheres[light_index]
    light_pts, light_nrm = sample_sphere_light(light.center, light.radius, n_samples, seed=seed)
    # 面積光源の pdf: 1 / (4π r²)
    area = 4.0 * math.pi * light.radius * light.radius
    pdf_area = 1.0 / area

    to_light = light_pts - point.unsqueeze(0)
    dist2 = (to_light * to_light).sum(-1)
    dist = dist2.sqrt().clamp_min(1e-6)
    wi = to_light / dist.unsqueeze(-1)

    cos_surf = (normal.unsqueeze(0) * wi).sum(-1).clamp_min(0.0)
    cos_light = (-wi * light_nrm).sum(-1).clamp_min(0.0)

    # ray: point + ε·normal → wi, max_t = dist
    origin = (point + normal * 1e-3).expand(n_samples, 3).contiguous()
    blocked = _occluded(origin, wi, dist, spheres, skip_index=light_index)
    visible = (~blocked).float()

    # geometry term G = cosθ_s * cosθ_l / dist²
    geom = cos_surf * cos_light / dist2.clamp_min(1e-6)
    # Lambert BRDF = 1/π (albedo は呼び出し側で掛ける)
    brdf = 1.0 / math.pi
    contrib = brdf * light.emission.unsqueeze(0) * geom.unsqueeze(-1) * visible.unsqueeze(-1)
    estimate = (contrib / pdf_area).mean(dim=0)
    return estimate
