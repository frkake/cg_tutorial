"""第14章: 3DGS レンダラ (Taichi 版).

完全なコード: chapters/14_gaussian_splatting/taichi/render.py

PyTorch 版と同じ projection を使って 3D Gaussian をスクリーンに落とし,
Taichi カーネルでラスタライズする橋渡しモジュール.
"""
import numpy as np
import torch

from cg_tutorial.loader import load_chapter_module

_g = load_chapter_module("14_gaussian_splatting", "pytorch", "gaussian")
_proj = load_chapter_module("14_gaussian_splatting", "pytorch", "projection")
_ti_spl = load_chapter_module("14_gaussian_splatting", "taichi", "splatting")


def render_numpy(model, cam) -> np.ndarray:
    """GaussianModel と PinholeCamera を受け取り numpy 画像を返す (推論のみ)."""
    with torch.no_grad():
        cov3d = model.covariance_3d()
        uv, cov2d, depth = _proj.project_gaussians(model.position, cov3d, cam)
    return _ti_spl.rasterize_numpy(
        uv.cpu().numpy(),
        cov2d.cpu().numpy(),
        depth.cpu().numpy(),
        model.opacity().detach().cpu().numpy(),
        model.color.detach().clamp(0, 1).cpu().numpy(),
        cam.height,
        cam.width,
    )
