"""第04章: 可視性 (depth test / occlusion) テスト.

レイ-球と レイ-平面の最近点選択、および球2個が重なったときに手前側が採用される
ことを検証する.
"""
import torch

from cg_tutorial.loader import load_chapter_module

sphere_mod = load_chapter_module("04_intersection", "pytorch", "sphere")
plane_mod = load_chapter_module("04_intersection", "pytorch", "plane")
raycast_mod = load_chapter_module("04_intersection", "pytorch", "raycast")


def _closest(ts: list[torch.Tensor], hits: list[torch.Tensor]) -> tuple[torch.Tensor, torch.Tensor]:
    """複数オブジェクトの交差 (t, hit) から最近点を選ぶ."""
    stacked_t = torch.stack(ts, dim=0)
    stacked_h = torch.stack(hits, dim=0)
    masked = torch.where(stacked_h, stacked_t, torch.full_like(stacked_t, float("inf")))
    min_t, _ = masked.min(dim=0)
    any_hit = stacked_h.any(dim=0)
    return min_t, any_hit


def test_depth_test_selects_front_sphere() -> None:
    """同一レイ上に 2 つの球 — 手前側 (z=2) が選ばれること."""
    o = torch.tensor([[0.0, 0.0, 5.0]])
    d = torch.tensor([[0.0, 0.0, -1.0]])
    t0, h0 = sphere_mod.intersect_sphere(o, d, torch.tensor([0.0, 0.0, 2.0]), 0.5)
    t1, h1 = sphere_mod.intersect_sphere(o, d, torch.tensor([0.0, 0.0, 0.0]), 0.5)
    t, h = _closest([t0, t1], [h0, h1])
    assert h.item()
    assert torch.allclose(t, torch.tensor([2.5]), atol=1e-5)


def test_occlusion_behind_sphere_not_visible() -> None:
    """手前の球に遮蔽されたとき、後ろの平面は可視判定に入らないこと."""
    o = torch.tensor([[0.0, 0.0, 5.0]])
    d = torch.tensor([[0.0, 0.0, -1.0]])
    t_sphere, h_sphere = sphere_mod.intersect_sphere(o, d, torch.zeros(3), 1.0)  # t = 4
    t_plane, h_plane = plane_mod.intersect_plane(
        o, d, torch.tensor([0.0, 0.0, -2.0]), torch.tensor([0.0, 0.0, 1.0])
    )  # t = 7
    t, _ = _closest([t_sphere, t_plane], [h_sphere, h_plane])
    # 球 (t=4) が平面 (t=7) より手前 — 可視点は球側
    assert torch.allclose(t, torch.tensor([4.0]), atol=1e-5)
    # 平面自体は当たっているが遮蔽されているため、最近点とは一致しない
    assert h_plane.item()
    assert not torch.allclose(t, t_plane)


def test_raycast_sphere_depth_only_inside_silhouette() -> None:
    """raycast_sphere の depth は球のシルエット内でのみ > 0 になること."""
    depth, normal = raycast_mod.raycast_sphere(
        32, 32, torch.zeros(3), 1.0, torch.tensor([0.0, 0.0, 5.0])
    )
    assert (depth >= 0).all()
    # ヒット画素では法線が単位ベクトル、miss 画素ではゼロ
    hit_mask = depth > 0
    if hit_mask.any():
        nrm = normal[hit_mask]
        lens = nrm.norm(dim=-1)
        assert torch.allclose(lens, torch.ones_like(lens), atol=1e-4)
    miss = normal[~hit_mask]
    assert torch.allclose(miss, torch.zeros_like(miss))
