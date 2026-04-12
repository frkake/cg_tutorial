"""第03章: シーン表現の可視化ヘルパ (PyTorch 版).

`plot_*` 関数は既存の matplotlib `ax` に描画する純粋関数. ノートブックと
`demo.py` / `generate_figures.py` の両方から呼ばれ、同じ図を再利用できる.

完全なコード: chapters/03_scene_representation/pytorch/visualize.py
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

import matplotlib.pyplot as plt
import numpy as np
import torch
from matplotlib.figure import Figure

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from mesh import Mesh  # noqa: E402
from point_cloud import PointCloud  # noqa: E402
from voxel import VoxelGrid  # noqa: E402

SdfFn = Callable[[torch.Tensor], torch.Tensor]


def plot_mesh(
    mesh: Mesh,
    ax,
    *,
    show_normals: bool = False,
    color: str = "steelblue",
    alpha: float = 0.6,
    title: str | None = None,
) -> None:
    """3D axes に三角形メッシュを描画する. 必要に応じて面法線も矢印表示."""
    v = mesh.vertices.detach().cpu().numpy()
    f = mesh.faces.detach().cpu().numpy()
    ax.plot_trisurf(v[:, 0], v[:, 1], f, v[:, 2], color=color, alpha=alpha, edgecolor="k", linewidth=0.1)
    if show_normals:
        fv = mesh.face_vertices().detach().cpu().numpy()
        centers = fv.mean(axis=1)  # (F, 3)
        normals = mesh.face_normals().detach().cpu().numpy() * 0.25
        ax.quiver(
            centers[:, 0], centers[:, 1], centers[:, 2],
            normals[:, 0], normals[:, 1], normals[:, 2],
            color="crimson", linewidth=0.7, arrow_length_ratio=0.3,
        )
    if title:
        ax.set_title(title)
    _equalize_3d(ax, v)


def plot_point_cloud(
    pc: PointCloud,
    ax,
    *,
    size: float = 2.0,
    color: str = "darkorange",
    title: str | None = None,
) -> None:
    p = pc.points.detach().cpu().numpy()
    c = pc.colors.detach().cpu().numpy() if pc.colors is not None else color
    ax.scatter(p[:, 0], p[:, 1], p[:, 2], s=size, c=c, depthshade=True)
    if title:
        ax.set_title(title)
    _equalize_3d(ax, p)


def plot_voxel_grid(
    grid: VoxelGrid,
    ax,
    *,
    color: str = "#4a90e2",
    edgecolor: str = "#244e78",
    alpha: float = 0.7,
    title: str | None = None,
) -> None:
    """ax.voxels でブーリアン占有を直接描画. 大きめの解像度は遅いので注意."""
    occ = grid.occupancy.detach().cpu().numpy().astype(bool)
    ax.voxels(occ, facecolors=color, edgecolor=edgecolor, alpha=alpha, linewidth=0.2)
    if title:
        ax.set_title(title)
    ax.set_box_aspect((1, 1, 1))


def plot_sdf_slice(
    sdf_fn: SdfFn,
    ax,
    *,
    z: float = 0.0,
    extent: float = 1.5,
    resolution: int = 200,
    cmap: str = "RdBu",
    title: str | None = None,
) -> None:
    """SDF の z=const 断面を heatmap + 0 等高線で描画."""
    xs = torch.linspace(-extent, extent, resolution)
    ys = torch.linspace(-extent, extent, resolution)
    Y, X = torch.meshgrid(ys, xs, indexing="ij")
    p = torch.stack([X, Y, torch.full_like(X, z)], dim=-1).reshape(-1, 3)
    d = sdf_fn(p).reshape(resolution, resolution).detach().cpu().numpy()
    vmax = float(np.abs(d).max())
    ax.imshow(
        d, cmap=cmap, origin="lower",
        extent=(-extent, extent, -extent, extent),
        vmin=-vmax, vmax=vmax,
    )
    ax.contour(
        d, levels=[0], colors="k", linewidths=1.3,
        extent=(-extent, extent, -extent, extent),
    )
    ax.set_aspect("equal")
    if title:
        ax.set_title(title)


def plot_all_representations(
    mesh: Mesh,
    pc: PointCloud,
    sdf_fn: SdfFn,
    grid: VoxelGrid,
    *,
    suptitle: str = "Four representations of the same sphere",
) -> Figure:
    """Mesh / PointCloud / SDF slice / Voxel の 4 パネル統合図を返す."""
    fig = plt.figure(figsize=(11, 9))
    ax1 = fig.add_subplot(2, 2, 1, projection="3d")
    plot_mesh(mesh, ax1, title="mesh (triangles)")
    ax2 = fig.add_subplot(2, 2, 2, projection="3d")
    plot_point_cloud(pc, ax2, title=f"point cloud (N={pc.size})")
    ax3 = fig.add_subplot(2, 2, 3)
    plot_sdf_slice(sdf_fn, ax3, title="SDF slice (z=0)")
    ax4 = fig.add_subplot(2, 2, 4, projection="3d")
    plot_voxel_grid(grid, ax4, title=f"voxel grid (res={grid.shape[0]})")
    fig.suptitle(suptitle, fontsize=13)
    fig.tight_layout()
    return fig


def save_figure(fig: Figure, path: str | Path, *, dpi: int = 130) -> Path:
    """親ディレクトリを自動作成して PNG 保存する."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return path


def _equalize_3d(ax, pts: np.ndarray) -> None:
    """3D axes の各軸を等しいスケールに揃える."""
    mn = pts.min(axis=0)
    mx = pts.max(axis=0)
    c = (mn + mx) / 2
    r = float((mx - mn).max()) * 0.55 + 1e-6
    ax.set_xlim(c[0] - r, c[0] + r)
    ax.set_ylim(c[1] - r, c[1] + r)
    ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1))
