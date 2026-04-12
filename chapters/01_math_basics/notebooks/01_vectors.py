"""marimo 原本: 第01章 ベクトル演算の可視化.

実行: uv run marimo edit chapters/01_math_basics/notebooks/01_vectors.py
Jupyter 変換: uv run python scripts/convert_notebooks.py chapters/01_math_basics/notebooks/01_vectors.py
原本は本 marimo ファイル. 完全なコードは chapters/01_math_basics/pytorch/vectors.py.
"""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo
    import torch

    from cg_tutorial.loader import load_chapter_module

    vectors = load_chapter_module("01_math_basics", "pytorch", "vectors")
    return mo, torch, vectors


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第01章: ベクトル演算

        本ノートブックでは、3D ベクトルの基本演算（内積・外積・正規化）を
        対話的に確認します。完全な実装は
        `chapters/01_math_basics/pytorch/vectors.py` にあります。
        """
    )
    return


@app.cell
def __(torch, vectors):
    a = torch.tensor([1.0, 2.0, 3.0])
    b = torch.tensor([4.0, -5.0, 6.0])
    print("a · b =", vectors.dot(a, b).item())
    print("a × b =", vectors.cross(a, b).tolist())
    print("|a|  =", vectors.length(a).item())
    print("â    =", vectors.normalize(a).tolist())
    return a, b


if __name__ == "__main__":
    app.run()
