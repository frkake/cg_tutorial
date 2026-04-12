"""第02章: ピンホールカメラと行列 (PyTorch 版).

完全なコード: chapters/02_camera/pytorch/camera.py

- `look_at`: ワールド → カメラ (ビュー) 行列
- `perspective`: カメラ → NDC (透視投影)
- `ortho`: カメラ → NDC (正投影)
- `ndc_to_pixel`: NDC → 画素座標
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import torch


def _norm(v: torch.Tensor) -> torch.Tensor:
    return v / torch.linalg.norm(v).clamp_min(1e-8)


def look_at(eye: torch.Tensor, target: torch.Tensor, up: torch.Tensor) -> torch.Tensor:
    """右手系のビュー行列 (4x4). カメラは -Z 方向を見る.

    数式:
        f = normalize(target - eye)   # forward (-Z)
        r = normalize(cross(f, up))   # right  (+X)
        u = cross(r, f)               # up     (+Y)
        V = [[ r, -dot(r,eye) ],
             [ u, -dot(u,eye) ],
             [-f,  dot(f,eye) ],
             [ 0, 1           ]]
    """
    f = _norm(target - eye)
    r = _norm(torch.cross(f, _norm(up), dim=-1))
    u = torch.cross(r, f, dim=-1)
    M = torch.eye(4, dtype=torch.float32)
    M[0, :3] = r
    M[1, :3] = u
    M[2, :3] = -f
    M[0, 3] = -torch.dot(r, eye)
    M[1, 3] = -torch.dot(u, eye)
    M[2, 3] = torch.dot(f, eye)
    return M


def perspective(fov_y: float, aspect: float, near: float, far: float) -> torch.Tensor:
    """OpenGL 形式の透視投影行列. fov_y はラジアン."""
    f = 1.0 / math.tan(fov_y / 2.0)
    M = torch.zeros(4, 4, dtype=torch.float32)
    M[0, 0] = f / aspect
    M[1, 1] = f
    M[2, 2] = (far + near) / (near - far)
    M[2, 3] = (2 * far * near) / (near - far)
    M[3, 2] = -1.0
    return M


def ortho(left: float, right: float, bottom: float, top: float, near: float, far: float) -> torch.Tensor:
    M = torch.eye(4, dtype=torch.float32)
    M[0, 0] = 2.0 / (right - left)
    M[1, 1] = 2.0 / (top - bottom)
    M[2, 2] = -2.0 / (far - near)
    M[0, 3] = -(right + left) / (right - left)
    M[1, 3] = -(top + bottom) / (top - bottom)
    M[2, 3] = -(far + near) / (far - near)
    return M


def ndc_to_pixel(ndc_xy: torch.Tensor, width: int, height: int) -> torch.Tensor:
    """NDC `[-1, 1]^2` を画素座標 `[0, W]×[0, H]` に変換. Y は上下反転."""
    x = (ndc_xy[..., 0] + 1.0) * 0.5 * width
    y = (1.0 - (ndc_xy[..., 1] + 1.0) * 0.5) * height
    return torch.stack([x, y], dim=-1)


@dataclass
class Camera:
    eye: torch.Tensor
    target: torch.Tensor
    up: torch.Tensor
    fov_y: float
    aspect: float
    near: float
    far: float
    width: int
    height: int

    def view_matrix(self) -> torch.Tensor:
        return look_at(self.eye, self.target, self.up)

    def projection_matrix(self) -> torch.Tensor:
        return perspective(self.fov_y, self.aspect, self.near, self.far)

    def project_points(self, points_world: torch.Tensor) -> torch.Tensor:
        """ワールド点 (N, 3) を画素座標 (N, 2) と深度 (N,) に投影する.

        戻り値: (pixels, depth_ndc).
        """
        V = self.view_matrix()
        P = self.projection_matrix()
        N = points_world.shape[0]
        ones = torch.ones(N, 1, dtype=points_world.dtype)
        hom = torch.cat([points_world, ones], dim=1)  # (N, 4)
        clip = hom @ (P @ V).T  # (N, 4)
        ndc = clip[:, :3] / clip[:, 3:4].clamp_min(1e-12)
        pix = ndc_to_pixel(ndc[:, :2], self.width, self.height)
        return pix, ndc[:, 2]
