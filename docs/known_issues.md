# Known Issues — Phase 7 QA

最終更新: 2026-04-12 (Phase 7 統合・品質保証)

このページは `tests/test_integration.py` と `uv run ruff/pyright` / notebook 変換 /
benchmark の結果から、既知の小さな残課題をまとめたもの。全部は今 fix せず、
本体機能への影響がないものは後続チケット化する方針。

## テスト

- `uv run pytest` : 182 件すべて green (2026-04-12 時点).
- `tests/test_integration.py` : 章 01〜14 のエントリデモ + ch01 / ch04 / ch11
  の 3 系統整合を 16x16 入力で通過.

## ruff (lint)

- `uv run ruff check .` : エラー 0, 警告のみ (許容).

## pyright (basic)

- Taichi 章 (`chapters/*/taichi`) は pyright から exclude した.
  理由: `ti.types.ndarray(...)`, `ti.f32` などは Python 型システムの
  サブセットではないため, static checker では解析不能. 実際のチェックは
  Taichi 自身のカーネルコンパイル時に行う.
- `reportInvalidTypeForm = none` : `load_chapter_module` の返り値を
  annotation として使っている箇所 (ch14 render.py など) で型として
  解決できないのを抑制.

### 残存している pyright エラー (22 件)

全て単体動作に影響しない **マトプロットlib / ドキュメント用ヘルパ** が中心。

| ファイル | 種別 | 対応方針 |
|---|---|---|
| `chapters/01_math_basics/pytorch/demo.py` | matplotlib 3D Axes stub gap | 後続 |
| `chapters/02_camera/pytorch/wireframe.py` | `rasterize_line` が tuple を要求 | 後続 (list → tuple 変換) |
| `chapters/02_camera/pytorch/camera.py` | `project_points` の実際の戻り値は `tuple[Tensor, Tensor]` | return type annotation を修正すべき (軽微) |
| `chapters/02_camera/tests/test_02_backends.py` | `module.attr` 代入 (テスト用 monkeypatch) | 無視可 |
| `chapters/03_scene_representation/pytorch3d/point_cloud.py` | PyTorch3D sample_points の Union 戻り値 | cast 追加 |
| `chapters/08_shading/pytorch/brdf_visualize.py` | PolarAxes メソッド判定 | matplotlib stub 問題 |
| `chapters/09_lighting/pytorch3d/render.py` | `Tensor | None` の narrowing 漏れ | 軽微 |
| `chapters/10_acceleration/pytorch/visualize_bvh.py` | `cm.viridis` が新 API で stub にない | `plt.get_cmap('viridis')` に差し替え可 |
| `chapters/11_volume_rendering/pytorch/volume.py` | `sample_ray` の return type 不一致 (実際は tuple) | 軽微 (annotation) |
| `chapters/13_nerf/pytorch/positional_encoding.py` | `nn.Module` を `Tensor * x` で使用 (narrowing) | 軽微 |
| `chapters/14_gaussian_splatting/pytorch/train.py` | `losses: list[float]` が `object` に narrow (dict 返り値の Union) | TrainResult を TypedDict 化すべき |
| `scripts/build_site.py` | `escape(str | None)` | `escape(s or "")` で fix 可 |

## ドキュメント整合性 (docs/chapters)

- `## 問題設定`, `## 実装対応`, `## 確認方法` は全 14 章にあり、
  基本的な仕様テンプレート準拠。
- 章によっては `実行コマンド` がコードブロック内のみで明示節として
  独立していない。`## 確認方法` セクション内に `uv run python chapters/...`
  形式は散在するが、節タイトルとしての「実行コマンド」「入力」「出力」
  の 3 点セットは揃っていない章がある。後続タスクで template 統一推奨。
  - `04_intersection.md`, `06_ray_tracing.md`, `07_monte_carlo.md`,
    `08_shading.md`, `10_acceleration.md`, `11_volume_rendering.md`,
    `12_differentiable.md`, `14_gaussian_splatting.md`
- 全 14 章とも「完全なファイルパス」は章文中・コードブロック内に記述あり
  (`chapters/NN_xxx/...` 形式).

## marimo → jupyter 変換

- `uv run python scripts/convert_notebooks.py` : 22/22 成功.

## ベンチマーク

- `scripts/benchmark.py` は骨格のみで、各章の個別 benchmark スクリプト
  (例: `chapters/10_acceleration/pytorch/benchmark.py`) に委譲。
- 個別ベンチマーク結果は `docs/performance.md` の Phase 7 results を参照。

## 修正済み (Phase 7)

- `chapters/01_math_basics/taichi/vectors.py`: Taichi 1.6.0 で
  `@ti.func` の `ti.template()` annotation と `@ti.kernel` の
  `-> None` 戻り値型, および `from __future__ import annotations` が
  非互換だった。未使用の `ti_dot` / `ti_cross` を削除し、
  `normalize_field` の `-> None` を外し、`from __future__` を削除して修正。
- `chapters/07_monte_carlo/pytorch/generate_outputs.py`: `zip(..., strict=False)`.
- `chapters/07_monte_carlo/taichi/pathtracer.py`: 未使用ループ変数 `bounce` を `_bounce` へ.
- `pyproject.toml` `[tool.pyright]` : `exclude` に `**/taichi` 追加,
  `reportInvalidTypeForm = "none"`.
- その他 `ruff --fix` により自動修正 (unused import, quoted annotations, etc.) 多数.
