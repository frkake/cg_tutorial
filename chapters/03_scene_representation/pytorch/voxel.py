"""第03章: ボクセルグリッド (PyTorch 版).

完全なコード: chapters/03_scene_representation/pytorch/voxel.py
"""
from __future__ import annotations

from dataclasses import dataclass

import torch


@dataclass
class VoxelGrid:
    occupancy: torch.Tensor  # (D, H, W) bool or float
    origin: torch.Tensor  # (3,) 世界座標の原点 (grid[0,0,0] の位置)
    voxel_size: float

    @property
    def shape(self) -> tuple[int, int, int]:
        D, H, W = self.occupancy.shape
        return int(D), int(H), int(W)


def voxelize_sdf(sdf_fn, origin: torch.Tensor, resolution: int, voxel_size: float) -> VoxelGrid:
    """SDF 関数 (points -> distances) を評価してボクセル化."""
    D = H = W = resolution
    zs = torch.linspace(0, (D - 1) * voxel_size, D) + origin[2]
    ys = torch.linspace(0, (H - 1) * voxel_size, H) + origin[1]
    xs = torch.linspace(0, (W - 1) * voxel_size, W) + origin[0]
    grid_x, grid_y, grid_z = torch.meshgrid(xs, ys, zs, indexing="ij")
    p = torch.stack([grid_x, grid_y, grid_z], dim=-1).reshape(-1, 3)
    d = sdf_fn(p).reshape(W, H, D)
    return VoxelGrid(occupancy=(d <= 0).permute(2, 1, 0), origin=origin, voxel_size=voxel_size)
