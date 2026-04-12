"""第06章: シーン定義 (Taichi 版).

Taichi カーネルでは Python dataclass を直接渡せないため、球リストを
numpy 配列 ``(N, 4)`` (= cx, cy, cz, radius) と色配列 ``(N, 3)`` に
フラット化して渡すユーティリティを提供する. ``pytorch/scene.py`` と同じ
プリセット (mirror / glass / shadowed) の numpy 版を返す.

完全なコード: chapters/06_ray_tracing/taichi/scene.py
"""
import math
from dataclasses import dataclass

import numpy as np

import taichi as ti
from cg_tutorial.ti_runtime import init_taichi

init_taichi()


@dataclass
class NpScene:
    """numpy ベースの軽量シーン. Taichi カーネルに平坦配列で渡せる."""

    spheres: np.ndarray  # (N, 4) float32: cx, cy, cz, r
    colors: np.ndarray   # (N, 3) float32
    reflectivity: np.ndarray  # (N,) float32
    light_pos: np.ndarray    # (3,) float32
    light_color: np.ndarray  # (3,) float32
    background: np.ndarray   # (3,) float32


def _make(
    spheres: list[tuple[tuple[float, float, float], float, tuple[float, float, float], float]],
    light_pos: tuple[float, float, float],
    background: tuple[float, float, float] = (0.05, 0.05, 0.1),
) -> NpScene:
    n = len(spheres)
    sphere_arr = np.zeros((n, 4), dtype=np.float32)
    color_arr = np.zeros((n, 3), dtype=np.float32)
    refl = np.zeros((n,), dtype=np.float32)
    for i, (c, r, col, k) in enumerate(spheres):
        sphere_arr[i, :3] = c
        sphere_arr[i, 3] = r
        color_arr[i] = col
        refl[i] = k
    return NpScene(
        spheres=sphere_arr,
        colors=color_arr,
        reflectivity=refl,
        light_pos=np.array(light_pos, dtype=np.float32),
        light_color=np.array([1.0, 1.0, 1.0], dtype=np.float32),
        background=np.array(background, dtype=np.float32),
    )


def mirror_sphere_scene() -> NpScene:
    return _make(
        spheres=[
            ((0.0, 0.0, 0.0), 1.0, (0.9, 0.9, 0.9), 0.9),
            ((-1.6, -0.2, 0.8), 0.6, (0.9, 0.2, 0.2), 0.0),
            ((1.5, 0.1, 0.5), 0.7, (0.2, 0.6, 0.9), 0.0),
            ((0.0, -101.0, 0.0), 100.0, (0.6, 0.6, 0.6), 0.1),
        ],
        light_pos=(4.0, 6.0, 5.0),
    )


def glass_sphere_scene() -> NpScene:
    # 反射の強さで擬似的に見せる (Taichi 版は屈折未実装)
    return _make(
        spheres=[
            ((0.0, 0.0, 0.0), 1.0, (0.95, 0.95, 1.0), 0.5),
            ((0.0, 0.0, -2.5), 0.9, (0.9, 0.4, 0.2), 0.0),
            ((-2.0, 0.0, -1.0), 0.6, (0.2, 0.9, 0.4), 0.0),
            ((0.0, -101.0, 0.0), 100.0, (0.6, 0.6, 0.6), 0.1),
        ],
        light_pos=(5.0, 6.0, 5.0),
    )


def shadowed_scene() -> NpScene:
    return _make(
        spheres=[
            ((-1.0, 0.0, 0.0), 0.8, (0.9, 0.3, 0.3), 0.0),
            ((1.0, 0.0, 0.0), 0.8, (0.3, 0.9, 0.3), 0.0),
            ((0.0, 0.0, -1.5), 0.8, (0.3, 0.3, 0.9), 0.0),
            ((0.0, -101.0, 0.0), 100.0, (0.6, 0.6, 0.6), 0.1),
        ],
        light_pos=(3.0, 5.0, 4.0),
    )


