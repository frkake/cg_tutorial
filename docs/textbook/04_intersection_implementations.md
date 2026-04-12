# 第4章 交差判定 — 実装ガイド

## この章の実装を読む前に

レイ (半直線) と幾何形状の交差判定は、レイトレーシングの基盤です。この章では **レイ-球**、**レイ-平面**、**レイ-三角形** (Möller–Trumbore 法) の 3 種を実装しています。PyTorch 版で数式とコードの対応を理解し、Taichi 版で GPU カーネル化の感覚を掴み、PyTorch3D 版で「ラスタライズベースの可視性判定」という別アプローチを見ます。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版はレイをバッチで扱います。`(H, W, 3)` 形状の origins / directions に対して、交差判定を全画素一括で実行します。`Rays` データクラスが `at(t)` メソッドを持ち、交差点の計算が直感的に書けます。

### コードの読み方

1. **`ray.py`** — `Rays` データクラスの定義。`origin + t * direction` がレイの方程式
2. **`sphere.py`** — `intersect_sphere`: 二次方程式を解く。判別式で交差有無を判定
3. **`plane.py`** — `intersect_plane`: 平面方程式にレイを代入
4. **`triangle.py`** — `intersect_triangle`: Möller–Trumbore 法。行列式・バリセントリック座標を同時に計算
5. **`raycast.py`** — `generate_rays` (カメラからレイ生成) + `cast` (シーン全体の G-buffer 生成)

### 注目ポイント

**Möller–Trumbore 法** (`triangle.py`):

```python
p = cross(direction, e2)        # 行列式の一部
det = dot(e1, p)                # 三角形とレイの平行度
u = dot(t_vec, p) / det         # バリセントリック座標 u
q = cross(t_vec, e1)
v = dot(direction, q) / det     # バリセントリック座標 v
t = dot(e2, q) / det            # 交差距離
```

1 回の交差判定で **距離 t とバリセントリック座標 (u, v)** が同時に得られます。`u ≥ 0, v ≥ 0, u+v ≤ 1` が三角形内部の条件です。

**自己交差の回避** (`reflection.py`, `shadow.py`):

```python
def offset_origin(hit_point, normal, eps=1e-3):
    return hit_point + eps * normal
```

反射レイや影レイの始点を法線方向にわずかにずらすことで、出発点の三角形との誤交差を防ぎます。

---

## Taichi 実装

### アプローチの特徴

Taichi 版は `intersection.py` にレイ-球交差のカーネルがあり、N 本のレイを並列処理します。レイ生成は `ray.py` の `make_pinhole_rays` で numpy ベースです。

### コードの読み方

1. **`ray.py`** — `make_pinhole_rays`: PyTorch 版と同じアルゴリズムを numpy で実装
2. **`intersection.py`** — `intersect_sphere_kernel`: 1 スレッド = 1 レイ
3. **`raycast.py`** — 統合パイプライン

### 注目ポイント

```python
@ti.kernel
def intersect_sphere_kernel(origins, directions, center, radius, out_t, out_hit):
    for i in range(origins.shape[0]):
        b = ox * dx + oy * dy + oz * dz   # 内積をスカラーで展開
```

PyTorch 版の `(a * b).sum(dim=-1)` が、各成分のスカラー積の和になっています。

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版は **レイキャスティングではなくラスタライズ** で可視性を判定します。`MeshRasterizer` が各画素で最も近い面を特定し、`fragments.zbuf` に深度を書き込みます。結果的に「どの面が見えるか」は同じですが、アプローチが根本的に異なります。

### コードの読み方

**`intersection.py`** — `rasterize_sphere_depth`: icosphere メッシュを作成 → ラスタライズ → `zbuf` を深度画像として返す。

### 注目ポイント

```python
fragments = rasterizer(meshes)
zbuf = fragments.zbuf[0, ..., 0]  # (H, W) 深度
zbuf[zbuf < 0] = float("inf")     # ヒットなし → inf
```

レイを飛ばさずに深度画像が得られます。GPU ラスタライザはこの操作をハードウェアで高速に実行します。

---

## 3 系統の対比

### 交差判定のアプローチ

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 手法 | レイ-プリミティブ交差 | レイ-プリミティブ交差 (カーネル) | ラスタライズ (面 → 画素) |
| 並列軸 | レイ (テンソル演算) | レイ (スレッド) | 面 (GPU ラスタライザ) |
| 出力 | `(t, hit_mask)` テンソル | `(t, hit)` numpy | `zbuf` 深度バッファ |
| 三角形交差 | Möller–Trumbore | なし (球のみ) | 内部実装 (見えない) |

### レイ生成

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 実装 | `generate_rays` (meshgrid + 正規化) | `make_pinhole_rays` (同等) | カメラが暗黙的に生成 |
| 出力形状 | `(H, W, 3)` torch.Tensor | `(H, W, 3)` numpy | N/A |

---

## パラメータチューニング

### エプシロン値

- **自己交差回避** (`eps=1e-3`): 小さすぎるとアクネ (黒い斑点) が出る。大きすぎると影が浮く
- **退化三角形判定** (`EPS=1e-7`): 行列式がゼロに近い三角形をスキップ
- **推奨**: デフォルトのまま変更しないのが安全

### 画像解像度

- **デフォルト**: 256×256
- **推奨**: 512×512 で球の輪郭が滑らかに
- レイトレーシングの計算量は解像度に比例 (O(H×W))

### カメラ配置

- **eye**: `(0, 0, 3)` がデフォルト。距離を変えると球の見かけの大きさが変わる
- **fov_y**: 45° がデフォルト。画角を狭くすると望遠効果

### より綺麗なレンダリングのために

1. **解像度を上げる** — 球のエッジのジャギーが減る
2. **法線を色に変換して確認** — `normal * 0.5 + 0.5` で法線マップを可視化
3. **複数オブジェクトのシーン** — `closest_hit` で最も近い交差を選択

---

## まとめ

PyTorch 版は Möller–Trumbore 法の数式がコードに直訳されており、交差判定の理論を学ぶのに最適です。Taichi 版は球交差のカーネル化で「1 レイ = 1 スレッド」の GPU 思考を体験できます。PyTorch3D 版は「レイを飛ばさずにラスタライズで可視性を得る」という別パラダイムを示しています。
