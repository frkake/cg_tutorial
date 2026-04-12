# 第10章: 空間加速構造

```bash
uv run pytest chapters/10_acceleration/tests/
uv run python chapters/10_acceleration/pytorch/demo.py
```

## 構成
- `pytorch/aabb.py` — AABB (union, center, surface_area, ray_aabb, inflate)
- `pytorch/bvh.py` — BVH (中点分割で構築、再帰探索)
- `pytorch/demo.py` — N を変えた build/traverse のベンチマーク

学習ドキュメント: [`docs/chapters/10_acceleration.md`](../../docs/chapters/10_acceleration.md)