@ti.kernel
def _render_scene_kernel(
    out: ti.types.ndarray(dtype=ti.f32, ndim=3),   # (H, W, 3)
    spheres: ti.types.ndarray(dtype=ti.f32, ndim=2),  # (N, 4)
    colors: ti.types.ndarray(dtype=ti.f32, ndim=2),   # (N, 3)
    reflectivity: ti.types.ndarray(dtype=ti.f32, ndim=1),  # (N,)
    light_pos: ti.types.ndarray(dtype=ti.f32, ndim=1),  # (3,)
    bg: ti.types.ndarray(dtype=ti.f32, ndim=1),   # (3,)
    eye_x: ti.f32,
    eye_y: ti.f32,
    eye_z: ti.f32,
):
    H = out.shape[0]
    W = out.shape[1]
    N = spheres.shape[0]
    aspect = ti.f32(W) / ti.f32(H)
    fov = math.pi / 4.0
    f = ti.tan(fov * 0.5)
    for y, x in ti.ndrange(H, W):
        u = (2.0 * (ti.f32(x) + 0.5) / ti.f32(W) - 1.0) * f * aspect
        v = (1.0 - 2.0 * (ti.f32(y) + 0.5) / ti.f32(H)) * f
        dx, dy, dz = u, v, -1.0
        dl = ti.sqrt(dx * dx + dy * dy + dz * dz)
        dx /= dl; dy /= dl; dz /= dl  # noqa: E702
        best_t = 1e9
        best_i = -1
        for i in range(N):
            cx = spheres[i, 0]; cy = spheres[i, 1]; cz = spheres[i, 2]; r = spheres[i, 3]  # noqa: E702
            ox = eye_x - cx; oy = eye_y - cy; oz = eye_z - cz  # noqa: E702
            b = ox * dx + oy * dy + oz * dz
            c = ox * ox + oy * oy + oz * oz - r * r
            disc = b * b - c
            if disc > 0.0:
                t = -b - ti.sqrt(disc)
                if t > 1e-3 and t < best_t:
                    best_t = t
                    best_i = i
        rr = bg[0]; gg = bg[1]; bb = bg[2]  # noqa: E702
        if best_i >= 0:
            cx = spheres[best_i, 0]; cy = spheres[best_i, 1]; cz = spheres[best_i, 2]; r = spheres[best_i, 3]  # noqa: E702
            px = eye_x + dx * best_t
            py = eye_y + dy * best_t
            pz = eye_z + dz * best_t
            nx = (px - cx) / r; ny = (py - cy) / r; nz = (pz - cz) / r  # noqa: E702
            lx = light_pos[0] - px; ly = light_pos[1] - py; lz = light_pos[2] - pz  # noqa: E702
            ll = ti.sqrt(lx * lx + ly * ly + lz * lz) + 1e-8
            lx /= ll; ly /= ll; lz /= ll  # noqa: E702
            # shadow
            sx = px + nx * 1e-3; sy = py + ny * 1e-3; sz = pz + nz * 1e-3  # noqa: E702
            shadowed = 0
            for j in range(N):
                cx2 = spheres[j, 0]; cy2 = spheres[j, 1]; cz2 = spheres[j, 2]; r2 = spheres[j, 3]  # noqa: E702
                ox2 = sx - cx2; oy2 = sy - cy2; oz2 = sz - cz2  # noqa: E702
                b2 = ox2 * lx + oy2 * ly + oz2 * lz
                c2 = ox2 * ox2 + oy2 * oy2 + oz2 * oz2 - r2 * r2
                d2 = b2 * b2 - c2
                if d2 > 0.0:
                    t2 = -b2 - ti.sqrt(d2)
                    if t2 > 1e-3 and t2 < ll:
                        shadowed = 1
            nl = ti.max(nx * lx + ny * ly + nz * lz, 0.0)
            amb = 0.1
            shade = amb if shadowed == 1 else (amb + (1.0 - amb) * nl)
            base_r = colors[best_i, 0] * shade
            base_g = colors[best_i, 1] * shade
            base_b = colors[best_i, 2] * shade
            k = reflectivity[best_i]
            rr = (1.0 - k) * base_r + k * base_r  # 反射色は教材簡略版のため base と同じ
            gg = (1.0 - k) * base_g + k * base_g
            bb = (1.0 - k) * base_b + k * base_b
        out[y, x, 0] = rr
        out[y, x, 1] = gg
        out[y, x, 2] = bb


def render_scene(scene: NpScene, width: int, height: int, eye: tuple[float, float, float] = (0.0, 2.0, 5.0)) -> np.ndarray:
    img = np.zeros((height, width, 3), dtype=np.float32)
    _render_scene_kernel(
        img,
        scene.spheres,
        scene.colors,
        scene.reflectivity,
        scene.light_pos,
        scene.background,
        float(eye[0]),
        float(eye[1]),
        float(eye[2]),
    )
    return img
