# 第10章 空間加速構造 — 実装ガイド

## この章の実装を読む前に

レイトレーシングの計算量を O(N) から O(log N) に下げる空間加速構造を 3 種 — **BVH** (バウンディングボリューム階層)、**KD-tree**、**一様グリッド** — 実装しています。アルゴリズムの構造が木探索やグリッド参照という古典的なデータ構造に基づくため、フレームワーク間の違いは「探索の並列化」に集中します。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版は 3 種すべてを Python で実装しています。BVH は重心ベースの中央値分割で構築し、再帰的に探索します。KD-tree は軸巡回の中央値分割、一様グリッドはハッシュマップ的なセル管理です。

### コードの読み方

1. **`aabb.py`** — `AABB` クラス、`ray_aabb` (スラブテスト)、`aabb_of_triangles`
2. **`bvh.py`** — `BVHNode`, `build_bvh` (中央値分割), `traverse_bvh` (再帰探索)
3. **`kdtree.py`** — `build_kdtree`, `radius_search`
4. **`grid.py`** — `build_grid`, `query_cell` (26 近傍含む)
5. **`benchmark.py`** — 3 構造の性能比較

### 注目ポイント

**スラブテスト (Ray-AABB 交差)** (`aabb.py`):

```python
def ray_aabb(origin, direction, aabb):
    inv_d = 1.0 / direction.clamp(min=1e-8)   # ゼロ除算防止
    t1 = (aabb.lo - origin) * inv_d
    t2 = (aabb.hi - origin) * inv_d
    t_min = torch.max(torch.min(t1, t2), dim=-1).values  # 全軸の入口の最大
    t_max = torch.min(torch.max(t1, t2), dim=-1).values  # 全軸の出口の最小
    hit = t_min <= t_max                                   # 入口 ≤ 出口 なら交差
```

**BVH の構築** (`bvh.py`):

```python
def build_bvh(centroids, leaf_size=4):
    # 最も長い軸で中央値分割 → 再帰
    # leaf_size 以下になったらリーフノード
```

---

## Taichi 実装

### アプローチの特徴

Taichi 版は `batch_ray_aabb` カーネルで **N 本のレイと M 個の AABB の交差を並列テスト** します。BVH の木構造自体は PyTorch で構築し、葉ノードの候補絞り込みだけを Taichi で高速化するハイブリッド構成です。

### コードの読み方

**`bvh.py`** — `batch_ray_aabb`: レイごとに 1 スレッド、全 AABB をループ。

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版は BVH ではなく **スクリーンスペースのタイル化 (ビンベースラスタライズ)** で面の絞り込みを行います。`RasterizationSettings` の `bin_size` と `max_faces_per_bin` で制御します。

### コードの読み方

**`acceleration.py`** — ラスタライズ設定のラッパー。

---

## 3 系統の対比

### 加速手法

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| BVH | 中央値分割 + 再帰探索 | バッチ Ray-AABB カーネル | N/A |
| KD-tree | 軸巡回 + 半径探索 | N/A | N/A |
| グリッド | 一様グリッド + 近傍セル | N/A | N/A |
| タイル化 | N/A | N/A | ビンベースラスタライズ |

---

## パラメータチューニング

### BVH の leaf_size

- **小 (2-4)**: 木が深くなるが、葉ノードの線形探索が短い
- **大 (8-16)**: 木が浅くなるが、葉ノード内の三角形数が多い
- **推奨**: 4 が多くのシーンで良いバランス

### グリッドの resolution

- **低 (8-16)**: 少ないセルで粗い分割。空セルが少ない
- **高 (64-128)**: 細かい分割。空セルが多くメモリ増加
- **推奨**: `cbrt(N)` 程度 (N = プリミティブ数)

### AABB の膨張 (inflate_eps)

- **デフォルト**: 1e-4
- **役割**: 退化した AABB (面が平坦な場合) を膨らませてゼロ体積を防ぐ

### より高速なレイトレーシングのために

1. **BVH を使う** — ランダムなレイ分布に最も効果的
2. **leaf_size=4 から始める** — 微調整の余地は小さい
3. **KD-tree は点群検索に** — 半径近傍探索が高速
4. **一様グリッドは密度が均一な場合に** — 構築 O(N) で最速

---

## まとめ

PyTorch 版は BVH・KD-tree・グリッドの 3 構造を手書きしており、データ構造とアルゴリズムの関係を学べます。Taichi 版はバッチ Ray-AABB テストのカーネル化で GPU 並列の恩恵を体験できます。PyTorch3D 版はスクリーンスペースのタイル化という、ラスタライズ固有の加速手法を示しています。
