"""第06章: レイキャスティング (PyTorch3D 版).

PyTorch3D は「レイ本数 N のバッチでシーンの可視サーフェス属性を取得する」タイプの
API (``MeshRasterizer``, ``RayBundle``) を提供する. 本モジュールでは
``MeshRasterizer`` を使って球メッシュに対する可視性バッファ (= どのレイがどの面に
ヒットしたか) と深度を取得する最小例を示す. 影・反射・屈折は PyTorch3D の API では
直接提供されないため、教材上は「可視性取得までを PyTorch3D で、二次レイは PyTorch
版を使う」ハイブリッドを想定する.

完全なコード: chapters/06_ray_tracing/pytorch3d/raycast.py
"""
from __future__ import annotations

import torch

try:
    from pytorch3d.renderer import (
        FoVPerspectiveCameras,
        MeshRasterizer,
        RasterizationSettings,
        look_at_view_transform,
    )
    from pytorch3d.structures import Meshes
    from pytorch3d.utils import ico_sphere

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


def raycast_sphere_scene(
    image_size: int = 128,
    eye: tuple[float, float, float] = (0.0, 0.0, 3.0),
):
    """単一球 (ico_sphere) に対して MeshRasterizer で可視性と深度を取得する.

    戻り値: (pix_to_face, zbuf) — 形状 (H, W) / (H, W). 当たらない画素は -1.
    """
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    mesh: Meshes = ico_sphere(level=3)
    R, T = look_at_view_transform(
        eye=torch.tensor([list(eye)], dtype=torch.float32),
        at=torch.zeros((1, 3)),
    )
    cam = FoVPerspectiveCameras(R=R, T=T, fov=45.0, degrees=True)
    settings = RasterizationSettings(image_size=image_size, blur_radius=0.0, faces_per_pixel=1)
    rasterizer = MeshRasterizer(cameras=cam, raster_settings=settings)
    fragments = rasterizer(mesh)
    pix_to_face = fragments.pix_to_face[0, :, :, 0]
    zbuf = fragments.zbuf[0, :, :, 0]
    return pix_to_face, zbuf
