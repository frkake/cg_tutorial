"""marimo 原本: 第03章 三角形メッシュの解剖学.

実行: uv run marimo edit chapters/03_scene_representation/notebooks/01_mesh.py
Jupyter 変換: uv run python scripts/convert_notebooks.py chapters/03_scene_representation/notebooks/01_mesh.py

OBJ の読込、面法線・頂点法線の計算、そして可視化を対話的に確認する.
生成した図は `chapters/03_scene_representation/outputs/` にも保存される.
"""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    from pathlib import Path

    import marimo as mo
    import matplotlib.pyplot as plt

    from cg_tutorial.loader import load_chapter_module

    mesh = load_chapter_module("03_scene_representation", "pytorch", "mesh")
    viz = load_chapter_module("03_scene_representation", "pytorch", "visualize")

    ROOT = Path(__file__).resolve().parents[3]
    OUT = ROOT / "chapters" / "03_scene_representation" / "outputs"
    return OUT, ROOT, mesh, mo, plt, viz


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第03章 ①: 三角形メッシュの解剖学

        OBJ を読み込んで **頂点 / 面 / 法線** がどう結びついているかを追います.
        各セルの図は notebook にインライン表示しつつ `outputs/` にも PNG 保存します.
        """
    )
    return


@app.cell
def __(ROOT, mesh):
    sphere_mesh = mesh.load_obj(ROOT / "assets" / "meshes" / "sphere.obj")
    print(f"vertices: {tuple(sphere_mesh.vertices.shape)}")
    print(f"faces   : {tuple(sphere_mesh.faces.shape)}")
    print(f"uvs     : {None if sphere_mesh.uvs is None else tuple(sphere_mesh.uvs.shape)}")
    return (sphere_mesh,)


@app.cell
def __(OUT, plt, sphere_mesh, viz):
    fig_fn = plt.figure(figsize=(6, 5))
    ax = fig_fn.add_subplot(1, 1, 1, projection="3d")
    viz.plot_mesh(sphere_mesh, ax, show_normals=True, title="面法線 (face normals)")
    fig_fn.tight_layout()
    fig_fn.savefig(OUT / "mesh_face_normals.png", dpi=130, bbox_inches="tight")
    fig_fn
    return (fig_fn,)


@app.cell
def __(mo):
    mo.md(
        r"""
        ## 頂点法線 — スムースシェーディングの土台

        面法線の面積加重平均で頂点ごとの法線が得られる. 法線を頂点間で
        補間することで、少ない三角形でも丸みを感じられるようになる.
        """
    )
    return


@app.cell
def __(OUT, plt, sphere_mesh, viz):
    fig_vn = plt.figure(figsize=(6, 5))
    ax2 = fig_vn.add_subplot(1, 1, 1, projection="3d")
    viz.plot_mesh(sphere_mesh, ax2, color="#a3c9ff", alpha=0.85, title="頂点法線 (vertex normals)")
    vn = sphere_mesh.vertex_normals().detach().cpu().numpy() * 0.2
    v = sphere_mesh.vertices.detach().cpu().numpy()
    ax2.quiver(
        v[:, 0], v[:, 1], v[:, 2],
        vn[:, 0], vn[:, 1], vn[:, 2],
        color="seagreen", linewidth=0.5, arrow_length_ratio=0.3,
    )
    fig_vn.tight_layout()
    fig_vn.savefig(OUT / "mesh_vertex_normals.png", dpi=130, bbox_inches="tight")
    fig_vn
    return (fig_vn,)


@app.cell
def __(mo):
    mo.md(
        r"""
        ## 落とし穴メモ

        - **OBJ は 1-indexed**: 読み込み時に必ず `-1` して 0-indexed に変換する.
        - **CCW / CW**: 外積の向きは頂点順序で反転する. 本リポジトリは右手系 CCW = 外向き.
        - **面法線 vs 頂点法線**: フラットシェーディングは前者、スムースシェーディングは後者を使う.
        """
    )
    return


if __name__ == "__main__":
    app.run()
