# 第06章 レイトレーシングの基礎

## 問題設定
画素ごとにレイを飛ばし、ヒットした表面を再帰的にトレースして、反射・屈折・影を含む画像を生成する。

## アルゴリズムの考え方
1. カメラから 1 ピクセルに 1 本レイを飛ばす
2. 最近ヒットを見つける
3. ヒット点で BRDF + 直接光計算 (影レイ)
4. 反射・屈折方向に再帰トレース (深度制限あり)

## 処理フロー
```
trace(ray, depth):
    if depth == 0: return 0
    hit = closest_hit(ray)
    if not hit: return background
    direct = shade(hit, lights)  # 影レイを飛ばす
    refl  = trace(reflect_ray(hit), depth-1)
    return (1-k) * direct + k * refl
```

## 実装対応
| 概念 | 関数 / ファイル |
|------|------|
| シーン表現 | `scene.Scene`, `whitted.SphereObj` |
| プリセット | `scene.mirror_sphere_scene` / `glass_sphere_scene` / `shadowed_scene` |
| 点光源 | `whitted.PointLight` |
| 最近ヒット | `whitted.closest_hit` |
| プライマリレイ | `raycaster.cast` (色/深度/法線辞書) |
| 反射レイ | `reflection.reflect` |
| 屈折レイ (Snell) | `refraction.refract` (全反射フラグ) |
| 影レイ | `shadow.in_shadow` |
| シェード + 影 | `whitted.shade_at_hit` |
| 再帰トレース | `whitted.trace` |
| 画像生成 | `whitted.render` |

完全なコード: `chapters/06_ray_tracing/pytorch/`

## つまずきどころ
- **self-intersection**: ヒット点から反射/影レイを飛ばすとき、法線方向に `1e-3` オフセットする。
- **反射レイの向き**: `r = d - 2(d·n)n` で `d` は **入射方向** (視線)、`n` は単位法線。
- **再帰深度制限**: 無限ループを防ぐため `depth > 0` を毎回チェック。

## 確認方法
- `demo.py` → `outputs/whitted.png` に 4 球 (3 色 + 地面) のシーン。
- 反射球に他球の像が映り、影が地面に落ちていれば OK。
- シーンプリセット出力: `outputs/mirror_sphere.png`, `outputs/glass_sphere.png`, `outputs/shadowed_scene.png` (各 128×128)。
- ノートブック `notebooks/01_ray_tracing.py` (marimo) でミラー/影シーンを対話的に確認できる。
- Taichi 版は `taichi/scene.py::render_scene` で同じプリセットを kernel で描画可能。
- PyTorch3D 版は `pytorch3d/raycast.py::raycast_sphere_scene` で MeshRasterizer から可視性/深度を取得する最小例を示す。
