# 第4章 交差判定 — レイとジオメトリを出会わせる

> **この章のゴール**
> - レイ(半直線)のパラメータ表記 $\mathbf{o} + t\mathbf{d}$ を自在に使えるようになる。
> - 球・平面・三角形とレイの交差判定を、数式から自分で導出できる。
> - Möller–Trumbore の三角形交差がなぜ定数的に速いのか、直感を持って説明できる。

前章まででシーンの表現を手に入れました。本章からは、いよいよ**光をシミュレートする**側に入ります。レイトレーシング系の手法はすべて「ある半直線が、シーンのどこと衝突するか?」という 1 つの問いに帰着します。この問いに答える道具をここで揃えます。

---

## 4.1 レイとは何か

**レイ** (ray) は、空間の 1 点 $\mathbf{o}$(origin, 原点)から、単位ベクトル $\mathbf{d}$(direction, 方向)の向きに伸びる**半直線**です。パラメータ $t \ge 0$ で点を表すと:

$$\mathbf{r}(t) = \mathbf{o} + t\mathbf{d}$$

$t = 0$ が起点、$t$ が大きくなるにつれてレイが進む、というイメージです。CG ではこの $t$ を**距離**として扱うのが普通で、そのためには **$\mathbf{d}$ は単位ベクトル**(正規化されている)である必要があります。非正規化だと $t$ が意味を持たない単位になります。

```mermaid
flowchart LR
    O([o<br/>origin]) -->|t=1| P1[p1]
    P1 -->|t=2| P2[p2]
    P2 -->|t=3| P3[p3]
```

CG が求めたいのは、典型的には「**このレイがシーンの何かに当たるとすれば、最も近い当たり点はどこか?**」、つまり $t > 0$ の最小の交差パラメータ $t^*$ を求めることです。

---

## 4.2 球とレイの交差 — 代数的な基本

中心 $\mathbf{c}$ 、半径 $r$ の球面上の点は $\|\mathbf{p} - \mathbf{c}\|^2 = r^2$ を満たします。レイの式を代入すると:

$$\|\mathbf{o} + t\mathbf{d} - \mathbf{c}\|^2 = r^2$$

左辺を展開しましょう。$\mathbf{m} = \mathbf{o} - \mathbf{c}$ とおくと:

$$\|\mathbf{m} + t\mathbf{d}\|^2 = \mathbf{m}\cdot\mathbf{m} + 2t\mathbf{m}\cdot\mathbf{d} + t^2 \mathbf{d}\cdot\mathbf{d} = r^2$$

$\mathbf{d}$ は単位ベクトルなので $\mathbf{d}\cdot\mathbf{d} = 1$。よって $t$ についての 2 次方程式:

$$t^2 + 2(\mathbf{m}\cdot\mathbf{d})\,t + (\mathbf{m}\cdot\mathbf{m} - r^2) = 0$$

$b = \mathbf{m}\cdot\mathbf{d}$、$c = \mathbf{m}\cdot\mathbf{m} - r^2$ とおくと、解は:

$$t = -b \pm \sqrt{b^2 - c}$$

判別式 $b^2 - c$ の符号でケース分けします:

| 判別式 | 解釈 |
|--------|------|
| $< 0$ | 交差なし(ヒットしない) |
| $= 0$ | 接する(重解) |
| $> 0$ | 2 点で交差 |

2 点交差の場合、$t_1 = -b - \sqrt{\cdot}$ と $t_2 = -b + \sqrt{\cdot}$ のうち、$t > 0$ を満たす**小さい方**が最近接ヒットです。$t_1 < 0$ なら原点が球内部にある(カメラが球の中)ということで、 $t_2$ を使います。

### ヒット点の法線

ヒット点 $\mathbf{p} = \mathbf{o} + t\mathbf{d}$ における球の外向き法線は、球の中心からヒット点へのベクトルを正規化したもの:

$$\mathbf{n} = \widehat{\mathbf{p} - \mathbf{c}}$$

シンプルですね。球はジオメトリとして美しいので、教材の最初のテストに最適です。

---

## 4.3 平面とレイの交差

