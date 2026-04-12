# 第08章 シェーディングと反射モデル

## 問題設定
表面がどう光を反射するかを定量化する。BRDF `f(ω_i, ω_o)` は入射方向と出射方向の関数。

## 考え方
- **Lambert**: `f = albedo / π` — 完全拡散
- **Phong / Blinn-Phong**: 鏡面成分を cosθ^n で近似 (物理的には不正確)
- **PBR (Cook-Torrance)**: microfacet + Fresnel + 幾何減衰

## 数式
```
Cook-Torrance:
  f = D * G * F / (4 (n·v)(n·l))
  D = a² / (π ((n·h)²(a²-1) + 1)²)   # GGX NDF
  G = Smith G1(n,v) * G1(n,l)
  F = F0 + (1-F0)(1-(v·h))^5         # Schlick
```

## 実装対応
| 概念 | 関数 |
|------|------|
| Lambert | `brdf.lambert` |
| Fresnel Schlick | `brdf.fresnel_schlick` |
| GGX NDF | `brdf.ndf_ggx` |
| Smith G | `brdf.g_smith_ggx` |
| Cook-Torrance | `brdf.cook_torrance` |

完全なコード: `chapters/08_shading/pytorch/brdf.py`

## つまずきどころ
- **metallic=1 の扱い**: F0 が albedo になるので色付き反射
- **roughness=0 の数値不安定**: GGX の分母で爆発。`max(α, 1e-4)` でクランプ

## 確認方法
- `pytorch/demo.py` → `outputs/pbr_grid.png` (2×3 球グリッド: dielectric/metallic × roughness)
- `pytorch/brdf_visualize.py` → `outputs/brdf_lobes.png` (極座標 BRDF ローブ) + `outputs/roughness_sweep.png` (roughness vs ピーク強度)
- `taichi/pbr.py` → `outputs/pbr_grid_taichi.png` + `outputs/roughness_sweep_taichi.png` (Taichi カーネルでの同等レンダリング)
- `notebooks/01_brdf.py`, `notebooks/02_pbr.py` — marimo で roughness/metallic をスライダ操作しながら観察
