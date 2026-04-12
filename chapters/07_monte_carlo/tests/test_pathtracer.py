"""第07章: パストレーサー関連のテスト.

- 白色拡散球 + 白色背景光: エネルギー保存（出力 ≤ 入力）
- Cornell Box: 左右の壁色が反映されるか
- NEE と MIS の pdf/重み関数の基本性質
"""
import math

import torch

from cg_tutorial.loader import load_chapter_module

pathtracer = load_chapter_module("07_monte_carlo", "pytorch", "pathtracer")
nee = load_chapter_module("07_monte_carlo", "pytorch", "nee")
mis = load_chapter_module("07_monte_carlo", "pytorch", "mis")


def _white_scene():
    Sphere = pathtracer.Sphere
    return [
        Sphere(
            torch.tensor([0.0, 5.0, 0.0]),
            1.0,
            torch.zeros(3),
            emission=torch.tensor([2.0, 2.0, 2.0]),
        ),
        Sphere(
            torch.tensor([0.0, -101.0, 0.0]),
            100.0,
            torch.tensor([0.9, 0.9, 0.9]),
            emission=torch.zeros(3),
        ),
    ]


def test_energy_conservation_white_diffuse() -> None:
    spheres = _white_scene()
    img = pathtracer.render(
        16, 16, spheres, eye=torch.tensor([0.0, 0.5, 4.0]), samples=4, max_depth=3, seed=0
    )
    assert torch.isfinite(img).all()
    # 拡散反射は光源輝度 (2) を超えないはず
    assert img.max().item() < 2.5


def test_cornell_walls_affect_color() -> None:
    Sphere = pathtracer.Sphere
    spheres = [
        Sphere(
            torch.tensor([0.0, 5.0, 0.0]),
            1.2,
            torch.zeros(3),
            emission=torch.tensor([5.0, 5.0, 5.0]),
        ),
        Sphere(
            torch.tensor([0.0, -101.0, 0.0]),
            100.0,
            torch.tensor([0.7, 0.7, 0.7]),
            emission=torch.zeros(3),
        ),
        Sphere(
            torch.tensor([-102.0, 0.0, 0.0]),
            100.0,
            torch.tensor([0.9, 0.1, 0.1]),
            emission=torch.zeros(3),
        ),
        Sphere(
            torch.tensor([102.0, 0.0, 0.0]),
            100.0,
            torch.tensor([0.1, 0.9, 0.1]),
            emission=torch.zeros(3),
        ),
        Sphere(
            torch.tensor([0.0, 0.0, -102.0]),
            100.0,
            torch.tensor([0.7, 0.7, 0.7]),
            emission=torch.zeros(3),
        ),
    ]
    img = pathtracer.render(
        32, 32, spheres, eye=torch.tensor([0.0, 0.0, 4.0]), samples=8, max_depth=4, seed=1
    )
    left = img[:, :4, :].mean(dim=(0, 1))
    right = img[:, -4:, :].mean(dim=(0, 1))
    # 左側は赤が強く、右側は緑が強い
    assert left[0] > left[1]
    assert right[1] > right[0]


def test_nee_direct_light_positive() -> None:
    Sphere = pathtracer.Sphere
    light = Sphere(
        torch.tensor([0.0, 3.0, 0.0]),
        0.5,
        torch.zeros(3),
        emission=torch.tensor([10.0, 10.0, 10.0]),
    )
    floor = Sphere(
        torch.tensor([0.0, -101.0, 0.0]),
        100.0,
        torch.tensor([0.8, 0.8, 0.8]),
        emission=torch.zeros(3),
    )
    spheres = [light, floor]
    point = torch.tensor([0.0, 0.0, 0.0])
    normal = torch.tensor([0.0, 1.0, 0.0])
    estimate = nee.estimate_direct(point, normal, spheres, light_index=0, n_samples=64, seed=0)
    assert (estimate >= 0).all()
    assert estimate.sum().item() > 0.0


def test_mis_power_heuristic_properties() -> None:
    w_a = mis.power_heuristic(torch.tensor(1.0), torch.tensor(1.0))
    w_b = mis.power_heuristic(torch.tensor(1.0), torch.tensor(0.0))
    assert math.isclose(w_a.item(), 0.5, abs_tol=1e-6)
    assert math.isclose(w_b.item(), 1.0, abs_tol=1e-6)
    # 重みの和 <= 1
    pa = torch.tensor([1.0, 2.0, 3.0])
    pb = torch.tensor([2.0, 1.0, 0.5])
    s = mis.power_heuristic(pa, pb) + mis.power_heuristic(pb, pa)
    assert torch.allclose(s, torch.ones_like(s), atol=1e-6)


def test_mis_balance_heuristic() -> None:
    w = mis.balance_heuristic(torch.tensor(2.0), torch.tensor(3.0))
    assert math.isclose(w.item(), 2.0 / 5.0, abs_tol=1e-6)
