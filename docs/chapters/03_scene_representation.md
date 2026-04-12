# 第03章 シーン表現と幾何表現

## 問題設定
3D シーンはどう表現するのが適切か? 同じ「球」を表すのにも、メッシュ・点群・SDF・ボクセルなど複数の表現があり、それぞれ得意な用途が違う。

## アルゴリズムの考え方
- **三角形メッシュ**: 頂点と面インデックスで表す。GPU ラスタライズに最適。
- **点群**: 離散サンプル点の集合。スキャナ出力や 3DGS で使う。
- **SDF (暗黙表現)**: 各点までの符号付距離を返す関数。ray marching と相性が良い。
- **ボクセル**: 3D の格子ブール/密度。NeRF の古典的前駆、ゲーム向けの密度場。

## 数式・処理手順の要点
- 面法線: `n = normalize((v1-v0) × (v2-v0))`
- 頂点法線: 隣接面法線の面積加重平均
- 球 SDF: `d(p) = ||p - c|| - r`
- ボックス SDF: `q = |p-c| - h; d = ||max(q,0)|| + min(max(q.x,q.y,q.z), 0)`

## 実装対応
| 概念 | ファイル:関数 |
|------|---------------|
| Mesh / OBJ ローダ | `chapters/03_scene_representation/pytorch/mesh.py` |
| 面法線・頂点法線 | `mesh.Mesh.face_normals`, `vertex_normals` |
| 点群サンプリング | `chapters/03_scene_representation/pytorch/point_cloud.py:mesh_to_point_cloud` |
| SDF (球/ボックス/トーラス) | `chapters/03_scene_representation/pytorch/sdf.py` |
| ボクセル化 | `chapters/03_scene_representation/pytorch/voxel.py:voxelize_sdf` |

## データ形状
- `vertices`: `(V, 3)` float32
- `faces`: `(F, 3)` int64
- `uvs`: `(V, 2)` float32
- `point cloud`: `(N, 3)` float32
- `voxel grid`: `(D, H, W)` bool

## つまずきどころ
- **OBJ の 1-indexed**: OBJ は頂点インデックスを 1 から始めるので `-1` して 0-indexed に変換する。
- **法線向き**: 頂点順序 (CCW / CW) で法線が反転する。右手系 CCW を徹底。
- **SDF の定義域**: 距離関数は連続でなければ ray marching が破綻する。

## 確認方法
- `uv run python chapters/03_scene_representation/pytorch/demo.py` で `outputs/` に下記の解説図一式を生成:
  - `representations.png` — 4 表現の並置
  - `mesh_face_normals.png` / `mesh_vertex_normals.png` — 面法線と頂点法線
  - `pointcloud_density.png` — 点群サンプリング密度の比較
  - `sdf_boolean.png` / `sdf_slices.png` — SDF のブーリアン演算と断面
  - `voxel_resolution.png` — ボクセル化解像度の比較
- `uv run pytest chapters/03_scene_representation/tests/` で
  - PyTorch / Taichi / PyTorch3D の 3 系統で同一結果を確認
  - メッシュ→点群→ボクセル化の整合性と球体積の ±15% を検証
