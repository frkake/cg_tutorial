# 第04章 可視性判定と交差判定

## 問題設定
レイ (半直線) とジオメトリ (球・平面・三角形) の最近接交差点を求める。これが全てのレイトレーシング系手法の土台。

## アルゴリズムの考え方
- **球**: `||o + td - c||² = r²` を展開して `t` の二次方程式を解く。判別式で hit/miss。
- **平面**: `n·(o + td - p) = 0` から `t = n·(p - o) / n·d`。
- **三角形**: Möller–Trumbore 法。面法線を計算せずに、バリセントリック (u, v) と `t` を同時に求める。
- **バリセントリック補間**: 頂点属性 `a0, a1, a2` を `w·a0 + u·a1 + v·a2` で補間 (`w = 1-u-v`)。

## 数式
### 球
`t = -b ± √(b² - c)` where `b = (o-c)·d`, `c = |o-c|² - r²`

### 三角形 (Möller–Trumbore)
```
e1 = v1 - v0, e2 = v2 - v0
p = d × e2, det = e1·p
u = (o - v0)·p / det
q = (o - v0) × e1
v = d·q / det
t = e2·q / det
hit iff det > ε, u ≥ 0, v ≥ 0, u+v ≤ 1
```

## 実装対応
| 概念 | ファイル:関数 |
|------|---------------|
| Ray | `chapters/04_intersection/pytorch/ray.py:Rays` |
| 球 | `sphere.py:intersect_sphere` |
| 平面 | `plane.py:intersect_plane` |
| 三角形 | `triangle.py:intersect_triangle` |
| 補間 | `triangle.py:interpolate_barycentric` |
| 画像レイキャスト | `raycast.py:raycast_sphere` |

## データ形状
- ray origin/direction: `(..., 3)` — バッチ対応
- hit_mask: `(...,)` bool
- t: `(...,)` (+inf = no hit)
- bary uv: `(..., 2)`

## つまずきどころ
- **ゼロ除算**: 平面で `denom ≈ 0` (レイ平行) の処理を忘れない。`torch.where` で安全化。
- **self-intersect**: `t > ε` (1e-6 程度) を閾値に。0 だとシャドウレイが自分に当たる。
- **方向の正規化**: `direction` は常に正規化しておく。非正規化だと `t` の単位が壊れる。
- **CCW 規約**: 外向き法線は CCW 頂点順から。CW と混ぜない。

## 確認方法
- `pytest chapters/04_intersection/tests/` — 8 ケース全通過
- `python chapters/04_intersection/pytorch/demo.py` → `outputs/depth.png` + `outputs/normal.png`
- 球がグラデーション (左下が緑、右上が青) の法線画像であれば正しい。
