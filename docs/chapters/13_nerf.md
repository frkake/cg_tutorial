# 第13章 NeRF — ニューラル輝度場

## 問題設定
離散サーフェス表現 (三角メッシュ・ボクセル) ではなく、座標を MLP に写像する
**連続的な密度場 + 色場** $(\sigma(\mathbf{x}), \mathbf{c}(\mathbf{x}))$ を
学習し、多視点画像から 3D シーンを復元する.

## 考え方
- 座標 $\mathbf{x}\in\mathbb{R}^3$ を MLP に入れ $(\sigma, \mathbf{c})$ を得る
- レイ $\mathbf{r}(t) = \mathbf{o} + t\mathbf{d}$ 上で等間隔サンプル
- 離散体積積分でピクセル色を合成
- 生の座標だと高周波を学習できないので **Fourier 位置エンコーディング** を挟む
- loss は観測画像とのピクセル MSE、最適化は Adam

## 数式
位置エンコーディング:
```
γ(p) = (sin(2^0 π p), cos(2^0 π p), ..., sin(2^(L-1) π p), cos(2^(L-1) π p))
```
体積積分:
```
δ_i = t_{i+1} - t_i
α_i = 1 - exp(-σ_i δ_i)
T_i = Π_{j<i} (1 - α_j)
C   = Σ T_i α_i c_i
```

## 実装対応
| 概念 | モジュール |
|------|------------|
| 位置エンコーディング | `pytorch/positional_encoding.py` |
| NeRF MLP | `pytorch/nerf_network.py` |
| ボリューム積分 | `pytorch/volume_rendering.py` |
| 階層サンプリング | `pytorch/hierarchical_sampling.py` |
| 合成データ | `pytorch/dataset.py` |
| 学習ループ | `pytorch/train.py` |
| ノベルビュー生成 | `pytorch/render.py` |
| end-to-end デモ | `pytorch/demo.py` |
| Taichi 概念実装 | `taichi/nerf.py` |
| PyTorch3D ラッパ | `pytorch3d/nerf.py` |

完全なコード: `chapters/13_nerf/`

## つまずきどころ
- **位置エンコーディングなし**だと MLP は低周波しか学習できず、画像がぼやける
- **exclusive 透過率** (自分のサンプルを含めない) を忘れない
- **最後の δ** は +∞ 扱いにして背景を吸収する
- **stratified sampling** (レイ上 jitter) を入れないと aliasing が出る
- MLP を大きくしすぎると CPU で遅くなる. 本章は 4 層 64 幅に抑える

## 確認方法
- `uv run pytest chapters/13_nerf/tests/` で 12 件の単体テスト + smoke test が通る
- `uv run python chapters/13_nerf/pytorch/demo.py` で
  `outputs/loss_curve.png` (MSE が log スケールで低下) と
  `outputs/novel_view.png` (訓練ビューにない角度の球画像) が生成される
- 小規模データセット検証は実データではなく `dataset.make_synthetic_dataset`
  が返す合成球シーンで行う (README 参照)

## 3 系統比較
- **PyTorch**: 学習ループと自動微分を担う主実装 (8 モジュール)
- **Taichi**: 勾配学習は不得手なので、位置エンコーディングと体積積分カーネルのみ提供し
  PyTorch 版と数値一致するかをテストする概念実装
- **PyTorch3D**: `ImplicitRenderer` に渡すための `(densities, features)` 返却関数を
  薄いラッパで提供. PyTorch3D がない環境では pytest marker で自動スキップ
