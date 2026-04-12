"""第05章: 統合レンダラ (PyTorch 版).

頂点変換 → ラスタライズ → (任意で) テクスチャサンプリングをつなぐ.
メッシュと Camera を入力に画像と深度を返す、教材用の最小パイプライン.

完全なコード: chapters/05_rasterization/pytorch/render.py
"""
from __future__ import annotations

from dataclasses import dataclass

import torch

from cg_tutorial.loader import load_chapter_module

_rz = load_chapter_module("05_rasterization", "pytorch", "rasterizer")
_tex = load_chapter_module("05_rasterization", "pytorch", "texture")
_interp = load_chapter_module("05_rasterization", "pytorch", "interpolation")


@dataclass
class RenderResult:
    color: torch.Tensor  # (H, W, 3)
    depth: torch.Tensor  # (H, W)


def render_mesh_flat(
    vertices: torch.Tensor,  # (V, 3)
    faces: torch.Tensor,  # (F, 3) int64
    camera,  # cg_tutorial の Camera 互換: project_points(verts)
) -> RenderResult:
    """フラットシェーディング: 面法線 0.5*n+0.5 をそのまま色に."""
    pix, z = camera.project_points(vertices)  # (V, 2), (V,)
    tris_2d = pix[faces]  # (F, 3, 2)
    tris_z = z[faces]

    fv = vertices[faces]  # (F, 3, 3)
    e1 = fv[:, 1] - fv[:, 0]
    e2 = fv[:, 2] - fv[:, 0]
    n = torch.cross(e1, e2, dim=-1)
    n = n / n.norm(dim=-1, keepdim=True).clamp_min(1e-12)
    base = n * 0.5 + 0.5  # (F, 3)
    tris_color = base.unsqueeze(1).expand(-1, 3, -1).contiguous()

    img, depth = _rz.rasterize(tris_2d, tris_z, tris_color, camera.width, camera.height)
    return RenderResult(color=img, depth=depth)


def render_mesh_textured(
    vertices: torch.Tensor,  # (V, 3)
    faces: torch.Tensor,  # (F, 3)
    uvs: torch.Tensor,  # (V, 2)
    texture: torch.Tensor,  # (TH, TW, 3)
    camera,
) -> RenderResult:
    """テクスチャ付きレンダ. 画素毎に UV を重心座標で補間して bilinear サンプリング.

    手組み全画素ループなので遅いが、教材用として挙動が追いやすい実装を優先.
    """
    pix, z = camera.project_points(vertices)  # (V, 2), (V,)
    H, W = camera.height, camera.width
    color = torch.zeros(H, W, 3, dtype=torch.float32)
    depth = torch.full((H, W), float("inf"), dtype=torch.float32)

    ys = torch.arange(H, dtype=torch.float32) + 0.5
    xs = torch.arange(W, dtype=torch.float32) + 0.5
    yy, xx = torch.meshgrid(ys, xs, indexing="ij")
    pixel = torch.stack([xx, yy], dim=-1)  # (H, W, 2)

    for i in range(faces.shape[0]):
        idx = faces[i]
        tri2d = pix[idx]  # (3, 2)
        tri_z = z[idx]  # (3,)
        tri_uv = uvs[idx]  # (3, 2)
        bary = _interp.barycentric(tri2d, pixel)  # (H, W, 3)
        inside = (bary >= 0).all(dim=-1)
        if not inside.any():
            continue
        zpix = (bary * tri_z).sum(dim=-1)
        uv_pix = bary @ tri_uv  # (H, W, 2) — 簡略: 透視補正なし (教材: 分離ノートで扱う)
        sampled = _tex.sample_bilinear(texture, uv_pix)
        closer = inside & (zpix < depth)
        depth = torch.where(closer, zpix, depth)
        color = torch.where(closer.unsqueeze(-1), sampled, color)
    return RenderResult(color=color, depth=depth)
