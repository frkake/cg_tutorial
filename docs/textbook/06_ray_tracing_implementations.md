# 第6章 レイトレーシング — 実装ガイド

## この章の実装を読む前に

Whitted スタイルのレイトレーシングは「カメラからレイを飛ばし、物体に当たったら反射・屈折・影の計算を再帰的に行う」アルゴリズムです。第 4 章の交差判定を組み合わせて、鏡面反射と影が自然に出る絵を生成します。3 系統の違いは「再帰的な処理をどう並列化するか」に現れます。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版は `(H, W, 3)` のバッチレイに対してベクトル演算で処理します。`trace` 関数が再帰的にレイを追跡し、`closest_hit` → `shade_at_hit` → 反射レイ生成 → 再帰 というループで構成されています。

### コードの読み方

1. **`scene.py`** — `SphereObj` (反射率付き球) と `PointLight` のデータ定義
2. **`raycaster.py`** — `primary_rays` (カメラからのレイ生成)、`cast` (G-buffer 生成)
3. **`whitted.py`** — `closest_hit` → `shade_at_hit` → `trace` の再帰パイプライン
4. **`reflection.py`** — `reflect` (反射ベクトル)、`offset_origin` (自己交差回避)
5. **`refraction.py`** — `refract` (Snell の法則)、全反射の判定
6. **`shadow.py`** — `in_shadow` (影レイ判定)

### 注目ポイント

**再帰的レイトレース** (`whitted.py`):

```python
def trace(origins, dirs, spheres, light, depth=3, background=(0.05, 0.05, 0.1)):
    if depth == 0:
        return torch.tensor(background).expand_as(origins)
    # 直接照明 + 反射
    color = shade_at_hit(...)
    refl_color = trace(refl_origins, refl_dirs, spheres, light, depth - 1)
    color = color * (1 - reflectivity) + refl_color * reflectivity
```

`depth` が再帰の最大回数です。反射率 `reflectivity` で直接照明と反射色をブレンドします。

**影の判定** (`shadow.py`):

```python
def in_shadow(hit_points, normals, light_position, closest_hit_fn, eps=1e-3):
    shadow_origins = hit_points + eps * normals   # 自己交差回避
    shadow_dirs = normalize(light_position - shadow_origins)
    _, t = closest_hit_fn(shadow_origins, shadow_dirs)
    return t < distance_to_light
```

---

## Taichi 実装

### アプローチの特徴

Taichi 版は `@ti.kernel` で 1 画素 = 1 スレッドのレンダリングカーネルを実装しています。再帰がカーネル内で展開されるため、全画素が独立に再帰的レイトレースを実行します。

### コードの読み方

**`whitted.py`** — `render_sphere_kernel` が全処理を 1 カーネルに凝縮。`scene.py` でシーンデータを numpy 化。

### 注目ポイント

```python
@ti.kernel
def render_sphere_kernel(out, cx, cy, cz, radius, light_x, light_y, light_z):
    for y, x in ti.ndrange(H, W):
        # レイ生成 → 交差判定 → シェーディング → すべてインライン
```

PyTorch 版では 6 ファイルに分散していた処理が 1 カーネルに集約されています。GPU カーネルでは関数呼び出しのオーバーヘッドを避けるため、インライン化が自然です。

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版はレイトレースではなく **ラスタライズ + 後処理** で近似します。`MeshRasterizer` で可視性を判定し、`pix_to_face` と `zbuf` を取得します。影や反射はライブラリのシェーダーに含まれません。

### コードの読み方

**`raycast.py`** — `raycast_sphere_scene`: icosphere をラスタライズして深度と面 ID を返す。

---

## 3 系統の対比

### 再帰処理

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 手法 | Python 再帰 + バッチ演算 | カーネル内ループ | サポートなし (ラスタライズのみ) |
| 並列軸 | 全画素同時 (テンソル) | 各画素独立 (スレッド) | N/A |
| 反射 | `trace` の再帰呼び出し | インラインで展開 | N/A |
| 影 | `in_shadow` 関数 | カーネル内で判定 | N/A |

---

## パラメータチューニング

### 再帰深度 (depth)

- **デフォルト**: 3
- **1**: 直接照明のみ（反射なし）
- **3-5**: 鏡面球が互いに映り込む。5 以上はほぼ変化なし
- **コスト**: 深度 N でレイ数が最大 N 倍

### 反射率 (reflectivity)

- **0.0**: 完全拡散体。影だけ見える
- **0.3-0.5**: 部分的な鏡面反射。現実の金属に近い
- **0.9-1.0**: ほぼ完全鏡面。環境が鮮明に映る

### 光源の強度と位置

- **position**: 光源を球の上に置くと影が短く、横に置くと長い影が出る
- **intensity**: 大きいと明るすぎて飽和 (白飛び)。`reinhard` トーンマッピングで対処

### 自己交差の回避 (eps)

- **デフォルト**: 1e-3
- **小さすぎる** (< 1e-5): アクネ (黒点) が出る
- **大きすぎる** (> 1e-1): 影やオブジェクトが浮いて見える

### より綺麗なレンダリングのために

1. **解像度 512 以上** — 球のシルエットと影の境界が滑らかに
2. **depth=3 以上** — 球同士の相互反射が見える
3. **背景色を暗めに** — `(0.05, 0.05, 0.1)` で反射が映える
4. **複数球を配置** — 相互反射と影の掛かり合いで奥行き感が出る

---

## まとめ

PyTorch 版はレイトレーシングの各段階 (交差・シェーディング・反射・影) が独立関数に分かれており、アルゴリズムの構造が追いやすいです。Taichi 版は全処理を 1 カーネルに凝縮しており、GPU プログラミングのインライン化の考え方を学べます。PyTorch3D 版は「レイを使わない可視性判定」というラスタライズの強みを対比として示しています。
