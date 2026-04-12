"""第14章: 密度化 (densification) と剪定 (pruning) — 概念版.

完全なコード: chapters/14_gaussian_splatting/pytorch/densification.py

実 3DGS 実装では視錐台内の勾配蓄積量と 2D 面積から split/clone を判定するが、
ここでは学習トイモデルとして以下だけを行う:

    - prune   : 不透明度が閾値未満 → 削除
    - clone   : 位置勾配ノルムが閾値以上 & スケール小 → 同じパラメータで複製
    - split   : 位置勾配ノルムが閾値以上 & スケール大 → 中心を摂動して 2 つに分割

本関数は新しい GaussianModel を返す (in-place ではない).
"""
from __future__ import annotations

import torch

from cg_tutorial.loader import load_chapter_module

_g = load_chapter_module("14_gaussian_splatting", "pytorch", "gaussian")


def _concat_params(
    a: _g.GaussianModel, extras: dict[str, torch.Tensor]
) -> _g.GaussianModel:
    position = torch.cat([a.position.detach(), extras["position"]], dim=0)
    log_scale = torch.cat([a.log_scale.detach(), extras["log_scale"]], dim=0)
    quat = torch.cat([a.quat.detach(), extras["quat"]], dim=0)
    logit_opacity = torch.cat([a.logit_opacity.detach(), extras["logit_opacity"]], dim=0)
    color = torch.cat([a.color.detach(), extras["color"]], dim=0)
    return _g.GaussianModel(position, log_scale, quat, logit_opacity, color)


def prune(model: _g.GaussianModel, opacity_threshold: float = 0.02) -> _g.GaussianModel:
    keep = model.opacity().detach() > opacity_threshold
    if keep.all():
        return model
    return _g.GaussianModel(
        model.position.detach()[keep].clone(),
        model.log_scale.detach()[keep].clone(),
        model.quat.detach()[keep].clone(),
        model.logit_opacity.detach()[keep].clone(),
        model.color.detach()[keep].clone(),
    )


def densify(
    model: _g.GaussianModel,
    grad_norm: torch.Tensor,                 # (N,) 位置勾配ノルム
    grad_threshold: float = 1e-3,
    split_scale_threshold: float = 0.05,
) -> _g.GaussianModel:
    """grad が閾値以上の Gaussian を clone/split する概念実装."""
    scale = torch.exp(model.log_scale.detach()).mean(dim=-1)   # (N,)
    need = grad_norm > grad_threshold
    if not need.any():
        return model
    is_large = scale > split_scale_threshold
    clone_mask = need & (~is_large)
    split_mask = need & is_large

    extras: dict[str, torch.Tensor] = {
        "position": torch.empty(0, 3),
        "log_scale": torch.empty(0, 3),
        "quat": torch.empty(0, 4),
        "logit_opacity": torch.empty(0),
        "color": torch.empty(0, 3),
    }

    def _take(mask: torch.Tensor, perturb: float = 0.0) -> dict[str, torch.Tensor]:
        pos = model.position.detach()[mask].clone()
        if perturb > 0:
            pos = pos + torch.randn_like(pos) * perturb
        return {
            "position": pos,
            "log_scale": model.log_scale.detach()[mask].clone(),
            "quat": model.quat.detach()[mask].clone(),
            "logit_opacity": model.logit_opacity.detach()[mask].clone(),
            "color": model.color.detach()[mask].clone(),
        }

    if clone_mask.any():
        extras = {k: torch.cat([extras[k], v], dim=0) for k, v in _take(clone_mask).items()}
    if split_mask.any():
        extras = {k: torch.cat([extras[k], v], dim=0) for k, v in _take(split_mask, perturb=0.02).items()}

    return _concat_params(model, extras)
