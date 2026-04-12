"""第12章: 微分可能レンダリング (PyTorch3D 版).

PyTorch3D の `SoftSilhouetteShader` / `MeshRenderer` を使うと,
三角形エッジがシグモイドでブレンドされ全画素に勾配が流れる.
ここではメッシュ頂点を `requires_grad=True` にして単純な
シルエット一致問題を解くためのユーティリティを提供する.

PyTorch3D が利用できない環境では `AVAILABLE = False` となり,
関数呼び出しは ImportError を送出する (graceful skip).

完全なコード: chapters/12_differentiable/pytorch3d/diff_render.py
"""
from __future__ import annotations

import torch

try:
    from pytorch3d.renderer import (
        BlendParams,
        FoVPerspectiveCameras,
        MeshRasterizer,
        MeshRenderer,
        RasterizationSettings,
        SoftSilhouetteShader,
        look_at_view_transform,
    )
    from pytorch3d.structures import Meshes

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


def build_silhouette_renderer(image_size: int = 64):
    """エッジがブレンドされる (= 微分可能な) シルエットレンダラを構築する."""
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    R, T = look_at_view_transform(dist=2.5, elev=0.0, azim=0.0)
    cameras = FoVPerspectiveCameras(R=R, T=T, fov=60.0, degrees=True)
    blend_params = BlendParams(sigma=1e-4, gamma=1e-4)
    settings = RasterizationSettings(
        image_size=image_size,
        blur_radius=1e-4,
        faces_per_pixel=50,
    )
    rasterizer = MeshRasterizer(cameras=cameras, raster_settings=settings)
    return MeshRenderer(rasterizer=rasterizer, shader=SoftSilhouetteShader(blend_params=blend_params))


def render_silhouette(verts: torch.Tensor, faces: torch.Tensor, image_size: int = 64) -> torch.Tensor:
    """(H, W, 4) シルエット画像を返す (最後のチャネルが α)."""
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    renderer = build_silhouette_renderer(image_size)
    mesh = Meshes(verts=[verts], faces=[faces])
    return renderer(mesh)[0]  # (H, W, 4)
