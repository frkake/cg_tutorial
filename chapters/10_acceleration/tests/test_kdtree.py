"""第10章: KD-tree のテスト."""
import torch

from cg_tutorial.loader import load_chapter_module

kd_mod = load_chapter_module("10_acceleration", "pytorch", "kdtree")


def _brute_force(points: torch.Tensor, query: torch.Tensor, radius: float) -> set[int]:
    d = points - query
    mask = (d * d).sum(dim=-1) <= radius * radius
    return set(torch.nonzero(mask, as_tuple=False).flatten().tolist())


def test_kdtree_build_node_count() -> None:
    torch.manual_seed(0)
    pts = torch.rand(50, 3)
    tree = kd_mod.build_kdtree(pts, leaf_size=4)
    assert tree.num_nodes > 1
    assert tree.points.shape == (50, 3)


def test_kdtree_radius_search_matches_brute_force() -> None:
    torch.manual_seed(1)
    pts = torch.rand(120, 3)
    tree = kd_mod.build_kdtree(pts, leaf_size=8)
    q = torch.tensor([0.5, 0.5, 0.5])
    r = 0.25
    got = set(kd_mod.radius_search(tree, q, r))
    expected = _brute_force(pts, q, r)
    assert got == expected


def test_kdtree_radius_small() -> None:
    pts = torch.tensor([[0.0, 0, 0], [1.0, 0, 0], [0.0, 1, 0], [0.0, 0, 1]])
    tree = kd_mod.build_kdtree(pts, leaf_size=1)
    got = set(tree.nodes and kd_mod.radius_search(tree, torch.tensor([0.0, 0, 0]), 0.5))
    assert got == {0}
