"""第14章: 3D→2D ガウシアン投影 (PyTorch 版).

完全なコード: chapters/14_gaussian_splatting/pytorch/projection.py

透視投影の Jacobian を用いて 3D 共分散を画像平面に写す.

    μ_cam = R_wc μ + t_wc                  # カメラ座標
    x = fx * μ_cam.x / μ_cam.z + cx        # ピクセル座標 (u)
    y = fy * μ_cam.y / μ_cam.z + cy        # ピクセル座標 (v)
    Σ_2d = J W Σ_3d Wᵀ Jᵀ
        W = カメラ回転 (3, 3)
        J = [[fx/z,  0,   -fx*x/z²],
             [0,   fy/z, -fy*y/z²]]
"""
from __future__ import annotations

from dataclasses import dataclass

import torch


@dataclass
class PinholeCamera:
    """簡易ピンホールカメラ. 回転 R (3,3), 並進 t (3,), fx/fy/cx/cy."""

    R: torch.Tensor
    t: torch.Tensor
    fx: float
    fy: float
    cx: float
    cy: float
    width: int
    height: int

    def world_to_camera(self, points_w: torch.Tensor) -> torch.Tensor:
        """(N, 3) world → (N, 3) camera."""
        return points_w @ self.R.T + self.t


def project_gaussians(
    means_w: torch.Tensor,     # (N, 3)
    cov3d: torch.Tensor,       # (N, 3, 3)
    cam: PinholeCamera,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """3D ガウシアンをスクリーン空間 (u, v, Σ_2d) に投影.

    戻り値:
        uv    : (N, 2)   ピクセル座標
        cov2d : (N, 2, 2) 2D 共分散
        depth : (N,)     z (カメラ座標)
    """
    means_c = means_w @ cam.R.T + cam.t                       # (N, 3)
    z = means_c[:, 2].clamp_min(1e-4)
    u = cam.fx * means_c[:, 0] / z + cam.cx
    v = cam.fy * means_c[:, 1] / z + cam.cy
    uv = torch.stack([u, v], dim=-1)                          # (N, 2)

    N = means_w.shape[0]
    J = torch.zeros(N, 2, 3, device=means_w.device, dtype=means_w.dtype)
    J[:, 0, 0] = cam.fx / z
    J[:, 0, 2] = -cam.fx * means_c[:, 0] / (z * z)
    J[:, 1, 1] = cam.fy / z
    J[:, 1, 2] = -cam.fy * means_c[:, 1] / (z * z)

    W = cam.R.unsqueeze(0).expand(N, 3, 3)                    # (N, 3, 3)
    JW = J @ W                                                # (N, 2, 3)
    cov2d = JW @ cov3d @ JW.transpose(-1, -2)                 # (N, 2, 2)
    # 数値安定のためちいさな対角レギュラライザを加える
    eye = torch.eye(2, device=cov2d.device, dtype=cov2d.dtype)
    cov2d = cov2d + 0.3 * eye
    return uv, cov2d, means_c[:, 2]
