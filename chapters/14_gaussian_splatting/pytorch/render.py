"""第14章: レンダラ統合 (PyTorch 版).

完全なコード: chapters/14_gaussian_splatting/pytorch/render.py

GaussianModel + カメラ → 画像 (H, W, 3) を作るフロントエンド.
"""
from __future__ import annotations

import torch

from cg_tutorial.loader import load_chapter_module

_g = load_chapter_module("14_gaussian_splatting", "pytorch", "gaussian")
_proj = load_chapter_module("14_gaussian_splatting", "pytorch", "projection")
_spl = load_chapter_module("14_gaussian_splatting", "pytorch", "splatting")


def render(
    model: _g.GaussianModel,
    cam: _proj.PinholeCamera,
    bg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> torch.Tensor:
    """(H, W, 3) を返す. autograd を通す."""
    cov3d = model.covariance_3d()
    uv, cov2d, depth = _proj.project_gaussians(model.position, cov3d, cam)
    color = model.color.clamp(0.0, 1.0)
    return _spl.rasterize(
        uv, cov2d, depth, model.opacity(), color, cam.height, cam.width, bg=bg
    )
