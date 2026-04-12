# 第6章 レイトレーシング — 画素から光を追いかける

> **この章のゴール**
> - Whitted 型レイトレーサの再帰構造(直接光 + 反射 + 影)を説明できる。
> - 反射レイと影レイの発射点・方向の計算式を導出できる。
> - 再帰深度制限と self-intersection 回避の必要性を理解する。

前章のラスタライズは「プリミティブから画素へ」の流れでした。本章は逆に、**画素から光を追いかける**手法に戻ります。物理的な光は光源から出発してシーンに散乱し、目に届きますが、目に届かない光を計算しても無駄なので、**逆向きに目から光線を飛ばす**のがレイトレースの発想です。

---

## 6.1 Whitted レイトレーシング

レイトレースの元祖は 1980 年の Turner Whitted の論文です。このアルゴリズムは次の 3 種類の効果を統一的に扱えます:

- **直接光**: 光源からヒット点への寄与(BRDF × 光の強度)
- **影**: ヒット点から光源までの間に遮蔽物があるかを**影レイ**で判定
- **鏡面反射・屈折**: ヒット点から反射方向/屈折方向に**新しいレイを再帰的に飛ばす**

「再帰」がキーワードで、1 本の最初のレイ(プライマリレイ)から派生するレイが木構造を成します:

```mermaid
flowchart TD
    C[camera 画素] -->|primary| H1[ヒット 1]
    H1 -->|shadow| L1[光源 1]
    H1 -->|reflection| H2[ヒット 2]
    H2 -->|shadow| L2[光源]
    H2 -->|reflection| H3[ヒット 3]
    H3 -->|depth=0| Stop[停止]
```

---

## 6.2 アルゴリズムの骨格

擬似コードにすると、わずか 10 行程度で主要な機能が表現できます:

```python
def trace(ray, depth):
    if depth == 0:
        return BLACK
    hit = closest_hit(ray, scene)
    if hit is None:
        return background_color
    direct = shade(hit, lights)        # 直接光(影レイを含む)
    refl_ray = reflect(ray, hit)       # 反射レイ
    refl_color = trace(refl_ray, depth - 1)
    k = hit.material.reflectivity
    return (1 - k) * direct + k * refl_color
```

再帰の深さを `depth` で制限するのが重要です。鏡同士が向かい合っていると理論上無限回跳ねますから、ここで止めないと計算が終わりません。

---

## 6.3 反射レイの作り方

入射方向 $\mathbf{d}$(視線方向、単位ベクトル)、ヒット点の法線 $\mathbf{n}$ に対して、鏡面反射の方向 $\mathbf{r}$ は:

$$\mathbf{r} = \mathbf{d} - 2(\mathbf{d}\cdot\mathbf{n})\mathbf{n}$$

導出は簡単です。$\mathbf{d}$ を法線方向の成分と接線方向の成分に分解し、法線方向の成分だけ符号反転すれば反射になります。$(\mathbf{d}\cdot\mathbf{n})$ が**符号付きの法線方向成分**で、それを 2 倍して引けば反転します。

```mermaid
flowchart LR
    D[d 入射] --> H((表面))
    H --> R[r 反射]
    N[n 法線] -.-> H
```

実装上の注意:

- $\mathbf{n}$ は単位ベクトル。非正規化だと反射角が狂う。
- $\mathbf{d}$ も単位ベクトル。
- 鏡面反射を繰り返すと誤差が蓄積するので、毎回正規化し直す。

---

## 6.4 影レイ — 遮蔽を調べる

ヒット点 $\mathbf{p}$ から各光源 $\mathbf{L}$ に向けてレイを飛ばし、**途中に何もなければ** 光が届いていると判断します:

```python
def in_shadow(p, light, scene):
    direction = normalize(light.position - p)
    distance = ||light.position - p||
    shadow_ray = Ray(p + eps * n, direction)
    hit, t = closest_hit(shadow_ray, scene)
    return hit is not None and t < distance
```

### self-intersection 問題

ヒット点からレイを飛ばすと、同じ三角形に**自分自身**が当たってしまうことがあります。浮動小数点の丸め誤差でヒット点がほんのわずか表面の内側にあるとき、新しいレイが $t \approx 0$ で自己交差するのです。結果としては「光源に行けない」と判定され、画面全体が真っ黒になります。

回避策は単純で、発射点を法線方向に**わずかにオフセット**します:

$$\mathbf{o}_\text{new} = \mathbf{p} + \epsilon \mathbf{n}, \quad \epsilon \approx 10^{-3}$$

