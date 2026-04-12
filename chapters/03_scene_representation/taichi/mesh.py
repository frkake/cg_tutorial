"""第03章: メッシュの法線計算 (Taichi 版).

面法線と頂点法線 (面積加重平均) を Taichi カーネルで並列計算する.
PyTorch 版 (mesh.Mesh.face_normals / vertex_normals) と同一の結果が得られることを
test_representations.py で検証する.
"""
import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def _face_normals_kernel(
    verts: ti.types.ndarray(dtype=ti.f32, ndim=2),
    faces: ti.types.ndarray(dtype=ti.i32, ndim=2),
    out_fn: ti.types.ndarray(dtype=ti.f32, ndim=2),
):
    for f in range(faces.shape[0]):
        i0, i1, i2 = faces[f, 0], faces[f, 1], faces[f, 2]
        e1x = verts[i1, 0] - verts[i0, 0]
        e1y = verts[i1, 1] - verts[i0, 1]
        e1z = verts[i1, 2] - verts[i0, 2]
        e2x = verts[i2, 0] - verts[i0, 0]
        e2y = verts[i2, 1] - verts[i0, 1]
        e2z = verts[i2, 2] - verts[i0, 2]
        nx = e1y * e2z - e1z * e2y
        ny = e1z * e2x - e1x * e2z
        nz = e1x * e2y - e1y * e2x
        s = ti.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
        out_fn[f, 0] = nx / s
        out_fn[f, 1] = ny / s
        out_fn[f, 2] = nz / s


@ti.kernel
def _accumulate_weighted_vn_kernel(
    verts: ti.types.ndarray(dtype=ti.f32, ndim=2),
    faces: ti.types.ndarray(dtype=ti.i32, ndim=2),
    out_vn: ti.types.ndarray(dtype=ti.f32, ndim=2),
):
    # PyTorch 版と同じ "未正規化 face normal = 面積 * 2 * 単位法線" を頂点に積む.
    for f in range(faces.shape[0]):
        i0, i1, i2 = faces[f, 0], faces[f, 1], faces[f, 2]
        e1x = verts[i1, 0] - verts[i0, 0]
        e1y = verts[i1, 1] - verts[i0, 1]
        e1z = verts[i1, 2] - verts[i0, 2]
        e2x = verts[i2, 0] - verts[i0, 0]
        e2y = verts[i2, 1] - verts[i0, 1]
        e2z = verts[i2, 2] - verts[i0, 2]
        nx = e1y * e2z - e1z * e2y
        ny = e1z * e2x - e1x * e2z
        nz = e1x * e2y - e1y * e2x
        for k in ti.static(range(3)):
            vi = faces[f, k]
            out_vn[vi, 0] += nx
            out_vn[vi, 1] += ny
            out_vn[vi, 2] += nz


@ti.kernel
def _normalize_rows_kernel(a: ti.types.ndarray(dtype=ti.f32, ndim=2)):
    for i in range(a.shape[0]):
        s = ti.sqrt(a[i, 0] ** 2 + a[i, 1] ** 2 + a[i, 2] ** 2) + 1e-12
        a[i, 0] /= s
        a[i, 1] /= s
        a[i, 2] /= s


def _as_numpy(vertices, faces):
    v = np.ascontiguousarray(np.asarray(vertices, dtype=np.float32))
    f = np.ascontiguousarray(np.asarray(faces, dtype=np.int32))
    if v.ndim != 2 or v.shape[1] != 3:
        raise ValueError(f"vertices must be (V, 3), got {v.shape}")
    if f.ndim != 2 or f.shape[1] != 3:
        raise ValueError(f"faces must be (F, 3), got {f.shape}")
    return v, f


def compute_face_normals(vertices, faces) -> np.ndarray:
    v, f = _as_numpy(vertices, faces)
    out = np.zeros((f.shape[0], 3), dtype=np.float32)
    _face_normals_kernel(v, f, out)
    return out


def compute_vertex_normals(vertices, faces) -> np.ndarray:
    v, f = _as_numpy(vertices, faces)
    vn = np.zeros_like(v)
    _accumulate_weighted_vn_kernel(v, f, vn)
    _normalize_rows_kernel(vn)
    return vn
