# Web 設計書 (docs ミラー)

本書は `web/web_page.md` (Web ページ設計の一次ソース) のうち、**学習導線と図の仕様**に関わる部分を docs 側に映したものです。CLAUDE.md のルール「章/仕様の変更は `docs/` と `web/` の両方に同一タスクで反映する」に従い、Web 側の追加・変更を教材ドキュメントからも辿れるように索引として維持します。

> 正本は `web/web_page.md`. 本書はフェーズ 6 の追加物を要約しつつ、各章の図 ID と実装状況表への入口を兼ねます。

## 1. 章ごとの WebGPU 図 ID

各章ページ (`web/chapters/NN_*.html`) の `<section class="viz-section" id="viz">` にある `data-requires-webgpu="<figure-id>"` スロットが示す図 ID を一覧化します。ID は `docs/visualizations.md` のコンポーネント索引と 1:1 で対応します。

| 章 | 図 ID | 目的 | フォールバック PNG |
|----|-------|------|---------------------|
| 01 数学・幾何の基礎 | `transform` | 回転・スケール行列の可視化 | `01_math_basics/transforms_demo.png` |
| 02 カメラ | `transform` | FoV / near / far とワイヤーフレームの関係 | `02_camera/wireframe.png` |
| 03 シーン表現 | `scene_repr` | mesh / pointcloud / SDF の切替 | `03_scene_representation/representations.png` |
| 04 交差判定 | `raycast` | レイ 1 本をドラッグして交差を観察 | `04_intersection/depth.png` |
| 05 ラスタライズ | `rasterize` | エッジ関数と barycentric 補間 | `05_rasterization/rasterize_cube.png` |
| 06 レイトレーシング | `raycast` | Whitted 型レイの軌跡 | `06_ray_tracing/whitted.png` |
| 07 モンテカルロ | `sampling` | SPP と分散の収束 | `07_monte_carlo/pathtrace.png` |
| 08 シェーディング | `brdf_lobe` | GGX ローブの 3D 表示 | `08_shading/pbr_grid.png` |
| 09 ライティング | `light` | 光源タイプ別の放射分布 | `09_lighting/lights.png` |
| 10 加速構造 | `bvh` | BVH 階層とレイのトラバーサル | (未生成) |
| 11 ボリュームレンダリング | `volume` | σ(t) 編集と T(t)・w(t) 追随 | `11_volume_rendering/volume.png` |
| 12 微分可能レンダリング | `diff_render` | 最適化前後の勾配可視化 | (未生成) |
| 13 NeRF | `nerf_march` | 階層サンプリングの点分布 | (未生成) |
| 14 3D Gaussian Splatting | `3dgs_splat` | 投影・ソート・合成の段階表示 | (未生成) |

PoC (Canvas 2D 実装済み) は `transform` / `rasterize` / `raycast` の 3 本。残りは **設計のみ** で、`web/assets/js/webgpu_components.js` がプレースホルダのフレームとフォールバック画像を描画します。

## 2. WebGPU コンポーネントの責務

`web/assets/js/webgpu_components.js` は実装本体ではなく **設計用スタブ** です。次の責務に限定します。

1. `[data-requires-webgpu]` 属性を持つ slot を DOM 走査で収集する。
2. `navigator.gpu` の有無を判定する。
3. 対応していればローディングフレーム (`data-webgpu-state="loading"`) を表示、非対応なら `data-fallback-png` をそのまま `<img>` で差し込む。
4. コンポーネント索引 (`COMPONENT_REGISTRY`) を `window.__cgWebGPU` に露出してデバッグ用に公開する。

スタイルは `web/assets/css/webgpu.css` で `webgpu-slot` / `webgpu-slot-frame` / `webgpu-figure-list` / `fallback-banner` を定義しています。

## 3. 3 系統比較 UI (`/compare`)

`web/compare.html` の章別 `.compare-grid` は、**出力画像**を 3 カラム (PyTorch / Taichi / PyTorch3D) に並べるレイアウトです。

- ブレークポイント: 1100px 以下で 2 カラム、780px 以下で 1 カラム。
- 画像が未生成のセルは `<em>未生成</em>` のプレースホルダを残し、生成待ちと差分が一目で分かるようにしています。
- 教材テキスト側の比較 (擬似コード ↔ 3 実装) は `docs/comparison.md` が一次ソース。Web はそれを HTML 化して表示し、末尾に画像比較ブロックを重ねる構成です。

## 4. レスポンシブとフォールバックの運用

`web/assets/css/style.css` の @media 階層:

| ブレークポイント | レイアウト |
|-----------------|-----------|
| `min-width: 1441px` | `max-width: 1600px` (ワイドデスクトップ) |
| `max-width: 1100px` | figures を本文下に落とし、`.compare-grid` を 2 カラム化 |
| `max-width: 900px` | `.compare-grid` を 1 カラム、card-grid を縮小 |
| `max-width: 780px` | 1 カラム化、navbar 縦積み、figures 非表示 |
| `max-width: 480px` | padding / フォントサイズをさらに縮小 |

フォールバックの優先順位 (WebGPU 非対応時):

1. 事前生成済みの PNG (`assets/outputs/NN_*/*.png` を経由) を `<img>` で表示。
2. PNG が無ければコンポーネントは設計中の旨を案内。
3. ページ先頭に `.fallback-banner` を差し込み、「Chrome 113+ / Edge 113+ / Safari 18+ で開くとインタラクティブ版が動く」旨を明示。

バナー挿入は `web/assets/js/nav.js` が担当し、ページ内に `[data-requires-webgpu]` が 1 つでもあり `navigator.gpu` が未定義のときだけ動きます。

## 5. 実装ガイドセクション

各章ページに `<section class="implementation-guide" id="impl-guide">` が挿入されます。ソースは `docs/textbook/{slug}_implementations.md` で、`build_site.py` の `render_implementation_guide()` が自動で HTML 変換・埋め込みを行います。

- **表示位置**: 教科書 (textbook) セクションと 3 系統コード表示 (chapter-compare) の間
- **内容**: 各フレームワークの解説 → 3 系統対比表 → パラメータチューニング
- **Graceful degradation**: `_implementations.md` が存在しない章ではセクション自体が省略される
- **TOC**: 「実装ガイド」の見出しが自動的に目次に含まれる

スタイルは `web/assets/css/style.css` の `.implementation-guide` セクションで定義。`.textbook` に近い見た目で、h2 に左ボーダー + 背景色を付けてフレームワーク別のセクションを区別できるようにしています。

## 6. docs ↔ web の同期ルール

- `docs/visualizations.md` — コンポーネント索引と実装進捗の **一次ソース**。本書の表はその索引を章視点に並べ替えたもの。
- `docs/comparison.md` — 3 系統比較の教材本文。Web 側 (`/compare`) はこれを HTML 化して表示する。
- `docs/curriculum.md` — 章の順序・依存関係。Web のナビゲーションとサイドバーはここから生成する。
- 本書 (`docs/web_design.md`) — Web 側でのみ発生する設計判断 (スロット ID、ブレークポイント、フォールバック挙動) を docs 側から辿れるようにする索引。

Web 側で新しい図 ID を追加する / レイアウト方針を変えるときは、**同じタスク内で** 本書・`docs/visualizations.md`・`web/web_page.md` の 3 点を更新してください。
