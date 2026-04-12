# 第04章: 可視性判定と交差判定

```bash
uv run pytest chapters/04_intersection/tests/
uv run python chapters/04_intersection/pytorch/demo.py
```

## 構成
- `pytorch/ray.py` — `Rays` データクラス
- `pytorch/sphere.py` — レイ-球交差 (二次方程式)
- `pytorch/plane.py` — レイ-平面交差
- `pytorch/triangle.py` — Möller–Trumbore + バリセントリック補間
- `pytorch/raycast.py` — 画像解像度のレイ生成 + 球への raycast
- `pytorch/demo.py` — 深度画像 + 法線画像
