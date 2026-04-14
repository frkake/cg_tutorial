# 第6章 レイトレーシング — 画素から光を追いかける

> **この章のゴール**
> - Whitted 型レイトレーサの再帰構造(直接光 + 反射 + 屈折 + 影)を説明できる。
> - 反射ベクトルの導出を自分の手で行い、屈折方向を Snell の法則から求められる。
> - 全反射条件とフレネル効果の基本を理解する。
> - 再帰深度制限と self-intersection 回避の必要性を理解し、Russian roulette の考え方を説明できる。
>
> **前提知識**: 第4章 (レイと交差判定)、第5章 (ラスタライズの基礎)
>
> **所要時間の目安**: 5〜7 時間（演習込み）

前章のラスタライズは「プリミティブから画素へ」の流れでした。本章は逆に、**画素から光を追いかける**手法に進みます。物理的な光は光源から出発してシーンに散乱し、目に届きますが、目に届かない光を計算しても無駄なので、**逆向きに目から光線を飛ばす**のがレイトレースの発想です。

### 歴史的背景

レイトレーシングのアイデア自体は 1960 年代から存在しましたが、再帰的なレイトレースを CG に持ち込んだのは 1980 年の Turner Whitted の論文 "An Improved Illumination Model for Shaded Display" です。わずか数行の擬似コードで反射・屈折・影を統一的に扱える美しいフレームワークを示し、CG の歴史を変えました。現代のパストレーサやリアルタイムレイトレーシング (DXR/Vulkan RT) も、この Whitted の枠組みの延長線上にあります。

---

## 6.1 Whitted レイトレーシング

Whitted のアルゴリズムは次の 4 種類の効果を統一的に扱います:

- **直接光**: 光源からヒット点への寄与(BRDF × 光の強度)
- **影**: ヒット点から光源までの間に遮蔽物があるかを**影レイ**で判定
- **鏡面反射**: ヒット点から反射方向に新しいレイを再帰的に飛ばす
- **屈折 (透過)**: ガラスや水のような透明体では、屈折方向にもレイを飛ばす

「再帰」がキーワードで、1 本のプライマリレイから派生するレイが木構造を成します:

![レイツリー: プライマリレイから反射・屈折・影レイが分岐する様子](figures/ch06/ray_tree.png)

```mermaid
flowchart TD
    C[camera 画素] -->|primary| H1[ヒット 1]
    H1 -->|shadow| L1[光源 1]
    H1 -->|reflection| H2[ヒット 2: 鏡面]
    H1 -->|refraction| H3[ヒット 3: ガラス内部]
    H2 -->|shadow| L2[光源]
    H2 -->|reflection| H4[ヒット 4]
    H3 -->|refraction| H5[ヒット 5: 出射]
    H4 -->|depth=0| Stop1[停止]
    H5 -->|depth=0| Stop2[停止]
```

<!-- viz: raycast -->

---

## 6.2 アルゴリズムの骨格

擬似コードにすると、わずか十数行で主要な機能が表現できます:

```python
def trace(ray, depth):
    if depth == 0:
        return BLACK
    hit = closest_hit(ray, scene)
    if hit is None:
        return background_color
    
    color = shade(hit, lights)              # 直接光(影レイを含む)
    
    if hit.material.is_reflective:
        refl_ray = reflect(ray, hit)        # 反射レイ
        refl_color = trace(refl_ray, depth - 1)
        kr = fresnel(ray, hit)              # フレネル反射率
        color += kr * refl_color
    
    if hit.material.is_transparent:
        refr_ray = refract(ray, hit)        # 屈折レイ
        if refr_ray is not None:            # 全反射でなければ
            refr_color = trace(refr_ray, depth - 1)
            color += (1 - kr) * refr_color
    
    return color
```

再帰の深さを `depth` で制限するのが重要です。鏡同士が向かい合っていると理論上無限回跳ねますから、ここで止めないと計算が終わりません。

---

## 6.3 反射ベクトルの導出

入射方向 $\mathbf{d}$（視線方向、単位ベクトル）、ヒット点の法線 $\mathbf{n}$（外向き単位ベクトル）に対して、鏡面反射の方向 $\mathbf{r}$ を求めます。

### ステップ 1: 法線方向と接線方向への分解

任意のベクトル $\mathbf{d}$ は、法線方向の成分 $\mathbf{d}_\perp$ と接線方向の成分 $\mathbf{d}_\parallel$ に分解できます:

