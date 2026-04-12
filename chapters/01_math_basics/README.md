# 第01章: 数学・幾何の基礎

学習ドキュメント: [`docs/chapters/01_math_basics.md`](../../docs/chapters/01_math_basics.md)

## 実行
```bash
uv run pytest chapters/01_math_basics/tests/
uv run python chapters/01_math_basics/pytorch/demo.py   # 出力画像を生成
```

## 構成
```
01_math_basics/
├── pytorch/
│   ├── vectors.py       # 内積・外積・正規化・法線
│   ├── transforms.py    # 平行移動・回転・スケール・合成
│   ├── quaternions.py   # クォータニオン演算
│   └── demo.py          # 変換の可視化 → outputs/
├── taichi/
│   ├── vectors.py       # @ti.kernel 版ベクトル演算
│   ├── transforms.py    # @ti.kernel 版変換
│   └── quaternions.py
├── pytorch3d/
│   ├── vectors.py       # pytorch3d 未インストールでも import できるスタブ
│   ├── transforms.py    # pytorch3d.transforms.Transform3d を使う
│   └── quaternions.py
├── tests/
│   ├── test_vectors.py
│   ├── test_transforms.py
│   └── test_quaternions.py
└── notebooks/
    ├── 01_vectors.py        # marimo 原本
    └── 02_transforms.py
```

## 到達目標
- 任意の 4×4 変換行列を構成し、点・ベクトルに正しく適用できる。
- クォータニオンで回転を表現し、slerp で補間できる。
- 3 系統 (PyTorch / Taichi / PyTorch3D) で同じ結果が出ることを確認できる。
