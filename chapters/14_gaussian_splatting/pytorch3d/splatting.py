"""第14章: 3DGS の PyTorch3D 類似実装.

完全なコード: chapters/14_gaussian_splatting/pytorch3d/splatting.py

PyTorch3D 自体は 3D Gaussian Splatting をネイティブ実装していない.
ここでは代わりに PyTorch3D の点群ラスタライザ (`PointsRasterizer`) を使い、
各 Gaussian を 3D 点 + 半径付きスプライトとして描画する最小ラッパを示す.
真の 3DGS (異方性共分散 + Jacobian 投影) とは異なる点に注意.
"""
from __future__ import annotations

import torch


def rasterize_points(
    positions: torch.Tensor,       # (N, 3) world
    colors: torch.Tensor,          # (N, 3)
    image_size: int,
    radius: float = 0.03,
    points_per_pixel: int = 8,
    R: torch.Tensor | None = None,
    T: torch.Tensor | None = None,
) -> torch.Tensor:
    """(H, W, 3) を返す. pytorch3d が未インストールなら ImportError."""
    from pytorch3d.renderer import (
        AlphaCompositor,
        PerspectiveCameras,
        PointsRasterizationSettings,
        PointsRasterizer,
        PointsRenderer,
    )
    from pytorch3d.structures import Pointclouds

    device = positions.device
    if R is None:
        R = torch.eye(3, device=device).unsqueeze(0)
    if T is None:
        T = torch.tensor([[0.0, 0.0, 3.0]], device=device)

    cams = PerspectiveCameras(R=R, T=T, device=device)
    settings = PointsRasterizationSettings(
        image_size=image_size,
        radius=radius,
        points_per_pixel=points_per_pixel,
    )
    rasterizer = PointsRasterizer(cameras=cams, raster_settings=settings)
    renderer = PointsRenderer(rasterizer=rasterizer, compositor=AlphaCompositor())
    pcl = Pointclouds(points=[positions], features=[colors])
    img = renderer(pcl)                       # (1, H, W, 3)
    return img[0]
