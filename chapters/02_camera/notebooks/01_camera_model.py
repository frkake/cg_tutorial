"""marimo 原本: 第02章 カメラモデルの可視化.

実行: uv run marimo edit chapters/02_camera/notebooks/01_camera_model.py
Jupyter 変換: uv run python scripts/convert_notebooks.py chapters/02_camera/notebooks/01_camera_model.py
完全なコード: chapters/02_camera/pytorch/camera.py, chapters/02_camera/pytorch/wireframe.py
"""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import math

    import marimo as mo
    import torch

    from cg_tutorial.loader import load_chapter_module

    camera = load_chapter_module("02_camera", "pytorch", "camera")
    wireframe = load_chapter_module("02_camera", "pytorch", "wireframe")
    return camera, math, mo, torch, wireframe


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第02章: ピンホールカメラとワイヤーフレーム投影

        `look_at` でビュー行列を、`perspective` で投影行列を作り、
        立方体の 8 頂点 × 12 エッジをスクリーンに描画します.
        """
    )
    return


@app.cell
def __(camera, math, torch, wireframe):
    cube = torch.tensor(
        [
            [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
            [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1],
        ],
        dtype=torch.float32,
    )
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    cam = camera.Camera(
        eye=torch.tensor([3.0, 3.0, 5.0]),
        target=torch.tensor([0.0, 0.0, 0.0]),
        up=torch.tensor([0.0, 1.0, 0.0]),
        fov_y=math.radians(45),
        aspect=1.0,
        near=0.1,
        far=100.0,
        width=256,
        height=256,
    )
    img = wireframe.render_wireframe(cam, cube, edges)
    print("image shape:", tuple(img.shape), "non-zero px:", int((img.sum(-1) > 0).sum().item()))
    return cam, cube, edges, img


@app.cell
def __(cam):
    V = cam.view_matrix()
    P = cam.projection_matrix()
    print("View:\n", V)
    print("Projection:\n", P)
    return P, V


if __name__ == "__main__":
    app.run()
