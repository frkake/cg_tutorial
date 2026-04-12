# 第07章 モンテカルロレンダリング

## 問題設定
光輸送方程式 `L_o(x,ω_o) = ∫ f(x,ω_i,ω_o) L_i(x,ω_i) cosθ dω_i` を確率的に推定する。

## 考え方
- **モンテカルロ積分**: `E[f/p]` のサンプル平均で積分値を推定
- **重要度サンプリング**: `p(ω)` を被積分関数の形に近づけるほど分散が小さくなる
- **コサイン重み半球**: Lambert BRDF との相性がよい
- **パストレース**: 反射を繰り返して画素の radiance を推定

## 数式
```
L ≈ (1/N) Σ f(x_i) / p(x_i)
cos-weighted pdf(ω) = cosθ / π
```

## 実装対応
| 概念 | ファイル:関数 |
|------|---------------|
| π のMC推定 | `mc_integration.estimate_pi` |
| コサイン重み半球 | `sampling.cosine_weighted_hemisphere` |
| 単純パストレーサ | `pathtracer.render` |
| Next Event Estimation | `nee.estimate_direct` |
| 多重重点サンプリング | `mis.balance_heuristic`, `mis.power_heuristic`, `mis.mis_combine` |
| Taichi 版パストレーサ | `taichi/pathtracer.render` |
| PyTorch3D 概念対応 | `pytorch3d/pathtracer.render_sphere_density` |

完全なコード: `chapters/07_monte_carlo/pytorch/`, `chapters/07_monte_carlo/taichi/`, `chapters/07_monte_carlo/pytorch3d/`

## つまずきどころ
- **pdf を忘れる**: 必ず `f/p` で割る。重点サンプリングの要。
- **エネルギー保存**: `albedo ≤ 1` を守る。1 を超えると発散する。
- **接空間への変換**: 法線周りに接空間基底を作って、そこにサンプルを変換する。
- **NEE の遮蔽判定**: 光源自身は遮蔽チェックから除外しないと自己遮蔽で 0 になる。
- **MIS の pdf 次元**: 2 つのサンプラの pdf は同じ測度 (立体角 / 面積) に揃えてから合成する。

## 確認方法
- `demo.py` → `outputs/pathtrace.png` で簡易 Cornell Box。
- `pytorch/generate_outputs.py` → `outputs/cornell_box.png`, `outputs/cornell_spp_grid.png`, `outputs/convergence.png`。
- spp=1/4/16/64 を並べて、ノイズが 1/√N で減ることを確認。
- PyTorch3D は完全なパストレーサーを持たないため、`render_sphere_density` で
  emission-absorption によるボリュームレンダリング的アナログを提供する（概念対応）。