$$\mathbf{d}_\perp = (\mathbf{d}\cdot\mathbf{n})\mathbf{n}, \qquad \mathbf{d}_\parallel = \mathbf{d} - \mathbf{d}_\perp$$

### ステップ 2: 法線成分のみ反転

鏡面反射とは「法線方向の速度成分だけ反転する」操作です。接線方向は保存されます:

$$\mathbf{r} = \mathbf{d}_\parallel + (-\mathbf{d}_\perp) = \mathbf{d} - 2\mathbf{d}_\perp = \mathbf{d} - 2(\mathbf{d}\cdot\mathbf{n})\mathbf{n}$$

### 反射の公式

$$\boxed{\mathbf{r} = \mathbf{d} - 2(\mathbf{d}\cdot\mathbf{n})\mathbf{n}}$$

![反射と屈折: 入射ベクトル d が法線 n に対して反射・屈折する図](figures/ch06/reflection_refraction.png)

### 検算

$\mathbf{d} = (1, -1, 0)/\sqrt{2}$、$\mathbf{n} = (0, 1, 0)$ のとき:

$$\mathbf{d}\cdot\mathbf{n} = -1/\sqrt{2}$$

$$\mathbf{r} = (1, -1, 0)/\sqrt{2} - 2 \cdot (-1/\sqrt{2}) \cdot (0, 1, 0) = (1, -1, 0)/\sqrt{2} + (0, 2, 0)/\sqrt{2} = (1, 1, 0)/\sqrt{2}$$

法線を対称軸にして反転していることが確認できます。

実装上の注意:

- $\mathbf{n}$ と $\mathbf{d}$ はどちらも単位ベクトルであること。非正規化だと反射角が狂う。
- 鏡面反射を繰り返すと浮動小数点誤差が蓄積するので、毎回正規化し直す。

<!-- viz: ch06_diagrams mode=reflection -->

---

## 6.4 屈折 — Snell の法則

ガラスや水のような透明体では、光が境界面を通過するときに**屈折**します。

### Snell の法則

入射角 $\theta_i$ と屈折角 $\theta_t$ の関係:

$$n_i \sin\theta_i = n_t \sin\theta_t$$

$n_i$, $n_t$ はそれぞれ入射側・透過側の**屈折率** (index of refraction) です。

| 物質 | 屈折率 $n$ |
|------|-----------|
| 真空 | 1.0 |
| 空気 | 1.0003 |
| 水 | 1.33 |
| ガラス | 1.5 |
| ダイヤモンド | 2.42 |

### 屈折方向の導出

入射方向 $\mathbf{d}$（面に向かう方向、単位ベクトル）と法線 $\mathbf{n}$ から屈折方向 $\mathbf{t}$ を求めます。$\eta = n_i / n_t$ とおくと:

$$\cos\theta_i = -\mathbf{d}\cdot\mathbf{n}$$

$$\cos^2\theta_t = 1 - \eta^2(1 - \cos^2\theta_i)$$

屈折方向は接線成分と法線成分に分けて:

$$\mathbf{t} = \eta\,\mathbf{d} + (\eta\cos\theta_i - \cos\theta_t)\,\mathbf{n}$$

### 全反射 (Total Internal Reflection)

$\cos^2\theta_t < 0$ となる場合、つまり:

$$\eta^2(1 - \cos^2\theta_i) > 1$$

のとき、屈折レイは存在せず**全反射**が起きます。これは $n_i > n_t$（密な媒質から疎な媒質へ出るとき）で入射角が大きい場合に発生します。水中からの浅い角度やダイヤモンドの内部反射がこれにあたります。

全反射の臨界角 $\theta_c$ は:

$$\sin\theta_c = \frac{n_t}{n_i}$$

実装では `cos2_t < 0` のチェックを入れて、全反射時は屈折レイを生成せず反射のみにします。

<!-- viz: ch06_diagrams mode=refraction -->

---

## 6.5 フレネル効果

現実の境界面では、光の一部が反射し、残りが透過します。その比率を決めるのが**フレネル方程式**です。

正確なフレネル方程式は偏光を考慮した複雑な式ですが、CG では**Schlick 近似**がほぼ標準的に使われます:

$$F(\theta_i) = F_0 + (1 - F_0)(1 - \cos\theta_i)^5$$

$$F_0 = \left(\frac{n_i - n_t}{n_i + n_t}\right)^2$$

