# 第9章 ライティング — 実装ガイド

## この章の実装を読む前に

この章は光源の種類 (点光源・平行光源・面光源)、影の計算 (シャドウマップ)、環境光 (IBL, AO) を扱います。第 8 章の BRDF と組み合わせて、現実に近いライティングを実現します。3 系統の違いは「光源サンプリングの柔軟性」と「影の実装手法」に現れます。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版は光源をデータクラスとして定義し、`.sample()` メソッドで方向・距離・放射量をタプルで返す統一インターフェースを持ちます。IBL (Image-Based Lighting) は等角射影の環境マップをモンテカルロ積分で評価します。

### コードの読み方

1. **`lights.py`** — `PointLight`, `DirectionalLight`, `AreaLight` の 3 クラス。`.sample()` の統一 API
2. **`shadow_map.py`** — 光源視点でのシャドウマップ生成
3. **`ibl.py`** — 環境マップの作成 (`make_synthetic_env_map`) とサンプリング (`diffuse_ibl`)
4. **`ao.py`** — SSAO と解析的 AO
5. **`gi_pathtracer.py`** — IBL を使ったグローバルイルミネーション

### 注目ポイント

**光源の逆二乗減衰** (`lights.py`):

```python
class PointLight:
    def sample(self, hit_points):
        direction = normalize(self.position - hit_points)
        distance = length(self.position - hit_points)
        radiance = self.intensity / (distance ** 2)   # 距離の二乗に反比例
        return direction, distance, radiance
```

**IBL の半球積分** (`ibl.py`):

```python
def diffuse_ibl(env, normals, samples=64, seed=0):
    # コサイン重点サンプリングでランバート反射の半球積分を近似
    # PDF = cos θ / π なので、推定量 = Σ Li(ωi) / samples
```

---

## Taichi 実装

### アプローチの特徴

Taichi 版は点光源・平行光源のカーネルと、スカイ/グラウンドモデルによる拡散 GI カーネルを実装しています。

### コードの読み方

1. **`lights.py`** — `_point_light_kernel`, `_directional_light_kernel`: N 個の交差点に対して並列に照明計算
2. **`gi.py`** — `_diffuse_gi_kernel`: コサイン重点サンプリングでスカイライトの GI
3. **`shadow.py`** — シャドウ判定カーネル

### 注目ポイント

```python
@ti.kernel
def _diffuse_gi_kernel(positions, normals, sky_color, ground_color, samples, out_rad):
    for i in range(positions.shape[0]):
        for s in range(samples):
            # ローカル座標系でコサイン重点サンプリング
            # 半球の上半分 → sky_color, 下半分 → ground_color
```

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版は `PointLights`, `DirectionalLights`, `AmbientLights` のラッパーを提供し、`MeshRenderer` のシェーダーに渡します。

### コードの読み方

1. **`lights.py`** — `make_point_light`, `make_directional_light`, `make_ambient_light`
2. **`render.py`** — `render_lit_sphere`: `HardPhongShader` + `PointLights` で球をレンダリング

---

## 3 系統の対比

### 光源の種類

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 点光源 | `PointLight` (逆二乗減衰) | カーネル (逆二乗減衰) | `PointLights` |
| 平行光源 | `DirectionalLight` | カーネル | `DirectionalLights` |
| 面光源 | `AreaLight` (サンプリング) | N/A | N/A |
| 環境光 | IBL (`diffuse_ibl`) | スカイ/グラウンドモデル | `AmbientLights` |

### 影の実装

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 手法 | シャドウマップ / 影レイ | 影レイカーネル | ライブラリ依存 |

---

## パラメータチューニング

### 光源の強度 (intensity)

- **PointLight**: `(1, 1, 1)` で距離 1 での明るさ。距離が離れると急速に減衰
- **推奨**: シーンの大きさに合わせて調整。半径 1 の球なら `(3, 3, 3)` 程度
- **白飛び対策**: `reinhard` トーンマッピングを適用

### 面光源のサンプル数

- **少 (4-8)**: ソフトシャドウがノイジー
- **多 (32-64)**: 滑らかなソフトシャドウ
- 面光源のサイズが大きいほど多くのサンプルが必要

### IBL のサンプル数

- **16**: 粗い近似。色ムラが出る
- **64**: 多くのシーンで十分
- **256**: 高品質。金属面の映り込みが滑らかに

### AO の設定

- **samples (16-64)**: SSAO のサンプル数。多いほど滑らか
- **radius (0.05-0.5)**: AO の影響範囲。大きいとグローバルな遮蔽、小さいとクレビスだけ

### より綺麗なレンダリングのために

1. **環境マップ + IBL を使う** — 単一光源より自然な照明
2. **AO を掛ける** — 隙間や角に柔らかい影が加わり立体感が増す
3. **面光源でソフトシャドウ** — 点光源のハードシャドウより自然
4. **トーンマッピング + ガンマ補正** — HDR 照明の最終出力処理

---

## まとめ

PyTorch 版は 3 種の光源と IBL・AO・シャドウマップを個別モジュールで実装しており、照明の各要素を組み合わせる過程を学べます。Taichi 版は光源計算と GI を並列カーネルで実行し、GPU でのライティング処理を体験できます。PyTorch3D 版はライブラリの光源オブジェクトでシェーダーに接続する宣言的なアプローチを示しています。
