# インタラクティブ可視化の設計と実装ステータス

本書は CG Tutorial の学習用 Web サイトに埋め込むインタラクティブ可視化コンポーネントの **一次ソース** です. 章ごとに必要なビジュアライザの要件・ID・操作・実装状況をここで管理し、`web/web_page.md` と `scripts/build_site.py` はこの表を参照します.

## 目的

- 学習者が数式・文章・静止画だけでは理解しづらい CG の「動く側面」をブラウザ上で試せるようにする
- スライダーやドラッグでパラメータを変え、因果関係を観察して直感を養う
- WebGPU 対応ブラウザではリアルタイム描画、非対応ブラウザでは各章の `outputs/*.png` にフォールバック

## 共通仕様

- **配置**: 章ページの「章サマリ」「実行のしかた」の直後、章本文の前
- **Props**: `scene` / `interactive` / `step` / `onChange` (`web/web_page.md §3.4` 準拠)
- **DOM プレースホルダ**: `<div class="cg-viz" data-viz="{id}" data-fallback-png="..."></div>`
- **ローダ**: `web/assets/js/viz/index.js` がページ内の `[data-viz]` を走査して動的 import
- **フォールバック**: WebGPU 未対応時は `data-fallback-png` に指定された `chapters/NN/outputs/*.png` を表示

## 可視化一覧

| ID | タイトル | 対応章 | 操作 | 実装状況 |
|----|---------|--------|------|----------|
| `transform` | 回転・スケール行列 | 01 | 回転角 / スケールのスライダー, 面/エッジのトグル, 自動回転 | ✅ 実装済 |
| `projection` | 透視投影 vs 正射影 | 02 | FOV スライダー, 回転 Y, 自動回転トグル | ✅ 実装済 |
| `sdf_2d` | SDF ブーリアン演算 | 03 | 円半径/ボックスサイズ, Union/Intersection/Subtraction 切替, 等値線トグル, ドラッグ | ✅ 実装済 |
| `intersection` | レイ-三角形交差判定 | 04 | レイ角度, 頂点ドラッグ, Möller–Trumbore ステップ表示, バリセントリック座標 | ✅ 実装済 |
| `rasterize` | 三角形ラスタライズ | 05 | 3 頂点のドラッグ, 走査進行度スライダー, barycentric 補間トグル | ✅ 実装済 |
| `raycast` | レイキャスト (3 球 + 地面) | 06 | カメラドラッグ, 光源角度スライダー, 影トグル, クリックでレイ情報 | ✅ 実装済 |
| `sampling` | モンテカルロサンプリング | 07 | π 推定/半球サンプリングモード切替, サンプル数 (対数), 収束グラフ, PDF オーバーレイ | ✅ 実装済 |
| `brdf_lobe` | BRDF ローブ (極座標断面) | 08 | roughness, shininess, 入射角, metallic スライダー, Lambert/Phong/GGX トグル, Fresnel カーブ | ✅ 実装済 |
| `light` | 光源タイプと影 | 09 | 点/平行/面光源切替, 光源位置ドラッグ, 強度スライダー, 影トグル, レイ表示 | ✅ 実装済 |
| `bvh` | 空間加速構造 (3D) | 10 | BVH/KD-tree/一様グリッド/スラブテスト切替, プリミティブ数, レイ角度, 深度レベル, ステップ再生, カメラドラッグ | ✅ 実装済 |
| `volume` | ボリュームレンダリング | 11 | サンプル数 (4–128), 密度 σ 倍率, ステップ表示, 連続/離散切替, 累積色バー | ✅ 実装済 |
| `diff_render` | 微分可能レンダリング | 12 | イテレーション (0–200), sharpness τ, 勾配ヒートマップ, Hard/Soft 切替, 再生 | ✅ 実装済 |
| `nerf_march` | NeRF 階層サンプリング | 13 | 粗/細サンプル数, ステップ (4 段階), 重みヒストグラム, 決定的/確率的切替, ポジショナルエンコーディング | ✅ 実装済 |
| `gs_splat` | ガウシアン投影と α ブレンド | 14 | ガウシアン数 (2–15), スケール, 深度順序表示, 個別/合成切替, 合成式パネル, ドラッグ | ✅ 実装済 |

