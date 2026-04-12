# 第12章 微分可能レンダリング

## 問題設定
画像 $I^*$ を与えられたとき, それを作り出したシーンパラメータ
$\theta$ (位置, 色, カメラ, テクスチャ, メッシュ頂点 …) を推定したい.
つまり

$$\theta^* = \arg\min_\theta \; \mathcal{L}(\mathrm{Render}(\theta),\; I^*)$$

を勾配降下で解く. 難所は **レンダラが微分可能であること**.

## 考え方
古典的ラスタライザには `if pixel_inside_triangle:` のような
硬い判定があり, 勾配がゼロもしくは不連続になる. これを **滑らかな
ソフトマスク** に置き換えると $\partial \text{画素}/\partial \theta$
が全域で有限になる.

- **ソフトディスク**: $\alpha = \sigma\big((r^2 - \|p - c\|^2)\kappa\big)$
- **ソフト三角形**: エッジ関数 $E_i(p)$ に $\sigma(E_i\cdot s)$ を掛ける
- **SoftRasterizer** (PyTorch3D): 複数三角形を確率的ブレンド

いずれも `sharpness`/`sigma` を大きくすると従来のハードエッジに,
小さくすると広範囲に勾配が伝わる.

## 数式
ソフトディスクの微分:
$$\frac{\partial \alpha}{\partial c} = \alpha(1-\alpha)\cdot 2\kappa\,(p - c)$$
原点が $c$ から離れる方向に対してのみ勾配が流れる.

## 実装対応
| 概念 | 関数 |
|------|------|
| ソフト球 | `diff_sphere.render_soft_sphere` |
| ソフト三角形 | `diff_rasterizer.soft_triangle` |
| Adam 最適化ループ | `diff_sphere.optimize_to_target` |
| カメラ推定 | `optimize_camera.optimize_theta` |
| テクスチャ推定 | `optimize_texture.optimize_texture` |
| Taichi autodiff | `taichi/diff_render.optimize_disk_center` |
| PyTorch3D 微分シルエット | `pytorch3d/diff_render.render_silhouette` |

完全なコード: `chapters/12_differentiable/pytorch/`

## つまずきどころ
- **ハード判定を残さない**: `if`, `torch.where(cond, a, b)` の `cond`
  自体は微分しない. エッジ付近で勾配が消えないよう最初から sigmoid 化する.
- **sharpness が大きすぎる**: ほぼ 0/1 になり勾配が shrink. 最初は緩め.
- **学習率の発散**: Adam のモーメンタムが 0 付近で振動する. lr を下げる.
- **バッチなし画像のループ**: Python ループは遅いが教材では許容.

## 確認方法
- `uv run pytest chapters/12_differentiable/tests/` で勾配テストと収束確認
- `pytorch/demo.py` → `outputs/before.png`, `outputs/after.png`,
  `outputs/loss_curve.png`
- `notebooks/02_optimization.py` で iteration ごとの描画を眺める
