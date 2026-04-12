# 第02章: カメラと画像形成

学習ドキュメント: [`docs/chapters/02_camera.md`](../../docs/chapters/02_camera.md)

```bash
uv run pytest chapters/02_camera/tests/
uv run python chapters/02_camera/pytorch/demo.py
```

## 構成
- `pytorch/camera.py` — look_at / perspective / ortho / ndc_to_pixel / Camera
- `pytorch/color.py` — ガンマ補正、Reinhard、露出補正
- `pytorch/wireframe.py` — Bresenham ラインでワイヤーフレーム描画
- `pytorch/demo.py` — キューブの投影画像を生成
- `tests/test_camera.py` — 5 ケース
