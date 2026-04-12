# 第13章 NeRF — 実装ガイド

## この章の実装を読む前に

NeRF (Neural Radiance Fields) は MLP で 3D 空間の密度と色を学習し、ボリュームレンダリングで画像を合成する手法です。第 11 章の体積積分と第 12 章の微分可能レンダリングの知識が前提です。3 系統の違いは「学習は PyTorch、推論の高速化は Taichi」という役割分担に現れます。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版は教材用の小規模 NeRF を実装しています。位置エンコーディング → 4 層 MLP (幅 64) → 密度 + 色 の構成で、合成データ (単色球) に対してオーバーフィットさせるデモです。方向依存性は省略し、位置のみの入力です。

### コードの読み方

1. **`positional_encoding.py`** — `PositionalEncoding`: フーリエ特徴量 `[sin(2^k πx), cos(2^k πx)]`
2. **`nerf_network.py`** — `NeRFNetwork` (`nn.Module`): 4 層 MLP。σ は `softplus`、色は `sigmoid`
3. **`volume_rendering.py`** — `compute_deltas`, `volume_render`: 第 11 章の体積積分を重みも返すように拡張
4. **`hierarchical_sampling.py`** — `sample_pdf` (逆 CDF サンプリング), `hierarchical_t_vals` (coarse + fine)
5. **`dataset.py`** — `make_synthetic_dataset`: 球のレイ-解析解から学習データを生成
6. **`train.py`** — 学習ループ: バッチレイ → 体積レンダリング → MSE ロス → 逆伝播
7. **`render.py`** — 学習済みモデルでの新視点合成

### 注目ポイント

**位置エンコーディング** (`positional_encoding.py`):

```python
class PositionalEncoding(nn.Module):
    # γ(x) = [x, sin(2^0 π x), cos(2^0 π x), ..., sin(2^(L-1) π x), cos(2^(L-1) π x)]
    # 入力 3 次元 → 出力 3 × (1 + 2L) = 39 次元 (L=6 の場合)
```

MLP は低周波バイアスを持つため、高周波の位置エンコーディングが細かいディテールの学習に不可欠です。

**学習ループの核心** (`train.py`):

```python
for i in range(iters):
    rays_o, rays_d, target_rgb = sample_batch(views, rays_per_batch)
    points, t_vals = sample_along_rays(rays_o, rays_d, t_near, t_far, num_samples)
    sigma, color = model(points)
    rgb, weights, acc = volume_render(sigma, color, t_vals)
    loss = mse_loss(rgb, target_rgb)
    loss.backward()
    optimizer.step()
```

**階層的サンプリング** (`hierarchical_sampling.py`):

```python
def sample_pdf(bins, weights, num_samples):
    # coarse パスの重みから PDF → CDF を構築
    # 逆 CDF で重要な領域にサンプルを集中
```

---

## Taichi 実装

### アプローチの特徴

Taichi 版は **推論のみ** を対象とし、位置エンコーディングと体積合成のカーネルを提供しています。学習は PyTorch で行い、学習済みの重みを使って Taichi カーネルで高速推論するハイブリッド構成です。

### コードの読み方

**`nerf.py`** — `positional_encoding_kernel`, `volume_composite_kernel`。

### 注目ポイント

```python
@ti.kernel
def volume_composite_kernel(sigma, color, delta, out_rgb):
    for i in range(N):
        T = 1.0
        for k in range(num_samples):
            alpha = 1.0 - ti.exp(-sigma[i, k] * delta[i, k])
            out_rgb[i, c] += T * alpha * color[i, k, c]
            T *= (1.0 - alpha)
```

学習時は PyTorch の autograd が必要ですが、推論時は勾配不要なので Taichi カーネルの方が高速です。

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版には NeRF 固有の実装はありません (`__init__.py` のみ)。PyTorch3D は `ImplicitRenderer` クラスを提供していますが、本教材では PyTorch 版で全ステップを明示しています。

---

## 3 系統の対比

### 学習と推論の分担

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 学習 | `torch.nn` + `autograd` | N/A (PyTorch で学習) | N/A |
| 推論 | Python ループ | GPU カーネル (高速) | N/A |
| 位置エンコーディング | `torch.sin/cos` | `ti.sin/ti.pow` カーネル | N/A |
| 体積合成 | `cumsum` + ベクトル演算 | スカラーループ | N/A |

---

## パラメータチューニング

### ネットワークサイズ

- **教材版**: num_freqs=6, hidden_dim=64, num_layers=4 (パラメータ ~15K)
- **論文版**: num_freqs=10, hidden_dim=256, num_layers=8 (パラメータ ~1.2M)
- **効果**: 大きいほど高周波のディテールを表現可能だが、学習時間が長い

### サンプル数 (num_samples)

- **少 (16-32)**: 粗い近似。表面のバンディングが出やすい
- **多 (64-128)**: 十分な精度。階層サンプリングと組み合わせるとさらに効率的
- **コスト**: MLP の順伝播回数 = レイ数 × サンプル数

### 学習率 (lr)

- **デフォルト**: 5e-3 (Adam)
- **大きすぎる**: ロスが振動して収束しない
- **小さすぎる**: 収束が遅い。教材の小規模データでは 5e-3 で十分

### イテレーション数 (iters)

- **200-500**: 小規模データ (球 1 個、6 視点)。概形は収束
- **1000-5000**: 色の収束まで
- **10000+**: 細部の再現。実用レベルの NeRF は数十万イテレーション

### レイバッチサイズ (rays_per_batch)

- **少 (128-256)**: メモリ節約。ノイジーな勾配
- **多 (1024-4096)**: 安定した勾配。GPU メモリに依存
- **推奨**: 512 (教材版のデフォルト)

### 位置エンコーディングの周波数数 (num_freqs)

- **低 (4)**: 低周波のみ。ぼやけた結果
- **中 (6)**: 教材版。基本的なディテール
- **高 (10)**: 論文版。細かいテクスチャも表現

### より綺麗なレンダリングのために

1. **num_freqs を上げる** — ディテールの解像度が上がる
2. **hidden_dim を 128 以上に** — MLP の表現力が上がる
3. **階層サンプリングを使う** — coarse で大まかな密度、fine で詳細
4. **学習データを増やす** — 視点数を増やすと新視点合成が安定
5. **白背景合成を忘れない** — `rgb += (1 - acc)` で背景を加算

---

## まとめ

PyTorch 版は位置エンコーディング・MLP・体積レンダリング・階層サンプリングの全コンポーネントが独立モジュールで実装されており、NeRF のパイプラインを一つずつ理解できます。Taichi 版は推論カーネルで「学習は PyTorch、推論は Taichi」というハイブリッド構成の実例を示しています。
