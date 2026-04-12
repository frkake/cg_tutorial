"""第10章: 単純 BVH (PyTorch 版).

教材向けの最小実装. 中点分割 (median split) で構築する. リスト状ノード.

完全なコード: chapters/10_acceleration/pytorch/bvh.py
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from aabb import AABB, aabb_of_points, inflate, ray_aabb  # noqa: E402


@dataclass
class BVHNode:
    aabb: AABB
    left: int = -1  # 子ノード index, -1 で葉
    right: int = -1
    prim_start: int = -1  # 葉の場合、プリミティブ範囲 [start, end)
    prim_end: int = -1


class BVH:
    def __init__(self, nodes: list[BVHNode], indices: list[int]) -> None:
        self.nodes = nodes
        self.indices = indices  # build 後のプリミティブ順序

    @property
    def num_nodes(self) -> int:
        return len(self.nodes)


def build_bvh(centroids: torch.Tensor, leaf_size: int = 4) -> BVH:
    """プリミティブの重心 (N, 3) から BVH を構築する."""
    N = centroids.shape[0]
    indices = list(range(N))
    nodes: list[BVHNode] = []

    def recurse(start: int, end: int) -> int:
        prim_ids = indices[start:end]
        pts = centroids[prim_ids]
        aabb = inflate(aabb_of_points(pts), eps=1e-3)
        node_idx = len(nodes)
        nodes.append(BVHNode(aabb=aabb))
        if end - start <= leaf_size:
            nodes[node_idx].prim_start = start
            nodes[node_idx].prim_end = end
            return node_idx
        # 最長軸で分割
        extent = aabb.hi - aabb.lo
        axis = int(torch.argmax(extent).item())
        prim_ids_sorted = sorted(prim_ids, key=lambda i: centroids[i, axis].item())
        indices[start:end] = prim_ids_sorted
        mid = (start + end) // 2
        nodes[node_idx].left = recurse(start, mid)
        nodes[node_idx].right = recurse(mid, end)
        return node_idx

    recurse(0, N)
    return BVH(nodes, indices)


def traverse_bvh(bvh: BVH, origin: torch.Tensor, direction: torch.Tensor) -> list[int]:
    """単一レイで葉ノードに対応するプリミティブ index のリストを返す (教材向け再帰版)."""
    candidates: list[int] = []

    def visit(node_idx: int) -> None:
        node = bvh.nodes[node_idx]
        _, hit = ray_aabb(origin.unsqueeze(0), direction.unsqueeze(0), node.aabb)
        if not hit.item():
            return
        if node.prim_start >= 0:  # leaf
            candidates.extend(bvh.indices[node.prim_start : node.prim_end])
        else:
            visit(node.left)
            visit(node.right)

    visit(0)
    return candidates
