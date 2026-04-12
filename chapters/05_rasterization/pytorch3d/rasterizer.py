"""第05章: ラスタライザ (PyTorch3D 版).

PyTorch 手組み版とは異なり、PyTorch3D は `MeshRasterizer` に**全てを委ねる**設計.
学習者が読み取るべきは「何を手放して何を得たか」:

- 手放した: エッジ関数、Z バッファ、画素ループ、補間ロジック
- 得た: バッチ対応、GPU、微分可能、アンチエイリアシング

完全なコード: chapters/05_rasterization/pytorch3d/rasterizer.py
"""
import torch

try:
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


def rasterize_mesh(verts: torch.Tensor, faces: torch.Tensor, image_size: int = 128):
    """メッシュをラスタライズして fragments を返す."""
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    mesh = Meshes(verts=[verts], faces=[faces])
    R, T = look_at_view_transform(eye=torch.tensor([[3.0, 2.5, 4.0]]), at=torch.tensor([[0.0, 0.0, 0.0]]))
    cam = FoVPerspectiveCameras(R=R, T=T, fov=45.0, degrees=True)
    settings = RasterizationSettings(
        image_size=image_size,
        blur_radius=0.0,
        faces_per_pixel=1,
    )
    rast = MeshRasterizer(cameras=cam, raster_settings=settings)
    return rast(mesh)
