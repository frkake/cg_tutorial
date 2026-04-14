# 第10章 空間加速構造 — O(N) から O(log N) へ

> **この章のゴール**
> - AABB(軸平行バウンディングボックス)の合成とレイとの交差(スラブテスト)を理解する。
> - BVH(境界ボリューム階層)の構築と探索を図解できる。
> - SAH (Surface Area Heuristic) による最適分割の考え方を説明できる。
> - なぜ空間分割がレンダリング全体の速度を桁違いに変えるかを説明できる。
>
> **前提知識**: 第4章 (レイとプリミティブの交差判定)、第9章 (ライティング)
>
> **所要時間の目安**: 4〜6 時間（演習込み）

前章までのレイトレース実装は、1 本のレイについて**シーンの全プリミティブ**と交差を試しました。プリミティブ数 $N$ に対して 1 レイあたり $O(N)$、画素数が $W \times H$ で 1 画素あたり 1 本のレイを飛ばすと**全体で $O(NWH)$** です。数万の三角形で HD 解像度になると、1 フレームに数分〜数時間かかってしまいます。

空間加速構造は、この $N$ を $\log N$ に変える道具です。歴史的には 1980 年代に均一グリッドと KD-tree が登場し、2000 年代以降は BVH が GPU レイトレーシングの標準になりました。NVIDIA RTX ハードウェアも内部で BVH を使っています。

---

## 10.1 基本アイデア — 当たらない部分を早く除外する

レイトレースの 99% の計算時間は「プリミティブとの交差判定」です。もし**「このレイはシーンの左半分には絶対に当たらない」とわかれば、左半分のプリミティブは全部スキップできます。**

この「ざっくりした当たる/当たらない判定」を、階層的に繰り返すのが加速構造の核心です。

![BVH の木構造 — ルートからリーフまでの階層と、各ノードの AABB がプリミティブを囲む様子](figures/ch10/bvh_tree_structure.png)

```mermaid
flowchart TD
    Root[シーン全体 AABB] -->|交差あり| L1[左半分 AABB]
    Root -->|交差あり| R1[右半分 AABB]
    L1 -->|交差なし| Skip1[128 三角形スキップ]
    R1 -->|交差あり| R2[右の左 AABB]
    R1 -->|交差あり| R3[右の右 AABB]
    R3 -->|交差あり| Leaf[葉: 8 三角形を実際に試す]
```

---

## 10.2 AABB — 軸平行バウンディングボックス

**AABB** (Axis-Aligned Bounding Box) は、軸に平行な 6 面体で物体を囲む最も単純な境界ボリュームです。2 つの 3D 点 `lo, hi` だけで定義され、`lo ≤ hi` を満たします。

### AABB の和集合

2 つの AABB を含む最小の AABB:

$$\text{union}(A, B) = (\min(A.\text{lo}, B.\text{lo}),\ \max(A.\text{hi}, B.\text{hi}))$$

成分ごとの min/max を取るだけ。

### AABB の表面積

後述する SAH で重要になる、AABB の表面積:

$$S(A) = 2(d_x d_y + d_y d_z + d_z d_x)$$

ここで $d_x = A.\text{hi}_x - A.\text{lo}_x$ 等。直方体の 6 面を計算しているだけです。

### レイ対 AABB の交差 — スラブテスト

AABB を 3 対のスラブ(平行な 2 平面の間の領域)の共通部分と見ます。$x$ 方向のスラブは $[lo_x, hi_x]$、$y, z$ 方向も同様。レイが各スラブに入る $t$ と出る $t$ を計算し、**全スラブの「入り」の最大値**と**全スラブの「出」の最小値**を求めます:

$$t_\text{enter} = \max(t_{x,\text{in}}, t_{y,\text{in}}, t_{z,\text{in}})$$
$$t_\text{exit} = \min(t_{x,\text{out}}, t_{y,\text{out}}, t_{z,\text{out}})$$

$t_\text{enter} \le t_\text{exit}$ かつ $t_\text{exit} \ge 0$ なら交差。

![スラブテスト — 3 軸のスラブ交差区間の重なりでレイと AABB の交差を判定](figures/ch10/slab_test.png)

各軸の $t$ の計算は:

$$t_{x,\text{in}} = \frac{lo_x - o_x}{d_x}, \quad t_{x,\text{out}} = \frac{hi_x - o_x}{d_x}$$

ただし $d_x < 0$ の場合は in と out が入れ替わるので、成分ごとに min/max を取ります。

