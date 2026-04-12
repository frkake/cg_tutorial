# 第5章 ラスタライズ — 実装ガイド

## この章の実装を読む前に

ラスタライズの核心は「三角形が覆う画素を決め、バリセントリック座標で属性を補間し、Z バッファで前後関係を解決する」という 3 ステップです。この章では PyTorch / Taichi / PyTorch3D の 3 系統が揃っており、同じアルゴリズムが **テンソル演算** / **GPU カーネル** / **高レベル API** でどう表現されるかを比較できます。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版は「数式をそのままテンソル演算に書き下す」スタイルです。エッジ関数も Z バッファ比較もすべて `torch` の演算で書かれており、アルゴリズムの各ステップが 1:1 でコードに対応しています。

三角形ごとに Python ループを回し、各三角形について全画素のエッジ関数を**一括ベクトル演算**で評価します。ループは遅いですが、「何が起きているか」が最も読み取りやすい構成です。

### コードの読み方

1. **`demo.py`** — エントリーポイント。カメラ設定・メッシュ読み込み・射影・ラスタライズ呼び出しの全体像を把握する
2. **`rasterizer.py`** — 核心。`edge_function` と `rasterize` の 2 関数だけで最小ラスタライザが完成している
3. **`vertex_transform.py`** — 頂点をモデル空間から画面座標に変換するパイプライン。`project_to_screen` が全段をまとめている
4. **`interpolation.py`** — バリセントリック座標の計算と透視補正補間。`interpolate_perspective` が発展的な内容
5. **`texture.py`** — UV サンプリング (nearest / bilinear / MipMap)
6. **`antialias.py`** — SSAA によるアンチエイリアシング
7. **`render.py`** — 上記を組み合わせた統合レンダラ

### 注目ポイント

**エッジ関数のベクトル化** (`rasterizer.py`):

```python
w0 = edge_function(v1, v2, pixel) / area   # pixel は (H, W, 2) の全画素グリッド
w1 = edge_function(v2, v0, pixel) / area
inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)  # 全画素の内外判定が一発
```

`pixel` が `(H, W, 2)` のグリッドなので、1 回のエッジ関数呼び出しで全画素分のバリセントリック座標が計算されます。ループは三角形に対してのみ。

**Z バッファの更新** (`rasterizer.py`):

```python
closer = inside & (z < depth)
depth = torch.where(closer, z, depth)
color = torch.where(closer.unsqueeze(-1), c, color)
```

`torch.where` を使い、条件を満たす画素だけを更新。分岐文なしで Z バッファの論理が完成しています。

---

## Taichi 実装

### アプローチの特徴

Taichi 版は「1 スレッドが 1 画素を担当する GPU カーネル」のスタイルで書かれています。PyTorch 版が三角形ループ × 全画素ベクトル演算なのに対し、Taichi 版は **画素ループ × 三角形ループ** という逆の構成です。これは GPU の SIMT アーキテクチャに自然に合う設計で、「各画素が独立に自分を覆う三角形を探す」イメージです。

### コードの読み方

1. **`rasterizer.py`** — `@ti.kernel` で書かれたラスタライズカーネルが核心。`rasterize_np` がラッパー
2. **`render.py`** — numpy ベースの統合レンダラ。カーネル呼び出しの外側の処理

### 注目ポイント

**画素並列ループ** (`rasterizer.py`):

```python
@ti.kernel
def rasterize_kernel(...):
    for y, x in ti.ndrange(H, W):       # GPU では各画素が並列に実行される
        best_z = depth[y, x]
        for i in range(F):               # 各画素が全三角形をチェック
            # ... エッジ関数をスカラーで計算
```

`for y, x in ti.ndrange(H, W)` が GPU カーネルのスレッド割り当てに対応します。各画素が独立に全三角形をスキャンするので同期不要です。

**スカラー演算** (`rasterizer.py`):

PyTorch 版ではベクトル化されたエッジ関数を使いますが、Taichi 版では座標を個別のスカラーとして扱います。`v0x, v0y` のように 1 要素ずつ取り出してエッジ関数を計算します。GPU カーネルでは各スレッドが自分の画素だけを処理するため、ベクトル化は不要で、むしろスカラー計算が自然です。

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版は「ライブラリが全部やってくれる」世界です。`Meshes` でデータを格納し、`FoVPerspectiveCameras` でカメラを設定し、`MeshRasterizer` + `HardFlatShader` を `MeshRenderer` に渡せば、ラスタライズ・深度テスト・シェーディングがすべて内部で処理されます。

### コードの読み方

**`render.py`** — この 1 ファイルだけです。`render_mesh` 関数が全処理を数行で完了します。

### 注目ポイント

**宣言的なパイプライン構築**:

```python
renderer = MeshRenderer(
    rasterizer=MeshRasterizer(cameras=cam, raster_settings=settings),
    shader=HardFlatShader(cameras=cam, lights=lights, ...),
)
images = renderer(mesh)
```

