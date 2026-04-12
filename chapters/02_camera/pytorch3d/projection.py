"""第02章: 投影パイプライン (PyTorch3D 版).

PyTorch 版 (chapters/02_camera/pytorch/camera.py::Camera.project_points) と
同じ入出力 (ピクセル, NDC 深度) を PyTorch3D の `FoVPerspectiveCameras` で実現する.

完全なコード: chapters/02_camera/pytorch3d/projection.py
"""
from __future__ import annotations

import torch

try:
    from pytorch3d.renderer import FoVPerspectiveCameras, look_at_view_transform

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


def _make_camera(
    eye: torch.Tensor,
    target: torch.Tensor,
    up: torch.Tensor,
    fov_y_deg: float,
    aspect: float,
    znear: float,
    zfar: float,
):
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    R, T = look_at_view_transform(
        eye=eye.unsqueeze(0),
        at=target.unsqueeze(0),
        up=up.unsqueeze(0),
    )
    return FoVPerspectiveCameras(
        R=R,
        T=T,
        fov=fov_y_deg,
        aspect_ratio=aspect,
        znear=znear,
        zfar=zfar,
        degrees=True,
    )


def project_points(
    points_world: torch.Tensor,
    eye: torch.Tensor,
    target: torch.Tensor,
    up: torch.Tensor,
    fov_y_deg: float,
    width: int,
    height: int,
    znear: float = 0.1,
    zfar: float = 100.0,
) -> tuple[torch.Tensor, torch.Tensor]:
    """ワールド点 (N, 3) → (画素 (N, 2), NDC 深度 (N,)).

    PyTorch 版と一致する座標系 (Y 軸が画面上向き) になるよう、
    PyTorch3D の返す画面座標 (Y 下向き) を反転しない — 代わりに本関数では
    `transform_points_screen` を使わず、`get_full_projection_transform` を
    手動適用して PyTorch 版の `Camera.project_points` に揃える.
    """
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")

    cam = _make_camera(eye, target, up, fov_y_deg, width / height, znear, zfar)

    # PyTorch3D は左手系で +Z がカメラ前方. ビュー × プロジェクションを取得して
    # NDC (X right, Y up) を得る.
    full = cam.get_full_projection_transform()
    p = points_world.unsqueeze(0) if points_world.ndim == 2 else points_world
    ndc = full.transform_points(p)[0]  # (N, 3), y 上向き, x 右向き
    pix_x = (ndc[:, 0] + 1.0) * 0.5 * width
    pix_y = (1.0 - (ndc[:, 1] + 1.0) * 0.5) * height
    pix = torch.stack([pix_x, pix_y], dim=-1)
    return pix, ndc[:, 2]