## 実装指針

- **フレームワーク非導入**: vanilla ES modules で書く (既存 `web/assets/js/` の方針に合わせる)
- **PoC 3 章は Canvas 2D 実装**: 小さなシーンなら CPU でも 30fps を狙えるため、初期導入のハードルを下げる. 実装パターンが固まった段階で WebGPU シェーダへ移行
- **共通 UI ヘルパ**: `runtime.js` の `createUIHelpers` がスライダー / トグル / ボタン生成を提供. 各 viz はこれを使って UI を宣言する
- **フォールバック**: WebGPU 非対応で **かつ** JS も無効な環境のために `<noscript>` で fallback 画像を埋め込む
- **アクセシビリティ**: `cg-viz` 要素は `tabindex="0"` でフォーカス可能. スライダーはネイティブ `<input type="range">` を使うのでキーボード操作可能

## 章実装との対応

各 viz の「元ネタ」は対応する章の PyTorch 実装にある. 挙動・数式が食い違ったら以下を正本として修正する:

- `transform` → `chapters/01_math_basics/pytorch/transforms.py` (`rotate_x`, `rotate_y`, `scale`)
- `projection` → `chapters/02_camera/pytorch/camera.py` (`perspective`, `ortho`)
- `sdf_2d` → `chapters/03_scene_representation/pytorch/sdf.py` (`sphere`, `box`, `union`, `intersect`, `subtract`)
- `intersection` → `chapters/04_intersection/pytorch/triangle.py` (Möller–Trumbore)
- `rasterize` → `chapters/05_rasterization/pytorch/rasterizer.py` (`edge_function`, `barycentric`)
- `raycast` → `chapters/06_ray_tracing/pytorch/whitted.py` (`intersect_sphere`, `shade`)
- `sampling` → `chapters/07_monte_carlo/pytorch/mc_integration.py`, `sampling.py` (`estimate_pi`, `uniform_hemisphere`, `cosine_weighted_hemisphere`)
- `brdf_lobe` → `chapters/08_shading/pytorch/brdf.py` (`lambert`, `ndf_ggx`, `fresnel_schlick`, `cook_torrance`)
- `light` → `chapters/09_lighting/pytorch/lights.py` (`PointLight`, `DirectionalLight`, `AreaLight`)
- `bvh` → `chapters/10_acceleration/pytorch/bvh.py`, `aabb.py`, `kdtree.py`, `grid.py`
- `volume` → `chapters/11_volume_rendering/pytorch/volume.py` (`transmittance`, `volume_integral`)
- `diff_render` → `chapters/12_differentiable/pytorch/diff_sphere.py`
- `nerf_march` → `chapters/13_nerf/pytorch/hierarchical_sampling.py` (`sample_pdf`)
- `gs_splat` → `chapters/14_gaussian_splatting/pytorch/projection.py`, `splatting.py`

## 実装状況

全 14 章 × 14 viz が Canvas 2D で実装完了. GPU シェーダ (WebGPU) への移行は、パフォーマンスが問題になった段階で検討する.

## 関連ファイル

- ランタイム: `web/assets/js/viz/runtime.js`
- ローダ: `web/assets/js/viz/index.js`
- 実装: `web/assets/js/viz/transform.js`, `rasterize.js`, `raycast.js`, `projection.js`, `sdf_2d.js`, `intersection.js`, `sampling.js`, `brdf_lobe.js`, `light.js`, `bvh.js`, `volume.js`, `diff_render.js`, `nerf_march.js`, `gs_splat.js`
- プレースホルダ生成: `scripts/build_site.py:render_viz_section`
- CSS: `web/assets/css/style.css` の `.cg-viz*` 以下
- 配信: `web/visualizations.html` (本書を HTML 化したもの)
