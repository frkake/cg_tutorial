"""第02章: ワイヤーフレームレンダラ (Taichi 版).

PyTorch 版 (chapters/02_camera/pytorch/wireframe.py) と同じインタフェースで
ワイヤーフレーム画像を生成する. 内部では以下を Taichi カーネルで行う:

1. (M*V) 行列を点群に適用して NDC を得る
2. NDC → 画素座標
3. Bresenham で各エッジを画像に描画

完全なコード: chapters/02_camera/taichi/wireframe.py
"""

import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def project_and_to_pixel_kernel(
    points: ti.types.ndarray(dtype=ti.f32, ndim=2),
    mvp: ti.types.ndarray(dtype=ti.f32, ndim=2),
    width: ti.i32,
    height: ti.i32,
    out_pix: ti.types.ndarray(dtype=ti.f32, ndim=2),
    out_depth: ti.types.ndarray(dtype=ti.f32, ndim=1),
):
    """(N, 3) 点群に 4x4 MVP を適用し、(N, 2) 画素座標 + (N,) NDC 深度を書く."""
    for i in range(points.shape[0]):
        x = (
            points[i, 0] * mvp[0, 0]
            + points[i, 1] * mvp[0, 1]
            + points[i, 2] * mvp[0, 2]
            + mvp[0, 3]
        )
        y = (
            points[i, 0] * mvp[1, 0]
            + points[i, 1] * mvp[1, 1]
            + points[i, 2] * mvp[1, 2]
            + mvp[1, 3]
        )
        z = (
            points[i, 0] * mvp[2, 0]
            + points[i, 1] * mvp[2, 1]
            + points[i, 2] * mvp[2, 2]
            + mvp[2, 3]
        )
        w = (
            points[i, 0] * mvp[3, 0]
            + points[i, 1] * mvp[3, 1]
            + points[i, 2] * mvp[3, 2]
            + mvp[3, 3]
        )
        inv_w = 1.0 / w if ti.abs(w) > 1e-12 else 1.0
        ndc_x = x * inv_w
        ndc_y = y * inv_w
        ndc_z = z * inv_w
        out_pix[i, 0] = (ndc_x + 1.0) * 0.5 * width
        out_pix[i, 1] = (1.0 - (ndc_y + 1.0) * 0.5) * height
        out_depth[i] = ndc_z


@ti.kernel
def draw_lines_kernel(
    img: ti.types.ndarray(dtype=ti.f32, ndim=3),
    pix: ti.types.ndarray(dtype=ti.f32, ndim=2),
    depth: ti.types.ndarray(dtype=ti.f32, ndim=1),
    edges: ti.types.ndarray(dtype=ti.i32, ndim=2),
):
    """各エッジを Bresenham で描画する. img: (H, W, 3).

    Taichi ではループ自動並列化を避けるため、エッジ単位で ti.loop_config(serialize=True)
    を付けて逐次化する. 同じ画素へ複数エッジが書き込むこともあるが、ワイヤーフレームの
    可視化用途では問題にならない.
    """
    H = img.shape[0]
    W = img.shape[1]
    ti.loop_config(serialize=True)
    for e in range(edges.shape[0]):
        a = edges[e, 0]
        b = edges[e, 1]
        da = depth[a]
        db = depth[b]
        if da >= -1.0 and da <= 1.0 and db >= -1.0 and db <= 1.0:
            x0 = ti.i32(pix[a, 0])
            y0 = ti.i32(pix[a, 1])
            x1 = ti.i32(pix[b, 0])
            y1 = ti.i32(pix[b, 1])
            dx = ti.abs(x1 - x0)
            dy = -ti.abs(y1 - y0)
            sx = 1 if x0 < x1 else -1
            sy = 1 if y0 < y1 else -1
            err = dx + dy
            done = 0
            while done == 0:
                if x0 >= 0 and x0 < W and y0 >= 0 and y0 < H:
                    img[y0, x0, 0] = 1.0
                    img[y0, x0, 1] = 1.0
                    img[y0, x0, 2] = 1.0
                if x0 == x1 and y0 == y1:
                    done = 1
                else:
                    e2 = 2 * err
                    if e2 >= dy:
                        err += dy
                        x0 += sx
                    if e2 <= dx:
                        err += dx
                        y0 += sy


def render_wireframe(
    vertices_np: np.ndarray,
    edges_np: np.ndarray,
    mvp_np: np.ndarray,
    width: int,
    height: int,
) -> np.ndarray:
    """(H, W, 3) float32 画像を numpy で返す.

    - vertices_np: (N, 3)
    - edges_np: (E, 2) int
    - mvp_np: (4, 4) プロジェクション × ビュー
    """
    verts = vertices_np.astype(np.float32)
    mvp = mvp_np.astype(np.float32)
    edges = edges_np.astype(np.int32)
    n = verts.shape[0]
    pix = np.zeros((n, 2), dtype=np.float32)
    depth = np.zeros((n,), dtype=np.float32)
    project_and_to_pixel_kernel(verts, mvp, width, height, pix, depth)
    img = np.zeros((height, width, 3), dtype=np.float32)
    draw_lines_kernel(img, pix, depth, edges)
    return img
