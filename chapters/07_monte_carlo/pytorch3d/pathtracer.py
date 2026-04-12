"""第07章: パストレーサー (PyTorch3D 版 — 概念対応).

PyTorch3D には完全な経路追跡 (Monte Carlo path tracer) の API は存在しない.
本モジュールは **概念的対応** として、PyTorch3D のボリュームレンダリング
(NeRF 系) API の考え方がパストレーシングとどう対応するかを示し、
実際の計算は最小限のレイマーチ風アナログに留める.

対応表:

| パストレーシング                                   | PyTorch3D のアナログ                                    |
|----------------------------------------------------|---------------------------------------------------------|
| レイ生成 (カメラ)                                  | ``pytorch3d.renderer.NDCMultinomialRaysampler``         |
| 反射経路の積分                                     | ``pytorch3d.renderer.EmissionAbsorptionRaymarcher``      |
| 光輸送 ∫ f Li cosθ dω                              | ボリューム内 radiance σ·c の前方積分                   |
| モンテカルロ推定 (高分散)                          | 決定論的積分 (分散 0 だがエネルギー保存は密度モデル依存) |

実装としては ``render_sphere_density`` のみを提供し、
「パストレーサーで球を描いた結果」と見た目だけを一致させる簡易関数として
ふるまう. PyTorch3D がインストールされていない環境では import エラーに
せず, ``HAS_PYTORCH3D = False`` を露出する.

完全なコード: chapters/07_monte_carlo/pytorch3d/pathtracer.py
"""
from __future__ import annotations

import math

import torch

try:
    import pytorch3d  # noqa: F401

    HAS_PYTORCH3D = True
except Exception:  # pragma: no cover - 環境依存
    HAS_PYTORCH3D = False


def render_sphere_density(
    width: int,
    height: int,
    sphere_center: torch.Tensor,
    sphere_radius: float,
    albedo: torch.Tensor,
    n_samples: int = 32,
) -> torch.Tensor:
    """球をボリューム密度でレイマーチする最小限のアナログ.

    パストレーシング的な多重散乱は行わず、emission-absorption で
    「球内部は密度 σ で, 色は albedo」という素朴なモデルを解く.
    そのため結果は PyTorch 版パストレーサーとはピクセル一致しないが、
    章の概念 (レイ→サンプル→前方積分) を PyTorch3D 風 API で表現する
    教材用の最小例として機能する.
    """
    aspect = width / height
    f = math.tan(math.radians(45) * 0.5)
    ys = torch.linspace(1.0 - 1.0 / height, -1.0 + 1.0 / height, height)
    xs = torch.linspace(-1.0 + 1.0 / width, 1.0 - 1.0 / width, width)
    yy, xx = torch.meshgrid(ys, xs, indexing="ij")
    dirs = torch.stack([xx * aspect * f, yy * f, -torch.ones_like(xx)], dim=-1)
    dirs = dirs / dirs.norm(dim=-1, keepdim=True)
    eye = torch.tensor([0.0, 0.0, 4.0])

    t = torch.linspace(0.0, 8.0, n_samples)  # (N,)
    # 点 = eye + t * dir
    pts = eye + t[:, None, None, None] * dirs.unsqueeze(0)  # (N, H, W, 3)
    dist = (pts - sphere_center).norm(dim=-1)  # (N, H, W)
    inside = (dist < sphere_radius).float()
    sigma = 2.0 * inside
    dt = (t[1] - t[0]).item()
    # emission-absorption: C = Σ T_i (1 - exp(-σ_i dt)) c_i
    alpha = 1.0 - torch.exp(-sigma * dt)
    T = torch.cumprod(torch.cat([torch.ones_like(alpha[:1]), 1.0 - alpha[:-1]], dim=0), dim=0)
    weights = T * alpha  # (N, H, W)
    color = (weights.unsqueeze(-1) * albedo.view(1, 1, 1, 3)).sum(dim=0)  # (H, W, 3)
    return color
