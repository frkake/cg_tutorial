# 第12章 微分可能レンダリング — 実装ガイド

## この章の実装を読む前に

微分可能レンダリングは「レンダリング結果の勾配をパラメータまで逆伝播する」技術です。通常のラスタライズの「この画素は三角形の内/外」という硬い判定を、sigmoid で**ソフト化**することで、勾配が流れるようにします。この章は第 13 章 (NeRF) と第 14 章 (3DGS) の最適化ループの基盤です。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版はソフトラスタライズを独自実装しています。エッジ関数に sigmoid を掛けてソフトマスクを作り、`torch.autograd` で自動微分します。最適化対象は球の位置・半径・色やカメラ角度です。

### コードの読み方

1. **`diff_rasterizer.py`** — `soft_triangle` (sigmoid ベースのソフトラスタライズ), `render_soft_triangle_scene`
2. **`diff_sphere.py`** — `DiffSphereRenderer` (`nn.Module`)、`render_soft_sphere`、`optimize_to_target`
3. **`optimize_camera.py`** — カメラ角度 θ の最適化
4. **`optimize_texture.py`** — テクスチャ最適化
5. **`loss.py`** — `mse_loss`, `perceptual_loss_stub`

### 注目ポイント

**ソフト三角形ラスタライズ** (`diff_rasterizer.py`):

```python
def soft_triangle(v0, v1, v2, color, height, width, sharpness=150.0):
    m0 = torch.sigmoid(edge_function(v0, v1, pixel) * sharpness)
    m1 = torch.sigmoid(edge_function(v1, v2, pixel) * sharpness)
    m2 = torch.sigmoid(edge_function(v2, v0, pixel) * sharpness)
    alpha = m0 * m1 * m2   # 積で内外判定を近似
    return alpha * color
```

`sharpness` が大きいと通常のラスタライズに近づき、小さいとエッジがぼける代わりに遠くの画素にも勾配が流れます。

**最適化ループ** (`diff_sphere.py`):

```python
def optimize_to_target(target, iters=100, lr=0.05, sharpness=20.0):
    model = DiffSphereRenderer()      # nn.Module (center, radius, color が Parameter)
    optimizer = Adam(model.parameters(), lr=lr)
    for i in range(iters):
        rendered = model(height, width, sharpness)
        loss = mse_loss(rendered, target)
        loss.backward()
        optimizer.step()
```

---

## Taichi 実装

### アプローチの特徴

Taichi 版は `ti.ad.Tape` (自動微分テープ) を使い、ディスクの中心位置を最適化します。勾配は Taichi のリバースモード自動微分で計算されます。

### コードの読み方

**`diff_render.py`** — テープベースの前方計算 → 逆方向計算 → パラメータ更新。

### 注目ポイント

```python
with ti.ad.Tape(loss):
    forward_render()    # テープに計算を記録
# テープを閉じると自動で逆伝播
center.grad            # 勾配が利用可能に
```

PyTorch の `loss.backward()` に相当する操作を Taichi のテープ API で行います。

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版は `SoftSilhouetteShader` を使い、メッシュのシルエットを微分可能にレンダリングします。`blur_radius` パラメータがソフト化の度合いを制御します。

### コードの読み方

**`diff_render.py`** — `SoftSilhouetteShader` + 頂点位置の最適化。

### 注目ポイント

```python
settings = RasterizationSettings(blur_radius=1e-4, ...)
shader = SoftSilhouetteShader()
# メッシュ頂点に requires_grad=True を設定して最適化
```

---

## 3 系統の対比

### ソフト化の手法

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 手法 | sigmoid(edge × sharpness) | ソフトディスク | `blur_radius` |
| 自動微分 | `torch.autograd` | `ti.ad.Tape` | `torch.autograd` (through shader) |
| 最適化対象 | 位置・半径・色・カメラ角度 | ディスク中心 | メッシュ頂点 |

---

## パラメータチューニング

### sharpness (ソフト化の鋭さ)

- **低 (10-30)**: エッジがぼける。遠くの画素にも勾配が流れ、大域的な最適化に有利
- **高 (100-200)**: シャープなエッジ。局所的な勾配のみ
- **戦略**: 低い sharpness から始めて徐々に上げる (coarse-to-fine)

```python
# 粗い最適化 → 細かい最適化
for phase, sharp in [(50, 20.0), (50, 100.0), (50, 200.0)]:
    optimize(iters=phase, sharpness=sharp)
```

### 学習率 (lr)

- **位置パラメータ**: 0.01-0.1。大きすぎると発散
- **色パラメータ**: 0.01-0.05。位置より安定
- **推奨**: Adam オプティマイザの lr=0.05 から開始

### イテレーション数 (iters)

- **50-100**: 単純なシーン (球 1 個)
- **500-1000**: 複雑なシーン (複数オブジェクト)
- **収束の目安**: loss が 2 桁下がったら十分

### blur_radius (PyTorch3D)

- **1e-4**: 微小なぼかし。シルエット付近のみ勾配が流れる
- **1e-2**: より広いぼかし。初期化が遠い場合に有効

### より良い最適化結果のために

1. **Coarse-to-fine** — sharpness を段階的に上げる
2. **初期値を妥当に** — ターゲットに近い位置から始める
3. **MSE よりパーセプチュアルロスを** — `perceptual_loss_stub` が低周波を優先
4. **学習率スケジューリング** — 後半は lr を下げると安定

---

## まとめ

PyTorch 版は sigmoid ベースのソフトラスタライズで「硬い判定をソフト化すると勾配が流れる」原理を明示的に実装しています。Taichi 版はテープベースの自動微分で GPU カーネルの微分を体験できます。PyTorch3D 版は `SoftSilhouetteShader` で微分可能レンダリングがライブラリ 1 行で実現できることを示しています。
