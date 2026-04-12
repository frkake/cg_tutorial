# 第2章 カメラ — 実装ガイド

## この章の実装を読む前に

カメラは「3D 空間の点を 2D 画面に射影する」変換パイプラインです。ビュー行列（カメラの姿勢）と射影行列（遠近法）の 2 段階で構成され、この章のコードは後のすべての章で使われます。3 系統を比較すると、座標系の規約の違い（右手系 vs 左手系）が具体的に見えてきます。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版は **右手系・列ベクトル規約** (`M @ p`) で、OpenGL に近い座標系です。`look_at` でビュー行列、`perspective` で射影行列を構築し、`Camera` クラスが全パイプラインをまとめています。

### コードの読み方

1. **`camera.py`** — `look_at`, `perspective`, `ortho`, `ndc_to_pixel` の基本関数 → `Camera` クラスの `project_points` で全段を結合
2. **`color.py`** — `linear_to_srgb`, `reinhard` などのカラー変換。レンダリング結果の後処理で使う
3. **`wireframe.py`** — `render_wireframe` で射影結果をワイヤフレーム描画。Bresenham のラインアルゴリズム

### 注目ポイント

**ビュー行列の構築** (`camera.py`):

```python
def look_at(eye, target, up):
    f = normalize(target - eye)       # 前方ベクトル
    r = normalize(cross(f, up))       # 右方ベクトル
    u = cross(r, f)                   # 上方ベクトル（再計算で直交性保証）
```

3 つの正規直交ベクトルから 4×4 ビュー行列を組み立てます。`up` を直接使わず `cross` で再計算する点が重要です。

**透視除算の安全処理** (`camera.py`):

```python
ndc = clip[:, :3] / clip[:, 3:].clamp_min(1e-12)
```

`w = 0` に近い点（カメラ平面上の点）でゼロ除算が起きるのを `clamp_min` で防いでいます。

---

## Taichi 実装

### アプローチの特徴

Taichi 版は `transform_points_kernel` で **N 個の点の行列変換を GPU 並列化** します。行列自体の構築は PyTorch に任せ、大量の点を一括変換する部分だけカーネル化しています。

### コードの読み方

**`camera.py`** — 1 つのカーネルだけ。4×4 行列 × N 点の乗算を `for i in range(N)` で並列実行します。

### 注目ポイント

```python
@ti.kernel
def transform_points_kernel(points, mat, out):
    for i in range(points.shape[0]):   # 各点が 1 スレッド
        # 4×4 行列を手動で展開して乗算
        inv_w = 1.0 / w if w > 1e-12 else 1.0
```

PyTorch 版の `clip[:, :3] / clip[:, 3:]` が、Taichi 版では要素ごとのスカラー演算になります。

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版は `FoVPerspectiveCameras` で **左手系・+Z 前方** を採用しています。PyTorch 版の右手系・-Z 前方とは座標系が反転しており、同じカメラ位置を指定しても内部の行列は異なります。

### コードの読み方

1. **`camera.py`** — `FoVPerspectiveCameras` の構築とラッパー
2. **`projection.py`** — `get_full_projection_transform()` で射影パイプラインを合成

### 注目ポイント

```python
R, T = look_at_view_transform(eye=eye.unsqueeze(0))
cam = FoVPerspectiveCameras(R=R, T=T, fov=fov_y_deg)
screen = cam.transform_points_screen(points.unsqueeze(0), image_size=...)
```

`unsqueeze(0)` でバッチ次元を追加する必要があります。PyTorch3D は常にバッチ処理を前提としています。

---

## 3 系統の対比

### 座標系の規約

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 手系 | 右手系 | 右手系 | **左手系** |
| カメラ前方 | -Z | -Z | **+Z** |
| Y 軸反転 | `ndc_to_pixel` で明示的にフリップ | 同左 | ライブラリ内部で処理 |

この違いは「同じシーンでも最終画像が左右反転する」原因になりがちです。

### 射影パイプライン

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 行列構築 | `look_at` + `perspective` (手動) | PyTorch に委譲 | `FoVPerspectiveCameras` |
| 点の変換 | `clip = hom @ M.T` | `@ti.kernel` で並列 | `.transform_points_screen()` |
| 出力 | `(pixels, depth_ndc)` | `numpy (N, 3)` | `(B, N, 3)` バッチ |

---

## パラメータチューニング

### 画角 (fov_y)

- **デフォルト**: 45° (≈ 0.785 rad)
- **狭い画角 (< 30°)**: 望遠レンズ的。遠近感が弱い。建築物の歪み軽減に
- **広い画角 (> 60°)**: 広角レンズ的。遠近感が強い。空間の広がりを表現
- **効果**: 同じ被写体でも画角を変えるだけで印象が大きく変わる

### Near / Far 平面

- **デフォルト**: near=0.1, far=100.0
- **near を小さくしすぎると**: 深度バッファの精度が低下し Z ファイティングが起きる
- **推奨**: `far / near < 1000` を維持すると深度精度が安定する

### ガンマ補正

- **`linear_to_srgb(img, gamma=2.2)`**: レンダリング結果をモニタ表示用に変換
- **効果**: 適用しないと暗部が潰れて見える。2.2 が標準
- **HDR → LDR**: `reinhard(hdr)` でトーンマッピング後にガンマ補正

### より綺麗なレンダリングのために

1. **画角 45° が無難** — 極端な広角・望遠は歪みが出やすい
2. **ガンマ補正を忘れない** — リニア空間のまま表示すると暗すぎる
3. **ワイヤフレームで確認** — 射影が正しいか `render_wireframe` で目視チェック

---

## まとめ

PyTorch 版を読めばビュー行列・射影行列の構築が一行ずつ追えます。Taichi 版は大量の点を並列変換する GPU カーネルの感覚を学べます。PyTorch3D 版は左手系という規約の違いを体験でき、「同じ操作でも座標系次第で結果が変わる」ことを実感できます。