点 $\mathbf{p}_0$ を通り、法線 $\mathbf{n}$ の平面の方程式は $\mathbf{n}\cdot(\mathbf{p} - \mathbf{p}_0) = 0$ です。レイの式を代入して $t$ について解くと:

$$\mathbf{n}\cdot(\mathbf{o} + t\mathbf{d} - \mathbf{p}_0) = 0 \quad \Rightarrow \quad t = \frac{\mathbf{n}\cdot(\mathbf{p}_0 - \mathbf{o})}{\mathbf{n}\cdot\mathbf{d}}$$

分母 $\mathbf{n}\cdot\mathbf{d}$ が重要です:

- **$\mathbf{n}\cdot\mathbf{d} = 0$**: レイが平面と平行。交差しない(または無数の交差)。
- **$\mathbf{n}\cdot\mathbf{d} > 0$**: レイが平面の裏側から入射。
- **$\mathbf{n}\cdot\mathbf{d} < 0$**: レイが平面の表側から入射(法線に向かって近づく)。

実装上は `denom ≈ 0` のケースをゼロ除算から守る必要があります。`torch.where` や小さな $\epsilon$ でのガードが定石です。

---

## 4.4 三角形との交差 — Möller–Trumbore 法

三角形を平面として扱い、上の平面交差で $t$ を求めた後で「ヒット点が三角形の内側か」をチェックする素朴な方法もあります。しかしこれは遅いし、浮動小数点誤差に弱い。

業界標準の **Möller–Trumbore** 法は、この 2 ステップをバリセントリック座標を使って 1 度にやってしまいます。

### バリセントリック座標の復習

三角形の内部の任意の点は、3 頂点の重み付き平均で表せます:

$$\mathbf{p} = w_0 \mathbf{v}_0 + w_1 \mathbf{v}_1 + w_2 \mathbf{v}_2, \quad w_0 + w_1 + w_2 = 1$$

点が三角形の内部にあるのは $w_0, w_1, w_2 \ge 0$ のときだけ。$u = w_1, v = w_2$ とおけば $w_0 = 1 - u - v$ で、条件は $u \ge 0, v \ge 0, u + v \le 1$ にまとまります。

### Möller–Trumbore の式

レイと三角形の交差は、次の 1 本の連立方程式として書けます:

$$\mathbf{o} + t\mathbf{d} = (1 - u - v)\mathbf{v}_0 + u\mathbf{v}_1 + v\mathbf{v}_2$$

未知数 3 つ($t, u, v$)、式は 3 本(x, y, z 成分)。線形代数としてはクラメルの公式で解けますが、三角関数なしのきれいな式にまとめるためにエッジベクトルと外積を使います:

$$\mathbf{e}_1 = \mathbf{v}_1 - \mathbf{v}_0, \quad \mathbf{e}_2 = \mathbf{v}_2 - \mathbf{v}_0$$

$$\mathbf{p} = \mathbf{d}\times\mathbf{e}_2, \quad \text{det} = \mathbf{e}_1\cdot\mathbf{p}$$

ここで `det` が 0 に近いなら、レイと三角形が平行で交差しません。さもなくば:

$$\mathbf{s} = \mathbf{o} - \mathbf{v}_0$$
$$u = (\mathbf{s}\cdot\mathbf{p}) / \text{det}$$
$$\mathbf{q} = \mathbf{s}\times\mathbf{e}_1$$
$$v = (\mathbf{d}\cdot\mathbf{q}) / \text{det}$$
$$t = (\mathbf{e}_2\cdot\mathbf{q}) / \text{det}$$

ヒット条件:

$$\text{det} > \epsilon, \quad u \ge 0, \quad v \ge 0, \quad u + v \le 1, \quad t > \epsilon$$

この式は、三角形の頂点以外の前計算(面法線など)を必要としないので、**アニメするメッシュやインスタンス化された三角形**でも高速に動きます。バッチ処理にも向いていて、GPU で大量の三角形 × 大量のレイを一気に捌けます。

### 頂点属性の補間

交差点でのテクスチャ座標や色は、$(u, v)$ をそのまま重みとして使って補間できます:

$$\text{attr}(\mathbf{p}) = (1 - u - v)\,a_0 + u\,a_1 + v\,a_2$$

