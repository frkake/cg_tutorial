# 第10章 空間加速構造 — O(N) から O(log N) へ

> **この章のゴール**
> - AABB(軸平行バウンディングボックス)の合成とレイとの交差(スラブテスト)を理解する。
> - BVH(境界ボリューム階層)の構築と探索を図解できる。
> - なぜ空間分割がレンダリング全体の速度を桁違いに変えるかを説明できる。

前章までのレイトレース実装は、1 本のレイについて**シーンの全プリミティブ**と交差を試しました。プリミティブ数 $N$ に対して 1 レイあたり $O(N)$、画素数が $W \times H$ で 1 画素あたり 1 本のレイを飛ばすと**全体で $O(NWH)$** です。数万の三角形で HD 解像度になると、1 フレームに数分〜数時間かかってしまいます。

空間加速構造は、この $N$ を $\log N$ に変える道具です。

---

## 9.1 基本アイデア — 当たらない部分を早く除外する

レイトレースの 99% の計算時間は「プリミティブとの交差判定」です。もし**「このレイはシーンの左半分には絶対に当たらない」とわかれば、左半分のプリミティブは全部スキップできます。**

この「ざっくりした当たる/当たらない判定」を、階層的に繰り返すのが加速構造の核心です。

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

## 9.2 AABB — 軸平行バウンディングボックス

**AABB** (Axis-Aligned Bounding Box) は、軸に平行な 6 面体で物体を囲む最も単純な境界ボリュームです。2 つの 3D 点 `lo, hi` だけで定義され、`lo ≤ hi` を満たします。

### AABB の和集合

2 つの AABB を含む最小の AABB:

$$\text{union}(A, B) = (\min(A.\text{lo}, B.\text{lo}),\ \max(A.\text{hi}, B.\text{hi}))$$

成分ごとの min/max を取るだけ。

### レイ対 AABB の交差 — スラブテスト

AABB を 3 対のスラブ(平行な 2 平面の間の領域)の共通部分と見ます。$x$ 方向のスラブは $[lo_x, hi_x]$、$y, z$ 方向も同様。レイが各スラブに入る $t$ と出る $t$ を計算し、**全スラブの「入り」の最大値**と**全スラブの「出」の最小値**を求めます:

$$t_\text{enter} = \max(t_{x,\text{in}}, t_{y,\text{in}}, t_{z,\text{in}})$$
$$t_\text{exit} = \min(t_{x,\text{out}}, t_{y,\text{out}}, t_{z,\text{out}})$$

$t_\text{enter} \le t_\text{exit}$ かつ $t_\text{exit} \ge 0$ なら交差。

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

`ray.direction.x == 0` だと `1/0` で無限大が出ます。言語によっては IEEE 754 の規則で計算が通ることもありますが、教材版では `safe_dir = sign(d) * max(|d|, eps)` のようにクランプして安全にします。

---

## 9.3 BVH — 階層的なバウンディングボックス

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

より洗練された構築法は **SAH** (Surface Area Heuristic) で、分割コストをノードの表面積に基づいて評価します。中点分割より賢く、レンダリング時間が短くなることが多いです。本教材では中点分割で十分です。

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

### さらなる最適化: near-first 順序

左右の子のうち「レイがまず入る側」を先に探索し、その結果で反対側の AABB を枝刈りできます。これで大半のレイが片側だけで済むようになります。

---

## 9.4 BVH の計算量

|  | 全探索 | BVH |
|--|-------|-----|
| 構築 | 0 | $O(N \log N)$ |
| 1 レイあたりの探索 | $O(N)$ | $O(\log N)$ 平均 |
| 構築時のメモリ | 0 | $O(N)$ ノード |

構築は 1 度きり、探索は画素ごと・レイごとですから、構築に多少時間を掛けても探索の高速化で何倍にも元が取れます。

---

## 9.5 他の加速構造

- **KD-tree**: 軸に沿った分割を繰り返すもう 1 種の二分木。昔は主流だったが、構築コストや動的シーンへの対応で BVH に置き換わった。
- **Grid(均一グリッド)**: 空間を一様な格子に区切る。構築が単純だが、シーンの密度にムラがあると効率が悪い。
- **Octree**: 8 分木。ボクセル系と相性が良い。
- **LBVH / PLOC**: GPU で並列構築できる BVH の変種。

本教材では BVH の中点分割版のみを扱いますが、考え方は他の構造にも横展開できます。

---

## 9.6 実装への対応

| 概念 | ファイル | 関数 |
|------|---------|------|
| AABB(作成・和集合) | `chapters/10_acceleration/pytorch/aabb.py` | `AABB`, `union` |
| ray–AABB スラブテスト | 同上 | `ray_aabb` |
| BVH 構築 | `bvh.py` | `build_bvh` |
| BVH 探索 | 同上 | `traverse_bvh` |

### 動作確認

```bash
uv run python chapters/10_acceleration/pytorch/demo.py
```

$N = 100, 1000, 5000$ の規模でベンチマークが実行され、**訪問したノード数**と**実際に交差を試した三角形の数**が $N$ より遥かに少ないことが確認できます。

---

## 9.7 つまずきポイント

1. **退化 AABB**: 単一の点や同一平面上の三角形で `lo == hi` になり、スラブテストでゼロ幅が問題を起こす。わずかに inflate する。
2. **方向成分ゼロ**: `ray.direction.x == 0` でゼロ除算。`safe_dir` で守る。
3. **leaf_size の選び方**: 小さすぎると木が深くて探索コストが上がる、大きすぎると葉の線形探索が増える。8 〜 32 程度が経験則。
4. **動的シーンの再構築**: オブジェクトが動くシーンでは BVH を毎フレーム再構築 or リフィットする必要がある。
5. **メモリレイアウト**: ポインタ経由のノードはキャッシュミスだらけ。実務ではノードを配列に連番で詰める実装が普通。

---

## 9.8 演習

1. **AABB の和集合**: 2 つの AABB を手書きして和集合を計算し、それが両方を含む最小の AABB になることを確認する。
2. **スラブテストの手計算**: 簡単な 2D 例で、レイが AABB に入る/入らないケースの $t_\text{enter}, t_\text{exit}$ を手で追う。
3. **BVH の深さ**: ランダムな $N$ 個の点で BVH を構築し、木の深さが $\log_2 N$ 付近になることを確認する。

---

## 次章へ

ここまでは**表面**のレンダリングでした。次章は**体積**(雲、煙、霧)のレンダリング — Beer-Lambert 則と ray marching の世界に入ります。これは後の NeRF・Gaussian Splatting につながる重要な下ごしらえです。

→ 第 11 章 ボリュームレンダリング
