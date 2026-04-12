"""第09章: ライティング統合レンダラ (PyTorch3D 版).

`HardPhongShader` に PointLights / DirectionalLights を差し込み、単純な球メッシュ
に対してシェーディング画像を生成する. 教材の都合上、解像度は小さく保つ.

完全なコード: chapters/09_lighting/pytorch3d/render.py
"""
import torch

try:
    from pytorch3d.renderer import (
        FoVPerspectiveCameras,
        HardPhongShader,
        MeshRasterizer,
        MeshRenderer,
        PointLights,
        RasterizationSettings,
        look_at_view_transform,
    )
    from pytorch3d.utils import ico_sphere

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


def render_lit_sphere(
    image_size: int = 128,
    light_location=(3.0, 3.0, 3.0),
    device: str = "cpu",
):
    """単一球 + 点光源で HardPhong レンダリング. 戻り値 (1, H, W, 4)."""
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    dev = torch.device(device)
    mesh = ico_sphere(3, device=dev)
    verts = mesh.verts_padded()
    mesh.textures = _white_texture(verts)
    R, T = look_at_view_transform(dist=3.0, elev=10.0, azim=30.0, device=dev)
    cameras = FoVPerspectiveCameras(device=dev, R=R, T=T)
    raster_settings = RasterizationSettings(image_size=image_size, blur_radius=0.0, faces_per_pixel=1)
    lights = PointLights(
        device=dev,
        location=torch.tensor([list(light_location)], dtype=torch.float32, device=dev),
    )
    renderer = MeshRenderer(
        rasterizer=MeshRasterizer(cameras=cameras, raster_settings=raster_settings),
        shader=HardPhongShader(device=dev, cameras=cameras, lights=lights),
    )
    return renderer(mesh)


def _white_texture(verts: torch.Tensor):
    from pytorch3d.renderer import TexturesVertex

    return TexturesVertex(verts_features=torch.ones_like(verts))
