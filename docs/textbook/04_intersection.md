# 第4章 交差判定 — レイとジオメトリを出会わせる

> **この章のゴール**
> - レイ(半直線)のパラメータ表記 $\mathbf{o} + t\mathbf{d}$ を自在に使えるようになる。
> - 球・平面・三角形・AABB とレイの交差判定を、数式から自分で導出できる。
> - Moller-Trumbore の三角形交差を段階的に導出し、なぜ定数的に速いのか直感を持って説明できる。
> - 浮動小数点の数値安定性に起因する典型的なバグとその対策を理解する。
>
> **前提知識**: 第1章 (ベクトル・行列)、第3章 (シーン表現)
>
> **所要時間の目安**: 4〜6 時間（演習込み）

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

### レイの生成: カメラから画素へ

レイトレーサでは、画素 $(u, v)$ ごとにレイを 1 本生成します。第2章のカメラパイプラインの**逆**を辿ります:

1. 画素座標 $(u, v)$ を NDC $[-1, 1]^2$ に変換
2. NDC の点を射影行列の逆で「アンプロジェクト」してカメラ空間の方向を得る
3. ビュー行列の逆で方向をワールド空間に戻す
4. カメラ位置 $\mathbf{o} = \text{eye}$、方向 $\mathbf{d} = \widehat{\text{world direction}}$ でレイを構築

この逆変換は第2章の `project_points` の逆関数に相当します。

<!-- viz: ch04_diagrams mode=ray_parameter -->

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

### 幾何学的な解法

代数的に解く以外に、幾何学的な直感を使う方法もあります:

1. レイの起点から球の中心への射影: $t_c = (\mathbf{c} - \mathbf{o}) \cdot \mathbf{d}$
2. 射影点と球の中心との距離の二乗: $d_\perp^2 = \|\mathbf{c} - \mathbf{o}\|^2 - t_c^2$
3. $d_\perp^2 > r^2$ なら miss。さもなくば交差区間の半分: $\Delta = \sqrt{r^2 - d_\perp^2}$
4. $t_1 = t_c - \Delta$, $t_2 = t_c + \Delta$

この方法は、$t_c < 0$ のとき(球がレイの後方)を早期に棄却できるため、実装によっては代数的解法より高速です。

### ヒット点の法線

ヒット点 $\mathbf{p} = \mathbf{o} + t\mathbf{d}$ における球の外向き法線は、球の中心からヒット点へのベクトルを正規化したもの:

$$\mathbf{n} = \widehat{\mathbf{p} - \mathbf{c}}$$

シンプルですね。球はジオメトリとして美しいので、教材の最初のテストに最適です。

<!-- viz: ch04_diagrams mode=ray_sphere -->

---

## 4.3 平面とレイの交差

点 $\mathbf{p}_0$ を通り、法線 $\mathbf{n}$ の平面の方程式は $\mathbf{n}\cdot(\mathbf{p} - \mathbf{p}_0) = 0$ です。レイの式を代入して $t$ について解くと:

$$\mathbf{n}\cdot(\mathbf{o} + t\mathbf{d} - \mathbf{p}_0) = 0 \quad \Rightarrow \quad t = \frac{\mathbf{n}\cdot(\mathbf{p}_0 - \mathbf{o})}{\mathbf{n}\cdot\mathbf{d}}$$

分母 $\mathbf{n}\cdot\mathbf{d}$ が重要です:

- **$\mathbf{n}\cdot\mathbf{d} = 0$**: レイが平面と平行。交差しない(または無数の交差)。
- **$\mathbf{n}\cdot\mathbf{d} > 0$**: レイが平面の裏側から入射。
- **$\mathbf{n}\cdot\mathbf{d} < 0$**: レイが平面の表側から入射(法線に向かって近づく)。

実装上は `denom ≈ 0` のケースをゼロ除算から守る必要があります。`torch.where` や小さな $\epsilon$ でのガードが定石です。

### ディスク（円盤）交差

平面交差を拡張して、中心 $\mathbf{p}_0$、半径 $R$ の円盤との交差を求められます。まず平面交差で $t$ を求め、ヒット点 $\mathbf{p} = \mathbf{o} + t\mathbf{d}$ が円盤内にあるかチェック:

$$\|\mathbf{p} - \mathbf{p}_0\|^2 \le R^2$$

ディスク型の面光源やスポットライトのモデリングで使います。

<!-- viz: ch04_diagrams mode=ray_plane -->

---

## 4.4 AABB とレイの交差 — 高速化の要

