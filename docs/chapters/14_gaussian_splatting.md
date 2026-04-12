# 第14章 3D Gaussian Splatting

## 問題設定
NeRF のような暗黙表現ではなく、**3D 空間に多数の異方性 Gaussian をばらまき、
各 Gaussian を画像平面にスプラットして合成する**ことで、学習可能かつ
リアルタイムに描画できる放射輝度場を得る (Kerbl et al., 2023)。

## 考え方
- **プリミティブ**: 各 Gaussian は `(μ, Σ_3d, α, c)` をもつ。Σ_3d = R S Sᵀ Rᵀ で
  回転 R とスケール S の分解表現を使うと勾配降下で扱いやすい。
- **スプラット**: 3D 共分散を画像平面に射影する `Σ_2d = J W Σ_3d Wᵀ Jᵀ`。
  J は透視投影のヤコビ行列。
- **合成**: 画像平面では 2D Gaussian を評価し、深度順にソートして
  front-to-back のアルファ合成 `C = Σ T_i α_i c_i` で画素色を得る。
- **Densification**: 視錐台内の位置勾配が大きい Gaussian を clone / split し、
  不透明度が低いものを prune することで適応的にプリミティブ数を増やす。

## 数式
```
Σ_3d = R S Sᵀ Rᵀ,    S = diag(exp(log_scale))
μ_cam = W μ + t
(u, v) = (fx μ_cam.x / z + cx,  fy μ_cam.y / z + cy)
Σ_2d  = J W Σ_3d Wᵀ Jᵀ + ε I
g(p)  = exp(-½ (p − (u,v))ᵀ Σ_2d⁻¹ (p − (u,v)))
α_i(p) = opacity_i · g_i(p)
C(p) = Σ_i T_i α_i(p) c_i ,   T_i = Π_{j<i} (1 − α_j)
```

## 実装対応
| 概念 | 関数 |
|------|------|
| 3D 共分散構築 | `gaussian.build_covariance_3d` |
| 画面空間投影 | `projection.project_gaussians` |
| ラスタライズ | `splatting.rasterize` |
| 密度化 / 剪定 | `densification.densify`, `densification.prune` |
| 学習ループ | `train.train` |
| Taichi 版 | `taichi/splatting.splat_kernel` |
| PyTorch3D 近似 | `pytorch3d/splatting.rasterize_points` (点群ラスタライザで代用) |

完全なコード: `chapters/14_gaussian_splatting/`

## つまずきどころ
- **異方性を潰さない**: log_scale と quaternion は別々に最適化する。
  等方的な球としてスタートし勾配で歪ませるのがコツ。
- **深度ソートの勾配**: argsort は微分不可能だが、ソート後の各重みへは勾配が流れる。
  並び替え自体は forward のみで決める。
- **数値安定**: Σ_2d に小さな I を足さないと投影で潰れて逆行列が発散する。
- **FPS は実装依存**: 純 PyTorch の密行列実装はタイルベースに比べ桁違いに遅い。
  Taichi 版でもタイル分割なしなので、真の 3DGS の速度比較には使えない点に注意。

## 確認方法
- `pytest chapters/14_gaussian_splatting/tests/` で 11 件のユニットテスト
- `python chapters/14_gaussian_splatting/pytorch/train.py` → `outputs/` に loss 曲線、
  レンダリング結果、`fps.txt` が保存される
- 投影テスト: world 原点を principal point に正しく落とすか
- スプラット合成テスト: 近い赤 Gaussian が遠い青 Gaussian を覆うこと
- ソート順依存テスト: 深度順を入れ替えると出力が変わる
