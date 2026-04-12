"""marimo 原本: 第06章 Whitted レイトレーシングの可視化.

実行: uv run marimo edit chapters/06_ray_tracing/notebooks/01_ray_tracing.py
完全なコード: chapters/06_ray_tracing/pytorch/
"""

import marimo

__generated_with__ = "0.23"
app = marimo.App(width="medium")


@app.cell
def __():
    import marimo as mo
    import torch

    from cg_tutorial.loader import load_chapter_module

    whitted = load_chapter_module("06_ray_tracing", "pytorch", "whitted")
    scene_mod = load_chapter_module("06_ray_tracing", "pytorch", "scene")
    reflection = load_chapter_module("06_ray_tracing", "pytorch", "reflection")
    refraction = load_chapter_module("06_ray_tracing", "pytorch", "refraction")
    return mo, whitted, scene_mod, reflection, refraction, torch


@app.cell
def __(mo):
    mo.md(
        r"""
        # 第06章: レイトレーシングの基礎

        1 ピクセル 1 本のレイを飛ばし、ヒット → 影判定 → 反射/屈折 → 再帰
        という流れで画像を生成します。本ノートでは ``scene_mod`` のプリセット
        (ミラー球 / ガラス球 / 影シーン) を小さい解像度でレンダリングして
        それぞれの見た目の違いを確認します。
        """
    )
    return


@app.cell
def __(scene_mod, whitted, torch):
    scene = scene_mod.mirror_sphere_scene()
    img_mirror = whitted.render(
        128, 128, scene.spheres, scene.light, eye=torch.tensor([0.0, 2.0, 5.0]), depth=3
    )
    return img_mirror, scene


@app.cell
def __(scene_mod, whitted, torch):
    shadowed = scene_mod.shadowed_scene()
    img_shadow = whitted.render(
        128,
        128,
        shadowed.spheres,
        shadowed.light,
        eye=torch.tensor([0.0, 2.0, 5.0]),
        depth=2,
    )
    return img_shadow, shadowed


@app.cell
def __(img_mirror, img_shadow):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(8, 4))
    axes[0].imshow(img_mirror.clamp(0, 1).numpy())
    axes[0].set_title("mirror sphere scene")
    axes[0].axis("off")
    axes[1].imshow(img_shadow.clamp(0, 1).numpy())
    axes[1].set_title("shadowed scene")
    axes[1].axis("off")
    plt.tight_layout()
    plt.show()
    return axes, fig, plt


@app.cell
def __(mo):
    mo.md(
        r"""
        ## 反射・屈折のベクトル復習
        - 反射: ``r = d - 2 (d·n) n``
        - 屈折 (Snell): ``η1 sinθ1 = η2 sinθ2`` — 全反射の場合は反射で代替。
        """
    )
    return


@app.cell
def __(reflection, refraction, torch):
    d = torch.tensor([[0.3, -0.7, -0.5]])
    d = d / d.norm()
    n = torch.tensor([[0.0, 1.0, 0.0]])
    r = reflection.reflect(d, n)
    t, valid = refraction.refract(d, n, ior=1.5)
    return d, n, r, t, valid


if __name__ == "__main__":
    app.run()
