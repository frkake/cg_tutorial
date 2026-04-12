# 第11章 ボリュームレンダリング

## 問題設定
表面ではなく**体積**を持つ物体 (雲・煙・霧) を積分でレンダリングする。

## 考え方
- **Beer-Lambert 則**: `T(t) = exp(-∫ σ(s) ds)` 透過率は光路上の吸収量の指数
- **離散体積積分**: サンプル点 i について `Σ T_i α_i c_i`, `α_i = 1 - exp(-σ_i δ_i)`
- **Ray marching**: レイに沿って等間隔 (または importance) サンプル

## 数式
```
L = ∫₀^∞ T(t) σ(t) c(t) dt  +  T(∞) c_bg
T(t) = exp(-∫₀^t σ(s) ds)
```

## 実装対応
| 概念 | 関数 |
|------|------|
| 透過率 | `volume.transmittance` |
| 離散体積積分 | `volume.volume_integral` |
| Ray marching 本体 | `ray_marching.render` |
| 統合レンダラ (PyTorch) | `volume_renderer.VolumeRenderer` |
| 統合レンダラ (Taichi) | `taichi/volume_renderer.VolumeRenderer` |
| 統合レンダラ (PyTorch3D) | `pytorch3d/volume_renderer.render_blob` |

完全なコード: `chapters/11_volume_rendering/`

## つまずきどころ
- **exclusive cumsum**: `T_i` は i より手前までの合計、自分を含めない
- **δ (サンプル間距離)** を忘れない。等間隔なら `(t_far-t_near)/N`
- **エネルギー保存**: `α` は [0,1]、累積 α は 1 を超えない

## 確認方法
- `demo.py` → `outputs/volume.png` / `outputs/volume_render.png` / `outputs/density_field.png` を生成
  - `volume.png`: `ray_marching.render` による最初期のプロシージャル雲
  - `volume_render.png`: `VolumeRenderer` 統合版のブロブ結果
  - `density_field.png`: 密度場 $\sigma(x,y,0)$ の 2D スライス可視化
- `test_transmittance_decays` で `exp(-t)` の理論値と一致
- 均一密度シーンで透過率の解析解 `exp(-σL)` が再現できる
- `notebooks/02_ray_marching.py` で $N$ を変えたときのバンディング収束を観察

## ノートブック
- `notebooks/01_volume_basics.py` — 透過率の離散/解析比較
- `notebooks/02_ray_marching.py` — `VolumeRenderer` + 密度場スライス + サンプル数スイープ