- 正面入射 ($\theta_i = 0$) では $F = F_0$（ガラスなら約 4%）
- 浅い角度 ($\theta_i \to 90°$) では $F \to 1$（ほぼ完全鏡面反射）

この「斜めから見ると鏡になる」現象は日常でもよく見られます — 水面や車のボンネット、窓ガラスなど。Whitted レイトレーサでは、反射レイの寄与に $F$ を、屈折レイの寄与に $1 - F$ を掛けることでエネルギー保存を近似的に実現します。

<!-- viz: ch06_diagrams mode=fresnel -->

---

## 6.6 影レイ — 遮蔽を調べる

ヒット点 $\mathbf{p}$ から各光源 $\mathbf{L}$ に向けてレイを飛ばし、**途中に何もなければ**光が届いていると判断します:

```python
def in_shadow(p, light, scene):
    direction = normalize(light.position - p)
    distance = length(light.position - p)
    shadow_ray = Ray(p + eps * n, direction)
    hit, t = closest_hit(shadow_ray, scene)
    return hit is not None and t < distance
```

### self-intersection 問題

ヒット点からレイを飛ばすと、同じ三角形に**自分自身**が当たってしまうことがあります。浮動小数点の丸め誤差でヒット点がほんのわずか表面の内側にあるとき、新しいレイが $t \approx 0$ で自己交差するのです。結果としては「光源に行けない」と判定され、画面全体が真っ黒になります。

回避策は単純で、発射点を法線方向に**わずかにオフセット**します:

$$\mathbf{o}_\text{new} = \mathbf{p} + \epsilon \mathbf{n}, \quad \epsilon \approx 10^{-3}$$

あるいは、$t > \epsilon$ を交差判定の条件に入れます（第 4 章でも触れました）。この 2 つを組み合わせるのが鉄板です。

---

## 6.7 shade 関数 — 直接光の計算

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

`cos_theta` の部分が第 1 章で予告した**ランバート反射**です。法線と光の方向の内積で明るさが決まる、という関係。背面 (`cos_theta < 0`) は `max(0, ...)` でクランプします。光がそこに届いていないので真っ暗が正解です。

シェーディングモデルの奥深い話は第 8 章で詳しく扱います。ここでは「影 + Lambert」という最小構成に留めます。

---

## 6.8 再帰深度の制限戦略

鏡やガラスがシーンにあると、レイが何度も反射・屈折を繰り返します。制限なしでは無限ループになるため、深度制限が必要です。

### 方法 1: 固定深度制限

最も単純で、`depth` をカウンタにして毎回デクリメント:

```python
if depth == 0:
    return BLACK
```

典型的には `depth = 4〜8` 程度。ほとんどのシーンでは 4 回程度の反射で十分暗くなります。

### 方法 2: エネルギーベースの打ち切り

累積反射率（throughput）が閾値を下回ったら停止:

```python
if throughput < 0.01:
    return BLACK
```

フレネルと材質の反射率の掛け算で throughput は急速に減衰するため、効率的です。

### 方法 3: Russian roulette

次章のモンテカルロ法で詳しく扱いますが、確率的にレイを打ち切る手法です。throughput に応じた確率 $q$ で打ち切り、生き残ったレイは $1/(1-q)$ 倍して補正します。バイアスのない推定を保てるため、パストレーシングでは標準的な手法です。Whitted レイトレーサでは通常、方法 1 または 2 で十分です。

---

## 6.9 全体の流れ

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
    Shade --> Refr[refract_ray]
    Refl --> Recurse1[trace 反射, depth-1]
    Refr --> Recurse2[trace 屈折, depth-1]
    Recurse1 --> Fresnel["混合: F*反射 + (1-F)*屈折 + 直接光"]
    Recurse2 --> Fresnel
    Fresnel --> ReturnC[返す: 色]
