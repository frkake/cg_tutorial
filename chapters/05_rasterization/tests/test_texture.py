"""第05章: テクスチャサンプリングと UV 補間のテスト."""
import torch

from cg_tutorial.loader import load_chapter_module

tex_mod = load_chapter_module("05_rasterization", "pytorch", "texture")
interp_mod = load_chapter_module("05_rasterization", "pytorch", "interpolation")


def _make_checker(size: int = 8) -> torch.Tensor:
    xs = torch.arange(size)
    ys = torch.arange(size)
    yy, xx = torch.meshgrid(ys, xs, indexing="ij")
    v = ((xx + yy) % 2).float()
    return v.unsqueeze(-1).expand(size, size, 3).contiguous()


def test_sample_nearest_corners() -> None:
    tex = _make_checker(4)
    # UV (0, 1) は画像の左上 (0, 0). (1, 0) は右下.
    c_tl = tex_mod.sample_nearest(tex, torch.tensor([0.0, 1.0]))
    c_br = tex_mod.sample_nearest(tex, torch.tensor([1.0, 0.0]))
    assert c_tl.shape == (3,)
    assert c_br.shape == (3,)


def test_sample_bilinear_center_average() -> None:
    # 2x2 市松: 中心 (0.5, 0.5) は 0.5 平均になるはず
    tex = torch.tensor(
        [[[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]], [[1.0, 1.0, 1.0], [0.0, 0.0, 0.0]]],
        dtype=torch.float32,
    )
    v = tex_mod.sample_bilinear(tex, torch.tensor([0.5, 0.5]))
    assert abs(v[0].item() - 0.5) < 1e-5


def test_barycentric_inside_and_outside() -> None:
    tri = torch.tensor([[0.0, 0.0], [10.0, 0.0], [0.0, 10.0]])
    inside = torch.tensor([2.0, 2.0])
    outside = torch.tensor([8.0, 8.0])
    bi = interp_mod.barycentric(tri, inside)
    bo = interp_mod.barycentric(tri, outside)
    assert (bi >= 0).all()
    assert not (bo >= 0).all()


def test_uv_interpolation_matches_linear() -> None:
    tri = torch.tensor([[0.0, 0.0], [10.0, 0.0], [0.0, 10.0]])
    uvs = torch.tensor([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]])
    # 重心座標 (0.5, 0.5, 0) の点 = (5, 0) では UV = (0.5, 0)
    bary = interp_mod.barycentric(tri, torch.tensor([5.0, 0.0]))
    uv = interp_mod.interpolate(bary, uvs)
    assert abs(uv[0].item() - 0.5) < 1e-5
    assert abs(uv[1].item()) < 1e-5


def test_perspective_correct_degenerates_to_linear_when_w_equal() -> None:
    tri = torch.tensor([[0.0, 0.0], [10.0, 0.0], [0.0, 10.0]])
    attrs = torch.tensor([[0.0], [1.0], [0.0]])
    bary = interp_mod.barycentric(tri, torch.tensor([5.0, 0.0]))
    lin = interp_mod.interpolate(bary, attrs)
    persp = interp_mod.interpolate_perspective(bary, attrs, torch.ones(3))
    assert abs(lin.item() - persp.item()) < 1e-5


def test_mipmap_levels_halve() -> None:
    tex = _make_checker(8)
    mips = tex_mod.build_mipmap(tex, levels=3)
    assert mips[0].shape[0] == 8
    assert mips[1].shape[0] == 4
    assert mips[2].shape[0] == 2
