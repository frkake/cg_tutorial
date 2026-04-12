"""第06章: 屈折レイの計算 (PyTorch 版, Snell の法則).

Snell の法則 ``n1 sinθ1 = n2 sinθ2`` をベクトル形式で解く.
全反射 (total internal reflection) の場合は反射方向を返す. 入射側の判定は
``cosθ = -d · n`` の符号で行い、負 (= 内側から外への入射) の場合は法線と
屈折率比を反転する.

完全なコード: chapters/06_ray_tracing/pytorch/refraction.py
"""
from __future__ import annotations

import torch


def refract(
    direction: torch.Tensor,
    normal: torch.Tensor,
    ior: float,
) -> tuple[torch.Tensor, torch.Tensor]:
    """屈折方向を計算する. 全反射の場合はフラグを立てて反射方向を返す.

    Args:
        direction: (..., 3) 入射方向 (単位ベクトル).
        normal:    (..., 3) 外向き単位法線.
        ior:       物体の屈折率 (真空 = 1, 入射側は 1 を仮定).

    Returns:
        (refracted, valid) — refracted: (..., 3) 屈折方向 (単位), valid: (...,) bool.
        valid=False の画素は全反射なので呼び出し側は反射方向を使う.
    """
    cos_i = -(direction * normal).sum(dim=-1, keepdim=True)  # (...,1)
    # 入射側/出射側を判定して eta と法線を整える
    entering = cos_i > 0.0
    n = torch.where(entering, normal, -normal)
    cos_i = cos_i.abs()
    eta = torch.where(entering, torch.full_like(cos_i, 1.0 / ior), torch.full_like(cos_i, ior))
    # Snell: sin^2 θt = eta^2 (1 - cos^2 θi)
    sin2_t = eta * eta * (1.0 - cos_i * cos_i)
    valid = (sin2_t <= 1.0).squeeze(-1)
    cos_t = torch.sqrt(torch.clamp(1.0 - sin2_t, min=0.0))
    refracted = eta * direction + (eta * cos_i - cos_t) * n
    refracted = refracted / refracted.norm(dim=-1, keepdim=True).clamp_min(1e-8)
    return refracted, valid
