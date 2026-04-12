"""第01章 デモ: 変換の可視化.

立方体を各種変換で動かして、3 つのサブプロットに並べて保存する.
出力: chapters/01_math_basics/outputs/transforms_demo.png

実行:
    uv run python chapters/01_math_basics/pytorch/demo.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import torch

# 自身を import path に追加して兄弟ファイルを扱えるようにする
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import transforms as T  # noqa: E402

ROOT = _HERE.parent
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

# 単位立方体の頂点 (8, 3)
CUBE = torch.tensor(
    [
        [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
        [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1],
    ],
    dtype=torch.float32,
)


def render_cube(ax: plt.Axes, M: torch.Tensor, title: str) -> None:
    p = T.apply_to_points(M, CUBE).numpy()
    # 全12 辺
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    for a, b in edges:
        ax.plot(*zip(p[a], p[b], strict=False), color="steelblue")
    ax.set_title(title, fontsize=10)
    ax.set_xlim(-3, 3)
    ax.set_ylim(-3, 3)
    ax.set_zlim(-3, 3)
    ax.set_box_aspect([1, 1, 1])


def main() -> None:
    cases = [
        ("identity", T.identity()),
        ("translate (2,0,0)", T.translate((2.0, 0.0, 0.0))),
        ("rotate_y 45°", T.rotate_y(math.pi / 4)),
        ("scale 0.5", T.scale(0.5)),
        ("T·R compose", T.compose(T.translate((1.5, 0, 0)), T.rotate_z(math.pi / 6))),
        ("full TRS", T.compose(
            T.translate((0, 1, 0)), T.rotate_x(math.pi / 6), T.scale((1.5, 0.5, 1.0))
        )),
    ]
    fig = plt.figure(figsize=(12, 8))
    for i, (name, M) in enumerate(cases):
        ax = fig.add_subplot(2, 3, i + 1, projection="3d")
        render_cube(ax, M, name)
    fig.suptitle("Chapter 01: transform demo", fontsize=14)
    fig.tight_layout()
    out = OUT / "transforms_demo.png"
    fig.savefig(out, dpi=120)
    plt.close(fig)
    print(f"✓ saved {out}")


if __name__ == "__main__":
    main()