自前実装なら 200 行以上かかるラスタライズ → 深度テスト → シェーディングのパイプラインが、コンポーネントを組み合わせるだけで完成します。ただし、内部で何が起きているかは一切見えません。PyTorch 版と Taichi 版を読んだ後に「これが隠蔽している処理」を理解するのが学習のポイントです。

**`RasterizationSettings` が品質を左右するパラメータ群**:

```python
settings = RasterizationSettings(
    image_size=image_size,   # 解像度
    blur_radius=0.0,         # エッジのぼかし (微分可能ラスタライズ用)
    faces_per_pixel=1,       # 1 画素あたりの三角形数 (MSAA 的な用途)
)
```

---

## 3 系統の対比

### エッジ関数の実装

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 実装 | `(b-a)` と `(c-a)` のテンソル外積 | スカラー座標 6 つで手計算 | ライブラリ内部 (見えない) |
| 粒度 | 全画素を一括計算 | 1 画素ずつ | N/A |
| 学べること | ベクトル化の発想 | GPU スレッドの視点 | API 設計の責務分担 |

### 深度バッファの更新

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 実装 | `torch.where(closer, z, depth)` | ローカル変数 `best_z` を逐次更新 | 内部で実装 |
| 同期 | 不要 (三角形ループが直列) | 不要 (画素が独立) | N/A |
| 学べること | 条件付きテンソル更新 | アトミック不要の設計 | パラメータで制御 (`faces_per_pixel`) |

### テクスチャサンプリング

PyTorch 版では `texture.py` に nearest / bilinear / MipMap の 3 手法が独立関数として実装されています。Taichi 版にはテクスチャ機能がまだありません。PyTorch3D 版はシェーダー内部で自動処理されます。

---

## パラメータチューニング

### 解像度 (width, height)

- **デフォルト**: 256×256 (demo.py)
- **推奨範囲**: 128 (プレビュー) 〜 1024 (高品質)
- **効果**: 解像度を上げるとエッジのジャギーが減り、細部が見えるようになる
- **コスト**: 計算量は O(W×H×F) なので、解像度 2 倍で計算量 4 倍

```python
# demo.py のカメラ設定を変更:
cam = camera_mod.Camera(..., width=512, height=512)
img, _ = rasterize(tris_2d, tris_z, tris_color, 512, 512)
```

### SSAA アンチエイリアシング (samples)

- **場所**: `antialias.py` の `rasterize_ssaa`
- **デフォルト**: `samples=4` (4×4 = 16 サンプル/画素)
- **推奨範囲**: 2 (軽量、4 サンプル) 〜 4 (高品質、16 サンプル)
- **効果**: 三角形のエッジのジャギーが滑らかになる
- **コスト**: samples² 倍の計算量。`samples=4` は `samples=2` の 4 倍遅い

```python
from antialias import rasterize_ssaa
img = rasterize_ssaa(tris_2d, tris_z, tris_color, 256, 256, samples=4)
```

### テクスチャサンプリング手法

- **nearest**: 最も速いがモアレやブロックノイズが出る。デバッグ用
- **bilinear**: テクセル間を滑らかに補間。通常はこれで十分
- **MipMap**: 遠方の三角形のちらつき (aliasing) を抑える。`build_mipmap(tex, levels=4)` でレベルを構築

```python
from texture import sample_bilinear, build_mipmap
# バイリニアサンプリング
color = sample_bilinear(texture, uv_coords)
# MipMap を使う場合
mips = build_mipmap(texture, levels=4)
```

### カメラ配置

- **eye (視点位置)**: オブジェクトに近づけると大きく映る。`(3, 2.5, 4)` がデフォルト
- **fov_y (画角)**: 小さくすると望遠レンズ的に、大きくすると広角に。45° がデフォルト
- **near / far**: 深度精度に影響。`near` を小さくしすぎると Z ファイティングが起きる

### より綺麗なレンダリングのために

1. **解像度を 512 以上にする** — 最も効果が大きい改善
2. **SSAA を有効にする** — エッジのジャギーが気になる場合は `samples=2` から試す
3. **bilinear サンプリングを使う** — テクスチャ付きレンダリングでは必須
4. **透視補正補間を有効にする** — 大きな三角形のテクスチャ歪みを修正 (`interpolation.py` の `interpolate_perspective`)
5. **PyTorch3D で比較画像を生成する** — `image_size=512` に変更し、プロの出力と比較

---

## まとめ

PyTorch 版を読めばアルゴリズムの全ステップが追えます。Taichi 版を読めば GPU が各画素を並列処理する感覚が掴めます。PyTorch3D 版を読めば、自前実装の何百行が API 数行に置き換わることが実感でき、「ライブラリが何を隠蔽しているか」が腑に落ちます。
