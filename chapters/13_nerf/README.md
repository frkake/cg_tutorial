# 第13章: NeRF — ニューラル輝度場

Neural Radiance Fields (NeRF) の最小実装. 座標を MLP に通して密度と色を出し、
体積積分でピクセル色を合成する. 教材では **合成データ・32x32・300 iter** まで縮小し、
CPU でも 30 秒程度で動く構成にしている.

## 構成

| ファイル | 役割 |
|----------|------|
| `pytorch/positional_encoding.py` | Fourier 位置エンコーディング (sin/cos, L=6) |
| `pytorch/nerf_network.py` | 4 層 64 幅の MLP + 密度/色ヘッド |
| `pytorch/volume_rendering.py` | $T_i, \alpha_i, w_i$ の離散体積積分 |
| `pytorch/hierarchical_sampling.py` | coarse weights からの逆 CDF fine sampling |
| `pytorch/dataset.py` | 合成球シーン (6 ビュー, 解析的レンダリング) |
| `pytorch/train.py` | ランダムレイバッチでの学習ループ |
| `pytorch/render.py` | 学習済みモデルで任意視点を描画 |
| `pytorch/demo.py` | end-to-end 実行 → `outputs/` に画像出力 |
| `taichi/nerf.py` | 位置エンコーディング/体積積分の Taichi カーネル (学習は PyTorch に任せる) |
| `pytorch3d/nerf.py` | `ImplicitRenderer` 向けの薄いラッパ |
| `notebooks/01_nerf.py` | marimo ノートブック原本 |
| `tests/test_nerf.py` | 単体テスト + 学習ループの smoke test |

## 実行

```bash
uv run pytest chapters/13_nerf/tests/ -q
uv run python chapters/13_nerf/pytorch/demo.py   # outputs/loss_curve.png, novel_view.png
```

## 小規模データセットの扱い

task.md 5.2 の「小規模データセット (lego 等) での学習・推論確認」チェックは、
**実データを落とさずに `dataset.py` が生成する合成球シーン**で代替している.
目的は学習ループが収束することと、ノベルビューが生成できることを確認すること.
実データでの本格的な学習はスコープ外 (時間・ディスク上の制約).

- 画像サイズ: 32x32
- 訓練ビュー: 6
- MLP: 4 層 64 幅 (オリジナル NeRF は 8 層 256)
- イテレーション: 300
- サンプル本数: 32 (coarse のみ. 階層サンプラは別モジュールで参照可能)

## 読む順序

1. `outputs/novel_view.png` を見て何を作っているか把握
2. `pytorch/demo.py` → `train.py` → `volume_rendering.py` → `nerf_network.py` → `positional_encoding.py`
3. `hierarchical_sampling.py` は coarse+fine 拡張として最後に読む
4. `tests/test_nerf.py` で各関数の境界条件を確認
