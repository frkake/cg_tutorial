# 第7章 モンテカルロ法 — 実装ガイド

## この章の実装を読む前に

モンテカルロ積分はレンダリング方程式を数値的に解く手法で、ランダムサンプリングで積分を近似します。この章ではパストレーサー (1 サンプル/バウンス)、Next Event Estimation (NEE)、Multiple Importance Sampling (MIS) を実装しています。3 系統の違いは「乱数生成と確率密度関数 (PDF) の扱い方」に現れます。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版はサンプリング戦略を独立モジュールに分離しており、**一様半球サンプリング → コサイン重点サンプリング → NEE → MIS** と段階的に改良を追えます。PDF を明示的に返す設計で、`f / pdf` の重み付けが見えます。

### コードの読み方

1. **`mc_integration.py`** — π の推定。モンテカルロの基本を具体例で理解
2. **`sampling.py`** — `uniform_hemisphere` と `cosine_weighted_hemisphere`。サンプルと PDF をタプルで返す
3. **`pathtracer.py`** — コサイン重点サンプリングによる基本パストレーサー
4. **`nee.py`** — Next Event Estimation: 光源を直接サンプリングして分散を下げる
5. **`mis.py`** — `balance_heuristic`, `power_heuristic`, `mis_combine`: 複数戦略の最適結合

### 注目ポイント

**コサイン重点サンプリング** (`sampling.py`):

```python
def cosine_weighted_hemisphere(n, seed=0):
    theta = torch.acos(torch.sqrt(1 - u1))  # cos θ に偏ったサンプリング
    pdf = torch.cos(theta) / math.pi         # PDF = cos θ / π
    return samples, pdf
```

Lambert BRDF (`ρ/π`) と PDF (`cos θ/π`) で `cos θ` が相殺し、推定量の分散が大幅に下がります。

**MIS の重み計算** (`mis.py`):

```python
def power_heuristic(pdf_a, pdf_b, beta=2.0):
    a = pdf_a ** beta
    return a / (a + pdf_b ** beta)
```

2 つのサンプリング戦略の PDF を使って最適な重みを計算します。どちらの戦略が「そのサンプルに適していたか」を事後的に判定する仕組みです。

---

## Taichi 実装

### アプローチの特徴

Taichi 版は `_render_kernel` で全画素のパストレーシングを並列実行します。乱数は `xorshift` をカーネル内で実装しています。

### コードの読み方

1. **`sampling.py`** — Taichi 用のサンプリングユーティリティ
2. **`pathtracer.py`** — `_render_kernel`: 画素ループ × サンプルループ × バウンスループの 3 重ネスト

### 注目ポイント

```python
@ti.kernel
def _render_kernel(origins, directions, ..., samples: ti.i32, max_depth: ti.i32):
    for y, x in ti.ndrange(H, W):
        for s in range(samples):           # spp ループ
            # max_depth 回バウンス
```

3 重ループの最外 (`y, x`) が GPU 並列、内側のサンプルとバウンスは直列です。各画素が独立に異なる乱数列を使うため、同期は不要です。

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版はパストレーシングではなく、**ボリュームレンダリングのレイマーチング** をモンテカルロの類似として実装しています。密度場のサンプリングがモンテカルロ積分と同じ構造を持つことを示す教材です。

### コードの読み方

**`pathtracer.py`** — `render_sphere_density`: 放射-吸収モデルでレイマーチング。

---

## 3 系統の対比

### サンプリング戦略

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 一様半球 | `uniform_hemisphere` | カーネル内 | N/A |
| コサイン重点 | `cosine_weighted_hemisphere` | インライン実装 | N/A |
| NEE | `estimate_direct` | N/A | N/A |
| MIS | `mis_combine` | N/A | N/A |
| 乱数 | `torch.Generator` | xorshift カーネル | `torch.rand` |

---

## パラメータチューニング

### サンプル数 (samples per pixel, spp)

- **1 spp**: ノイズだらけ。構造は見える程度
- **16 spp**: ノイズが減り始める。学習・デバッグに十分
- **64-256 spp**: 滑らかな画像。最終品質用
- **分散は 1/√spp で減少**: spp を 4 倍にしてノイズが半分

```python
img = render(width=256, height=256, spheres=scene, eye=eye, samples=64)
```

### 最大バウンス深度 (max_depth)

- **1**: 直接照明のみ。影は出るがカラーブリーディングなし
- **3-4**: 間接照明が 2-3 回反射。多くのシーンで十分
- **コスト**: バウンスごとにレイ 1 本 (分岐なし) なのでコストは深度に線形

### 光源のアルベドとエミッション

- **albedo**: 表面色。高いと明るい間接照明が出る
- **emission**: 発光量。`(10, 10, 10)` 程度で明るい光源

### より綺麗なレンダリングのために

1. **spp を 64 以上にする** — 最も効果的なノイズ削減
2. **コサイン重点サンプリングを使う** — 一様サンプリングより同じ spp で低ノイズ
3. **NEE を有効にする** — 小さな光源では劇的に分散が下がる
4. **MIS を使う** — NEE と BRDF サンプリングの最適結合
5. **トーンマッピング + ガンマ補正** — HDR 出力を `reinhard` → `linear_to_srgb` で変換

---

## まとめ

PyTorch 版はサンプリング戦略を独立モジュールに分けており、「一様 → コサイン重点 → NEE → MIS」と段階的に改良を追跡できます。Taichi 版は 3 重ループの GPU カーネルで、全画素が独立にパストレースする並列構造を体験できます。PyTorch3D 版はモンテカルロ積分の枠組みがボリュームレンダリングにも適用できることを示しています。
