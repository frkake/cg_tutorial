"""第02章: カメラ (PyTorch3D 版).

`pytorch3d.renderer.FoVPerspectiveCameras` を使うと、ビュー行列・投影行列の構築・
ワールド→スクリーン変換を 1 行で書けます. 本リポジトリの PyTorch 版 (手組み実装) と
何が隠蔽されているかを比較するのに使います.

完全なコード: chapters/02_camera/pytorch3d/camera.py
"""

import torch

try:
    from pytorch3d.renderer import FoVPerspectiveCameras, look_at_view_transform

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


def make_camera(eye: tuple[float, float, float], target: tuple[float, float, float], fov_y_deg: float = 45.0):
    """PyTorch3D のカメラオブジェクトを生成する.

    PyTorch3D のカメラは (B, ...) バッチ次元前提なので、内部で unsqueeze する.
    """
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    R, T = look_at_view_transform(
        eye=torch.tensor([eye], dtype=torch.float32),
        at=torch.tensor([target], dtype=torch.float32),
        up=torch.tensor([[0.0, 1.0, 0.0]]),
    )
    return FoVPerspectiveCameras(R=R, T=T, fov=fov_y_deg, degrees=True)


def project_points(cam, points: torch.Tensor) -> torch.Tensor:
    """(N, 3) 点群をスクリーン座標 (N, 2) に投影する."""
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    # PyTorch3D は (B, N, 3) を要求
    p = points.unsqueeze(0) if points.ndim == 2 else points
    screen = cam.transform_points_screen(p, image_size=(256, 256))
    return screen[0, :, :2]
