"""第09章: シャドウのテスト."""
import torch

from cg_tutorial.loader import load_chapter_module

shadow_map = load_chapter_module("09_lighting", "pytorch", "shadow_map")


def test_shadow_map_depth_range() -> None:
    light_pos = torch.tensor([0.0, 0.0, 3.0])
    sm = shadow_map.render_shadow_map(
        light_pos=light_pos,
        sphere_center=torch.zeros(3),
        sphere_radius=1.0,
        resolution=32,
    )
    assert sm.depth.shape == (32, 32)
    finite = sm.depth[torch.isfinite(sm.depth)]
    assert (finite > 0).all()
    # 球 (半径1) までの距離は 2.0 付近から開始
    assert finite.min().item() > 1.5


def test_shadow_map_self_shadow_behind_sphere() -> None:
    light_pos = torch.tensor([0.0, 0.0, 3.0])
    sm = shadow_map.render_shadow_map(
        light_pos=light_pos,
        sphere_center=torch.zeros(3),
        sphere_radius=1.0,
        resolution=32,
    )
    # 球の裏側 (光源から見て遠い側) は影
    behind = torch.tensor([[0.0, 0.0, -1.5]])
    assert shadow_map.in_shadow(sm, behind).item()
    # 光源のすぐ近くは影ではない
    near_light = torch.tensor([[0.0, 0.0, 2.8]])
    assert not shadow_map.in_shadow(sm, near_light).item()
