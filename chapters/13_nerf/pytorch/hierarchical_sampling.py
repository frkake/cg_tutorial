"""第13章: 階層サンプリング (coarse + fine).

coarse 段で得られた weights を PDF とみなし、逆 CDF で重要度の高い区間に
fine サンプルを追加する. これにより同じサンプル数でもより細かい構造を
表現できる.

完全なコード: chapters/13_nerf/pytorch/hierarchical_sampling.py
"""
from __future__ import annotations

import torch


def sample_pdf(
    bins: torch.Tensor,  # (..., N+1)
    weights: torch.Tensor,  # (..., N)
    num_samples: int,
    deterministic: bool = False,
) -> torch.Tensor:
    """inverse CDF sampling. (..., num_samples) を返す."""
    weights = weights + 1e-5  # 全零でも NaN にならないように
    pdf = weights / weights.sum(dim=-1, keepdim=True)
    cdf = torch.cumsum(pdf, dim=-1)
    cdf = torch.cat([torch.zeros_like(cdf[..., :1]), cdf], dim=-1)  # (..., N+1)

    shape = list(weights.shape[:-1]) + [num_samples]
    if deterministic:
        u = torch.linspace(0.0, 1.0, num_samples, device=weights.device)
        u = u.expand(shape).contiguous()
    else:
        u = torch.rand(shape, device=weights.device)

    # u を cdf 上で searchsorted
    inds = torch.searchsorted(cdf, u, right=True)
    below = torch.clamp(inds - 1, min=0)
    above = torch.clamp(inds, max=cdf.shape[-1] - 1)

    cdf_below = torch.gather(cdf, -1, below)
    cdf_above = torch.gather(cdf, -1, above)
    bins_below = torch.gather(bins, -1, below)
    bins_above = torch.gather(bins, -1, above)

    denom = cdf_above - cdf_below
    denom = torch.where(denom < 1e-5, torch.ones_like(denom), denom)
    t = (u - cdf_below) / denom
    samples = bins_below + t * (bins_above - bins_below)
    return samples


def hierarchical_t_vals(
    t_coarse: torch.Tensor,  # (..., Nc)
    weights: torch.Tensor,  # (..., Nc)
    num_fine: int,
    deterministic: bool = False,
) -> torch.Tensor:
    """coarse weights から fine サンプルを生成し、coarse と結合してソートした t を返す."""
    mids = 0.5 * (t_coarse[..., 1:] + t_coarse[..., :-1])
    # bins は mids、対応する weights は内側 (端を捨てる)
    fine = sample_pdf(mids, weights[..., 1:-1], num_fine, deterministic=deterministic)
    combined, _ = torch.sort(torch.cat([t_coarse, fine.detach()], dim=-1), dim=-1)
    return combined
