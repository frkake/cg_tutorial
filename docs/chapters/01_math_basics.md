# 第01章 数学・幾何の基礎

## 問題設定
CG レンダリングで使う幾何処理は、ほぼ全てがベクトル・行列・変換の組み合わせです。本章では、後の全章で前提となる数学的ツールキットを**最小限・正確に**揃えます。

## アルゴリズムの考え方
- **ベクトル**: 位置・方向・法線を 3 次元ベクトルで扱う。内積は「平行度」、外積は「直交する方向」。
- **同次座標**: 3D 点を 4D (x,y,z,1) として扱うことで、平行移動まで含めた変換を単一の 4×4 行列で表せる。
- **変換の合成**: 行列の乗算順序は左から適用される `M = T · R · S`。右掛け/左掛けの混乱に注意。
- **クォータニオン**: ジンバルロック回避と滑らかな補間 (slerp) のため、回転はクォータニオンで持つのが定石。

## 数式・処理手順の要点

### 基本演算
- 内積: $\mathbf{a}\cdot\mathbf{b} = \sum_i a_i b_i$
- 外積: $\mathbf{a}\times\mathbf{b} = (a_y b_z - a_z b_y,\ a_z b_x - a_x b_z,\ a_x b_y - a_y b_x)$
- 正規化: $\hat{\mathbf{v}} = \mathbf{v}/\|\mathbf{v}\|$
- 三角形法線: $\mathbf{n} = \widehat{(v_1-v_0)\times(v_2-v_0)}$

### 変換行列 (4×4, 同次座標)
- 平行移動 $T(\mathbf{t})$: 単位行列の最終列に $(t_x,t_y,t_z,1)^\top$
- スケール $S(s_x,s_y,s_z)$: 対角成分
- 回転 $R_x(\theta), R_y(\theta), R_z(\theta)$: 標準形
- 合成: $M = T\,R\,S$ (オブジェクトを拡大→回転→平行移動の順に効く)

### クォータニオン
- 単位クォータニオン $q = (w, x, y, z),\ \|q\|=1$
- 軸角度から: $q = (\cos(\theta/2),\ \sin(\theta/2)\hat{\mathbf{a}})$
- 合成回転: $q_1 \otimes q_2$
- slerp: $q(t) = \frac{\sin((1-t)\Omega)}{\sin\Omega}q_0 + \frac{\sin(t\Omega)}{\sin\Omega}q_1$

## 擬似コード
```text
def translate(t): return [[1,0,0,tx],[0,1,0,ty],[0,0,1,tz],[0,0,0,1]]
def rotate_y(theta):
    c, s = cos(theta), sin(theta)
    return [[c,0,s,0],[0,1,0,0],[-s,0,c,0],[0,0,0,1]]
def apply(M, p):
    p4 = [p.x, p.y, p.z, 1]
    return (M @ p4)[:3]
```

## 実装への対応関係

| 概念 | 完全なコードの場所 | 関数 |
|------|--------------------|------|
| 内積・外積・正規化 | `chapters/01_math_basics/pytorch/vectors.py` | `dot`, `cross`, `normalize`, `face_normal` |
| 平行移動 / 回転 / スケール | `chapters/01_math_basics/pytorch/transforms.py` | `translate`, `rotate_x/y/z`, `scale`, `compose` |
| クォータニオン | `chapters/01_math_basics/pytorch/quaternions.py` | `from_axis_angle`, `quat_to_mat`, `slerp` |
| Taichi カーネル版 | `chapters/01_math_basics/taichi/vectors.py` | `@ti.kernel` |
| PyTorch3D 版 | `chapters/01_math_basics/pytorch3d/transforms.py` | `Transform3d` wrapper |

## 重要なデータ構造・テンソル形状
- ベクトル: `(..., 3)` torch.float32
- 行列: `(4, 4)` または `(B, 4, 4)` — 先頭にバッチ次元
- 点群: `(N, 3)`
- クォータニオン: `(..., 4)` で `(w, x, y, z)` 順

## 典型的なバグ・つまずきどころ
- **行列乗算順**: `A @ B` と `B @ A` は別。右から列ベクトルを掛ける慣習を徹底する。
- **クォータニオンの順**: `(w, x, y, z)` か `(x, y, z, w)` か、ライブラリで異なる。本リポジトリは `(w, x, y, z)`。
- **次元不一致**: `normalize` で 0 ベクトルを入れると NaN。`torch.clamp_min(norm, 1e-8)` で防ぐ。
- **度 vs ラジアン**: 全て**ラジアン**に統一。度を使う場合は `math.radians` で明示変換。

## 出力画像による確認方法
- `chapters/01_math_basics/outputs/transforms_grid.png` にキューブの 6 通りの変換結果を並べた画像を出力。正しく実装できていれば、各キューブが期待位置に配置されます。
- `uv run python chapters/01_math_basics/pytorch/demo.py` で生成。

## 3 系統の対応
- PyTorch: テンソル演算で行列を直接組み立てる
- Taichi: `@ti.kernel` 内で行ごとにマトリクスを書き下す (カーネル感覚)
- PyTorch3D: `pytorch3d.transforms.Transform3d` API を使い、合成・逆・適用が Fluent に書ける
