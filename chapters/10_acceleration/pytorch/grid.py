"""第10章: 一様グリッド (PyTorch 版).

シーンをセル (voxel) 単位に等分し、各セルに含まれる点 index を保存する.
構築は O(N)、クエリセルの近傍参照は O(1) に近い (密度が均一な場合).

完全なコード: chapters/10_acceleration/pytorch/grid.py
"""
from __future__ import annotations

from dataclasses import dataclass

import torch


@dataclass
class UniformGrid:
    lo: torch.Tensor  # (3,)
    hi: torch.Tensor  # (3,)
    resolution: tuple[int, int, int]
    cells: dict[tuple[int, int, int], list[int]]

    def cell_size(self) -> torch.Tensor:
        return (self.hi - self.lo) / torch.tensor(self.resolution, dtype=self.lo.dtype)


def build_grid(points: torch.Tensor, resolution: int = 16) -> UniformGrid:
    """(N, 3) の点群を解像度 `resolution^3` の一様グリッドに登録する."""
    lo = points.min(dim=0).values - 1e-4
    hi = points.max(dim=0).values + 1e-4
    res: tuple[int, int, int] = (resolution, resolution, resolution)
    size = (hi - lo) / torch.tensor(res, dtype=points.dtype)
    cells: dict[tuple[int, int, int], list[int]] = {}
    for i in range(points.shape[0]):
        rel = (points[i] - lo) / size
        ix = min(max(int(rel[0].item()), 0), resolution - 1)
        iy = min(max(int(rel[1].item()), 0), resolution - 1)
        iz = min(max(int(rel[2].item()), 0), resolution - 1)
        cells.setdefault((ix, iy, iz), []).append(i)
    return UniformGrid(lo=lo, hi=hi, resolution=res, cells=cells)


def query_cell(grid: UniformGrid, point: torch.Tensor) -> list[int]:
    """`point` が属するセル + 6 近傍セルの点 index を返す (近傍探索の候補)."""
    size = grid.cell_size()
    rel = (point - grid.lo) / size
    cx = min(max(int(rel[0].item()), 0), grid.resolution[0] - 1)
    cy = min(max(int(rel[1].item()), 0), grid.resolution[1] - 1)
    cz = min(max(int(rel[2].item()), 0), grid.resolution[2] - 1)
    ids: list[int] = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                key = (cx + dx, cy + dy, cz + dz)
                if key in grid.cells:
                    ids.extend(grid.cells[key])
    return ids
