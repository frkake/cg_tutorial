"""第05章: 統合レンダラ (Taichi 版).

PyTorch 版と同じ入力 (頂点 / 面 / camera) を受け取り、内部で Taichi 版
ラスタライザを呼ぶ薄いラッパ. 教材では Taichi カーネルの使い方に集中し、
行列演算や投影は numpy に任せる.

完全なコード: chapters/05_rasterization/taichi/render.py
"""
import numpy as np

from cg_tutorial.loader import load_chapter_module

_rz = load_chapter_module("05_rasterization", "taichi", "rasterizer")


def render_mesh_flat_np(
    vertices: np.ndarray,  # (V, 3)
    faces: np.ndarray,  # (F, 3) int
    pixels: np.ndarray,  # (V, 2) スクリーン座標 (camera で事前計算)
    depths: np.ndarray,  # (V,) NDC z
    height: int,
    width: int,
) -> tuple[np.ndarray, np.ndarray]:
    """フラットシェーディング. 面法線から色を作り、Taichi ラスタライザに流す.

    戻り値: color (H, W, 3), depth (H, W).
    """
    faces = faces.astype(np.int64)
    tris_2d = pixels[faces]  # (F, 3, 2)
    tris_z = depths[faces]  # (F, 3)
    fv = vertices[faces]  # (F, 3, 3)
    e1 = fv[:, 1] - fv[:, 0]
    e2 = fv[:, 2] - fv[:, 0]
    n = np.cross(e1, e2)
    nn = np.linalg.norm(n, axis=-1, keepdims=True)
    nn = np.clip(nn, 1e-12, None)
    n = n / nn
    base = n * 0.5 + 0.5  # (F, 3)
    tris_color = np.broadcast_to(base[:, None, :], (base.shape[0], 3, 3)).copy()
    return _rz.rasterize_np(
        tris_2d.astype(np.float32),
        tris_z.astype(np.float32),
        tris_color.astype(np.float32),
        height,
        width,
    )
