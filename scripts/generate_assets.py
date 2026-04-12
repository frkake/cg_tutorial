"""プロシージャルにメッシュ / テクスチャを生成するスクリプト.

実行:
    uv run python scripts/generate_assets.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def write_obj(path: Path, vertices: np.ndarray, faces: np.ndarray, *, vt: np.ndarray | None = None) -> None:
    """(V, 3) 頂点と (F, 3) 面から OBJ を書き出す (1 始まりのインデックスに注意)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = [f"# generated {path.name}"]
    for v in vertices:
        lines.append(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}")
    if vt is not None:
        for t in vt:
            lines.append(f"vt {t[0]:.6f} {t[1]:.6f}")
    for f in faces:
        if vt is not None:
            lines.append("f " + " ".join(f"{i + 1}/{i + 1}" for i in f))
        else:
            lines.append("f " + " ".join(str(i + 1) for i in f))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_cube() -> tuple[np.ndarray, np.ndarray]:
    v = np.array(
        [
            [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
            [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1],
        ],
        dtype=np.float32,
    )
    f = np.array(
        [
            [0, 2, 1], [0, 3, 2],  # -Z
            [4, 5, 6], [4, 6, 7],  # +Z
            [0, 1, 5], [0, 5, 4],  # -Y
            [2, 3, 7], [2, 7, 6],  # +Y
            [1, 2, 6], [1, 6, 5],  # +X
            [0, 4, 7], [0, 7, 3],  # -X
        ],
        dtype=np.int64,
    )
    return v, f


def make_sphere(n_u: int = 32, n_v: int = 16, radius: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    """UV 球: 経度 n_u × 緯度 n_v."""
    us = np.linspace(0, 2 * np.pi, n_u + 1)[:-1]
    vs = np.linspace(0, np.pi, n_v + 1)
    verts = []
    for v in vs:
        for u in us:
            x = radius * np.sin(v) * np.cos(u)
            y = radius * np.cos(v)
            z = radius * np.sin(v) * np.sin(u)
            verts.append([x, y, z])
    verts_arr = np.array(verts, dtype=np.float32)

    faces = []
    for j in range(n_v):
        for i in range(n_u):
            a = j * n_u + i
            b = j * n_u + (i + 1) % n_u
            c = (j + 1) * n_u + i
            d = (j + 1) * n_u + (i + 1) % n_u
            faces.append([a, c, b])
            faces.append([b, c, d])
    return verts_arr, np.array(faces, dtype=np.int64)


def make_checkerboard(size: int = 256, tiles: int = 8) -> np.ndarray:
    """チェッカーボード (size, size, 3) uint8."""
    img = np.zeros((size, size, 3), dtype=np.uint8)
    step = size // tiles
    for j in range(tiles):
        for i in range(tiles):
            if (i + j) % 2 == 0:
                img[j * step : (j + 1) * step, i * step : (i + 1) * step] = 230
            else:
                img[j * step : (j + 1) * step, i * step : (i + 1) * step] = 40
    return img


def main() -> None:
    import imageio.v3 as iio

    mesh_dir = ASSETS / "meshes"
    tex_dir = ASSETS / "textures"
    v, f = make_cube()
    write_obj(mesh_dir / "cube.obj", v, f)
    v, f = make_sphere()
    write_obj(mesh_dir / "sphere.obj", v, f)
    v, f = make_sphere(n_u=16, n_v=8, radius=0.5)
    write_obj(mesh_dir / "sphere_small.obj", v, f)

    tex_dir.mkdir(parents=True, exist_ok=True)
    iio.imwrite(tex_dir / "checkerboard.png", make_checkerboard())
    print(f"✓ generated assets in {ASSETS}")


if __name__ == "__main__":
    main()
