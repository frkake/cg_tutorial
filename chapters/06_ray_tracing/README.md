# 第06章: レイトレーシングの基礎

```bash
uv run pytest chapters/06_ray_tracing/tests/
uv run python chapters/06_ray_tracing/pytorch/demo.py
```

## 構成
- `pytorch/whitted.py` — Whitted-style トレーサ: 球シーン + 影 + 反射 (再帰)
- `pytorch/raycaster.py` — プライマリレイのみを飛ばして色/深度/法線を返す薄い層
- `pytorch/reflection.py` — 反射レイ計算 (`r = d - 2(d·n)n`)
- `pytorch/refraction.py` — 屈折レイ計算 (Snell / 全反射フラグ)
- `pytorch/shadow.py` — シャドウレイ遮蔽判定
- `pytorch/scene.py` — シーン定義とプリセット (mirror / glass / shadowed)
- `pytorch/demo.py` — 3 球 + 地面の反射画像
- `taichi/whitted.py` — 単一球 Taichi カーネル版
- `taichi/scene.py` — 複数球プリセット + 影付き kernel 版
- `pytorch3d/raycast.py` — MeshRasterizer で可視性/深度を取得する最小例
- `notebooks/01_ray_tracing.py` — marimo ノートブック
- `tests/test_raytracer.py`, `tests/test_06_backends.py`

本章の学習ドキュメント: [`docs/chapters/06_ray_tracing.md`](../../docs/chapters/06_ray_tracing.md)
