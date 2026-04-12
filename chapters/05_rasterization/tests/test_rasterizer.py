"""第05章: ラスタライザのテスト."""
import torch

from cg_tutorial.loader import load_chapter_module

r = load_chapter_module("05_rasterization", "pytorch", "rasterizer")


def test_edge_function_sign() -> None:
    a = torch.tensor([0.0, 0.0])
    b = torch.tensor([1.0, 0.0])
    c = torch.tensor([0.0, 1.0])
    assert r.edge_function(a, b, c).item() > 0  # CCW


def test_rasterize_single_triangle_covers_center() -> None:
    tris = torch.tensor([[[2.0, 2.0], [14.0, 2.0], [8.0, 14.0]]])
    depth = torch.zeros(1, 3)
    color = torch.tensor([[[1.0, 0.0, 0.0]] * 3])
    img, z = r.rasterize(tris, depth, color, width=16, height=16)
    # 中央付近 (8, 8) は三角形内部
    assert img[8, 8, 0].item() > 0.9
    # 角の (0, 0) は外
    assert img[0, 0, 0].item() < 0.1


def test_depth_buffer_keeps_closer() -> None:
    tris = torch.tensor(
        [
            [[2.0, 2.0], [30.0, 2.0], [16.0, 30.0]],  # back
            [[2.0, 2.0], [30.0, 2.0], [16.0, 30.0]],  # front (same shape, different z)
        ]
    )
    depth = torch.tensor([[1.0, 1.0, 1.0], [0.0, 0.0, 0.0]])
    color = torch.tensor([[[1.0, 0.0, 0.0]] * 3, [[0.0, 1.0, 0.0]] * 3])
    img, z = r.rasterize(tris, depth, color, 32, 32)
    assert img[16, 16, 1].item() > 0.9  # 前 (緑) が残る
