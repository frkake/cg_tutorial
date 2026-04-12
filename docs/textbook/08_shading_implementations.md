# 第8章 シェーディング — 実装ガイド

## この章の実装を読む前に

BRDF (双方向反射率分布関数) は「表面がどのように光を反射するか」を記述する関数です。この章では Lambert (拡散)、Phong / Blinn-Phong (経験的鏡面)、Cook-Torrance GGX (物理ベース) の 4 モデルを実装しています。PyTorch 版で数式とコードの 1:1 対応を確認し、Taichi 版で GPU カーネル化を、PyTorch3D 版でライブラリの Phong シェーダーを見ます。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版は各 BRDF モデルを独立関数として実装しています。入力は全て `(..., 3)` のバッチテンソルで、法線・視線・光源方向のドット積から反射量を計算します。Cook-Torrance は Fresnel・NDF・幾何減衰の 3 要素に分解されています。

### コードの読み方

1. **`brdf.py`** — 全 BRDF モデルの実装。Lambert → Phong → Blinn-Phong → Cook-Torrance の順に複雑化
2. **`brdf_visualize.py`** — BRDF ローブの極座標可視化
3. **`demo.py`** — 球に各シェーディングモデルを適用して比較画像を生成

### 注目ポイン��

**Cook-Torrance マイクロファセット BRDF** (`brdf.py`):

```python
def cook_torrance(n, v, l, albedo, metallic, roughness):
    h = normalize(v + l)                  # ハーフベクトル
    F = fresnel_schlick(dot(h, v), f0)    # フレネル
    D = ndf_ggx(dot(n, h), alpha)         # 法線分布
    G = g_smith_ggx(dot(n, v), dot(n, l), alpha)  # 幾何減衰
    specular = D * G * F / (4 * n_dot_v * n_dot_l + 1e-8)
    diffuse = (1 - F) * (1 - metallic) * albedo / pi
    return (diffuse + specular) * n_dot_l
```

**Fresnel Schlick 近似**:

```python
def fresnel_schlick(cos_theta, f0):
    return f0 + (1 - f0) * (1 - cos_theta) ** 5
```

斜めから見ると反射が強くなる「フレネル効果」の近似式です。

---

## Taichi 実装

### アプローチの特徴

Taichi 版は Cook-Torrance GGX を `shade_kernel` にまとめ、`(H, W)` の法線マップに対して並列シェーディングを実行します。`@ti.func` で Fresnel やNDF を分離しつつ、カーネル内でインライン化されます。

### コードの読み方

1. **`brdf.py`** — `shade_kernel`: 法線マップ + マスク → シェーディング結果
2. **`pbr.py`** — PBR レンダリングのユーティリティ

### 注目ポイント

```python
@ti.func
def fresnel(cos_theta: ti.f32, f0: ti.f32) -> ti.f32:
    x = 1.0 - cos_theta
    return f0 + (1.0 - f0) * x * x * x * x * x  # (1-cosθ)^5 を展開
```

`**5` の代わりに `x * x * x * x * x` と手動展開しています。Taichi カーネル内ではこの方が確実に最適化されます。

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版は `HardPhongShader` を使い、メッシュのシェーディングをライブラリに任せます。Phong モデルのみで Cook-Torrance は提供されません。

### コードの読み方

**`shading.py`** — `render_phong`: `MeshRenderer` + `HardPhongShader` で Phong シェーディング。

---

## 3 系統の対比

### BRDF モデルの対応

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| Lambert | `lambert(albedo)` | カーネル内 | シェーダー内部 |
| Phong / Blinn-Phong | `phong`, `blinn_phong` | N/A | `HardPhongShader` |
| Cook-Torrance GGX | `cook_torrance` | `shade_kernel` | サポートなし |
| Fresnel | `fresnel_schlick` | `@ti.func fresnel` | 内部 |

---

## パラメータチューニング

### roughness (粗さ)

- **0.05-0.1**: 鏡のような鏡面反射。ハイライトが小さく鋭い
- **0.3-0.5**: プラスチックや塗装面。程よいハイライト
- **0.8-1.0**: マットな素材。ハイライトがほぼ消える
- **注意**: `α = roughness²` なので、0.5 と 1.0 の見た目の差は大きい

### metallic (金属度)

- **0.0**: 非金属 (誘電体)。拡散反射が主で、F0 = 0.04
- **1.0**: 金属。拡散反射なし、反射色がアルベドに従う
- **中間値 (0.0-1.0)**: 物理的には不正確だが、アーティスティックな用途で使われる

### shininess (Phong / Blinn-Phong)

- **低 (8-16)**: 広いハイライト
- **高 (64-256)**: 鋭いハイライト。金属的な見た目
- **Cook-Torrance に移行すれば** roughness 1 つで直感的に制御できる

### より綺麗なレンダリングのために

1. **Cook-Torrance を使う** — Phong より物理的に正確
2. **roughness = 0.3 から始める** — 多くの素材に近い
3. **Fresnel 効果を観察する** — 球のシルエット付近で反射が強くなるのを確認
4. **トーンマッピングを適用する** — 鏡面反射は HDR になりやすい

---

## まとめ

PyTorch 版は 4 つの BRDF モデルが独立関数として実装されており、Lambert から Cook-Torrance まで段階的に物理精度が上がる過程を追えます。Taichi 版は Cook-Torrance を GPU カーネルで実行し、画素並列シェーディングの実際を見せます。PyTorch3D 版は `HardPhongShader` でシェーディングの複雑さがライブラリに吸収される様子を示しています。
