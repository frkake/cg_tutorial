"""第11章: ボリュームレンダラ (PyTorch3D 版).

PyTorch3D には `pytorch3d.renderer.VolumeRenderer` があり、離散ボクセル
グリッドに対する emission-absorption モデルのレンダリングを提供する.
本ファイルでは球形ブロブの密度・カラーを `Volumes` としてボクセル化し、
レンダラに投げる最小例を示す.
完全なコード: chapters/11_volume_rendering/pytorch3d/volume_renderer.py
"""
from __future__ import annotations

import torch

try:
    from pytorch3d.renderer import (
        EmissionAbsorptionRaymarcher,
        FoVPerspectiveCameras,
        NDCMultinomialRaysampler,
        VolumeRenderer,
        look_at_view_transform,
    )
    from pytorch3d.structures import Volumes

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


def build_blob_volume(grid_size: int = 64, device: torch.device | None = None) -> "Volumes":
    """球形ブロブの密度・色を (1, C, D, H, W) ボクセルグリッドに焼き込む."""
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    if device is None:
        device = torch.device("cpu")
    axis = torch.linspace(-1.5, 1.5, grid_size, device=device)
    z, y, x = torch.meshgrid(axis, axis, axis, indexing="ij")
    r = torch.sqrt(x * x + y * y + z * z)
    sigma = torch.clamp(1.5 - r * 1.2, min=0.0) * 3.0  # (D, H, W)
    up = (y + 1.0) * 0.5
    color = torch.stack(
        [0.8 + 0.2 * up, 0.5 + 0.3 * up, 0.3 + 0.6 * up],
        dim=0,
    )  # (3, D, H, W)
    densities = sigma.unsqueeze(0).unsqueeze(0)  # (1, 1, D, H, W)
    features = color.unsqueeze(0)  # (1, 3, D, H, W)
    voxel_size = 3.0 / grid_size
    return Volumes(densities=densities, features=features, voxel_size=voxel_size)


def render_blob(
    image_size: int = 128,
    grid_size: int = 64,
    eye: tuple[float, float, float] = (0.0, 0.0, 4.0),
) -> torch.Tensor:
    """PyTorch3D VolumeRenderer を使ってブロブをレンダリング. (H, W, 4) を返す."""
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    device = torch.device("cpu")
    volumes = build_blob_volume(grid_size=grid_size, device=device)

    R, T = look_at_view_transform(
        eye=torch.tensor([eye], device=device),
        at=torch.tensor([[0.0, 0.0, 0.0]], device=device),
    )
    cameras = FoVPerspectiveCameras(R=R, T=T, fov=45.0, degrees=True, device=device)

    raysampler = NDCMultinomialRaysampler(
        image_width=image_size,
        image_height=image_size,
        n_pts_per_ray=64,
        min_depth=1.0,
        max_depth=6.0,
    )
    raymarcher = EmissionAbsorptionRaymarcher()
    renderer = VolumeRenderer(raysampler=raysampler, raymarcher=raymarcher)
    images, _ = renderer(cameras=cameras, volumes=volumes)
    return images[0]  # (H, W, 4)
