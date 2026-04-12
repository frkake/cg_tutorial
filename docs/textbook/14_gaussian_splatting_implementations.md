# 第14章 3D Gaussian Splatting — 実装ガイド

## この章の実装を読む前に

3D Gaussian Splatting (3DGS) はシーンを大量の 3D ガウシアン関数の集合で表現し、それらを 2D に投影・合成してレンダリングする手法です。NeRF と同じく微分可能レンダリングで学習しますが、MLP を使わず**陽にパラメータ (位置・スケール・回転・不透明度・色)** を持つため、推論が高速です。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版は `GaussianModel` (`nn.Module`) で全パラメータを管理し、3D → 2D 投影 (ヤコビアン射影) → 前方-後方アルファ合成のパイプラインを実装しています。密度制御 (prune / densify) も含まれます。

### コードの読み方

1. **`gaussian.py`** — `GaussianModel`: パラメータ定義、`quaternion_to_rotation`, `build_covariance_3d`
2. **`projection.py`** — `PinholeCamera`, `project_gaussians`: ヤコビアン行列で 3D 共分散を 2D に射影
3. **`splatting.py`** — `rasterize`: 深度ソート → 前方-後方のアルファ合成
4. **`densification.py`** ��� `prune` (低不透明度の除去), `densify` (クローン / スプリット)
5. **`render.py`** — 統合パイプライン
6. **`train.py`** — `TrainConfig` と学習ループ

### 注目ポイント

**3D 共分散から 2D 共分散への射影** (`projection.py`):

```python
def project_gaussians(means_w, cov3d, cam):
    # ヤコビアン: J = [[fx/z, 0, -fx*x/z²], [0, fy/z, -fy*y/z²]]
    # 2D 共分散: Σ_2d = J @ R @ Σ_3d @ (J @ R)^T
    cov2d += 0.3 * eye(2)   # 数値安定化
```

3D の楕円体が 2D の楕円に射影される過程がヤコビアン行列で記述されます。正則化項 `0.3 * I` がないと行列が特異になる場合があります。

**前方-後方アルファ合成** (`splatting.py`):

```python
def rasterize(uv, cov2d, depth, opacity, color, height, width):
    order = torch.argsort(depth)           # 深度ソート (近→遠)
    # マハラノビス距離: m² = (p-μ)^T Σ⁻¹ (p-μ)
    g = torch.exp(-0.5 * m2.clamp_max(60))  # ガウシアン値
    alpha = opacity * g
    # exclusive cumprod: T[i] = Π_{j<i} (1-α_j)
    weights = T * alpha
    rgb = (weights.unsqueeze(-1) * color).sum(dim=0)
```

**パラメータの制約** (`gaussian.py`):

```python
class GaussianModel(nn.Module):
    log_scale: Parameter      # exp() でスケールを正に保証
    quat: Parameter           # 正規化で単位クォータニオンに
    logit_opacity: Parameter  # sigmoid() で [0, 1] に制約
```

スケール・不透明度を直接最適化すると負になりうるため、`log` / `logit` 空間で最適化します。

---

## Taichi 実装

### アプローチの特徴

Taichi 版は **推論のみ** を対象とし、画素並列のスプラッティングカーネルを実装しています。学習は PyTorch で行い、学習済みパラメータを Taichi に渡して高速レンダリングします。

### コードの読み方

1. **`splatting.py`** — `splat_kernel`: 1 画素 = 1 スレッド、全ガウシアンをループ
2. **`render.py`** — `render_numpy`: PyTorch モデルから numpy に変換してカーネル呼び出し

### 注目ポイント

```python
@ti.kernel
def splat_kernel(uv, inv_cov2d, opacity, color, depth_order, out):
    for y, x in ti.ndrange(H, W):
        T = 1.0
        for k in range(N):
            i = depth_order[k]
            # マハラノビス距離をスカラー計算
            # alpha = opacity[i] * exp(-0.5 * m2)
            out[y, x, c] += T * alpha * color[i, c]
            T *= (1.0 - alpha)
```

PyTorch 版の行列演算が、Taichi 版では 2×2 逆行列のスカラー展開になっています。

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版は `PointsRasterizer` + `AlphaCompositor` で点スプライトベースのレンダリングを行います。3D ガウシアンの異方性 (回転・スケール) は近似的にしか表現されません。

### コードの読み方

**`splatting.py`** — `rasterize_points`: `Pointclouds` を作成し `PointsRasterizer` で描画。

---

## 3 系統の対比

### レンダリング方式

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 共分散射影 | ヤコビアン (正確) | PyTorch 出力を使用 | N/A (等方的点スプライト) |
| ソート | `torch.argsort` | 事前ソート済み配列 | 内蔵 |
| 合成 | 行列演算 (dense N×P) | 画素並列ループ | `AlphaCompositor` |
| 学習 | `torch.autograd` | 推論のみ | 非対応 |

### スケーラビリティ

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 教材版 | N=200, 64×64 | 同規模 | 同規模 |
| 実用版 | 数万ガウシアン | 高速推論向き | 点スプライトのみ |
| ボトルネック | dense N×(H×W) 行列 | 全ガウシアンを画素ごとにスキャン | 異方性なし |

---

## パラメータチューニング

### ガウシアンの初期数 (num_gaussians)

- **少 (50-100)**: 粗い近似。大きなガウシアンでカバー
- **中 (200-500)**: 教材の標準。基本的な形状を表現
- **多 (1000+)**: 細部まで表現可能。学習時間が長い

### 学習率 (lr)

- **位置**: 1e-3 〜 5e-2。大きすぎるとガウシアンが飛び散る
- **log_scale**: 5e-3 〜 5e-2。スケールの変化は緩やかが良い
- **色**: 1e-2 〜 5e-2。比較的安定

### 不透明度のしきい値 (opacity_threshold)

- **prune 時**: 0.02-0.1。sigmoid(logit) がこの値を下回るガウシアンを削除
- **低すぎる**: ゴーストが残る
- **高すぎる**: 有用なガウシアンも削除される

### 密度制御 (densification)

- **grad_threshold**: 1e-3。位置勾配がこれを超えると clone/split の候補
- **split_scale_threshold**: 0.05。大きいガウシアンは split、小さいのは clone
- **タイミング**: 学習の中盤 (500-5000 iter) で実行

### 正則化 (共分散の数値安定化)

- **デフォルト**: `cov2d += 0.3 * I`
- **効果**: 特異行列を防ぐ。小さすぎるとアーティファクト、大きすぎるとぼける

### より綺麗なレンダリングのために

1. **ガウシアン数を増やす** — 最も直接的な品質向上
2. **密度制御を有効にする** — 勾配が大きい領域にガウシアンを追加
3. **不透明度の prune を定期的に** — 不要なガウシアンを削除して効率化
4. **学習率を下げて長く学習** — 後半は lr を 0.1 倍にすると安定
5. **解像度を上げる** — 64→256 で出力品質が大幅に向上 (ただし学習時間も増加)

---

## まとめ

PyTorch 版は 3DGS の全パイプライン — ガウシアン表現・ヤコビアン射影・前方-後方合成・密度制御 — を独立モジュールで実装しており、各ステップの数学的な意味を追えます。Taichi 版は画素並列のスプラッティングカーネルで推論の高速化を示しています。PyTorch3D 版は点スプライトベースの近似で「ライブラリの既存機能で 3DGS をどこまで模倣できるか」の限界を示しています。
