"""第06章: レイトレーサのテスト."""
import math

import torch

from cg_tutorial.loader import load_chapter_module

whitted = load_chapter_module("06_ray_tracing", "pytorch", "whitted")
reflection = load_chapter_module("06_ray_tracing", "pytorch", "reflection")
refraction = load_chapter_module("06_ray_tracing", "pytorch", "refraction")
shadow_mod = load_chapter_module("06_ray_tracing", "pytorch", "shadow")
raycaster = load_chapter_module("06_ray_tracing", "pytorch", "raycaster")
scene_mod = load_chapter_module("06_ray_tracing", "pytorch", "scene")


def test_closest_hit_picks_nearer_sphere() -> None:
    spheres = [
        whitted.SphereObj(torch.tensor([0.0, 0.0, 0.0]), 1.0, torch.tensor([1.0, 0.0, 0.0])),
        whitted.SphereObj(torch.tensor([0.0, 0.0, -5.0]), 1.0, torch.tensor([0.0, 1.0, 0.0])),
    ]
    o = torch.tensor([[0.0, 0.0, 3.0]])
    d = torch.tensor([[0.0, 0.0, -1.0]])
    idx, t = whitted.closest_hit(o, d, spheres)
    assert idx.item() == 0  # 近い球 = index 0


def test_render_produces_image() -> None:
    spheres = [
        whitted.SphereObj(torch.tensor([0.0, 0.0, 0.0]), 1.0, torch.tensor([1.0, 0.0, 0.0]))
    ]
    light = whitted.PointLight(torch.tensor([3.0, 3.0, 3.0]), torch.tensor([1.0, 1.0, 1.0]))
    img = whitted.render(32, 32, spheres, light, eye=torch.tensor([0.0, 0.0, 3.0]), depth=2)
    assert img.shape == (32, 32, 3)
    # 赤いサンプルが見える
    assert img[..., 0].max().item() > 0.3


def test_reflection_direction_follows_law() -> None:
    # 真下向きのレイが水平な床 (n=+y) に当たったら真上に反射
    d = torch.tensor([[0.0, -1.0, 0.0]])
    n = torch.tensor([[0.0, 1.0, 0.0]])
    r = reflection.reflect(d, n)
    assert torch.allclose(r, torch.tensor([[0.0, 1.0, 0.0]]), atol=1e-6)


def test_reflection_preserves_length() -> None:
    d = torch.tensor([[0.3, -0.7, -0.5]])
    d = d / d.norm()
    n = torch.tensor([[0.1, 0.9, 0.2]])
    n = n / n.norm()
    r = reflection.reflect(d, n)
    assert abs(r.norm().item() - 1.0) < 1e-5


def test_refraction_snell_normal_incidence() -> None:
    # 真上から入射 (d=-y) → 真下 (法線: n=+y, ior=1.5) に屈折. 方向は変わらず.
    d = torch.tensor([[0.0, -1.0, 0.0]])
    n = torch.tensor([[0.0, 1.0, 0.0]])
    refr, valid = refraction.refract(d, n, ior=1.5)
    assert bool(valid.item()) is True
    assert torch.allclose(refr, torch.tensor([[0.0, -1.0, 0.0]]), atol=1e-6)


def test_refraction_snell_angle() -> None:
    # 30deg 入射, ior=1.5 → sinθt = sin30 / 1.5 = 1/3
    theta_i = math.radians(30.0)
    d = torch.tensor([[math.sin(theta_i), -math.cos(theta_i), 0.0]])
    n = torch.tensor([[0.0, 1.0, 0.0]])
    refr, valid = refraction.refract(d, n, ior=1.5)
    assert bool(valid.item()) is True
    # refr の xy 成分から θt を取得
    sin_t = refr[0, 0].item()
    assert abs(sin_t - (math.sin(theta_i) / 1.5)) < 1e-5


def test_refraction_total_internal_reflection() -> None:
    # 内側 → 外側, 入射角 > 臨界角で全反射. ior=1.5, critical=asin(1/1.5)~41.8deg
    theta_i = math.radians(60.0)
    # 内側から出る場合: 法線が上向きで direction は +y 成分を持つ (外向き)
    d = torch.tensor([[math.sin(theta_i), math.cos(theta_i), 0.0]])
    n = torch.tensor([[0.0, 1.0, 0.0]])
    _, valid = refraction.refract(d, n, ior=1.5)
    assert bool(valid.item()) is False


def test_shadow_detects_occluder() -> None:
    # 球 A (遮蔽) が球 B のヒット点と光源の間にある設定
    blocker = whitted.SphereObj(torch.tensor([0.0, 1.5, 0.0]), 0.5, torch.tensor([1.0, 1.0, 1.0]))
    target = whitted.SphereObj(torch.tensor([0.0, 0.0, 0.0]), 1.0, torch.tensor([1.0, 0.0, 0.0]))
    spheres = [blocker, target]
    hit_points = torch.tensor([[0.0, 1.0, 0.0]])  # target の上端
    normals = torch.tensor([[0.0, 1.0, 0.0]])
    light_pos = torch.tensor([0.0, 5.0, 0.0])

    def closest(o: torch.Tensor, d: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        return whitted.closest_hit(o, d, spheres)

    assert bool(shadow_mod.in_shadow(hit_points, normals, light_pos, closest).item()) is True


def test_shadow_open_path() -> None:
    # 光源までの経路に遮蔽がない場合
    target = whitted.SphereObj(torch.tensor([0.0, 0.0, 0.0]), 1.0, torch.tensor([1.0, 0.0, 0.0]))
    spheres = [target]
    hit_points = torch.tensor([[0.0, 1.0, 0.0]])
    normals = torch.tensor([[0.0, 1.0, 0.0]])
    light_pos = torch.tensor([0.0, 5.0, 0.0])

    def closest(o: torch.Tensor, d: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        return whitted.closest_hit(o, d, spheres)

    assert bool(shadow_mod.in_shadow(hit_points, normals, light_pos, closest).item()) is False


def test_trace_depth_limit_stops_recursion() -> None:
    # depth=0 を指定したら trace は黒を返すだけ (再帰しない)
    spheres = [whitted.SphereObj(torch.tensor([0.0, 0.0, 0.0]), 1.0, torch.tensor([1.0, 0.0, 0.0]))]
    light = whitted.PointLight(torch.tensor([3.0, 3.0, 3.0]), torch.tensor([1.0, 1.0, 1.0]))
    origins = torch.tensor([[[0.0, 0.0, 3.0]]])
    dirs = torch.tensor([[[0.0, 0.0, -1.0]]])
    out0 = whitted.trace(origins, dirs, spheres, light, depth=0)
    assert out0.abs().max().item() == 0.0
    out2 = whitted.trace(origins, dirs, spheres, light, depth=2)
    assert out2.abs().max().item() > 0.0


def test_raycaster_primary_hit_produces_color() -> None:
    scene = scene_mod.mirror_sphere_scene()
    out = raycaster.cast(16, 16, scene.spheres, eye=torch.tensor([0.0, 2.0, 5.0]))
    assert out["color"].shape == (16, 16, 3)
    assert out["hit"].any().item() is True


def test_scene_presets_construct() -> None:
    for fn in (scene_mod.mirror_sphere_scene, scene_mod.glass_sphere_scene, scene_mod.shadowed_scene):
        s = fn()
        assert len(s.spheres) >= 3
        assert s.light is not None
