# 第03章: シーン表現

```bash
uv run pytest chapters/03_scene_representation/tests/
uv run python chapters/03_scene_representation/pytorch/demo.py
```

## 構成
- `pytorch/mesh.py` — 三角形メッシュ + OBJ ローダ + 法線計算
- `pytorch/point_cloud.py` — 点群 + 面積加重サンプリング
- `pytorch/sdf.py` — 球/ボックス/トーラス SDF + union/intersect/subtract
- `pytorch/voxel.py` — ボクセルグリッド + SDF→voxel 変換
- `pytorch/demo.py` — 3 表現を並べて可視化
