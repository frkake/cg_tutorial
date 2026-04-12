# 第05章 ラスタライズ

## 問題設定
三角形メッシュを与えて、各画素に当たる三角形の色と深度を決める。GPU が内部でやっていることをソフトウェアで再現する。

## アルゴリズムの考え方
**エッジ関数**: 画素 `P` と辺 `(A, B)` に対し `E(A, B, P) = (B.x - A.x)(P.y - A.y) - (B.y - A.y)(P.x - A.x)`。符号が「線の左右」を示し、三つの辺で全て正なら画素は三角形内部。

3 つの `E` を面積で割ればバリセントリック座標 `(w0, w1, w2)` が得られ、深度と頂点属性を補間できる。

## 処理フロー
```
for each triangle T:
    (v0, v1, v2) = T の 2D 画素座標
    area = edge_function(v0, v1, v2)
    for each pixel P:
        w0 = edge_function(v1, v2, P) / area
        w1 = edge_function(v2, v0, P) / area
        w2 = edge_function(v0, v1, P) / area
        if w0, w1, w2 >= 0:
            z = w0*z0 + w1*z1 + w2*z2
            if z < depth_buffer[P]:
                color[P] = w0*c0 + w1*c1 + w2*c2
                depth_buffer[P] = z
```

## 実装対応
| 概念 | モジュール / 関数 |
|------|------|
| エッジ関数 | `rasterizer.edge_function` |
| 全画素ラスタライズ + Z バッファ | `rasterizer.rasterize` |
| 頂点変換 (モデル→スクリーン) | `vertex_transform.project_to_screen` |
| 重心座標 / 線形補間 / 透視補正補間 | `interpolation.barycentric`, `interpolate`, `interpolate_perspective` |
| テクスチャサンプリング (最近傍 / バイリニア / MipMap) | `texture.sample_nearest`, `sample_bilinear`, `build_mipmap` |
| SSAA (MSAA 概念実装) | `antialias.rasterize_ssaa` |
| 統合レンダラ (フラット / テクスチャ) | `render.render_mesh_flat`, `render_mesh_textured` |

完全なコード: `chapters/05_rasterization/pytorch/*.py`

## データ形状
- `tris_2d`: `(F, 3, 2)`
- `tris_depth`: `(F, 3)`
- `tris_color`: `(F, 3, 3)`
- 出力 `color`: `(H, W, 3)`, `depth`: `(H, W)`

## つまずきどころ
- **裏面カリング**: CCW なら `area > 0`、CW なら負。符号が一定でないと補間が壊れる。
- **透視補正補間**: 本実装は**透視補正なし**の教材版。正確には `1/w` を線形補間する必要がある。
- **全画素ループの遅さ**: 三角形数 × 画素数の演算。教材として読みやすさを優先。実運用はバウンディングボックスで画素を絞る。

## 確認方法
- `uv run python chapters/05_rasterization/pytorch/demo.py` → `outputs/rasterize_cube.png`
- `uv run python chapters/05_rasterization/pytorch/outputs_demo.py` → `outputs/flat.png`, `textured.png`, `depth.png`
- キューブが法線ベースの色 (面ごとに異なる色) で描画されていれば OK。
- `test_depth_buffer_keeps_closer`: 近い三角形が遠い三角形を上書きする。
- `test_texture.py`: UV 補間と nearest / bilinear / MipMap の数値検証。

## ノートブック
- `notebooks/01_rasterization.py` — エッジ関数ベースの最小ラスタライザ
- `notebooks/02_texture.py` — UV サンプリング・バイリニア・MipMap の可視化
