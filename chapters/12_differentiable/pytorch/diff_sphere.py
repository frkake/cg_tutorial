"""第12章: 微分可能な球レンダラ (PyTorch 版).

スクリーンに投影した**ソフトディスク**として球を描画する. 色と 2D 位置を
`torch.nn.Parameter` として保持し, 画像 MSE を勾配降下で最小化する.

硬い `if` 判定の代わりに, 円盤のエッジをシグモイドで鈍らせることで
全画素に勾配が流れる (微分可能レンダリングの基本ルール).

完全なコード: chapters/12_differentiable/pytorch/diff_sphere.py

    α(x, y) = σ((r² - |p - c|²) / τ)    # ソフトマスク
    I = α · color + (1 - α) · bg
"""
from __future__ import annotations

import torch


def _pixel_grid(height: int, width: int, device: torch.device | None = None) -> torch.Tensor:
    """正規化画素座標 (H, W, 2), 値域 [-1, 1]."""
    ys = torch.linspace(-1.0, 1.0, height, device=device)
    xs = torch.linspace(-1.0, 1.0, width, device=device)
    gy, gx = torch.meshgrid(ys, xs, indexing="ij")
    return torch.stack([gx, gy], dim=-1)  # (H, W, 2)


def render_soft_sphere(
    center: torch.Tensor,      # (2,) — スクリーン空間の円中心
    radius: torch.Tensor,      # スカラー — 半径 (正規化座標)
    color: torch.Tensor,       # (3,) — RGB
    height: int,
    width: int,
    sharpness: float = 200.0,
    background: torch.Tensor | None = None,
) -> torch.Tensor:
    """微分可能なソフト球レンダリング. 戻り値 (H, W, 3)."""
    if background is None:
        background = torch.zeros(3, device=center.device)
    grid = _pixel_grid(height, width, device=center.device)  # (H, W, 2)
    d2 = ((grid - center) ** 2).sum(dim=-1)                    # (H, W)
    # ソフトマスク: 円の内側で ~1, 外側で ~0. sharpness が小さいほどボケる.
    alpha = torch.sigmoid((radius * radius - d2) * sharpness)  # (H, W)
    img = alpha.unsqueeze(-1) * color + (1.0 - alpha.unsqueeze(-1)) * background
    return img


class DiffSphereRenderer(torch.nn.Module):
    """最適化対象の球パラメータを保持する薄いラッパ.

    Attributes:
        center: (2,)
        radius: スカラー
        color: (3,)
    """

    def __init__(
        self,
        init_center: tuple[float, float] = (0.0, 0.0),
        init_radius: float = 0.3,
        init_color: tuple[float, float, float] = (0.5, 0.5, 0.5),
        height: int = 64,
        width: int = 64,
        sharpness: float = 200.0,
    ) -> None:
        super().__init__()
        self.center = torch.nn.Parameter(torch.tensor(init_center, dtype=torch.float32))
        self.radius = torch.nn.Parameter(torch.tensor(init_radius, dtype=torch.float32))
        self.color = torch.nn.Parameter(torch.tensor(init_color, dtype=torch.float32))
        self.height = height
        self.width = width
        self.sharpness = sharpness

    def forward(self) -> torch.Tensor:
        return render_soft_sphere(
            self.center, self.radius, self.color, self.height, self.width, self.sharpness
        )


def optimize_to_target(
    target: torch.Tensor,
    iters: int = 100,
    lr: float = 0.05,
    init_center: tuple[float, float] = (-0.3, -0.3),
    init_radius: float = 0.15,
    init_color: tuple[float, float, float] = (0.2, 0.2, 0.2),
    sharpness: float = 20.0,
) -> tuple[DiffSphereRenderer, list[float]]:
    """ターゲット画像に一致するよう球パラメータを最適化する.

    sharpness を控えめにする (デフォルト 20) と, 中心が外れていても
    シグモイドのテールから勾配が流れる. 実用では coarse-to-fine に
    段階的に sharpness を上げていくとより鮮明に収束する.
    """
    H, W, _ = target.shape
    model = DiffSphereRenderer(init_center, init_radius, init_color, H, W, sharpness)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    losses: list[float] = []
    for _ in range(iters):
        opt.zero_grad()
        img = model()
        loss = ((img - target) ** 2).mean()
        loss.backward()
        opt.step()
        losses.append(float(loss.detach()))
    return model, losses
