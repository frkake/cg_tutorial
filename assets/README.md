# assets/

本リポジトリで使う共通アセット。

## プロシージャル生成

`cube.obj`, `sphere.obj`, `sphere_small.obj`, `checkerboard.png` は次のコマンドで生成します。

```bash
uv run python scripts/generate_assets.py
```

## 外部アセット (任意)

以下は学習の進行に応じて取得してください (本リポジトリにはチェックインしません)。

| アセット | 入手元 | 用途 |
|---------|--------|------|
| `meshes/bunny.obj` | [Stanford bunny](https://graphics.stanford.edu/data/3Dscanrep/) | メッシュ系の章 |
| `meshes/cornell_box.obj` | [Cornell Box 原データ](https://www.graphics.cornell.edu/online/box/data.html) | 07 Monte Carlo |
| `textures/env_*.hdr` | [Poly Haven HDRIs](https://polyhaven.com/hdris) | 09 Lighting (IBL) |
| `datasets/nerf_lego/` | [NeRF synthetic lego](https://drive.google.com/drive/folders/1JDdLGDruGNXWnM1eqY1FNL9PlStjaKWi) | 13 NeRF |
| `datasets/3dgs_truck/` | [3DGS official data](https://graphdeco-inria.github.io/gaussian-splatting/) | 14 3D Gaussian Splatting |

## ディレクトリ構成

```
assets/
├── meshes/
│   ├── cube.obj
│   ├── sphere.obj
│   └── sphere_small.obj
├── textures/
│   └── checkerboard.png
└── datasets/   (未チェックイン)
```
