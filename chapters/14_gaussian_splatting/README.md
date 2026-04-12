# 第14章: 3D Gaussian Splatting

```bash
uv run pytest chapters/14_gaussian_splatting/tests/
uv run python chapters/14_gaussian_splatting/pytorch/train.py
```

## 構成
- `pytorch/gaussian.py` — 3D Gaussian データ構造 (位置/スケール/クォータニオン/不透明度/色)
- `pytorch/projection.py` — Jacobian を使った 3D→2D 共分散投影
- `pytorch/splatting.py` — 深度ソート + front-to-back アルファ合成 (純 PyTorch)
- `pytorch/densification.py` — prune / clone / split の概念実装
- `pytorch/train.py` — 単一画像オーバーフィッティング学習ループ
- `pytorch/render.py` — レンダラ統合
- `taichi/splatting.py` — 画素並列 Taichi カーネル版ラスタライザ
- `taichi/render.py` — Taichi 推論用ラッパ
- `pytorch3d/splatting.py` — PyTorch3D 点群ラスタライザで似せた最小ラッパ (真の 3DGS とは異なる)
- `notebooks/01_3dgs.py` — marimo スモークデモ
- `outputs/` — `loss_curve.png`, `render.png`, `fps.txt`

学習ドキュメント: [`docs/chapters/14_gaussian_splatting.md`](../../docs/chapters/14_gaussian_splatting.md)

## 小規模データセットについて
実 3DGS は COLMAP 出力の SfM 点群を入力とするが, 本章では**合成単一画像オーバーフィット**を
"小規模データセット" として扱う. 64×64 のグラデーション画像に対して 200 個の Gaussian を
80 イテレーション最適化するだけのスモークデモで, 以下を同時に確認できる:

- 3D Gaussian のパラメータ化と autograd が正しく繋がる
- 深度ソート + アルファ合成の順序依存
- densify/prune のロジックが壊れていない
- FPS 計測 (`outputs/fps.txt`)

COLMAP シーンでの学習はスコープ外 (真のラスタライズカーネル + SH 係数が必要).
