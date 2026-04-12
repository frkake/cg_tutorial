"""第08章: シェーディング (PyTorch3D 版).

PyTorch3D は `SoftPhongShader` / `HardPhongShader` などを用意しており、Meshes +
カメラ + ライト を渡すだけでシェーディングが走ります. 本ファイルは API 呼び出しの
最小例を示し、手組み BRDF 版 (`chapters/08_shading/pytorch/brdf.py`) との対比に使う.

完全なコード: chapters/08_shading/pytorch3d/shading.py
"""
import torch

try:
    from pytorch3d.renderer import (
        FoVPerspectiveCameras,
        HardPhongShader,
        Materials,
        MeshRasterizer,
        MeshRenderer,
        PointLights,
        RasterizationSettings,
        look_at_view_transform,
    )
    from pytorch3d.structures import Meshes

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


def render_phong(verts: torch.Tensor, faces: torch.Tensor, image_size: int = 128):
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    from pytorch3d.renderer.mesh.textures import TexturesVertex

    n_verts = verts.shape[0]
    tex = TexturesVertex(verts_features=torch.ones(1, n_verts, 3) * torch.tensor([0.8, 0.4, 0.2]))
    mesh = Meshes(verts=[verts], faces=[faces], textures=tex)

    R, T = look_at_view_transform(eye=torch.tensor([[0.0, 0.0, 3.0]]), at=torch.tensor([[0.0, 0.0, 0.0]]))
    cam = FoVPerspectiveCameras(R=R, T=T, fov=45.0, degrees=True)
    lights = PointLights(location=torch.tensor([[2.0, 2.0, 2.0]]))
    settings = RasterizationSettings(image_size=image_size, blur_radius=0.0, faces_per_pixel=1)
    renderer = MeshRenderer(
        rasterizer=MeshRasterizer(cameras=cam, raster_settings=settings),
        shader=HardPhongShader(cameras=cam, lights=lights, materials=Materials()),
    )
    return renderer(mesh)[0, :, :, :3]