あるいは、$t > \epsilon$ を交差判定の条件に入れます(第 4 章でも触れました)。この 2 つを組み合わせるのが鉄板です。

---

## 6.5 shade 関数 — 直接光の計算

ヒット点で実際の色を決めるのが `shade` 関数です。一番単純な Lambert 拡散 + 影だと:

```python
def shade(hit, lights):
    color = AMBIENT * hit.material.albedo  # 環境光
    for light in lights:
        if in_shadow(hit.p, light, scene):
            continue
        l = normalize(light.pos - hit.p)
        cos_theta = max(0, dot(hit.n, l))
        color += hit.material.albedo * light.intensity * cos_theta
    return color
```

`cos_theta` の部分が第 1 章で予告した**ランバート反射**です。法線と光の方向の内積で明るさが決まる、という関係。背面(`cos_theta < 0`)は `max(0, ...)` でクランプします。光がそこに届いていないので真っ暗が正解です。

シェーディングモデルの奥深い話は第 8 章で詳しく扱います。ここでは「影 + Lambert 」という最小構成に留めます。

---

## 6.6 全体の流れ

```mermaid
flowchart TD
    Pixel([画素 i, j]) --> Primary[プライマリレイを作る<br/>camera から画素方向]
    Primary --> Trace[trace ray, depth]
    Trace --> Depth{depth == 0?}
    Depth -->|Yes| ReturnBlack[返す: 黒]
    Depth -->|No| Hit{closest_hit}
    Hit -->|miss| Bg[返す: 背景色]
    Hit -->|hit| Shade[shade: 直接光 + 影]
    Shade --> Refl[reflect_ray]
    Refl --> Recurse[trace ray', depth-1]
    Recurse --> Mix[混合: 直接 * 1-k + 反射 * k]
    Mix --> ReturnC[返す: 色]
```

---

## 6.7 実装への対応

| 概念 | ファイル | 関数 |
|------|---------|------|
| 球オブジェクト | `chapters/06_ray_tracing/pytorch/whitted.py` | `SphereObj` |
| 点光源 | 同上 | `PointLight` |
| 最近ヒット | 同上 | `closest_hit` |
| シェード + 影 | 同上 | `shade_at_hit` |
| 再帰トレース | 同上 | `trace` |
| 画像生成 | 同上 | `render` |

### 動作確認

```bash
uv run python chapters/06_ray_tracing/pytorch/demo.py
```

`outputs/whitted.png` に 4 つの球(3 色 + 地面)のシーンが出力されます。反射する球には他の球の像が映り、地面には影が落ちているはずです。これが出れば Whitted の 3 要素がすべて動いている証拠です。

---

## 6.8 つまずきポイント

1. **self-intersection**: ヒット点から飛ばす全てのレイは `eps` 分だけオフセットする。
2. **反射方向の符号**: $\mathbf{r} = \mathbf{d} - 2(\mathbf{d}\cdot\mathbf{n})\mathbf{n}$。$\mathbf{d}$ を入射方向、$\mathbf{n}$ を外向き単位法線と取り違えないこと。
3. **再帰深度制限**: `depth == 0` のチェックを最初に入れる。忘れると鏡同士のシーンでスタックオーバーフロー。
4. **反射率の初期値**: マテリアルに `reflectivity` を持たせ忘れると、混合が意味不明になる。デフォルト 0(完全拡散)推奨。
5. **影判定の距離チェック**: 光源より先の障害物に当たった場合は影にしてはいけない。`t < distance_to_light` を条件に入れる。

---

## 6.9 演習

1. **反射方向の検算**: $\mathbf{d} = (1, -1, 0)/\sqrt 2$、$\mathbf{n} = (0, 1, 0)$ のとき、反射方向が $(1, 1, 0)/\sqrt 2$ になることを確認する。
2. **depth による違い**: `depth = 1, 2, 3` で出力を比べる。1 なら反射なし、2 なら 1 回反射、のような階段状の差が出るはず。
3. **影の有無**: `in_shadow` 判定をスキップした場合と正しく判定した場合で、地面の陰影がどう変わるかを見る。

---

## 次章へ

Whitted はシンプルですが、大域照明(光が何度も拡散反射する効果)や**柔らかい影**、**ぼやけた反射**を扱えません。これらを自然に扱うには、レイの方向を**確率的に**サンプリングする必要があります。次章はモンテカルロレンダリングの世界に入ります。

→ 第 7 章 モンテカルロレンダリング
