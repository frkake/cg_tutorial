"""第12章: 微分可能レンダリング (Taichi 版).

Taichi の自動微分 (`ti.ad.Tape`) を使い, ソフトディスクの
中心位置・色を勾配降下で最適化する. 簡素化のため画像は
モノクロ (単チャネル) + 単色. 目的は autodiff テープの
API を確かめること.

使い方:
    diff = optimize_disk_center(target_np, iters=80, lr=0.05)

完全なコード: chapters/12_differentiable/taichi/diff_render.py
"""
import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()

H = 32
W = 32

center = ti.Vector.field(2, ti.f32, shape=(), needs_grad=True)
image = ti.field(ti.f32, shape=(H, W), needs_grad=True)
target = ti.field(ti.f32, shape=(H, W))
loss = ti.field(ti.f32, shape=(), needs_grad=True)


@ti.kernel
def render():
    for i, j in ti.ndrange(H, W):
        x = 2.0 * ti.cast(j, ti.f32) / ti.cast(W, ti.f32) - 1.0
        y = 2.0 * ti.cast(i, ti.f32) / ti.cast(H, ti.f32) - 1.0
        d2 = (x - center[None][0]) ** 2 + (y - center[None][1]) ** 2
        image[i, j] = 1.0 / (1.0 + ti.exp(20.0 * (d2 - 0.09)))


_INV_N = 1.0 / float(H * W)


@ti.kernel
def compute_loss():
    for i, j in ti.ndrange(H, W):
        diff = image[i, j] - target[i, j]
        loss[None] += diff * diff * _INV_N


def optimize_disk_center(
    target_np: np.ndarray,
    init_center: tuple[float, float] = (-0.3, -0.3),
    iters: int = 80,
    lr: float = 0.1,
) -> tuple[np.ndarray, list[float]]:
    """Taichi autodiff でディスク中心を target に合わせる."""
    assert target_np.shape == (H, W), f"expected {(H, W)}, got {target_np.shape}"
    target.from_numpy(target_np.astype(np.float32))
    center[None] = ti.Vector(list(init_center))

    history: list[float] = []
    for _ in range(iters):
        loss[None] = 0.0
        with ti.ad.Tape(loss=loss):
            render()
            compute_loss()
        g = center.grad[None]
        c = center[None]
        center[None] = ti.Vector([c[0] - lr * g[0], c[1] - lr * g[1]])
        history.append(float(loss[None]))
    return np.array([center[None][0], center[None][1]], dtype=np.float32), history