**AABB** (Axis-Aligned Bounding Box、軸平行バウンディングボックス) は、各軸に平行な面で囲まれた直方体です。BVH (Bounding Volume Hierarchy, 第10章) の構成要素として極めて重要で、レイトレーシングの高速化に不可欠な道具です。

### slab 法

AABB は「3 組の平行な板 (slab) の交わり」として表現できます。各軸について:

$$t_\text{min}^x = \frac{x_\text{lo} - o_x}{d_x}, \quad t_\text{max}^x = \frac{x_\text{hi} - o_x}{d_x}$$

$d_x < 0$ の場合、$t_\text{min}$ と $t_\text{max}$ が逆転するので、必要に応じて swap します。

3 軸の区間 $[t_\text{min}^x, t_\text{max}^x]$, $[t_\text{min}^y, t_\text{max}^y]$, $[t_\text{min}^z, t_\text{max}^z]$ の**共通区間**が存在すれば、レイは AABB と交差しています:

$$t_\text{enter} = \max(t_\text{min}^x, t_\text{min}^y, t_\text{min}^z)$$
$$t_\text{exit} = \min(t_\text{max}^x, t_\text{max}^y, t_\text{max}^z)$$

交差条件: $t_\text{enter} \le t_\text{exit}$ かつ $t_\text{exit} \ge 0$

![AABB の slab 法](figures/ch04/aabb_slab.png)

*各軸の slab（灰色の帯）の交差区間（青）が重なる部分がレイと AABB の交差区間。3 軸すべてで重なりがあれば hit。*

### $d_x = 0$ の扱い

レイが軸に平行な場合（$d_x = 0$）、$1/d_x$ が無限大になります。IEEE 754 の浮動小数点では $1/0 = \pm\infty$ なので:

- $o_x$ が slab 内なら: $t_\text{min} = -\infty$, $t_\text{max} = +\infty$（常に交差）
- $o_x$ が slab 外なら: $t_\text{min} = +\infty$, $t_\text{max} = -\infty$（交差しない）

IEEE 754 の挙動を正しく利用すれば、**特別な場合分けなし**で正しく動きます。これは AABB 交差判定の実装上のエレガントなポイントです。

### なぜ AABB が重要か

1 つの三角形との交差判定は安価ですが、数百万の三角形すべてと試すのは現実的ではありません。BVH は空間を階層的に AABB で分割し、「この AABB と交差しないならその中の三角形も見なくていい」という枝刈りで $O(N) \to O(\log N)$ を実現します。AABB 交差判定は BVH 走査中に**最も頻繁に呼ばれる関数**であり、その高速性がレイトレーサ全体の性能を左右します。

<!-- viz: intersection -->

---

## 4.5 三角形との交差 — Moller-Trumbore 法

三角形を平面として扱い、上の平面交差で $t$ を求めた後で「ヒット点が三角形の内側か」をチェックする素朴な方法もあります。しかしこれは遅いし、浮動小数点誤差に弱い。

業界標準の **Moller-Trumbore** 法は、この 2 ステップをバリセントリック座標を使って 1 度にやってしまいます。

### バリセントリック座標の復習

三角形の内部の任意の点は、3 頂点の重み付き平均で表せます:

$$\mathbf{p} = w_0 \mathbf{v}_0 + w_1 \mathbf{v}_1 + w_2 \mathbf{v}_2, \quad w_0 + w_1 + w_2 = 1$$

点が三角形の内部にあるのは $w_0, w_1, w_2 \ge 0$ のときだけ。$u = w_1, v = w_2$ とおけば $w_0 = 1 - u - v$ で、条件は $u \ge 0, v \ge 0, u + v \le 1$ にまとまります。

### 導出: ステップ 1 — 連立方程式の立式

レイと三角形の交差は、次の条件を満たす $t, u, v$ を求める問題です:

$$\mathbf{o} + t\mathbf{d} = (1 - u - v)\mathbf{v}_0 + u\mathbf{v}_1 + v\mathbf{v}_2$$

右辺を展開して移項すると:

$$\mathbf{o} - \mathbf{v}_0 = -t\mathbf{d} + u(\mathbf{v}_1 - \mathbf{v}_0) + v(\mathbf{v}_2 - \mathbf{v}_0)$$

ここでエッジベクトルを定義します:

$$\mathbf{e}_1 = \mathbf{v}_1 - \mathbf{v}_0, \quad \mathbf{e}_2 = \mathbf{v}_2 - \mathbf{v}_0, \quad \mathbf{s} = \mathbf{o} - \mathbf{v}_0$$