```

<!-- viz: ch06_diagrams mode=recursion_depth -->

---

## 6.10 実装への対応

| 概念 | ファイル | 関数 |
|------|---------|------|
| 球オブジェクト | `chapters/06_ray_tracing/pytorch/whitted.py` | `SphereObj` |
| 点光源 | 同上 | `PointLight` |
| 最近ヒット | 同上 | `closest_hit` |
| シェード + 影 | 同上 | `shade_at_hit` |
| 反射レイ | 同上 | `reflect_ray` |
| 屈折レイ | 同上 | `refract_ray` |
| フレネル計算 | 同上 | `fresnel_schlick` |
| 再帰トレース | 同上 | `trace` |
| 画像生成 | 同上 | `render` |

### 動作確認

```bash
uv run python chapters/06_ray_tracing/pytorch/demo.py
```

`outputs/whitted.png` に 4 つの球（3 色 + 地面）のシーンが出力されます。反射する球には他の球の像が映り、地面には影が落ちているはずです。ガラス球があれば背景が屈折して歪んで見えます。これが出れば Whitted の全要素が動いている証拠です。

---

## 6.11 つまずきポイント

| # | つまずきポイント | 症状 | 対策 |
|---|-----------------|------|------|
| 1 | **self-intersection** | 画面が真っ黒、または影がべったり | ヒット点から飛ばす全てのレイは `eps` 分だけオフセットする |
| 2 | **反射方向の符号** | 反射像が裏返る、消える | $\mathbf{r} = \mathbf{d} - 2(\mathbf{d}\cdot\mathbf{n})\mathbf{n}$ で $\mathbf{d}$ は入射方向、$\mathbf{n}$ は外向き法線 |
| 3 | **屈折レイの法線反転忘れ** | ガラス球の内側から出るとき結果がおかしい | 裏面ヒット時は法線を反転し、$\eta = n_t/n_i$ に切り替える |
| 4 | **全反射チェック漏れ** | `sqrt` に負の値が入り NaN | `cos2_t < 0` なら屈折レイを生成しない |
| 5 | **再帰深度制限なし** | スタックオーバーフロー | `depth == 0` のチェックを最初に入れる |
| 6 | **反射率の初期値** | 色の混合が意味不明 | マテリアルに `reflectivity` を持たせる。デフォルト 0（完全拡散）推奨 |
| 7 | **影判定の距離チェック** | 光源の向こうの物体で影になる | `t < distance_to_light` を条件に入れる |
| 8 | **フレネルの $\cos\theta$ に負の値** | 透明体の色が爆発 | $\cos\theta = |\mathbf{d}\cdot\mathbf{n}|$ で絶対値を取る |

---

## 6.12 演習

### 基礎

1. **反射方向の検算**: $\mathbf{d} = (1, -1, 0)/\sqrt{2}$、$\mathbf{n} = (0, 1, 0)$ のとき、反射方向が $(1, 1, 0)/\sqrt{2}$ になることを手計算で確認する。さらに $\mathbf{d} = (0, -1, 1)/\sqrt{2}$ の場合も計算せよ。

2. **Snell の法則の検算**: 空気 ($n=1.0$) からガラス ($n=1.5$) に $\theta_i = 30°$ で入射するとき、$\theta_t$ を求めよ。逆にガラスから空気に同じ角度で出る場合は?

3. **depth による違い**: `depth = 1, 2, 3` で出力を比べる。1 なら反射なし、2 なら 1 回反射、のような階段状の差が出るはず。

### 応用

4. **全反射の臨界角**: ガラス ($n=1.5$) から空気 ($n=1.0$) に出るときの臨界角 $\theta_c$ を求めよ。ダイヤモンド ($n=2.42$) ではどうなるか。臨界角が小さいほど「内部に閉じ込められやすい」ことを説明せよ。

5. **フレネルの効果**: Schlick 近似で、ガラス ($F_0 \approx 0.04$) の $\theta_i = 0°, 30°, 60°, 80°, 89°$ での反射率 $F$ を計算し、グラフにプロットせよ。角度が浅くなると急激に反射率が上がることを確認する。

6. **影の有無の比較**: `in_shadow` 判定をスキップした場合と正しく判定した場合で、地面の陰影がどう変わるかを見る。影がなくても立体感はどこから来ているかを考察せよ。

### 発展

7. **屈折レイトレーサの実装**: ガラス球を追加して、背景が球を通して歪んで見えるシーンを描画せよ。フレネルを考慮し、反射と屈折の寄与を正しく混合すること。全反射が起きるケースも確認せよ。

---

## 次章へ

Whitted はシンプルですが、大域照明（光が何度も拡散反射する効果）や**柔らかい影**、**ぼやけた反射**を扱えません。これらを自然に扱うには、レイの方向を**確率的に**サンプリングする必要があります。次章はモンテカルロレンダリングの世界に入ります。

→ [第 7 章 モンテカルロレンダリング](07_monte_carlo.md)
