"""第10章: AABB / BVH のテスト."""
import torch

from cg_tutorial.loader import load_chapter_module

aabb_mod = load_chapter_module("10_acceleration", "pytorch", "aabb")
bvh_mod = load_chapter_module("10_acceleration", "pytorch", "bvh")


def test_aabb_union() -> None:
    a = aabb_mod.AABB(torch.tensor([0.0, 0, 0]), torch.tensor([1.0, 1, 1]))
    b = aabb_mod.AABB(torch.tensor([-1.0, 0, 0]), torch.tensor([0.5, 2, 1]))
    u = a.union(b)
    assert torch.allclose(u.lo, torch.tensor([-1.0, 0, 0]))
    assert torch.allclose(u.hi, torch.tensor([1.0, 2, 1]))


def test_ray_aabb_hit() -> None:
    a = aabb_mod.AABB(torch.tensor([-1.0, -1, -1]), torch.tensor([1.0, 1, 1]))
    o = torch.tensor([[0.0, 0, 5]])
    d = torch.tensor([[0.0, 0, -1]])
    _, hit = aabb_mod.ray_aabb(o, d, a)
    assert hit.item()


def test_bvh_build() -> None:
    torch.manual_seed(0)
    pts = torch.rand(50, 3)
    bvh = bvh_mod.build_bvh(pts, leaf_size=4)
    assert bvh.num_nodes > 1


def test_bvh_traverse_covers_hit() -> None:
    pts = torch.tensor([[0.0, 0, 0], [5.0, 0, 0], [10.0, 0, 0]])
    bvh = bvh_mod.build_bvh(pts, leaf_size=1)
    # 原点から +X 方向へのレイは全ての点を候補に含む
    cands = bvh_mod.traverse_bvh(bvh, torch.tensor([-1.0, 0, 0]), torch.tensor([1.0, 0, 0]))
    assert len(cands) >= 1
