"""第04章: 交差判定テスト."""
import torch

from cg_tutorial.loader import load_chapter_module

ray_mod = load_chapter_module("04_intersection", "pytorch", "ray")
sphere_mod = load_chapter_module("04_intersection", "pytorch", "sphere")
plane_mod = load_chapter_module("04_intersection", "pytorch", "plane")
tri_mod = load_chapter_module("04_intersection", "pytorch", "triangle")


def test_ray_at() -> None:
    r = ray_mod.Rays(torch.zeros(3), torch.tensor([1.0, 0.0, 0.0]))
    p = r.at(torch.tensor(2.5))
    assert torch.allclose(p, torch.tensor([2.5, 0.0, 0.0]))


def test_sphere_hit_center() -> None:
    o = torch.tensor([[0.0, 0.0, 5.0]])
    d = torch.tensor([[0.0, 0.0, -1.0]])
    t, hit = sphere_mod.intersect_sphere(o, d, torch.zeros(3), 1.0)
    assert hit.item()
    assert torch.allclose(t, torch.tensor([4.0]), atol=1e-5)


def test_sphere_miss() -> None:
    o = torch.tensor([[5.0, 5.0, 5.0]])
    d = torch.tensor([[0.0, 0.0, -1.0]])
    _, hit = sphere_mod.intersect_sphere(o, d, torch.zeros(3), 1.0)
    assert not hit.item()


def test_plane_hit() -> None:
    o = torch.tensor([[0.0, 2.0, 0.0]])
    d = torch.tensor([[0.0, -1.0, 0.0]])
    t, hit = plane_mod.intersect_plane(o, d, torch.zeros(3), torch.tensor([0.0, 1.0, 0.0]))
    assert hit.item() and torch.allclose(t, torch.tensor([2.0]))


def test_plane_parallel_miss() -> None:
    o = torch.tensor([[0.0, 2.0, 0.0]])
    d = torch.tensor([[1.0, 0.0, 0.0]])
    _, hit = plane_mod.intersect_plane(o, d, torch.zeros(3), torch.tensor([0.0, 1.0, 0.0]))
    assert not hit.item()


def test_triangle_hit_center() -> None:
    o = torch.tensor([[0.25, 0.25, 1.0]])
    d = torch.tensor([[0.0, 0.0, -1.0]])
    v0 = torch.tensor([0.0, 0.0, 0.0])
    v1 = torch.tensor([1.0, 0.0, 0.0])
    v2 = torch.tensor([0.0, 1.0, 0.0])
    t, bary, hit = tri_mod.intersect_triangle(o, d, v0, v1, v2)
    assert hit.item()
    assert torch.allclose(t, torch.tensor([1.0]), atol=1e-5)


def test_triangle_miss_outside() -> None:
    o = torch.tensor([[0.9, 0.9, 1.0]])
    d = torch.tensor([[0.0, 0.0, -1.0]])
    v0 = torch.tensor([0.0, 0.0, 0.0])
    v1 = torch.tensor([1.0, 0.0, 0.0])
    v2 = torch.tensor([0.0, 1.0, 0.0])
    _, _, hit = tri_mod.intersect_triangle(o, d, v0, v1, v2)
    assert not hit.item()


def test_barycentric_interpolation() -> None:
    a0 = torch.tensor([1.0, 0.0, 0.0])
    a1 = torch.tensor([0.0, 1.0, 0.0])
    a2 = torch.tensor([0.0, 0.0, 1.0])
    bary = torch.tensor([0.2, 0.3])  # w=0.5
    out = tri_mod.interpolate_barycentric(bary, a0, a1, a2)
    assert torch.allclose(out, torch.tensor([0.5, 0.2, 0.3]))