これで行列形式に書き直せます:

$$\begin{pmatrix} -\mathbf{d} & \mathbf{e}_1 & \mathbf{e}_2 \end{pmatrix} \begin{pmatrix} t \\ u \\ v \end{pmatrix} = \mathbf{s}$$

### 導出: ステップ 2 — クラメルの公式の適用

$3 \times 3$ の連立方程式をクラメルの公式で解きます。行列式は:

$$\text{det} = \det(-\mathbf{d},\ \mathbf{e}_1,\ \mathbf{e}_2) = -\mathbf{d} \cdot (\mathbf{e}_1 \times \mathbf{e}_2)$$

スカラ三重積の性質 $\mathbf{a} \cdot (\mathbf{b} \times \mathbf{c}) = -\mathbf{b} \cdot (\mathbf{a} \times \mathbf{c}) = \mathbf{b} \cdot (\mathbf{c} \times \mathbf{a})$ を使って符号と順序を整理すると:

$$\text{det} = \mathbf{e}_1 \cdot (\mathbf{d} \times \mathbf{e}_2)$$

### 導出: ステップ 3 — 中間ベクトルの導入

外積の計算結果を使い回すために中間ベクトルを定義します:

$$\mathbf{p} = \mathbf{d} \times \mathbf{e}_2, \quad \mathbf{q} = \mathbf{s} \times \mathbf{e}_1$$

すると:

$$\text{det} = \mathbf{e}_1 \cdot \mathbf{p}$$

クラメルの公式から各解は:

$$t = \frac{\mathbf{e}_2 \cdot \mathbf{q}}{\text{det}}, \quad u = \frac{\mathbf{s} \cdot \mathbf{p}}{\text{det}}, \quad v = \frac{\mathbf{d} \cdot \mathbf{q}}{\text{det}}$$

### 導出: ステップ 4 — ヒット条件の整理

最終的な判定条件をまとめます:

$$\text{det} > \epsilon, \quad u \ge 0, \quad v \ge 0, \quad u + v \le 1, \quad t > \epsilon$$

計算コストを整理すると:

| 操作 | 回数 |
|------|------|
| 外積 | 2 回 ($\mathbf{p}$, $\mathbf{q}$) |
| 内積 | 4 回 |
| 除算 | 1 回 ($1/\text{det}$ を1度だけ計算) |
| 加減算 | 数回 |

三角形の頂点以外の前計算(面法線など)を必要としないので、**アニメするメッシュやインスタンス化された三角形**でも高速に動きます。バッチ処理にも向いていて、GPU で大量の三角形 x 大量のレイを一気に捌けます。

### 片面判定と両面判定

$\text{det} > \epsilon$ という条件は、レイが三角形の**表面側からのみ**交差するケースです（バックフェイスカリング）。裏面からの交差も許す場合は $|\text{det}| > \epsilon$ とし、$\text{det} < 0$ のとき符号を反転させます。

どちらを使うかはアプリケーション次第です。閉じたメッシュ（外側から光が当たるだけ）なら片面で十分ですが、薄い板（紙、葉っぱ）のような両面が見えるオブジェクトでは両面判定が必要です。

### 頂点属性の補間

交差点でのテクスチャ座標や色は、$(u, v)$ をそのまま重みとして使って補間できます:

$$\text{attr}(\mathbf{p}) = (1 - u - v)\,a_0 + u\,a_1 + v\,a_2$$

これはバリセントリック補間の一般形で、ラスタライズ(第 5 章)でも同じ式が出てきます。

<!-- viz: ch04_diagrams mode=attribute_interpolation -->

---

## 4.6 数値安定性 — 浮動小数点の罠

交差判定は理論的にはきれいな数学ですが、実装では**浮動小数点の有限精度**が常に問題を起こします。ここでは典型的な 3 つの問題と対策を扱います。

### 問題 1: Self-intersection (自己交差)

ヒット点から新たにレイを飛ばすとき（影レイ、反射レイなど）、ヒット点がわずかに表面の**内側**にあると、元の三角形に再度ヒットしてしまいます。

![Self-intersection の図](figures/ch04/self_intersection.png)

*左: ヒット点からの影レイが自分自身に当たり、全面が影になる。右: $\epsilon$ オフセットで正しい結果。*

**対策**: $t > \epsilon$（典型的に $10^{-4}$ 〜 $10^{-3}$）を条件にする。あるいはヒット点を法線方向に微小量だけオフセットする:

$$\mathbf{o}_\text{new} = \mathbf{p}_\text{hit} + \epsilon \cdot \mathbf{n}$$

$\epsilon$ が小さすぎると自己交差が残り、大きすぎると表面の細かい構造を飛び越えてしまう — これはトレードオフです。

<!-- viz: ch04_diagrams mode=epsilon_avoidance -->

### 問題 2: 隣接三角形のクラック

2 つの三角形が辺を共有するとき、その辺上の点は**どちらの三角形にも属さない**と判定されることがあります。浮動小数点の丸め誤差で、一方では $u + v > 1 + \epsilon$ と判定され、他方でも同様に棄却される — 結果としてメッシュの辺に沿って1ピクセルの隙間（クラック）が見えます。

**対策**:
- ラスタライズではトップ・レフトルール（辺上のピクセルをどちらの三角形に割り当てるかを決定論的に定める）を使う
- レイトレースでは水密 (watertight) な交差判定アルゴリズム（Woop et al., 2013）が知られている

### 問題 3: $t \approx 0$ の判定

レイの起点が表面上にあるケース（影レイ、反射レイ）では、$t$ が非常に小さい正の値を取ることがあります。これを「有効なヒット」として扱うと自己交差になりますが、閾値が大きすぎると近接する別のオブジェクトを見落とします。

**経験的な値**: $\epsilon = 10^{-4}$ を基本とし、シーンのスケールに応じて調整。ワールド単位がメートルなら $10^{-4}$ m = 0.1 mm は十分小さい。

### 問題 4: 判別式の桁落ち

球交差の判別式 $b^2 - c$ で、$b^2$ と $c$ がほぼ等しいとき(レイが球に接するケース)、桁落ちが発生して判別式の符号が不正確になります。

**対策**: 判別式が非常に小さい正の値のとき、交差はしているが数値的に信頼できないことを認識する。実用上は「接する」ケースは「miss」扱いにしても問題ないことが多いです。

---

## 4.7 全体のフロー

レイトレース側からのフローを図にしておきましょう。

```mermaid
flowchart TD
    Start(["レイ r = o + td"]) --> Loop{"シーンの全プリミティブ"}
    Loop --> Test["intersect(r, prim)"]
    Test --> Hit{"ヒットか?"}
    Hit -->|Yes| Update["t_min = min(t_min, t)"]
    Hit -->|No| Next["次へ"]
    Update --> Next
    Next --> Loop
    Loop -->|全部終わり| Done(["最近接ヒット t_min"])
```

ナイーブには全プリミティブを試します。$O(N)$ ですね。第 10 章の BVH で、ここを $O(\log N)$ にする話をします。BVH の各ノードが AABB を持ち、4.4 節の AABB 交差判定で枝刈りすることで、大多数の三角形をスキップできます。

---

## 4.8 交差判定のまとめ

各プリミティブの交差判定を比較しておきます:

| プリミティブ | 方程式の次数 | 解の個数 | 前計算 | 典型的な用途 |
|-------------|------------|---------|--------|------------|
| 球 | 2次 | 0〜2 | なし | テスト、パーティクル |
| 平面 | 1次 | 0〜1 | なし | 地面、壁 |
| AABB | 1次 x 3 | 0〜1 (区間) | なし | BVH ノード |
| 三角形 (MT法) | 1次 (3x3線形) | 0〜1 | エッジベクトル | メッシュ全般 |

球だけが 2 次方程式（$\sqrt{}$ を含む）で、他はすべて線形です。三角形の Moller-Trumbore 法が高速なのは、2 次方程式を回避しているからでもあります。

---

## 4.9 最小の擬似コード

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

### バッチ処理の考え方

GPU で効率的に実行するには、レイと三角形を行列演算でバッチ処理します:

```python
# rays: (R, 3) origins, (R, 3) directions
# triangles: (T, 3, 3) vertices
# => hit_mask: (R, T) bool, t: (R, T) float, uv: (R, T, 2) float
```

ただし $R \times T$ のテンソルはメモリを大量に消費するため、実用的にはタイル分割（レイをチャンクに分けて処理）や BVH による枝刈りを組み合わせます。

---

## 4.10 実装への対応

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

## 4.11 つまずきポイント

