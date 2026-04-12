# 第09章 ライティングと大域照明

## 問題設定
シーンの光源モデルを定義し、直接光・間接光・環境光を計算する。本章では
解析光源 (点 / 平行 / 面)、シャドウマップ、IBL、AO、GI パストレーサーを
一通り揃え、BRDF (第08章) と組み合わせて最小限のライティングパイプラインを
構築する。

## 考え方
- **点光源**: 逆二乗則で減衰、立体角ゼロ
- **平行光源**: 太陽を模した無限遠方
- **面光源**: 面上をサンプリングして多点光源として計算
- **シャドウマップ**: 光源視点で深度を記録し、シェーディング点の距離と比較
- **IBL (Image-Based Lighting)**: HDR 環境マップを半球積分。HDR アセットが
  無い環境では `make_synthetic_env_map` で手続き的に生成
- **AO (SSAO)**: スクリーン空間で半球サンプリングし、深度バッファと比較
- **GI パストレーサー**: 第07章のパストレーサーに環境マップを背景放射として
  組み合わせる

## 実装対応
| 役割 | PyTorch | Taichi | PyTorch3D |
|------|---------|--------|-----------|
| 光源 (Point/Dir/Area) | `pytorch/lights.py` | `taichi/lights.py` | `pytorch3d/lights.py` |
| IBL | `pytorch/ibl.py` | — | (環境マップは共通) |
| シャドウ | `pytorch/shadow_map.py` | `taichi/shadow.py` | — |
| AO | `pytorch/ao.py` | — | — |
| GI | `pytorch/gi_pathtracer.py` | `taichi/gi.py` | — |
| 統合レンダラ | `pytorch/render_outputs.py` | — | `pytorch3d/render.py` |

完全なコード: `chapters/09_lighting/`

## つまずきどころ
- **AreaLight のサンプリング**: `pdf = 1 / area`, ヒット点と光源点の距離で
  二乗減衰
- **シャドウレイの自己交差**: 発射点を `n * eps` だけ法線方向にオフセット
- **IBL の equirectangular サンプリング**: `theta = acos(y)`, `phi = atan2(z, x)`

## 確認方法
```bash
uv run pytest chapters/09_lighting/tests/ -q
uv run python chapters/09_lighting/pytorch/render_outputs.py
uv run marimo edit chapters/09_lighting/notebooks/01_lights.py
uv run marimo edit chapters/09_lighting/notebooks/02_gi.py
```

出力画像は `chapters/09_lighting/outputs/` に保存される:

- `point_light.png` / `directional_light.png` / `area_light.png` — 各光源タイプ
- `env_map.png` / `ibl.png` — 合成環境マップと拡散 IBL
- `shadow_map.png` — 光源視点の深度
- `ao.png` — SSAO
- `gi.png` — IBL 統合パストレース
