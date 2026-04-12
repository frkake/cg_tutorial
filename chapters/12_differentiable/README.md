# 第12章: 微分可能レンダリング

```bash
uv run pytest chapters/12_differentiable/tests/
uv run python chapters/12_differentiable/pytorch/demo.py
```

## 構成
- `pytorch/diff_sphere.py` — ソフトディスク球の微分可能レンダラ + 最適化
- `pytorch/diff_rasterizer.py` — ソフトエッジ三角形ラスタライザ
- `pytorch/optimize_camera.py` — カメラ角 θ の最適化
- `pytorch/optimize_texture.py` — テクスチャ画素の最適化
- `pytorch/loss.py` — MSE / L1 / perceptual スタブ
- `pytorch/demo.py` — `outputs/` に before/after/loss 画像を出力
- `taichi/diff_render.py` — Taichi `ti.ad.Tape` によるディスク中心最適化
- `pytorch3d/diff_render.py` — `SoftSilhouetteShader` 経由の微分可能シルエット
- `pytorch3d/optimize.py` — メッシュ頂点の最適化ミニ例
- `notebooks/01_diff_rendering.py`, `notebooks/02_optimization.py` — marimo

学習ドキュメント: [`docs/chapters/12_differentiable.md`](../../docs/chapters/12_differentiable.md)
