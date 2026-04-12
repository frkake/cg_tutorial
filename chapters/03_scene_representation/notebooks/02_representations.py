"""marimo 原本: 第03章 ② 4 表現 (Mesh / 点群 / SDF / Voxel) の比較.

実行: uv run marimo edit chapters/03_scene_representation/notebooks/02_representations.py
Jupyter 変換: uv run python scripts/convert_notebooks.py chapters/03_scene_representation/notebooks/02_representations.py

同じ球という対象を 4 通りに表現し、それぞれの得手不得手を図で実感する.
"""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    from pathlib import Path

    import marimo as mo
    import matplotlib.pyplot as plt
    import torch

    from cg_tutorial.loader import load_chapter_module

    mesh = load_chapter_module("03_scene_representation", "pytorch", "mesh")
    pc_mod = load_chapter_module("03_scene_representation", "pytorch", "point_cloud")
    sdf = load_chapter_module("03_scene_representation", "pytorch", "sdf")
    voxel = load_chapter_module("03_scene_representation", "pytorch", "voxel")
    viz = load_chapter_module("03_scene_representation", "pytorch", "visualize")

    ROOT = Path(__file__).resolve().parents[3]
    OUT = ROOT / "chapters" / "03_scene_representation" / "outputs"
    return OUT, ROOT, mesh, mo, pc_mod, plt, sdf, torch, viz, voxel


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第03章 ②: 4 表現を並べて見る

        3D の「球」は、Mesh / 点群 / SDF / Voxel のどれで表しても等価ですが、
        **どの操作が速いか・記憶効率がどうか・補間できるか** がまったく違います.
        """
    )
    return


@app.cell
def __(ROOT, mesh, pc_mod, sdf, torch, voxel):
    def sphere_sdf(p):
        return sdf.sphere(p, torch.zeros(3), 1.0)

    scene_mesh = mesh.load_obj(ROOT / "assets" / "meshes" / "sphere.obj")
    scene_pc = pc_mod.mesh_to_point_cloud(scene_mesh.vertices, scene_mesh.faces, n=1500, seed=0)
    scene_grid = voxel.voxelize_sdf(
        sphere_sdf,
        origin=torch.tensor([-1.1, -1.1, -1.1]),
        resolution=20,
        voxel_size=2.2 / 20,
    )
    return scene_grid, scene_mesh, scene_pc, sphere_sdf


@app.cell
def __(OUT, scene_grid, scene_mesh, scene_pc, sphere_sdf, viz):
    fig_all = viz.plot_all_representations(scene_mesh, scene_pc, sphere_sdf, scene_grid)
    fig_all.savefig(OUT / "representations.png", dpi=130, bbox_inches="tight")
    fig_all
    return (fig_all,)


@app.cell
def __(mo):
    mo.md(
        r"""
        ## 点群の密度を変える

        メッシュ面積に比例して点をサンプリングすると、点数 N を増やすほど
        球面を忠実に覆う一方、データ量も線形に増える.
        """
    )
    return


@app.cell
def __(OUT, pc_mod, plt, scene_mesh, viz):
    fig_pc = plt.figure(figsize=(12, 4))
    for i, n in enumerate([100, 600, 3000], start=1):
        pc_n = pc_mod.mesh_to_point_cloud(scene_mesh.vertices, scene_mesh.faces, n=n, seed=i)
        ax = fig_pc.add_subplot(1, 3, i, projection="3d")
        viz.plot_point_cloud(pc_n, ax, size=1.5, title=f"N = {n}")
    fig_pc.suptitle("サンプリング密度")
    fig_pc.tight_layout()
    fig_pc.savefig(OUT / "pointcloud_density.png", dpi=130, bbox_inches="tight")
    fig_pc
    return (fig_pc,)


@app.cell
def __(mo):
    mo.md(
        r"""
        ## SDF のブーリアン演算

        SDF なら `min` / `max` を組み合わせるだけで和・交わり・差が作れる.
        同じことをメッシュで行うにはかなりの補助構造が必要.
        """
    )
    return


@app.cell
def __(OUT, plt, sdf, torch, viz):
    def s_sphere(p):
        return sdf.sphere(p, torch.zeros(3), 0.9)

    def s_box(p):
        return sdf.box(p, torch.tensor([0.4, 0.0, 0.0]), torch.tensor([0.7, 0.5, 0.5]))

    def s_torus(p):
        return sdf.torus(p, torch.zeros(3), 0.7, 0.25)

    fig_bool, axes = plt.subplots(1, 3, figsize=(12, 4))
    viz.plot_sdf_slice(lambda p: sdf.union(s_sphere(p), s_box(p)), axes[0], title="球 ∪ 箱")
    viz.plot_sdf_slice(lambda p: sdf.intersect(s_sphere(p), s_box(p)), axes[1], title="球 ∩ 箱")
    viz.plot_sdf_slice(lambda p: sdf.subtract(s_sphere(p), s_torus(p)), axes[2], title="球 − トーラス")
    fig_bool.suptitle("SDF ブーリアン (z=0 断面)")
    fig_bool.tight_layout()
    fig_bool.savefig(OUT / "sdf_boolean.png", dpi=130, bbox_inches="tight")
    fig_bool
    return (fig_bool,)


@app.cell
def __(mo):
    mo.md(
        r"""
        ## ボクセル解像度のトレードオフ

        解像度を倍にするとメモリは 8 倍. 粗すぎると角張り、細かすぎると爆発する.
        """
    )
    return


@app.cell
def __(OUT, plt, sphere_sdf, torch, viz, voxel):
    fig_vx = plt.figure(figsize=(12, 4))
    for i, res in enumerate([10, 16, 24], start=1):
        grid = voxel.voxelize_sdf(
            sphere_sdf,
            origin=torch.tensor([-1.1, -1.1, -1.1]),
            resolution=res,
            voxel_size=2.2 / res,
        )
        ax = fig_vx.add_subplot(1, 3, i, projection="3d")
        viz.plot_voxel_grid(grid, ax, title=f"res = {res}")
    fig_vx.suptitle("ボクセル解像度")
    fig_vx.tight_layout()
    fig_vx.savefig(OUT / "voxel_resolution.png", dpi=130, bbox_inches="tight")
    fig_vx
    return (fig_vx,)


if __name__ == "__main__":
    app.run()
