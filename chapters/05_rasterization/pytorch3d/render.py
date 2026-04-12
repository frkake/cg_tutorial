"""第05章: 統合レンダラ (PyTorch3D 版).

`MeshRenderer` = ラスタライザ + シェーダ. 学習者が注目すべきは
「自前実装なら 100 行掛かる部分を 1 オブジェクトで切り替えられる」点.

完全なコード: chapters/05_rasterization/pytorch3d/render.py
"""
import torch

try:
    from pytorch3d.renderer import (
        FoVPerspectiveCameras,
        HardFlatShader,
        MeshRasterizer,
        MeshRenderer,
        PointLights,
        RasterizationSettings,
        TexturesVertex,
        look_at_view_transform,
    )
    from pytorch3d.structures import Meshes

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


def render_mesh(
    verts: torch.Tensor,  # (V, 3)
    faces: torch.Tensor,  # (F, 3)
    image_size: int = 128,
    eye: tuple[float, float, float] = (3.0, 2.5, 4.0),
):
    """PyTorch3D でメッシュをレンダ. 頂点色は白固定.

    戻り値: (H, W, 4) RGBA テンソル.
    """
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    device = verts.device
    vert_color = torch.ones_like(verts)[None]  # (1, V, 3)
    mesh = Meshes(
        verts=[verts],
        faces=[faces],
        textures=TexturesVertex(verts_features=vert_color),
    )
    R, T = look_at_view_transform(
        eye=torch.tensor([eye], device=device),
        at=torch.tensor([[0.0, 0.0, 0.0]], device=device),
    )
    cam = FoVPerspectiveCameras(R=R, T=T, fov=45.0, degrees=True, device=device)
    settings = RasterizationSettings(
        image_size=image_size, blur_radius=0.0, faces_per_pixel=1
    )
    lights = PointLights(location=[[eye[0], eye[1], eye[2]]], device=device)
    renderer = MeshRenderer(
        rasterizer=MeshRasterizer(cameras=cam, raster_settings=settings),
        shader=HardFlatShader(device=device, cameras=cam, lights=lights),
    )
    return renderer(mesh)[0]
