# 第11章 ボリュームレンダリング — 実装ガイド

## この章の実装を読む前に

ボリュームレンダリングはレイに沿って密度場を積分し、半透明な媒質 (煙・雲・霧) を描画する手法です。Beer-Lambert 法則に基づく透過率 (transmittance) と、離散サンプルの重み付き合成が核心です。この章の体積積分の枠組みは第 13 章 (NeRF) と第 14 章 (3DGS) の基盤になります。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版は `transmittance` と `volume_integral` を独立関数として実装しており、体積レンダリング方程式の各項がコードに対応しています。密度場はプロシージャル関数 (正弦波の組み合わせ) で定義されています。

### コードの読み方

1. **`volume.py`** — `transmittance`, `volume_integral`, `sample_ray`: 体積レンダリングの核心
2. **`ray_marching.py`** — `density_fn` (プロシージャル密度), `render` (統合レンダラ)
3. **`volume_renderer.py`** — `VolumeRenderer` クラス: ブロブ密度 + 色 + レンダリング + 密度スライス可視化

### 注目ポイント

**透過率の計算** (`volume.py`):

```python
def transmittance(sigma, delta):
    tau = sigma * delta                              # 光学的厚さ
    cum = torch.cumsum(tau, dim=-1)
    cum = torch.cat([zeros_like(cum[..., :1]), cum[..., :-1]], dim=-1)  # exclusive
    return torch.exp(-cum)
```

**exclusive cumsum** が重要です。`T[i]` はサンプル `i` の**手前まで**の累積減衰で、サンプル `i` 自身の寄与は含みません。inclusive にすると二重カウントになり、色が暗くなります。

**体積積分** (`volume.py`):

```python
def volume_integral(sigma, color, delta):
    alpha = 1 - torch.exp(-sigma * delta)   # 区間 i の不透明度
    T = transmittance(sigma, delta)          # 累積透過率
    weights = T * alpha                      # 寄与重み
    rgb = (weights.unsqueeze(-1) * color).sum(dim=-2)
```

---

## Taichi 実装

### アプローチの特徴

Taichi 版は 1 画素 = 1 スレッドのカーネルで、レイに沿ったサンプリングと体積合成をインラインで実行します。サンプル数は固定 (32-64 ステップ) です。

### コードの読み方

**`ray_marching.py`** — `render_kernel`: `for y, x in ti.ndrange(H, W)` で全画素並列。内側にサンプリングループ。

### 注目ポイント

```python
@ti.kernel
def render_kernel(out, ...):
    for y, x in ti.ndrange(H, W):
        T = 1.0                                # 透過率をスカラーで管理
        for step in range(num_steps):
            alpha = 1.0 - ti.exp(-sigma * dt)
            out[y, x, c] += T * alpha * color  # 前から後ろへ順に合成
            T *= (1.0 - alpha)
```

PyTorch 版の `cumsum` + ベクトル演算が、Taichi 版ではスカラーの逐次更新 (`T *= (1-alpha)`) になっています。

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版は `Volumes` データ構造にボクセル化した密度・色を格納し、`EmissionAbsorptionRaymarcher` で体積レンダリングします。ボクセルグリッドを事前に計算する方式です。

### コードの読み方

**`volume_renderer.py`** — `Volumes` にグリッドサイズ・密度・色を格納 → `VolumeRenderer` に渡す。

---

## 3 系統の対比

### 体積レンダリングの方式

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 密度場 | プロシージャル関数 | 代数的関数 (インライン) | ボクセルグリッド |
| サンプリング | `linspace` でバッチ生成 | カーネル内ループ | `NDCMultinomialRaysampler` |
| 合成 | `cumsum` + ベクトル演算 | スカラー逐次更新 | 内蔵レイマーチャー |

---

## パラメータチューニング

### サンプル数 (num_steps / n_pts_per_ray)

- **少 (16-32)**: バンディング (縞模様) が見える。高速
- **中 (64-128)**: 多くのシーンで十分滑らか
- **多 (256)**: 高品質だが遅い
- **バンディングの原因**: サンプル間隔 `dt` が大きいと密度の急変を捉え損ねる

```python
points = sample_ray(origin, direction, t_near=1.0, t_far=6.0, n=128)
```

### t_near / t_far (レイのクリップ距離)

- **t_near**: ボリュームの手前の境界。近すぎるとカメラの前が白くなる
- **t_far**: 奥の境界。遠すぎると無駄なサンプルが増える
- **推奨**: ボリュームの境界球に合わせて設定

### 密度のスケーリング

- **低密度**: 煙のように透ける。`sigma * 0.5` でスケールダウン
- **高密度**: 不透明に近づく。`sigma * 3.0` でスケールアップ
- **色の強度**: 発光量を上げると煙が明るくなる

### ボクセル解像度 (PyTorch3D)

- **32³**: 粗い。ボクセルの角張りが目立つ
- **64³**: 標準。多くの用途に十分
- **128³**: 精細だがメモリ 8 倍

### より綺麗なレンダリングのために

1. **サンプル数を 64 以上に** — バンディング除去に最も効果的
2. **密度を適度に** — 高すぎると不透明な塊、低すぎると何も見えない
3. **背景色と対比** — 暗い背景で明るいボリュームが映える
4. **ジッター (perturb) を加える** — 均等サンプリングの縞模様を軽減

---

## まとめ

PyTorch 版は透過率と体積積分の数式がコードに直訳されており、exclusive cumsum の重要性を理解できます。Taichi 版は前方から後方への逐次合成を GPU カーネルで実行し、体積レンダリングの本質的なシンプルさを示します。PyTorch3D 版はボクセル化 + 組み込みレイマーチャーで「ライブラリが積分をどう抽象化するか」を学べます。
