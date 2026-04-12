# 第3章 シーン表現 — 実装ガイド

## この章の実装を読む前に

3D シーンを表現する 4 つの方法 — **メッシュ** (三角形の集合)、**SDF** (符号付き距離関数)、**点群**、**ボクセル** — を実装しています。各フレームワークで「同じ幾何形状をどう保持し操作するか」が異なり、データ構造の設計思想の違いが見えます。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版は 4 種すべてを独立モジュールとして実装しており、最も網羅的です。`Mesh` データクラスは `(V, 3)` の頂点と `(F, 3)` の面インデックスを持ち、法線計算は `index_add_` で面法線を頂点に集約する面積加重平均です。

### コードの読み方

1. **`mesh.py`** — `Mesh` データクラス、OBJ ローダー、面法線・頂点法線の計算
2. **`sdf.py`** — 球・ボックス・トーラスの SDF とブーリアン演算 (union / intersect / subtract)
3. **`point_cloud.py`** — 球面上の一様サンプリング、メッシュから面積加重サンプリング
4. **`voxel.py`** — SDF からのボクセル化 (`meshgrid` で格子点を生成 → SDF 評価)

### 注目ポイント

**面積加重の頂点法線** (`mesh.py`):

```python
normals = torch.zeros(V, 3)
for k in range(3):
    normals.index_add_(0, faces[:, k], fn_unnorm)  # 面法線を頂点に集約
```

`index_add_` は面法線 `fn_unnorm`（面積に比例する大きさ）を各頂点に足し込みます。大きな面ほど頂点法線への寄与が大きくなり、自然な重み付けになります。

**SDF のブーリアン演算** (`sdf.py`):

```python
def union(a, b):     return torch.minimum(a, b)
def intersect(a, b): return torch.maximum(a, b)
def subtract(a, b):  return torch.maximum(a, -b)
```

SDF の値は「表面までの距離」なので、`min` で和集合、`max` で積集合が表現できます。

---

## Taichi 実装

### アプローチの特徴

Taichi 版は `mesh.py` と `sdf.py` のみで、法線計算と SDF 評価をカーネル化しています。点群・ボクセルは PyTorch に任せています。

### コードの読み方

1. **`mesh.py`** — `_face_normals_kernel` (1 スレッド = 1 面) + `_accumulate_weighted_vn_kernel` (頂点への集約) + `_normalize_rows_kernel`
2. **`sdf.py`** — 各プリミティブの SDF 評価カーネル

### 注目ポイント

```python
@ti.kernel
def _face_normals_kernel(verts, faces, out_fn):
    for f in range(faces.shape[0]):       # 各面が 1 スレッド
        nx = e1y * e2z - e1z * e2y        # 外積を手動展開
```

PyTorch 版の `torch.cross` が Taichi 版では 3 行のスカラー演算になります。GPU カーネルでは組み込み関数より手動展開のほうが最適化されやすい場合があります。

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版は `Meshes` と `Pointclouds` のデータ構造を活用します。`Meshes` はバッチ処理が標準で、複数メッシュを 1 オブジェクトで扱えます。法線計算は `.verts_normals_list()` で自動です。

### コードの読み方

1. **`mesh.py`** — `Meshes(verts=[...], faces=[...])` の構築と OBJ ロード (`pytorch3d.io.load_obj`)
2. **`point_cloud.py`** — `sample_points_from_meshes` でメッシュから点群をサンプリング

### 注目ポイント

```python
mesh = Meshes(verts=[verts], faces=[faces])
normals = mesh.verts_normals_list()[0]  # 自動計算
```

PyTorch 版で `index_add_` + 正規化を手書きした頂点法線が 1 行で完了します。

---

## 3 系統の対比

### 法線計算

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 面法線 | `cross(e1, e2)` + normalize | カーネル内で手動外積 | 自動 (内部で計算) |
| 頂点法線 | `index_add_` で面積加重集約 | 集約カーネル + 正規化カーネル | `.verts_normals_list()` |
| コード量 | ~30 行 | ~50 行 (3 カーネル) | 1 行 |

### データ構造

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| メッシュ | `@dataclass Mesh` | numpy 配列 | `Meshes` (バッチ対応) |
| 点群 | `@dataclass PointCloud` | N/A | `Pointclouds` (バッチ対応) |
| SDF | 関数として定義 | カーネル関数 | サポートなし |
| ボクセル | `@dataclass VoxelGrid` | N/A | N/A |

---

## パラメータチューニング

### メッシュ解像度

- **cube.obj**: 12 面。学習用には十分だが、曲面の近似は粗い
- **sphere.obj**: 320 面程度。滑らかな球を表現
- 頂点法線を使えば低ポリゴンでも滑らかなシェーディングが可能

### 点群のサンプル数

- **少 (100-500)**: 形状の概要のみ。疎でスカスカに見える
- **多 (10000+)**: 表面を密にカバー。メッシュに近い見た目
- `mesh_to_point_cloud(vertices, faces, n=5000)` で調整

### SDF のボクセル化解像度

- **低 (32³)**: 32,768 ボクセル。角が丸い
- **中 (64³)**: 262,144 ボクセル。多くの形状を十分表現
- **高 (128³)**: 2M ボクセル。メモリ 8 倍だが精細

### より綺麗な結果のために

1. **頂点法線を使う** — フラットシェーディングよりスムーズシェーディングが滑らか
2. **点群は 5000 点以上** — 表面のカバー率が上がる
3. **SDF ブーリアンで複雑形状を作る** — `union`, `subtract` の組み合わせ

---

## まとめ

PyTorch 版は 4 種の表現を全て手書きしており、データ構造の設計を学べます。Taichi 版は法線計算のカーネル化で「面単位の並列処理」を体験できます。PyTorch3D 版は `Meshes` / `Pointclouds` の高レベル API で「ライブラリがデータ構造をどう抽象化するか」を示しています。
