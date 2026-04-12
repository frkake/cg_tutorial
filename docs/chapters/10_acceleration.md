# 第10章 空間加速構造

## 問題設定
シーンの全プリミティブとレイの交差をナイーブに試すと O(N) 掛かる。空間分割で O(log N) に近づけたい。

## 考え方
- **AABB**: 軸平行バウンディングボックス。union / ray-AABB スラブテスト
- **BVH**: プリミティブを階層的にグループ化。構築は中点分割 or SAH
- **KD-tree**: 軸整列の二分空間分割。近傍探索に強い
- **一様グリッド**: シーンを voxel 格子に区切るハッシュ型構造。密度が均一なら O(1) に近い

## BVH 構築 (中点分割)
1. 全プリミティブの AABB を計算
2. 最長軸で中央値ソート
3. 左右に再分割、`leaf_size` 以下で止める

## 実装対応
| 概念 | ファイル:関数 |
|------|---------------|
| AABB union/ray | `aabb.py:AABB`, `ray_aabb` |
| BVH 構築 | `bvh.py:build_bvh` |
| 再帰探索 | `bvh.py:traverse_bvh` |
| KD-tree 構築/半径探索 | `kdtree.py:build_kdtree`, `radius_search` |
| 一様グリッド | `grid.py:build_grid`, `query_cell` |
| ベンチマーク | `benchmark.py:run` (brute-force vs KD-tree vs grid) |
| PyTorch3D の加速 | `pytorch3d/acceleration.py:AccelSettings` (coarse/fine ビンラスタ) |

完全なコード: `chapters/10_acceleration/pytorch/`

## PyTorch3D の視点
PyTorch3D はユーザ向けに BVH を公開しないが、`MeshRasterizer` はスクリーン空間
ビン + coarse/fine 2 パスで内部的に空間加速を行う. `bin_size` / `max_faces_per_bin`
パラメータで挙動を制御できる. 詳細は `pytorch3d/acceleration.py:explain()`.

## つまずきどころ
- **退化 AABB**: 単一点 or 同一平面三角形で `lo==hi`。ε を足して inflate
- **direction 0 成分**: スラブテストで nan を生む。`safe_dir` でクランプ
- **KD-tree の far 側枝刈り**: 分割面までの距離が `radius` 未満なら必ず far 側も訪問

## 確認方法
- `pytorch/demo.py`: N={100, 1000, 5000} の BVH 構築+探索時間
- `pytorch/benchmark.py`: 半径探索のブルートフォース / KD-tree / グリッド比較
  → `outputs/benchmark.png`
- `pytorch/visualize_bvh.py`: BVH 全ノードの AABB を 2D 投影 → `outputs/bvh_vis.png`
- `taichi/benchmark.py`: Taichi カーネル vs NumPy のレイ-AABB バッチ処理
