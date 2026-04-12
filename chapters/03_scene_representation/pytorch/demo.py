"""第03章 デモ: 4 表現 (メッシュ / 点群 / SDF / ボクセル) の解説図をまとめて保存.

`visualize.py` の plot_* を呼び出して ``chapters/03_scene_representation/outputs/``
以下に PNG を一括生成する. marimo ノートブックからも同じ関数群を使う.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

import mesh as M  # noqa: E402
import point_cloud as PC  # noqa: E402
import sdf as S  # noqa: E402
import visualize as V  # noqa: E402
import voxel as VX  # noqa: E402

ROOT = _HERE.parents[2]
OUT = _HERE.parent / "outputs"


def _sphere_sdf(p: torch.Tensor) -> torch.Tensor:
    return S.sphere(p, torch.zeros(3), 1.0)


def _build_demo_scene():
    sphere_mesh = M.load_obj(ROOT / "assets" / "meshes" / "sphere.obj")
    pc = PC.mesh_to_point_cloud(sphere_mesh.vertices, sphere_mesh.faces, n=1500)
    grid = VX.voxelize_sdf(
        _sphere_sdf,
        origin=torch.tensor([-1.1, -1.1, -1.1]),
        resolution=20,
        voxel_size=2.2 / 20,
    )
    return sphere_mesh, pc, grid


def figure_representations(mesh, pc, grid) -> Path:
    fig = V.plot_all_representations(mesh, pc, _sphere_sdf, grid)
    return V.save_figure(fig, OUT / "representations.png")


def figure_face_normals(mesh) -> Path:
    fig = plt.figure(figsize=(6, 5))
    ax = fig.add_subplot(1, 1, 1, projection="3d")
    V.plot_mesh(mesh, ax, show_normals=True, title="Face normals")
    fig.tight_layout()
    return V.save_figure(fig, OUT / "mesh_face_normals.png")


def figure_vertex_normals(mesh) -> Path:
    fig = plt.figure(figsize=(6, 5))
    ax = fig.add_subplot(1, 1, 1, projection="3d")
    V.plot_mesh(mesh, ax, color="#a3c9ff", alpha=0.85, title="Vertex normals (smooth shading)")
    vn = mesh.vertex_normals().detach().cpu().numpy() * 0.2
    v = mesh.vertices.detach().cpu().numpy()
    ax.quiver(
        v[:, 0], v[:, 1], v[:, 2], vn[:, 0], vn[:, 1], vn[:, 2],
        color="seagreen", linewidth=0.5, arrow_length_ratio=0.3,
    )
    fig.tight_layout()
    return V.save_figure(fig, OUT / "mesh_vertex_normals.png")


def figure_pointcloud_density() -> Path:
    sphere_mesh = M.load_obj(ROOT / "assets" / "meshes" / "sphere.obj")
    fig = plt.figure(figsize=(12, 4))
    for i, n in enumerate([100, 600, 3000], start=1):
        pc_n = PC.mesh_to_point_cloud(sphere_mesh.vertices, sphere_mesh.faces, n=n, seed=i)
        ax = fig.add_subplot(1, 3, i, projection="3d")
        V.plot_point_cloud(pc_n, ax, size=1.5, title=f"N = {n}")
    fig.suptitle("Mesh to point cloud sampling density", fontsize=12)
    fig.tight_layout()
    return V.save_figure(fig, OUT / "pointcloud_density.png")


def figure_voxel_resolution() -> Path:
    fig = plt.figure(figsize=(12, 4))
    for i, res in enumerate([10, 16, 24], start=1):
        grid = VX.voxelize_sdf(
            _sphere_sdf,
            origin=torch.tensor([-1.1, -1.1, -1.1]),
            resolution=res,
            voxel_size=2.2 / res,
        )
        ax = fig.add_subplot(1, 3, i, projection="3d")
        V.plot_voxel_grid(grid, ax, title=f"res = {res}")
    fig.suptitle("Voxelization resolution comparison", fontsize=12)
    fig.tight_layout()
    return V.save_figure(fig, OUT / "voxel_resolution.png")


def figure_sdf_boolean() -> Path:
    def sphere_fn(p):
        return S.sphere(p, torch.zeros(3), 0.9)

    def box_fn(p):
        return S.box(p, torch.tensor([0.4, 0.0, 0.0]), torch.tensor([0.7, 0.5, 0.5]))

    def torus_fn(p):
        return S.torus(p, torch.zeros(3), 0.7, 0.25)

    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    V.plot_sdf_slice(lambda p: S.union(sphere_fn(p), box_fn(p)), axes[0], title="sphere ∪ box")
    V.plot_sdf_slice(lambda p: S.intersect(sphere_fn(p), box_fn(p)), axes[1], title="sphere ∩ box")
    V.plot_sdf_slice(lambda p: S.subtract(sphere_fn(p), torus_fn(p)), axes[2], title="sphere − torus")
    fig.suptitle("SDF boolean operations (z=0 slice)", fontsize=12)
    fig.tight_layout()
    return V.save_figure(fig, OUT / "sdf_boolean.png")


def figure_sdf_slices() -> Path:
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    for ax, z in zip(axes, [-0.7, 0.0, 0.7], strict=True):
        V.plot_sdf_slice(_sphere_sdf, ax, z=z, title=f"z = {z:+.1f}")
    fig.suptitle("Sphere SDF slices at various z", fontsize=12)
    fig.tight_layout()
    return V.save_figure(fig, OUT / "sdf_slices.png")


def main() -> None:
    sphere_mesh, pc, grid = _build_demo_scene()
    figures = [
        figure_representations(sphere_mesh, pc, grid),
        figure_face_normals(sphere_mesh),
        figure_vertex_normals(sphere_mesh),
        figure_pointcloud_density(),
        figure_voxel_resolution(),
        figure_sdf_boolean(),
        figure_sdf_slices(),
    ]
    for p in figures:
        print(f"✓ saved {p.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
