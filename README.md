# CG Tutorial — CG レンダリング学習リポジトリ

CG レンダリングを体系的かつ実践的に学習できる自己完結型リポジトリです。古典的なラスタライズから 3D Gaussian Splatting まで、**14 章構成のカリキュラム** で段階的に学習できます。

## 特徴

- **3 系統実装**: 同じアルゴリズムを **PyTorch** / **Taichi** / **PyTorch3D** で実装し、パラダイムの違いを学べます。
- **仕様駆動開発**: 各章は「仕様定義 → テスト → 実装 → ドキュメント → 検証」の順で構築されています。
- **marimo 原本**: ノートブック教材は `marimo` (.py) を原本とし、必要に応じて Jupyter に変換します。
- **画像で検証**: すべての章は実行可能で、出力画像により正しさを確認できます。

## クイックスタート

```bash
# 1. 環境構築（torch + taichi + pytorch3d + marimo + 開発ツール 全部入り）
#    pytorch3d は git からソースビルドされます (初回のみ約 10-15 分)
uv sync --all-extras

# 2. 動作確認
uv run pytest

# 3. 章別サンプル実行
uv run python chapters/01_math_basics/pytorch/demo.py
uv run python scripts/run_all_chapters.py   # 全11章のデモを一括実行
```

**1 コマンド (`uv sync --all-extras`) で torch / taichi / pytorch3d / marimo / 開発ツールまで全てが揃います**。pytorch3d は `pyproject.toml` の `[tool.uv.sources]` で git から自動ビルドされるので、追加の手作業は不要です。

最小構成や個別 extras、CUDA 切替などの詳細は [`docs/setup.md`](docs/setup.md) を参照してください。

## ディレクトリ構成

```
cg_tutorial/
├── src/cg_tutorial/       # 共通ライブラリ (全章で共有)
├── chapters/NN_<name>/    # 各章の実装
│   ├── pytorch/           # PyTorch 版
│   ├── taichi/            # Taichi 版
│   ├── pytorch3d/         # PyTorch3D 版
│   ├── tests/             # 章別テスト
│   ├── notebooks/         # marimo ノートブック
│   ├── outputs/           # 実行結果 (画像)
│   └── README.md          # 章の実装ガイド
├── docs/                  # カリキュラム・学習ドキュメント
├── assets/                # 共通アセット (メッシュ、テクスチャ)
├── scripts/               # ユーティリティスクリプト
├── tests/                 # 共通ライブラリのテスト
└── web/                   # Web ページ設計
```

## カリキュラム

| 章 | タイトル | 軸 |
|----|---------|-----|
| 01 | 数学・幾何の基礎 | 基礎 |
| 02 | カメラと画像形成 | 画像形成 |
| 03 | シーン表現と幾何表現 | 表現 |
| 04 | 可視性判定と交差判定 | 可視性 |
| 05 | ラスタライズ | 画像形成 |
| 06 | レイトレーシングの基礎 | 光輸送 |
| 07 | モンテカルロレンダリング | 光輸送 |
| 08 | シェーディングと反射モデル | 光輸送 |
| 09 | ライティングと大域照明 | 光輸送 |
| 10 | 空間加速構造 | 高速化 |
| 11 | ボリュームレンダリング | 表現・光輸送 |
| 12 | 微分可能レンダリングと最適化 | 最適化 |
| 13 | ニューラルレンダリング (NeRF) | 表現・最適化 |
| 14 | 3D Gaussian Splatting | 表現・最適化 |

詳細は [`docs/curriculum.md`](docs/curriculum.md) を参照してください。

## Web 教材サイトの立ち上げ

`docs/textbook/` のマークダウンからインタラクティブな学習サイトを生成・閲覧できます。

```bash
# 1. サイトをビルド (docs/ → web/ への HTML 生成 + 画像コピー)
uv run python scripts/build_site.py

# 2. ローカルサーバーを起動
uv run python -m http.server 8000 -d web

# 3. ブラウザで http://localhost:8000 を開く
```

教科書の図を再生成する場合:

```bash
# 全章の図を一括生成 (matplotlib)
for ch in docs/textbook/figures/ch*/generate_figures.py; do
  uv run python "$ch"
done

# サイトを再ビルド
uv run python scripts/build_site.py
```

## 開発コマンド

```bash
uv run pytest                                      # 全テスト
uv run pytest chapters/01_math_basics/tests/       # 章別テスト
uv run ruff check .                                # lint
uv run pyright                                     # 型チェック
uv run python scripts/run_all_chapters.py          # 全章サンプル実行
uv run python scripts/benchmark.py                 # 3 系統ベンチマーク
```

## ライセンス

MIT License