| # | つまずきポイント | 症状 | 対策 |
|---|-----------------|------|------|
| 1 | **方向ベクトルの非正規化** | $t$ が歪んだ単位になって距離比較が壊れる | レイ生成時に必ず `normalize(d)` |
| 2 | **Self-intersection** | 影が真っ黒、反射が自分自身を映す | $t > \epsilon$ ($10^{-4}$ 〜 $10^{-3}$) でガード |
| 3 | **ゼロ除算** | NaN / Inf が伝播して画面が真っ黒 | 平面の `denom`、MT法の `det` を $\epsilon$ でガード |
| 4 | **CCW 規約の不統一** | 法線が反転して裏面が表示される | シーン全体で頂点順序を統一する |
| 5 | **入射と反射の混同** | シェーディングの明暗が逆になる | レイの $\mathbf{d}$ は入射方向。視線方向は $-\mathbf{d}$ |
| 6 | **AABB の min/max 逆転** | $d_x < 0$ のときに miss 判定が壊れる | swap を忘れずに（または IEEE 754 の $\pm\infty$ を活用） |
| 7 | **隣接三角形のクラック** | メッシュの辺に沿って1ピクセルの隙間 | 水密な交差判定を使う、または辺の共有を考慮 |
| 8 | **判別式の桁落ち** | 球の接線付近でランダムに hit/miss | 接するケースは miss 扱いにするか、$\epsilon$ を調整 |

---

## 4.12 演習

### 基礎（手計算）

1. **球交差の導出**: $\mathbf{o} = (0, 0, 5), \mathbf{d} = (0, 0, -1)$, 球 $\mathbf{c} = (0, 0, 0), r = 1$ のとき、ヒット $t$ が 4 と 6 になることを手計算で確認する。

2. **平面交差**: $\mathbf{o} = (0, 1, 0)$, $\mathbf{d} = (0, -1, 0)$, 平面 $y = 0$ (法線 $(0, 1, 0)$, 点 $(0, 0, 0)$) のとき、$t = 1$ であることを確認する。

3. **AABB 交差**: $\mathbf{o} = (-2, 0.5, 0.5)$, $\mathbf{d} = (1, 0, 0)$, AABB = $[0, 1]^3$ のとき、slab 法で $t_\text{enter} = 2$, $t_\text{exit} = 3$ であることを手計算で確認する。

### 応用（実装）

4. **退化ケース**: $\mathbf{d}$ が 平面の法線と直交($\mathbf{n}\cdot\mathbf{d} = 0$)のとき、実装が NaN を返さないことを確認する。

5. **バリセントリック補間**: 三角形の 3 頂点に色 (赤/緑/青) を割り当て、各バリセントリック $(u, v)$ で色補間した結果が中心 ($u = v = 1/3$) で灰色 $(1/3, 1/3, 1/3)$ になることを確認する。

6. **Moller-Trumbore の全ステップ**: 三角形 $v_0 = (0, 0, 0)$, $v_1 = (1, 0, 0)$, $v_2 = (0, 1, 0)$ に対して、レイ $\mathbf{o} = (0.2, 0.2, 1)$, $\mathbf{d} = (0, 0, -1)$ で MT 法の各中間値 ($\mathbf{e}_1, \mathbf{e}_2, \mathbf{p}, \mathbf{s}, \mathbf{q}, \text{det}, u, v, t$) を手計算で求めよ。$t = 1$, $u = 0.2$, $v = 0.2$ になるはず。

### 発展（分析）

7. **Self-intersection の実験**: $\epsilon = 0, 10^{-6}, 10^{-4}, 10^{-2}$ で影レイを飛ばし、画像を比較せよ。$\epsilon = 0$ では影にゴミが出て、$\epsilon = 10^{-2}$ では壁と床の境界付近の影が消えることを確認し、最適な $\epsilon$ の範囲を報告せよ。

8. **AABB 交差判定の性能**: 同じレイ群に対して、(a) 全三角形との交差判定 と (b) まず AABB で棄却してから内部の三角形と交差判定、の 2 通りで計算時間を比較せよ。三角形数 $N = 100, 1000, 10000$ で加速比がどう変わるか報告せよ。

9. **数値精度の可視化**: 球の接線に近いレイ（判別式 $b^2 - c \approx 0$）で、float32 と float64 の結果を比較せよ。float32 で miss と判定されるが float64 では hit と判定されるケースを具体的に示せ。

---

## 次章へ — 「もう一つの描画法: ラスタライズ」

本章の交差判定はレイトレースの土台でした。次章では、**対極のアプローチ** — シーン側から画素を決めるラスタライズに進みます。同じ「三角形と画素の対応」という問題を、全く別の視点から解くことになります。

→ [第 5 章 ラスタライズ](05_rasterization.md)
