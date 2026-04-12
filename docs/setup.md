# 環境構築ガイド

本リポジトリは Python 3.11 + [uv](https://github.com/astral-sh/uv) を前提としています。

## 前提

| 項目 | バージョン / 条件 |
|------|-------------------|
| OS | Linux (Ubuntu 20.04 / WSL2 で検証) |
| GLIBC | 2.31 以上 |
| Python | 3.11 (`.python-version` で固定) |
| uv | 0.8 以上 |
| ビルドツール | `g++ >= 9`, `cmake` (pytorch3d のソースビルドに使用) |
| CUDA | 任意。無くても CPU で全章動作 |
| GPU | 任意。第12章以降で GPU があると現実的な速度 |

## クイックスタート (1 コマンド)

```bash
# uv 未インストールの場合: curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync --all-extras
```

これだけで以下が自動的に揃います:

- **torch** (GPU 利用可能なら CUDA ビルド)
- **taichi 1.6.0** (GLIBC 互換版)
- **pytorch3d 0.7.8** (git から**ソースビルド**して導入)
- **marimo**, **jupyter** (notebook 教材用)
- **pytest**, **ruff**, **pyright** (開発ツール)
- 共通ライブラリ `cg_tutorial`

pytorch3d はソースビルドのため初回のみ**約 10-15 分**かかります。2 回目以降はキャッシュされるため数秒で完了します。

## extras の選び分け

もし最小構成で始めたい場合は `extras` を個別指定できます:

```bash
uv sync                       # 最小 (torch + pytorch3d + 共通ライブラリのみ)
uv sync --extra dev           # + pytest/ruff/pyright
uv sync --extra notebook      # + marimo/jupyter
uv sync --extra taichi        # + taichi 1.6.0
uv sync --all-extras          # 全部 (推奨)
```

pytorch3d はベースの `dependencies` に含まれているため、どの `extras` を選んでも必ずビルドされます。ビルドをスキップしたい場合は下記「pytorch3d をビルドしない」を参照。

## 動作確認

```bash
uv run python -c "
import torch, taichi as ti, pytorch3d, marimo
print('torch     ', torch.__version__, 'cuda=', torch.cuda.is_available())
print('taichi    ', ti.__version__)
print('pytorch3d ', pytorch3d.__version__)
print('marimo    ', marimo.__version__)
"
uv run pytest -q
```

すべて通過すれば環境構築は完了です。

## pytorch3d のビルド詳細

pytorch3d は PyPI に cp311 用 wheel が公開されていないため、本リポジトリでは git からソースビルドして導入しています。設定は `pyproject.toml` に集約済み:

```toml
[project]
dependencies = ["...", "pytorch3d"]

[tool.uv.sources]
pytorch3d = { git = "https://github.com/facebookresearch/pytorch3d.git", rev = "stable" }

[tool.uv]
# pytorch3d の setup.py は torch を import するため、ビルド隔離を無効化して
# プロジェクト venv の torch を使ってビルドする.
no-build-isolation-package = ["pytorch3d"]
```

ビルド自体は `uv sync` が自動で行います。ユーザ側で追加コマンドを打つ必要はありません。

### CUDA / CPU の切替

pytorch3d の setup.py は次のロジックで CUDA ビルドの可否を決めます:

1. `torch.cuda.is_available()` が True
2. かつ `CUDA_HOME`（または `nvcc`）が検出できる
3. または `FORCE_CUDA=1` を明示

いずれも満たさなければ**自動的に CPU ビルド**になります。本リポジトリの検証環境 (nvcc 未インストール) では CPU ビルドが自動選択されます。

明示的に切り替えたい場合:

```bash
FORCE_CUDA=1 uv sync --all-extras   # CUDA ビルドを強制 (30-60 分、nvcc 必須)
FORCE_CUDA=0 uv sync --all-extras   # CPU ビルドを強制
```

### pytorch3d をビルドしない

何らかの事情でビルドを避けたい場合は、`pyproject.toml` の `dependencies` から `"pytorch3d"` を外して `uv sync` してください。コード側は `try: import pytorch3d` で graceful にスキップされるため、pytorch3d 未インストールでも `pytorch/` 版だけで学習できます。

## 依存関係の管理方針

- 全ての直接依存は `pyproject.toml` の `[project]` / `[project.optional-dependencies]` に記載
- バージョンは `uv.lock` に固定 (`uv lock --upgrade` で更新)
- 章ごとに追加パッケージが必要な場合は、その章の README に個別インストールコマンドを記載

## バージョン固定の理由

### Python 3.11
`taichi==1.6.0` の manylinux 互換性 (後述) と、PyTorch 2.11 の cp311 wheel が安定しているため。

### taichi==1.6.0
`taichi>=1.7` の Linux wheel は GLIBC 2.32 以上を要求します。Ubuntu 20.04 / WSL2 の標準 GLIBC は 2.31 なので、`1.6.0` を固定します。より新しい taichi を使いたい場合は OS のアップグレードか `taichi-nightly` の個別インストールが必要です。

### pytorch3d stable (git)
PyPI では cp311 ビルドの提供が途切れているため、公式の `stable` ブランチを直接参照しています。`uv.lock` にはコミット SHA が固定されるので再現性は確保されます。

## GPU 利用の前提条件

- NVIDIA GPU + ドライバがある場合、PyTorch は自動で GPU を使用します。
- 第13章 (NeRF) / 第14章 (3DGS) は GPU 強推奨です。
- GPU が無い場合は `CUDA_VISIBLE_DEVICES=""` で CPU 強制可能。
- pytorch3d の CUDA ビルドが必要な演算 (高速 knn 等) を使う場合は `FORCE_CUDA=1` で再ビルド。

## トラブルシューティング

### `GLIBC_2.32 not found` (taichi)
Python 3.11 + taichi 1.6.0 を使っているか確認してください。`.python-version` と `pyproject.toml` に固定済み。`uv sync` で自動選択されます。

### pytorch3d のビルドが途中で止まる (OOM)
C++ 並列コンパイルがメモリを食い尽くしている可能性があります。次のように並列度を下げて再実行してください:

```bash
MAX_JOBS=2 uv sync --all-extras
```

### `nvcc: command not found` が出る
`FORCE_CUDA=1` を設定しているのに CUDA toolkit がない状態です。環境変数を外すか CUDA toolkit をインストールしてください。

### `error: no matching function for call to 'at::...'` (torch 不一致)
古いキャッシュが原因の可能性があります:

```bash
uv cache clean pytorch3d
uv sync --all-extras
```

### `uv sync` の初回が遅い
初回は数百 MB (torch + cuDNN + triton) のダウンロード + pytorch3d の C++ ビルド (約 10-15 分) が走ります。2 回目以降は全てキャッシュされます。
