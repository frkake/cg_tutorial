"""第13章: Taichi による NeRF の概念実装.

Taichi は autograd で MLP を学習させるのには不向き (PyTorch に任せる) だが、
学習済みパラメータを受け取って体積積分を並列化するといった用途には有効.
ここでは教育用に位置エンコーディング + ボリューム積分のカーネルだけを示す.

完全なコード: chapters/13_nerf/taichi/nerf.py
"""
import math

import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@ti.kernel
def positional_encoding_kernel(
    inp: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (M, 3)
    out: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (M, 3 + 3*2*L)
    num_freqs: ti.i32,
):
    M = inp.shape[0]
    for m in range(M):
        for c in ti.static(range(3)):
            out[m, c] = inp[m, c]
        for c in ti.static(range(3)):
            for k in range(num_freqs):
                freq = ti.pow(2.0, ti.f32(k)) * math.pi
                base = 3 + c * 2 * num_freqs + k * 2
                v = inp[m, c] * freq
                out[m, base + 0] = ti.sin(v)
                out[m, base + 1] = ti.cos(v)


def positional_encode(points: np.ndarray, num_freqs: int = 6) -> np.ndarray:
    """(M, 3) -> (M, 3 + 3*2*num_freqs). PyTorch 版と同一スペック."""
    out_dim = 3 + 3 * 2 * num_freqs
    out = np.zeros((points.shape[0], out_dim), dtype=np.float32)
    positional_encoding_kernel(points.astype(np.float32), out, num_freqs)
    return out


@ti.kernel
def volume_composite_kernel(
    sigma: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (R, N)
    color: ti.types.ndarray(dtype=ti.f32, ndim=3),  # (R, N, 3)
    delta: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (R, N)
    out_rgb: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (R, 3)
):
    R = sigma.shape[0]
    N = sigma.shape[1]
    for r in range(R):
        T = 1.0
        cr = 0.0
        cg = 0.0
        cb = 0.0
        for i in range(N):
            a = 1.0 - ti.exp(-sigma[r, i] * delta[r, i])
            w = T * a
            cr += w * color[r, i, 0]
            cg += w * color[r, i, 1]
            cb += w * color[r, i, 2]
            T *= 1.0 - a
        out_rgb[r, 0] = cr
        out_rgb[r, 1] = cg
        out_rgb[r, 2] = cb


def composite(sigma: np.ndarray, color: np.ndarray, delta: np.ndarray) -> np.ndarray:
    out = np.zeros((sigma.shape[0], 3), dtype=np.float32)
    volume_composite_kernel(sigma.astype(np.float32), color.astype(np.float32), delta.astype(np.float32), out)
    return out
