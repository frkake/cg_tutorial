"""第08章: BRDFs (PyTorch 版).

完全なコード: chapters/08_shading/pytorch/brdf.py

含める反射モデル: Lambert, Phong, Blinn-Phong, GGX microfacet.
"""
from __future__ import annotations

import math

import torch

INV_PI = 1.0 / math.pi


def lambert(albedo: torch.Tensor) -> torch.Tensor:
    """Lambert BRDF = albedo / π. 入力 (..., 3) -> (..., 3)."""
    return albedo * INV_PI


def phong(n_dot_r: torch.Tensor, specular: torch.Tensor, shininess: float) -> torch.Tensor:
    """Phong 鏡面項. n_dot_r = max(dot(reflect(L,n), V), 0)."""
    return specular * torch.clamp(n_dot_r, min=0.0) ** shininess


def blinn_phong(n_dot_h: torch.Tensor, specular: torch.Tensor, shininess: float) -> torch.Tensor:
    """Blinn-Phong. n_dot_h = max(dot(n, H), 0)."""
    return specular * torch.clamp(n_dot_h, min=0.0) ** shininess


def fresnel_schlick(cos_theta: torch.Tensor, f0: torch.Tensor) -> torch.Tensor:
    """Schlick の Fresnel 近似."""
    return f0 + (1.0 - f0) * (1.0 - cos_theta.clamp(min=0.0)) ** 5


def ndf_ggx(n_dot_h: torch.Tensor, alpha: float) -> torch.Tensor:
    """GGX (Trowbridge-Reitz) 法線分布関数."""
    a2 = alpha * alpha
    denom = n_dot_h * n_dot_h * (a2 - 1.0) + 1.0
    return a2 / (math.pi * denom * denom + 1e-8)


def g_smith_ggx(n_dot_v: torch.Tensor, n_dot_l: torch.Tensor, alpha: float) -> torch.Tensor:
    """Smith 幾何減衰項 (Schlick 近似)."""
    k = (alpha + 1.0) ** 2 / 8.0

    def g1(x: torch.Tensor) -> torch.Tensor:
        return x / (x * (1.0 - k) + k + 1e-8)

    return g1(n_dot_v) * g1(n_dot_l)


def cook_torrance(
    n: torch.Tensor,
    v: torch.Tensor,
    l: torch.Tensor,
    albedo: torch.Tensor,
    metallic: float,
    roughness: float,
) -> torch.Tensor:
    """PBR BRDF (GGX microfacet). 全入力 (..., 3), 法線は単位ベクトル想定."""
    h = v + l
    h = h / h.norm(dim=-1, keepdim=True).clamp_min(1e-8)
    n_dot_v = torch.clamp((n * v).sum(dim=-1, keepdim=True), min=1e-4)
    n_dot_l = torch.clamp((n * l).sum(dim=-1, keepdim=True), min=0.0)
    n_dot_h = torch.clamp((n * h).sum(dim=-1, keepdim=True), min=0.0)
    v_dot_h = torch.clamp((v * h).sum(dim=-1, keepdim=True), min=0.0)
    f0 = torch.full_like(albedo, 0.04) * (1.0 - metallic) + albedo * metallic
    F = fresnel_schlick(v_dot_h, f0)
    D = ndf_ggx(n_dot_h, max(roughness ** 2, 1e-4))
    G = g_smith_ggx(n_dot_v, n_dot_l, max(roughness ** 2, 1e-4))
    specular = (D * G * F) / (4.0 * n_dot_v * n_dot_l + 1e-8)
    kd = (1.0 - F) * (1.0 - metallic)
    diffuse = kd * albedo * INV_PI
    return (diffuse + specular) * n_dot_l
