"""第04章: 交差判定 (PyTorch3D 版).

PyTorch3D の `ops.point_mesh_distance` など、交差判定そのものは直接 API 化されて
いません. 代わりに `Meshes` を `MeshRasterizer` 経由でラスタライズし、`pix_to_face`
バッファから「どのレイがどの面に当たったか」を取得するのが PyTorch3D 流です.

本ファイルでは最小例として球メッシュをレンダラに通して深度画像を得る方法を示す.
完全なコード: chapters/04_intersection/pytorch3d/intersection.py
"""
import torch

try:
    from pytorch3d.io import load_obj
    from pytorch3d.renderer import (
        FoVPerspectiveCameras,
        MeshRasterizer,
        RasterizationSettings,
        look_at_view_transform,
    )
    from pytorch3d.structures import Meshes

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


def rasterize_sphere_depth(mesh_path: str, image_size: int = 128):
    """球 OBJ を PyTorch3D で「ラスタライズ = 可視性判定」して fragments を返す."""
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    verts, faces, _ = load_obj(mesh_path)
    mesh = Meshes(verts=[verts], faces=[faces.verts_idx])
    R, T = look_at_view_transform(eye=torch.tensor([[0.0, 0.0, 3.0]]), at=torch.tensor([[0.0, 0.0, 0.0]]))
    cam = FoVPerspectiveCameras(R=R, T=T, fov=45.0, degrees=True)
    settings = RasterizationSettings(image_size=image_size, blur_radius=0.0, faces_per_pixel=1)
    rasterizer = MeshRasterizer(cameras=cam, raster_settings=settings)
    fragments = rasterizer(mesh)
    # fragments.zbuf: (1, H, W, 1) — 当たらない画素は -1.0
    return fragments.zbuf[0, :, :, 0]
