"""第10章: KD-tree (PyTorch 版).

点群に対する軸整列二分空間分割. 近傍探索を教材向けに最小実装. 各ノードは
`split_axis` と `split_value` をもち、葉は点 index のリストを保持する.

完全なコード: chapters/10_acceleration/pytorch/kdtree.py
"""
from __future__ import annotations

from dataclasses import dataclass, field

import torch


@dataclass
class KDNode:
    split_axis: int = -1
    split_value: float = 0.0
    left: int = -1
    right: int = -1
    prim_ids: list[int] = field(default_factory=list)  # 葉の点 index


class KDTree:
    def __init__(self, nodes: list[KDNode], points: torch.Tensor) -> None:
        self.nodes = nodes
        self.points = points  # (N, 3)

    @property
    def num_nodes(self) -> int:
        return len(self.nodes)


def build_kdtree(points: torch.Tensor, leaf_size: int = 4) -> KDTree:
    """(N, 3) の点群から KD-tree を構築する (軸循環, 中央値分割)."""
    N = points.shape[0]
    nodes: list[KDNode] = []

    def recurse(ids: list[int], depth: int) -> int:
        node_idx = len(nodes)
        nodes.append(KDNode())
        if len(ids) <= leaf_size:
            nodes[node_idx].prim_ids = ids
            return node_idx
        axis = depth % 3
        ids_sorted = sorted(ids, key=lambda i: points[i, axis].item())
        mid = len(ids_sorted) // 2
        nodes[node_idx].split_axis = axis
        nodes[node_idx].split_value = float(points[ids_sorted[mid], axis].item())
        nodes[node_idx].left = recurse(ids_sorted[:mid], depth + 1)
        nodes[node_idx].right = recurse(ids_sorted[mid:], depth + 1)
        return node_idx

    recurse(list(range(N)), 0)
    return KDTree(nodes, points)


def radius_search(tree: KDTree, query: torch.Tensor, radius: float) -> list[int]:
    """`query` から半径 `radius` 以内の点 index を返す."""
    r2 = radius * radius
    result: list[int] = []

    def visit(node_idx: int) -> None:
        node = tree.nodes[node_idx]
        if node.split_axis < 0:
            for pid in node.prim_ids:
                d = tree.points[pid] - query
                if float((d * d).sum().item()) <= r2:
                    result.append(pid)
            return
        q = float(query[node.split_axis].item())
        diff = q - node.split_value
        near, far = (node.left, node.right) if diff < 0 else (node.right, node.left)
        visit(near)
        if diff * diff <= r2:
            visit(far)

    visit(0)
    return result