これはバリセントリック補間の一般形で、ラスタライズ(第 5 章)でも同じ式が出てきます。

---

## 4.5 全体のフロー

レイトレース側からのフローを図にしておきましょう。

```mermaid
flowchart TD
    Start([レイ r = o + td]) --> Loop{シーンの<br/>全プリミティブ}
    Loop --> Test[intersect_*(r, prim)]
    Test --> Hit{ヒットか?}
    Hit -->|Yes| Update[t* = min(t*, t)<br/>best = prim]
    Hit -->|No| Next[次へ]
    Update --> Next
    Next --> Loop
    Loop -->|全部終わり| Done([最近接ヒット t*])
```

ナイーブには全プリミティブを試します。O(N) ですね。第 10 章の BVH で、ここを O(log N) にする話をします。

---

## 4.6 最小の擬似コード

```python
def closest_hit(ray, primitives, t_max=1e30):
    best = None
    best_t = t_max
    for prim in primitives:
        hit, t = intersect(ray, prim)
        if hit and t < best_t:
            best_t = t
            best = prim
    return best, best_t
```

`intersect` は球・平面・三角形それぞれの実装にディスパッチします。実運用ではオブジェクト単位ではなくテンソル一括で処理するのが普通で、`hit_mask`, `t`, `bary_uv` といったバッチ対応の配列を返します。

---

## 4.7 実装への対応

| 概念 | ファイル | 関数 |
|------|---------|------|
| Ray | `chapters/04_intersection/pytorch/ray.py` | `Rays` |
| 球交差 | `sphere.py` | `intersect_sphere` |
| 平面交差 | `plane.py` | `intersect_plane` |
| 三角形交差 | `triangle.py` | `intersect_triangle` |
| バリセントリック補間 | `triangle.py` | `interpolate_barycentric` |
| 画像レイキャスト | `raycast.py` | `raycast_sphere` |

### 動作確認

```bash
uv run pytest chapters/04_intersection/tests/
uv run python chapters/04_intersection/pytorch/demo.py
```

`outputs/depth.png` と `outputs/normal.png` が生成されます。法線画像では球がグラデーション(左下が緑、右上が青など)で表示されます。これは法線 $(x, y, z)$ を RGB に対応させた可視化です。

---

## 4.8 つまずきポイント

1. **方向ベクトルの非正規化**: `direction` を正規化し忘れると、$t$ が歪んだ単位になって比較が壊れる。
2. **self-intersection**: ヒット点から新たにレイを飛ばすとき、$t > \epsilon$ (1e-4 〜 1e-3 程度) を条件にしないと、自分自身に当たってしまう。影が真っ黒になるバグの定番原因。
3. **ゼロ除算**: 平面の `denom ≈ 0`、Möller–Trumbore の `det ≈ 0` は必ずガードする。
4. **CCW 規約**: 頂点順序で法線が反転する。シーン全体で統一する。
5. **入射方向と反射方向の混同**: 「レイの向き $\mathbf{d}$」は入射方向。シェーディングでは $-\mathbf{d}$(視線の逆向き)を使う場面もあるので要注意。

---

## 4.9 演習

1. **球交差の導出**: $\mathbf{o} = (0, 0, 5), \mathbf{d} = (0, 0, -1)$, 球 $\mathbf{c} = (0, 0, 0), r = 1$ のとき、ヒット $t$ が 4 と 6 になることを手計算で確認する。
2. **退化ケース**: $\mathbf{d}$ が 平面の法線と直交($\mathbf{n}\cdot\mathbf{d} = 0$)のとき、実装が NaN を返さないことを確認する。
3. **バリセントリック補間**: 三角形の 3 頂点に色 (赤/緑/青) を割り当て、各バリセントリック $(u, v)$ で色補間した結果が中心で灰色になることを確認する。

---

## 次章へ

本章の交差判定はレイトレースの土台でした。次章では、**対極のアプローチ** — シーン側から画素を決めるラスタライズに進みます。同じ「三角形と画素の対応」という問題を、全く別の視点から解くことになります。

→ 第 5 章 ラスタライズ