```python
def ray_aabb(ray, aabb):
    inv_d = 1.0 / ray.direction
    t1 = (aabb.lo - ray.origin) * inv_d
    t2 = (aabb.hi - ray.origin) * inv_d
    t_min = min(t1, t2)   # 成分ごと
    t_max = max(t1, t2)
    t_enter = max(t_min.x, t_min.y, t_min.z)
    t_exit = min(t_max.x, t_max.y, t_max.z)
    return t_enter <= t_exit and t_exit >= 0
```

### ゼロ除算対策

`ray.direction.x == 0` だと `1/0` で無限大が出ます。IEEE 754 準拠の環境では `1/0 = +inf`, `1/(-0) = -inf` となり、スラブテストのロジックは正しく動きます（$t_{in} = +\inf$ ならそのスラブには入らない、と判定される）。しかし言語や環境によっては NaN が出るので、教材版では `safe_dir = sign(d) * max(|d|, eps)` のようにクランプして安全にします。

<!-- viz: ch10_diagrams mode=complexity_graph -->

---

## 10.3 BVH — 階層的なバウンディングボックス

**BVH** (Bounding Volume Hierarchy) は、プリミティブを**二分木**状にグループ化し、各ノードに「その部分木の全プリミティブを包む AABB」を持たせたデータ構造です。

### 構築(中点分割)

最も単純な構築方法は**中点分割**:

1. 全プリミティブの AABB を計算(各プリミティブの `lo, hi`)
2. それらの中心座標を集める
3. **最も長い軸**(x, y, z のどれか)を選ぶ
4. その軸で中央値を取り、プリミティブを 2 つに分割
5. 左右それぞれで再帰。プリミティブ数が `leaf_size`(例えば 8)以下になったら葉にする

```python
def build_bvh(prims, leaf_size=8):
    if len(prims) <= leaf_size:
        return LeafNode(prims, aabb=union_all(prims))
    
    aabb = union_all(prims)
    axis = argmax(aabb.hi - aabb.lo)     # 最長軸
    prims.sort(key=lambda p: p.centroid[axis])
    mid = len(prims) // 2
    left = build_bvh(prims[:mid], leaf_size)
    right = build_bvh(prims[mid:], leaf_size)
    return InternalNode(left, right, aabb=union(left.aabb, right.aabb))
```

中点分割は実装が簡単ですが、プリミティブの分布が偏っている場合（例: 部屋の中に小さな物体が密集）に効率の悪い木を作ってしまうことがあります。

<!-- viz: bvh -->

### SAH — Surface Area Heuristic

**SAH** は、BVH の分割位置を「レンダリング時の期待コスト」を最小化するように選ぶヒューリスティックです。1989 年に Goldsmith & Salmon が提案し、現在もオフライン BVH 構築の標準手法です。

SAH のコスト関数は:

$$C(L, R) = C_\text{trav} + \frac{S(L)}{S(P)} \cdot N_L \cdot C_\text{isect} + \frac{S(R)}{S(P)} \cdot N_R \cdot C_\text{isect}$$

各項の意味:
- $C_\text{trav}$: ノードをトラバースするコスト（定数）
- $S(L), S(R), S(P)$: 左子・右子・親ノードの AABB の表面積
- $N_L, N_R$: 左子・右子に含まれるプリミティブ数
- $C_\text{isect}$: 1 回のプリミティブ交差判定のコスト（定数）

**核心のアイデア**: レイがランダムな方向から飛んでくるとき、ある AABB にヒットする確率はその表面積に比例します。したがって、$S(L)/S(P)$ は「親にヒットしたレイが左の子にもヒットする条件付き確率」の近似です。

SAH の実装手順:
1. 分割軸を選ぶ（3 軸を試すか、最長軸のみ）
2. プリミティブを軸に沿ってソートする
3. 全ての分割位置（$N-1$ 通り）についてコスト $C$ を計算する
4. 最もコストの低い分割を採用する
5. 分割しない方がコストが低い場合（$N \cdot C_\text{isect} < C_\text{best}}$）は葉にする

```python
def sah_split(prims, axis, c_trav=1.0, c_isect=1.0):
    prims.sort(key=lambda p: p.centroid[axis])
    n = len(prims)
    best_cost = float('inf')
    best_split = n // 2
    
    # 左からの累積 AABB を前計算
    left_aabbs = [None] * n
    left_aabbs[0] = prims[0].aabb
    for i in range(1, n):
        left_aabbs[i] = union(left_aabbs[i-1], prims[i].aabb)
    
    # 右からの累積 AABB + コスト計算
    right_aabb = prims[n-1].aabb
    parent_area = surface_area(left_aabbs[n-1])
    for i in range(n-2, 0, -1):
        right_aabb = union(right_aabb, prims[i+1].aabb)
        cost = (c_trav
                + surface_area(left_aabbs[i]) / parent_area * (i+1) * c_isect
                + surface_area(right_aabb) / parent_area * (n-i-1) * c_isect)
        if cost < best_cost:
            best_cost = cost
            best_split = i + 1
    
    return best_split, best_cost
```

