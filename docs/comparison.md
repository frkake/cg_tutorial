# 3 系統実装の比較ガイド

本リポジトリでは、同じアルゴリズムを **PyTorch** / **Taichi** / **PyTorch3D** の 3 系統で実装しています。単純なコード比較ではなく、「どこが本質で、どこがライブラリ都合か」を切り分けるための比較学習用の教材です。

## 各系統の役割

### PyTorch 版 (主実装)

- **位置づけ**: 教材の**起点**。全章で最初に読むべき実装。
- **特徴**:
  - テンソル演算ベースで書かれ、アルゴリズムがそのままコードに現れる。
  - 自動微分が使える (12 章以降で本領発揮)。
  - GPU 対応は `.to(device)` のみ。
- **抽象化のレイヤ**: ほとんどなし。計算の粒度はユーザが握る。
- **学習者が読み取れるもの**: 数式からコードへの 1:1 対応、データ形状、演算の順序。

### Taichi 版 (カーネル実装の比較)

- **位置づけ**: 「GPU カーネル DSL で書くとどうなるか」を学ぶ比較対象。
- **特徴**:
  - `@ti.kernel` でデコレートされた関数は GPU カーネルにコンパイルされる。
  - ループを**あえて書く**ことで、並列性や共有メモリの議論に入れる。
  - 型注釈が厳格。
- **抽象化のレイヤ**: 配列確保、カーネル起動、並列化を Taichi が担う。
- **学習者が読み取れるもの**: ピクセル / レイ単位の処理を「1 スレッドが何をするか」の視点で書く感覚。

### PyTorch3D 版 (高レベル抽象化の比較)

- **位置づけ**: 「ライブラリが何を隠蔽しているか」を学ぶ比較対象。
- **特徴**:
  - `Meshes`, `Pointclouds`, `FoVPerspectiveCameras`, `MeshRasterizer`, `MeshRenderer` など高レベル API を使う。
  - 数行で微分可能レンダリングが動く。
  - バッチ化されたメッシュを標準で扱える。
- **抽象化のレイヤ**: シーン表現、カメラ、ラスタライズ、シェーダーまで全部ライブラリ持ち。
- **学習者が読み取れるもの**: 「API 境界」の設計、何がユーザ責任で何がライブラリ責任か。

### 注意: PyTorch3D のインストール

PyTorch3D は PyPI で cp311 wheel が提供されていないため、**インストールが面倒**です。本リポジトリでは graceful に skip する設計になっており、PyTorch3D 版コードは教材として読めれば十分で、実行は必須ではありません。インストール手順は [`docs/setup.md`](setup.md)。

## 使い分けの指針

| ケース | 推奨系統 |
|--------|---------|
| まず動かしてアルゴリズムを理解したい | PyTorch |
| GPU の並列化を感覚で学びたい | Taichi |
| 高レベル API の責務分担を学びたい | PyTorch3D |
| 自分のプロジェクトに組み込みたい | PyTorch (汎用性) |
| 研究論文を読む前の準備 | PyTorch + PyTorch3D |
| ゲームやリアルタイム向けの実装感覚 | Taichi |

## 抽象化の比較表 (例: ラスタライズ)

| 処理段階 | PyTorch | Taichi | PyTorch3D |
|---------|---------|--------|-----------|
| 頂点変換 | ユーザがテンソル乗算 | `@ti.kernel` 内で明示 | `Cameras.transform_points_screen` |
| エッジ関数 | ユーザがベクトル化 | `@ti.kernel` 内で明示 | 内部で実装 (見えない) |
| 深度バッファ | ユーザが `torch.min` | `@ti.kernel` で atomic | 内部で実装 |
| 属性補間 | ユーザが明示 | `@ti.kernel` で明示 | 内部で実装 |
| アンチエイリアシング | ユーザが実装 | ユーザが実装 | `blur_radius`, `faces_per_pixel` パラメータ |

「PyTorch3D は何もしなくて済むが、何が起きているか見えない」—— この対比こそが 3 系統を並べる理由です。

## Web ページ上の比較表示

Web ページ (`web/web_page.md` 参照) では、上記の対応表を**対話的**に表示します。アルゴリズムの各ステップをクリックすると、PyTorch / Taichi / PyTorch3D の対応コード箇所がハイライトされ、「共通部分」と「ライブラリ依存部分」が色分けされる設計です。

## 共通部分と実装依存部分の見分け方

本リポジトリでは次の命名規則で区別しています:

- `chapters/NN_xxx/pytorch/algorithm.py` — **本質のアルゴリズム**。PyTorch のテンソル演算だけ。
- `chapters/NN_xxx/taichi/algorithm.py` — 同じアルゴリズム。`@ti.kernel` 周りが**ライブラリ都合**。
- `chapters/NN_xxx/pytorch3d/algorithm.py` — 同じアルゴリズム。`Meshes` / `Renderer` などの**ライブラリ都合**が多い。

各ファイルの冒頭 docstring に「このファイルで見るべき本質」と「無視して良いライブラリ都合」を書き分けています。

## 各章の実装ガイド

上記の全体的な比較に加えて、各章ごとに「PyTorch で実装するとどうなり、Taichi で実装するとどうなり、PyTorch3D で実装するとどうなるか」を解説する**実装ガイド**を用意しています。コードを読む前の解説、フレームワーク間の対比、パラメータチューニングの指針が含まれます。

- `docs/textbook/01_math_basics_implementations.md` — 数学基礎
- `docs/textbook/02_camera_implementations.md` — カメラ
- `docs/textbook/03_scene_representation_implementations.md` — シーン表現
- `docs/textbook/04_intersection_implementations.md` — 交差判定
- `docs/textbook/05_rasterization_implementations.md` — ラスタライズ
- `docs/textbook/06_ray_tracing_implementations.md` — レイトレーシング
- `docs/textbook/07_monte_carlo_implementations.md` — モンテカルロ法
- `docs/textbook/08_shading_implementations.md` — シェーディング
- `docs/textbook/09_lighting_implementations.md` — ライティング
- `docs/textbook/10_acceleration_implementations.md` — 空間加速構造
- `docs/textbook/11_volume_rendering_implementations.md` — ボリュームレンダリング
- `docs/textbook/12_differentiable_implementations.md` — 微分可能レンダリング
- `docs/textbook/13_nerf_implementations.md` — NeRF
- `docs/textbook/14_gaussian_splatting_implementations.md` — 3D Gaussian Splatting

Web ページでは、各章の教科書セクションと 3 系統コード表示の間に「実装ガイド」セクションとして自動挿入されます。
