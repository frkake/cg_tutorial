"""第03章: 三角形メッシュ (PyTorch 版).

完全なコード: chapters/03_scene_representation/pytorch/mesh.py
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import torch


@dataclass
class Mesh:
    """三角形メッシュ. 頂点 (V, 3)、面 (F, 3) インデックス."""

    vertices: torch.Tensor  # (V, 3) float
    faces: torch.Tensor  # (F, 3) int64
    uvs: torch.Tensor | None = None  # (V, 2) float, optional

    @property
    def num_vertices(self) -> int:
        return int(self.vertices.shape[0])

    @property
    def num_faces(self) -> int:
        return int(self.faces.shape[0])

    def face_vertices(self) -> torch.Tensor:
        """(F, 3, 3) の頂点テンソルを返す. 添字の意味: (face, corner, xyz)."""
        return self.vertices[self.faces]

    def face_normals(self) -> torch.Tensor:
        """外向き法線 (F, 3). 隣接する 2 辺の外積を正規化."""
        fv = self.face_vertices()  # (F, 3, 3)
        e1 = fv[:, 1] - fv[:, 0]
        e2 = fv[:, 2] - fv[:, 0]
        n = torch.cross(e1, e2, dim=-1)
        return n / n.norm(dim=-1, keepdim=True).clamp_min(1e-12)

    def vertex_normals(self) -> torch.Tensor:
        """頂点法線 (V, 3). 面法線の面積加重平均."""
        fv = self.face_vertices()
        e1 = fv[:, 1] - fv[:, 0]
        e2 = fv[:, 2] - fv[:, 0]
        face_n = torch.cross(e1, e2, dim=-1)  # 未正規化 = 面積 * 単位法線 * 2
        vn = torch.zeros_like(self.vertices)
        for c in range(3):
            vn.index_add_(0, self.faces[:, c], face_n)
        return vn / vn.norm(dim=-1, keepdim=True).clamp_min(1e-12)


def load_obj(path: Path | str) -> Mesh:
    """シンプルな OBJ ローダ (v, vt, f のみ)."""
    path = Path(path)
    verts: list[list[float]] = []
    uvs: list[list[float]] = []
    faces: list[list[int]] = []
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        tok = line.split()
        tag = tok[0]
        if tag == "v":
            verts.append([float(x) for x in tok[1:4]])
        elif tag == "vt":
            uvs.append([float(x) for x in tok[1:3]])
        elif tag == "f":
            # サポート: "a", "a/b", "a/b/c", "a//c"
            idx = []
            for t in tok[1:4]:
                idx.append(int(t.split("/")[0]) - 1)
            faces.append(idx)
    v = torch.tensor(verts, dtype=torch.float32)
    f = torch.tensor(faces, dtype=torch.int64)
    uv = torch.tensor(uvs, dtype=torch.float32) if uvs else None
    return Mesh(vertices=v, faces=f, uvs=uv)