典型的な改善効果は、中点分割と比べて**レンダリング時間が 1.5〜3 倍高速**になります。構築時間は $O(N \log^2 N)$（ナイーブ実装）ですが、ビニング (binning) で $O(N \log N)$ に落とせます。

<!-- viz: ch10_diagrams mode=sah_comparison -->

### 探索

レイが来たら、ルートから再帰的に探索します。各ノードの AABB と交差しなければその部分木は**全スキップ**、交差すれば左右の子を再帰:

```python
def traverse(node, ray, best_t):
    if not ray_aabb(ray, node.aabb):
        return None
    if node.is_leaf():
        hit = None
        for prim in node.prims:
            h, t = intersect(ray, prim)
            if h and t < best_t:
                best_t = t
                hit = prim
        return hit
    left = traverse(node.left, ray, best_t)
    right = traverse(node.right, ray, best_t)
    return closest(left, right)
```

木が概ねバランスしていれば、平均的に訪問するノード数は $O(\log N)$。素朴な全探索との差は $N = 10^6$ なら 1000 倍以上になります。

### トラバース順序の最適化 — near-first

上の素朴なトラバースでは、左右の子を固定順序で探索しています。しかし**レイが先に到達する側**の子を先に探索すると、大幅な枝刈りが可能になります。

原理は単純です:

1. 左右の子ノードそれぞれの AABB とレイの交差判定を行い、$t_\text{enter}$ を取得する
2. $t_\text{enter}$ が小さい方（レイが先に到達する方 = near side）を先に探索する
3. near side でヒットが見つかり、その $t_\text{hit}$ が far side の $t_\text{enter}$ より小さければ、far side は探索不要

```python
def traverse_ordered(node, ray, best_t):
    if not ray_aabb(ray, node.aabb):
        return None
    if node.is_leaf():
        return test_leaf(node, ray, best_t)
    
    t_left = ray_aabb_t(ray, node.left.aabb)    # 交差時の t_enter
    t_right = ray_aabb_t(ray, node.right.aabb)
    
    # near-first: t_enter が小さい方を先に探索
    if t_left > t_right:
        near, far = node.right, node.left
        t_near, t_far = t_right, t_left
    else:
        near, far = node.left, node.right
        t_near, t_far = t_left, t_right
    
    hit = traverse_ordered(near, ray, best_t)
    if hit:
        best_t = hit.t
    # far side の AABB の入口が現在の best_t より遠ければスキップ
    if t_far < best_t:
        hit2 = traverse_ordered(far, ray, best_t)
        if hit2 and hit2.t < best_t:
            hit = hit2
    return hit
```

この最適化により、典型的なシーンではトラバースされるノード数が**30〜50% 削減**されます。

---

## 10.4 BVH の計算量

|  | 全探索 | BVH (中点分割) | BVH (SAH) |
|--|-------|---------------|-----------|
| 構築 | 0 | $O(N \log N)$ | $O(N \log^2 N)$ |
| 1 レイあたりの探索 | $O(N)$ | $O(\log N)$ 平均 | $O(\log N)$ 平均（定数が小さい） |
| 構築時のメモリ | 0 | $O(N)$ ノード | $O(N)$ ノード |

構築は 1 度きり、探索は画素ごと・レイごとですから、構築に多少時間を掛けても探索の高速化で何倍にも元が取れます。

---

## 10.5 他の加速構造

- **KD-tree**: 軸に沿った分割を繰り返すもう 1 種の二分木。空間を「空間ごと」に分割する（BVH は「オブジェクトごと」に分割）。トラバースが高速な反面、構築が複雑で動的シーンに弱い。2000 年代前半まで主流だったが、BVH に置き換わった。
- **Grid（均一グリッド）**: 空間を一様な格子に区切る。構築が $O(N)$ と高速だが、シーンの密度にムラがあると効率が悪い（teapot in a stadium 問題）。
- **Octree**: 8 分木。ボクセル系と相性が良い。

### LBVH — GPU 並列構築

**LBVH** (Linear BVH) は、Morton コード（Z-order curve）を使ってプリミティブの空間的な位置を 1 次元に写し、そのソート順序で BVH を構築する手法です。

```mermaid
flowchart LR
    C[重心座標] --> M[Morton コード<br/>3D → 1D]
    M --> Sort[ソート<br/>GPU radix sort]
    Sort --> Tree[二分木構築<br/>隣接要素を束ねる]
```

利点:
- **ソートベース**: 構築が並列化しやすく、GPU で高速に実行できる
- **$O(N \log N)$**: ソートの計算量が支配的
- **決定的**: 同じ入力なら同じ木が出る

