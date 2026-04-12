"""第03章: 点群 (PyTorch3D 版).

`pytorch3d.structures.Pointclouds` をラップし、メッシュ → 点群の変換と
法線推定を PyTorch3D の ops で行う. 未インストール環境でも import 自体は
成功するよう遅延インポートにしている (関数呼び出し時のみ pytorch3d を要求).

完全なコード: chapters/03_scene_representation/pytorch3d/point_cloud.py
"""
from __future__ import annotations

import torch

try:
    from pytorch3d.ops import sample_points_from_meshes
    from pytorch3d.structures import Meshes, Pointclouds

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


def _require() -> None:
    if not AVAILABLE:
        raise ImportError("pytorch3d is required (docs/setup.md 参照)")


def to_pointclouds(points: torch.Tensor, colors: torch.Tensor | None = None) -> "Pointclouds":
    """(N, 3) [+ (N, 3) 色] から PyTorch3D Pointclouds (バッチサイズ 1) を作る."""
    _require()
    return Pointclouds(
        points=[points],
        features=[colors] if colors is not None else None,
    )


def from_mesh(mesh: "Meshes", n: int, *, return_normals: bool = False) -> "Pointclouds":
    """メッシュ上から一様 (面積加重) に n 点サンプリングして Pointclouds にする."""
    _require()
    if return_normals:
        samples, normals = sample_points_from_meshes(mesh, num_samples=n, return_normals=True)
        # normals: (B, N, 3) を features として格納
        return Pointclouds(points=list(samples), normals=list(normals))
    samples = sample_points_from_meshes(mesh, num_samples=n)
    return Pointclouds(points=list(samples))


def get_points(pc: "Pointclouds", batch_index: int = 0) -> torch.Tensor:
    """バッチ 1 件の (N, 3) テンソルを取得する."""
    _require()
    return pc.points_list()[batch_index]
