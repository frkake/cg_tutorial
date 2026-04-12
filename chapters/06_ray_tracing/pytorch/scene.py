"""第06章: シーン定義 (PyTorch 版).

複数オブジェクトと光源をまとめた軽量コンテナと、教材用の 3 プリセット:
- ``mirror_sphere_scene``: 鏡面球 1 つ + 着色球 + 地面
- ``glass_sphere_scene``:  ガラス球 + 着色球 + 地面
- ``shadowed_scene``:      拡散球 3 つ + 地面 (影が目立つ配置)

完全なコード: chapters/06_ray_tracing/pytorch/scene.py
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

import torch

from cg_tutorial.loader import load_chapter_module

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

whitted = load_chapter_module("06_ray_tracing", "pytorch", "whitted")

SphereObj = whitted.SphereObj
PointLight = whitted.PointLight


@dataclass
class Scene:
    """球リスト + 単一点光源 + 背景色をまとめた最小シーン."""

    spheres: list[SphereObj]
    light: PointLight
    background: tuple[float, float, float] = (0.05, 0.05, 0.1)
    # 屈折率 (球インデックスごと, 0.0 = 屈折なし)
    iors: list[float] = field(default_factory=list)


def _ground() -> SphereObj:
    return SphereObj(
        center=torch.tensor([0.0, -101.0, 0.0]),
        radius=100.0,
        color=torch.tensor([0.6, 0.6, 0.6]),
        reflectivity=0.1,
    )


def mirror_sphere_scene() -> Scene:
    """中央に鏡面球、左右に色球、下に地面."""
    spheres = [
        SphereObj(torch.tensor([0.0, 0.0, 0.0]), 1.0, torch.tensor([0.9, 0.9, 0.9]), reflectivity=0.9),
        SphereObj(torch.tensor([-1.6, -0.2, 0.8]), 0.6, torch.tensor([0.9, 0.2, 0.2]), reflectivity=0.0),
        SphereObj(torch.tensor([1.5, 0.1, 0.5]), 0.7, torch.tensor([0.2, 0.6, 0.9]), reflectivity=0.0),
        _ground(),
    ]
    light = PointLight(torch.tensor([4.0, 6.0, 5.0]), torch.tensor([1.0, 1.0, 1.0]))
    return Scene(spheres=spheres, light=light, iors=[0.0] * len(spheres))


def glass_sphere_scene() -> Scene:
    """中央にガラス球 (屈折率 1.5) + 背景に着色球 + 地面."""
    spheres = [
        SphereObj(torch.tensor([0.0, 0.0, 0.0]), 1.0, torch.tensor([0.95, 0.95, 1.0]), reflectivity=0.1),
        SphereObj(torch.tensor([0.0, 0.0, -2.5]), 0.9, torch.tensor([0.9, 0.4, 0.2]), reflectivity=0.0),
        SphereObj(torch.tensor([-2.0, 0.0, -1.0]), 0.6, torch.tensor([0.2, 0.9, 0.4]), reflectivity=0.0),
        _ground(),
    ]
    light = PointLight(torch.tensor([5.0, 6.0, 5.0]), torch.tensor([1.0, 1.0, 1.0]))
    iors = [1.5, 0.0, 0.0, 0.0]
    return Scene(spheres=spheres, light=light, iors=iors)


def shadowed_scene() -> Scene:
    """拡散球 3 つ + 地面. 影の重なりを確認するための配置."""
    spheres = [
        SphereObj(torch.tensor([-1.0, 0.0, 0.0]), 0.8, torch.tensor([0.9, 0.3, 0.3]), reflectivity=0.0),
        SphereObj(torch.tensor([1.0, 0.0, 0.0]), 0.8, torch.tensor([0.3, 0.9, 0.3]), reflectivity=0.0),
        SphereObj(torch.tensor([0.0, 0.0, -1.5]), 0.8, torch.tensor([0.3, 0.3, 0.9]), reflectivity=0.0),
        _ground(),
    ]
    light = PointLight(torch.tensor([3.0, 5.0, 4.0]), torch.tensor([1.0, 1.0, 1.0]))
    return Scene(spheres=spheres, light=light, iors=[0.0] * len(spheres))