欠点:
- SAH に比べてトラバース品質がやや劣る
- Morton コードの量子化精度に制限がある

実務では LBVH で高速に初期 BVH を構築し、その後 SAH ベースの局所的な最適化（リフィット、再構築）を行うハイブリッド戦略が使われます。

---

## 10.6 実装への対応

| 概念 | ファイル | 関数 |
|------|---------|------|
| AABB（作成・和集合） | `chapters/10_acceleration/pytorch/aabb.py` | `AABB`, `union` |
| ray-AABB スラブテスト | 同上 | `ray_aabb` |
| BVH 構築 | `bvh.py` | `build_bvh` |
| BVH 探索 | 同上 | `traverse_bvh` |

### 動作確認

```bash
uv run python chapters/10_acceleration/pytorch/demo.py
```

$N = 100, 1000, 5000$ の規模でベンチマークが実行され、**訪問したノード数**と**実際に交差を試した三角形の数**が $N$ より遥かに少ないことが確認できます。

---

## 10.7 つまずきポイント

| # | つまずきポイント | 症状 | 対策 |
|---|-----------------|------|------|
| 1 | **退化 AABB** | スラブテストで NaN/false negative | 単一の点や同一平面上の三角形で `lo == hi` になる。わずかに inflate する |
| 2 | **方向成分ゼロ** | ゼロ除算で NaN | `ray.direction.x == 0` に対して `safe_dir` で守る |
| 3 | **leaf_size の選び方** | 木が深すぎる or 葉の線形探索が多い | 小さすぎると木が深い、大きすぎると葉が重い。8〜32 が経験則 |
| 4 | **動的シーンの再構築** | フレームが進むと BVH が合わなくなる | オブジェクトが動くシーンでは毎フレーム再構築 or リフィット |
| 5 | **メモリレイアウト** | キャッシュミスでトラバースが遅い | ポインタ経由のノードは非効率。ノードを配列に連番で詰める |
| 6 | **SAH の $C_\text{trav}$ / $C_\text{isect}$ 比** | 最適な分割が得られない | ハードウェア依存のパラメータ。GPU では $C_\text{trav}/C_\text{isect} \approx 0.5$〜$1.0$ が目安 |
| 7 | **near-first の判定ミス** | 最近傍ヒットを見逃す | $t_\text{enter}$ の比較を間違えるとヒットを見逃す。AABB 非交差時は $t = \infty$ を返す |
| 8 | **Morton コードの精度** | LBVH の品質が劣化 | 32bit Morton コードでは各軸 10bit。シーンが大きいと量子化誤差が目立つ |

---

## 10.8 演習

### 基礎（式を手で計算）

1. **AABB の和集合**: 2 つの AABB $A = ([1,2,3], [4,5,6])$, $B = ([0,3,1], [3,7,5])$ の和集合を手計算し、結果が $([0,2,1], [4,7,6])$ になることを確認する。

2. **スラブテストの手計算**: 2D で、レイ $\mathbf{o}=(0,0), \mathbf{d}=(1,1)$ が AABB $([1,1], [3,3])$ に当たるかを手で追う。$t_\text{enter}, t_\text{exit}$ を求めよ。

### 応用（実装して確認）

3. **BVH の深さ**: ランダムな $N$ 個の点で BVH を構築し、木の深さが $\log_2 N$ 付近になることを確認する。$N = 100, 1000, 10000$ で試せ。

4. **SAH vs 中点分割**: 同じシーン（ランダムな三角形群）に対して中点分割と SAH で BVH を構築し、レイ 1000 本あたりの平均トラバースノード数を比較せよ。

5. **near-first の効果**: トラバース順序を near-first と固定順の 2 通りで実装し、訪問ノード数の削減率を計測せよ。

### 発展（考察）

6. **teapot in a stadium 問題**: 巨大な平面（スタジアム）の中に小さな物体（ティーポット）があるシーンで、均一グリッドの効率が悪化する理由を分析し、BVH ではこの問題が緩和される理由を説明せよ。

7. **LBVH の Morton コード**: 3D 座標 $(x, y, z)$ をそれぞれ 3bit に量子化し、ビットインターリーブで 9bit の Morton コードを手計算せよ。座標が近い点同士が Morton コードでも近い値を取ることを確認し、Z-order curve の空間充填性について考察せよ。

---

## 次章へ

ここまでは**表面**のレンダリングでした。次章は**体積**(雲、煙、霧)のレンダリング — Beer-Lambert 則と ray marching の世界に入ります。これは後の NeRF・Gaussian Splatting につながる重要な下ごしらえです。

→ [第 11 章 ボリュームレンダリング](11_volume_rendering.md)
