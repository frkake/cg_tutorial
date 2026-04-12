"""第03章: メッシュ (PyTorch3D 版).

`pytorch3d.structures.Meshes` を使うと、頂点・面・法線・テクスチャをバッチ単位で
統一的に扱えます. PyTorch3D がライブラリとして何を抽象化しているかを学ぶ材料.

完全なコード: chapters/03_scene_representation/pytorch3d/mesh.py
"""
from __future__ import annotations

from pathlib import Path

import torch

try:
    from pytorch3d.io import load_obj
    from pytorch3d.structures import Meshes

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


def load_mesh(path: str | Path) -> Meshes:
    """OBJ を読み込み PyTorch3D の Meshes に変換."""
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    verts, faces, _ = load_obj(str(path))
    return Meshes(verts=[verts], faces=[faces.verts_idx])


def vertex_normals(mesh: Meshes) -> torch.Tensor:
    """頂点法線. PyTorch3D 側が計算してくれる."""
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    return mesh.verts_normals_list()[0]
