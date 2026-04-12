"""第05章: 頂点変換パイプライン (PyTorch 版).

モデル → ワールド → カメラ → クリップ → NDC → スクリーンの各段階を
分けて実装する. ラスタライザに渡す 2D 座標と深度を計算するのが目的.

完全なコード: chapters/05_rasterization/pytorch/vertex_transform.py
"""
from __future__ import annotations

from dataclasses import dataclass

import torch


def to_homogeneous(points: torch.Tensor) -> torch.Tensor:
    """(N, 3) → (N, 4) 同次座標 (w=1)."""
    ones = torch.ones(points.shape[:-1] + (1,), dtype=points.dtype, device=points.device)
    return torch.cat([points, ones], dim=-1)


def apply_matrix(mat: torch.Tensor, points: torch.Tensor) -> torch.Tensor:
    """(4, 4) 行列を (N, 3) 点列に適用して (N, 3) を返す. w 正規化含む."""
    hom = to_homogeneous(points)  # (N, 4)
    out = hom @ mat.T  # (N, 4)
    return out[..., :3] / out[..., 3:4].clamp_min(1e-12)


def clip_to_ndc(clip: torch.Tensor) -> torch.Tensor:
    """クリップ座標 (N, 4) を NDC (N, 3) に変換."""
    return clip[..., :3] / clip[..., 3:4].clamp_min(1e-12)


def ndc_to_screen(ndc: torch.Tensor, width: int, height: int) -> torch.Tensor:
    """NDC `[-1,1]^2` を画素座標 `[0,W]×[0,H]` (Y 下向き) に."""
    x = (ndc[..., 0] + 1.0) * 0.5 * width
    y = (1.0 - (ndc[..., 1] + 1.0) * 0.5) * height
    return torch.stack([x, y], dim=-1)  # (N, 2)


@dataclass
class ClipSpace:
    """クリップ空間の中間表現."""

    clip: torch.Tensor  # (N, 4)
    view_z: torch.Tensor  # (N,) カメラ空間 Z (負値が視錐台内)


def transform_vertices(
    vertices_model: torch.Tensor,  # (V, 3)
    model: torch.Tensor,  # (4, 4)
    view: torch.Tensor,  # (4, 4)
    projection: torch.Tensor,  # (4, 4)
) -> ClipSpace:
    """モデル座標から clip 座標まで段階的に変換する."""
    hom = to_homogeneous(vertices_model)  # (V, 4)
    world = hom @ model.T
    camera = world @ view.T
    clip = camera @ projection.T
    return ClipSpace(clip=clip, view_z=camera[..., 2])


def project_to_screen(
    vertices_model: torch.Tensor,  # (V, 3)
    model: torch.Tensor,
    view: torch.Tensor,
    projection: torch.Tensor,
    width: int,
    height: int,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """頂点を画面座標に射影する便利関数.

    戻り値:
        pixel: (V, 2) 画素座標
        depth_ndc: (V,) NDC の z (深度バッファ用)
        inv_w: (V,) 1/w (透視補正補間用)
    """
    cs = transform_vertices(vertices_model, model, view, projection)
    w = cs.clip[..., 3:4].clamp_min(1e-12)
    ndc = cs.clip[..., :3] / w
    pix = ndc_to_screen(ndc, width, height)
    return pix, ndc[..., 2], 1.0 / w.squeeze(-1)
