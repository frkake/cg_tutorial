# 第8章 シェーディングと反射モデル — BRDF の世界

> **この章のゴール**
> - BRDF（双方向反射分布関数）が入出射方向の 2 変数関数であることを理解する。
> - Lambert のエネルギー保存を自分で導出できる。
> - Lambert、Blinn-Phong、Cook-Torrance（GGX）の 3 モデルの違いを説明できる。
> - マイクロファセット理論の 3 要素（D, G, F）の役割と Cook-Torrance の分母の由来を語れる。
> - GGX と Beckmann の特性差、実用的な材質パラメータを使ってシーンを設計できる。
>
> **前提知識**: 第7章 (モンテカルロレンダリング)、積分の基礎
>
> **所要時間の目安**: 5〜7 時間（演習込み）

前章では BRDF を「何らかの関数」として扱ってきました。本章ではその中身に踏み込みます。面がどうやって光を跳ね返すかを数式化したものが**反射モデル**で、CG の絵のリアルさはほぼこれで決まります。

### 歴史的背景

反射モデルの歴史は 1970 年代に遡ります。1975 年の Phong による経験的ハイライトモデル、1977 年の Blinn による改良、1982 年の Cook-Torrance によるマイクロファセットベースの物理モデル。その後 2007 年に Walter らが GGX 分布を提案し、2012 年の Disney BRDF (Burley) で「roughness と metallic の 2 パラメータ」という直感的な UI が確立されました。現在のゲームエンジン（Unreal Engine、Unity）や映画 VFX はすべてこの流れの上にあります。

---

## 8.1 BRDF とは何か

**BRDF** (Bidirectional Reflectance Distribution Function、双方向反射分布関数) は、ある点 $\mathbf{x}$ における反射の振る舞いを表す関数です:

$$f_r(\omega_i, \omega_o)$$

- $\omega_i$: 入射方向（光源から面に向かう向きの逆、つまり面から光源へ）
- $\omega_o$: 出射方向（面からカメラへ）

返す値は「入射方向 $\omega_i$ のうち、どれくらいの割合が $\omega_o$ に出ていくか」を表す密度です。単位は $1/\text{sr}$（ステラジアンの逆数）。

BRDF が満たすべき物理的な性質:

1. **非負性**: $f_r \ge 0$（負の光は存在しない）
2. **ヘルムホルツの相反性**: $f_r(\omega_i, \omega_o) = f_r(\omega_o, \omega_i)$（入射と出射を入れ替えても同じ）
3. **エネルギー保存**: $\int_\Omega f_r(\omega_i, \omega_o)\,(\mathbf{n}\cdot\omega_o)\,d\omega_o \le 1$（反射する光は入ってくる光を超えない）

![BRDF ローブ比較: Lambert (半球状), Phong (細長い), GGX (裾が広い)](figures/ch08/brdf_lobe_comparison.png)

---

## 8.2 Lambert 反射 — 完全拡散の理想

最も単純な BRDF は、定数です:

$$f_\text{Lambert}(\omega_i, \omega_o) = \frac{\rho}{\pi}$$

$\rho$ はアルベド（反射率、色）で $[0, 1]$ の値。定数ということは、**出射方向に関係なくどの方向にも同じ強さで反射する**という意味で、理想的な拡散反射を表します。紙、つや消しペンキ、布などのモデル化に使われます。

### エネルギー保存の証明

なぜ $\pi$ で割るのか、エネルギー保存の条件から導出します。任意の入射方向に対して、全半球への出射の合計が 1 以下でなければなりません:

$$\int_\Omega f_r\,(\mathbf{n}\cdot\omega_o)\,d\omega_o \le 1$$

Lambert BRDF を代入して、半球を球面座標 $(\theta, \phi)$ で積分します:

$$\int_\Omega \frac{\rho}{\pi}\,\cos\theta\,d\omega = \frac{\rho}{\pi}\int_0^{2\pi}\int_0^{\pi/2}\cos\theta\,\sin\theta\,d\theta\,d\phi$$

$\phi$ 積分:

$$\int_0^{2\pi} d\phi = 2\pi$$

$\theta$ 積分（$u = \cos\theta$, $du = -\sin\theta\,d\theta$ と置換）:

$$\int_0^{\pi/2}\cos\theta\sin\theta\,d\theta = \int_1^0 u\,(-du) = \int_0^1 u\,du = \frac{1}{2}$$

合わせると:

$$\frac{\rho}{\pi} \cdot 2\pi \cdot \frac{1}{2} = \rho$$

$\rho \le 1$ なのでエネルギー保存が成立します。$\rho = 1$ でちょうど全エネルギーを反射。つまり **$\pi$ で割る正規化はエネルギー保存のための必然的な帰結**であり、天下り的に入れているのではありません。

<!-- viz: ch08_diagrams mode=phong_vs_blinn -->

---

## 8.3 Phong と Blinn-Phong — 鏡面ハイライトの近似

Lambert は拡散しかできないので、プラスチックや磨かれた金属の**鏡面ハイライト**を表せません。最初期の解法が 1975 年の Phong モデル:

$$f_\text{Phong}(\omega_i, \omega_o) = k_d\frac{\rho}{\pi} + k_s\frac{(n+2)}{2\pi}(\mathbf{r}\cdot\omega_o)^n$$

$\mathbf{r}$ は入射方向の反射方向、$n$ は「尖り具合」の指数。$n$ が大きいほど鋭いハイライトになります。$(n+2)/(2\pi)$ は正規化係数で、これを付けるとエネルギー保存に近づきます（正確には満たしませんが）。

Blinn による改良版は、反射方向 $\mathbf{r}$ の代わりに**ハーフベクトル** $\mathbf{h} = \widehat{\omega_i + \omega_o}$ を使います:

$$f_\text{Blinn}(\omega_i, \omega_o) = k_d\frac{\rho}{\pi} + k_s\frac{(n+2)}{2\pi}(\mathbf{n}\cdot\mathbf{h})^n$$

ハーフベクトルは「入射と出射の二等分線方向」で、この向きが表面法線と一致するほどハイライトが強くなります。このハーフベクトルの考え方は Cook-Torrance でも使われ、現代の PBR に引き継がれています。

### Phong の限界

Phong / Blinn-Phong は**経験則**のモデルで、エネルギー保存や相反性を厳密には満たしません。リアルタイムゲームで長年使われてきましたが、2010 年代以降は物理ベースの Cook-Torrance に置き換わっています。ただし計算コストが低いため、モバイルや LOD の遠距離オブジェクトでは今も使われることがあります。

---

## 8.4 マイクロファセット理論 — 表面を無数の小さな鏡の集まりと見る

現代の PBR の基本思想はこうです:

> 「肉眼では滑らかに見える面でも、顕微鏡レベルでは無数の小さな平面（ファセット）が並んでいる。各ファセットは完全な鏡で反射する。表面の**粗さ**は、ファセットの法線分布で決まる。」

```mermaid
flowchart LR
    Smooth[滑らかな面] -->|顕微鏡| Facets[無数の小さな鏡]
    Facets --> Stats[法線分布 D]
    Facets --> Shadow[相互遮蔽 G]
    Facets --> Fresnel[エッジ反射 F]
```

入射光 $\omega_i$ を $\omega_o$ に反射させられるのは、法線がハーフベクトル $\mathbf{h}$ に一致するファセットだけです。それがどれくらい存在するかを統計的に扱うのが**マイクロファセット BRDF**で、Cook-Torrance モデルは次の形をしています:

$$f_r(\omega_i, \omega_o) = \frac{D(\mathbf{h})\,G(\omega_i, \omega_o)\,F(\omega_i, \mathbf{h})}{4\,(\mathbf{n}\cdot\omega_i)\,(\mathbf{n}\cdot\omega_o)}$$

### 分母 $4(\mathbf{n}\cdot\omega_i)(\mathbf{n}\cdot\omega_o)$ の導出

この分母は天下り的に置かれているわけではなく、マイクロファセット理論から導出されます。

マイクロファセットの鏡面反射を巨視的な BRDF に変換するとき、2 つの座標変換のヤコビアンが必要です:

1. **ファセット法線 $\mathbf{m}$ からハーフベクトル $\mathbf{h}$ への変換**: ファセットが法線 $\mathbf{m} = \mathbf{h}$ を持つものだけが $\omega_i \to \omega_o$ の反射に寄与する

2. **立体角の変換**: ファセット法線の分布 $D(\mathbf{h})$ はファセット法線の立体角で定義されているが、BRDF は出射方向 $\omega_o$ の立体角で定義されている。この変換のヤコビアンが:

$$\frac{d\omega_h}{d\omega_o} = \frac{1}{4(\omega_o \cdot \mathbf{h})}$$

3. **射影面積の補正**: 巨視的な面の面積に対するファセットの射影面積の比率として $(\mathbf{n}\cdot\omega_i)$ と $(\mathbf{n}\cdot\omega_o)$ が分母に入る

これらを合わせると分母 $4(\mathbf{n}\cdot\omega_i)(\mathbf{n}\cdot\omega_o)$ が自然に現れます。$D$, $G$, $F$ の 3 項はそれぞれ「法線が合うファセットの割合」「遮蔽されないファセットの割合」「フレネル反射率」を表し、分母はそれらを正しい単位（$1/\text{sr}$）の BRDF に変換するための幾何的な補正項です。

<!-- viz: brdf_lobe -->

---

## 8.5 法線分布関数 $D$ — GGX vs Beckmann

$D(\mathbf{h})$ は、ファセット法線がハーフベクトル $\mathbf{h}$ に揃っている確率密度です。**粗さ** $\alpha$（0 が鏡、1 がつや消し）で形を制御します。

### GGX (Trowbridge-Reitz)

現代の標準:

$$D_\text{GGX}(\mathbf{h}) = \frac{\alpha^2}{\pi\bigl((\mathbf{n}\cdot\mathbf{h})^2(\alpha^2 - 1) + 1\bigr)^2}$$

### Beckmann

GGX 以前の標準:

$$D_\text{Beckmann}(\mathbf{h}) = \frac{1}{\pi\alpha^2(\mathbf{n}\cdot\mathbf{h})^4}\exp\!\left(\frac{(\mathbf{n}\cdot\mathbf{h})^2 - 1}{\alpha^2(\mathbf{n}\cdot\mathbf{h})^2}\right)$$

### 両者の比較

| 特性 | GGX | Beckmann |
|------|-----|----------|
| 裾野 (tail) | **長い** — ゆっくり減衰 | 短い — 指数的に急減衰 |
| ハイライトの見た目 | ピーク周囲にぼんやりした光の広がり | シャープに切れる |
| 現実との一致 | 多くの実測データに近い | プラスチックなど一部に適合 |
| 採用状況 | **業界標準** (Unreal, Unity, Disney) | 研究目的やレガシー |
| 計算コスト | ほぼ同等 | ほぼ同等（exp がやや重い） |

GGX の「長い裾」は、ハイライトの外側にかすかな光の広がり（グレア感）を生み、これが現実の金属やプラスチックの反射に非常に近いことがわかっています。この特性が GGX が業界標準となった最大の理由です。

> **$\alpha$ の定義**: 実装では通常 $\alpha = \text{roughness}^2$ と取るのが慣習です。これはユーザが roughness を線形に動かしたときの見かけの変化を知覚的に滑らかにするためです。

<!-- viz: ch08_diagrams mode=ggx_ndf -->

---

## 8.6 幾何減衰項 $G$ — Smith モデル

$G$ は**ファセットの相互遮蔽**を表します。粗い面では、ある方向から入る光が手前のマイクロ凸凹に遮られたり（shadowing）、反射した光が別の凸凹に遮られたり（masking）します。この確率補正が $G$ です。

Smith 近似では、入射側と出射側を独立と仮定して:

$$G(\omega_i, \omega_o) = G_1(\omega_i)\,G_1(\omega_o)$$

各 $G_1$ は GGX と整合した形で:

$$G_1(\omega) = \frac{2(\mathbf{n}\cdot\omega)}{(\mathbf{n}\cdot\omega) + \sqrt{\alpha^2 + (1 - \alpha^2)(\mathbf{n}\cdot\omega)^2}}$$

粗さ $\alpha$ が大きく、角度が浅い（端の方向）ほど $G$ が小さくなり、エッジが暗くなります。

### $G$ の直感的な理解

- $\alpha = 0$（完全鏡面）: $G = 1$（遮蔽なし）
- $\alpha$ が大きい + 浅い角度: $G \ll 1$（凸凹に遮られて光が届かない/出ていかない）
- $G$ がないと grazing angle（端）で BRDF が発散し、リム部分が異常に明るくなる

<!-- viz: ch08_diagrams mode=smith_g -->

---

## 8.7 フレネル項 $F$ — 斜めから見ると鏡になる

$F$ は**入射角に応じて反射率が変わる**現象です。水面を真上から見ると透明で底が見えますが、浅い角度から見ると空を映す鏡になる、あの現象。

### 正確なフレネル方程式

偏光を考慮した正確なフレネル方程式は、s 偏光と p 偏光それぞれについて:

$$R_s = \left(\frac{n_i\cos\theta_i - n_t\cos\theta_t}{n_i\cos\theta_i + n_t\cos\theta_t}\right)^2, \quad R_p = \left(\frac{n_t\cos\theta_i - n_i\cos\theta_t}{n_t\cos\theta_i + n_i\cos\theta_t}\right)^2$$

無偏光の場合は $F = (R_s + R_p) / 2$ です。これは正確ですが計算コストが高く、CG ではほとんどの場合 Schlick 近似で十分です。

### Schlick 近似

$$F_\text{Schlick}(\omega_i, \mathbf{h}) = F_0 + (1 - F_0)(1 - (\omega_i\cdot\mathbf{h}))^5$$

$F_0$ は**正面から見たときの反射率**で、屈折率から計算できます:

$$F_0 = \left(\frac{n_i - n_t}{n_i + n_t}\right)^2$$

Schlick 近似は $(1 - \cos\theta)^5$ のべき乗で実際のフレネル曲線を近似しています。指数 5 は経験的なフィッティングですが、ほとんどの材質で正確なフレネル方程式との誤差は数%以内に収まります。

![フレネル曲線: 入射角に対する反射率の変化。非金属は低い F0 から始まり 90 度で 1 に近づく](figures/ch08/fresnel_curve.png)

### 実用的な材質パラメータ表

| 材質 | $F_0$ (RGB) | roughness 目安 | metallic |
|------|-------------|---------------|----------|
| 水 | (0.02, 0.02, 0.02) | 0.0〜0.1 | 0 |
| プラスチック (白) | (0.04, 0.04, 0.04) | 0.3〜0.6 | 0 |
| ガラス | (0.04, 0.04, 0.04) | 0.0〜0.05 | 0 |
| ゴム | (0.04, 0.04, 0.04) | 0.7〜1.0 | 0 |
| 木材 (ニス塗り) | (0.04, 0.04, 0.04) | 0.3〜0.5 | 0 |
| 肌 | (0.028, 0.028, 0.028) | 0.3〜0.5 | 0 |
| 鉄 | (0.56, 0.57, 0.58) | 0.2〜0.8 | 1 |
| 銅 | (0.95, 0.64, 0.54) | 0.2〜0.5 | 1 |
| 金 | (1.00, 0.71, 0.29) | 0.1〜0.4 | 1 |
| 銀 | (0.97, 0.96, 0.91) | 0.1〜0.3 | 1 |
| アルミニウム | (0.91, 0.92, 0.92) | 0.2〜0.5 | 1 |
| チタン | (0.54, 0.50, 0.47) | 0.3〜0.6 | 1 |

**金属は $F_0$ が色付き**、非金属は $F_0$ がほぼ灰色 (0.04 付近)、というのが大きな違いです。これを表す 1 ビットのパラメータが `metallic` で、PBR の UI では metallic と roughness の 2 スライダがお馴染みです。

> **実用 Tips**: ほとんどの非金属の $F_0$ は 0.02〜0.05 の範囲に収まります。宝石（ダイヤモンド $F_0 \approx 0.17$）は例外です。金属の $F_0$ 値は実測データベース（Filament プロジェクトなど）から入手できます。

---

## 8.8 コード上の組み立て

```python
def cook_torrance(n, l, v, albedo, roughness, metallic):
    h = normalize(l + v)
    alpha = roughness ** 2
    
    # F0: 非金属は (0.04, 0.04, 0.04)、金属は albedo
    F0 = mix(vec3(0.04), albedo, metallic)
    
    D = ndf_ggx(n, h, alpha)
    G = g_smith_ggx(n, l, v, alpha)
    F = fresnel_schlick(v, h, F0)
    
    denom = 4 * max(dot(n, l), 0) * max(dot(n, v), 0) + 1e-4
    specular = D * G * F / denom
    
    # 拡散はフレネルで残った分だけ
    kd = (1 - F) * (1 - metallic)
    diffuse = kd * albedo / pi
    
    return diffuse + specular
```

### エネルギー保存の仕組み

この組み立てでは、フレネル $F$ が拡散と鏡面のバランスを自動的に取ります:

- $F$ が大きい（浅い角度 or 金属）→ 鏡面成分が支配的、拡散は `(1 - F)` で減少
- $F$ が小さい（正面入射、非金属）→ 拡散成分が支配的

さらに `metallic = 1` のとき `kd = 0` となり、金属の拡散反射がゼロになるのも物理的に正しい挙動です（金属は自由電子が光を吸収するため拡散反射がない）。

ただし厳密なエネルギー保存は Cook-Torrance でも完全には保証されません。Kulla-Conty (2017) の手法で、マルチスキャタリング（ファセット間の多重反射）によるエネルギー損失を補正する方法が提案されています。

<!-- viz: ch08_diagrams mode=ct_decomposition -->

---

## 8.9 PBR ワークフローの 2 つの流派

実務では PBR マテリアルの指定方法に 2 つの流派があります:

### Metallic-Roughness ワークフロー

- パラメータ: `albedo` (base color), `metallic`, `roughness`
- `metallic = 0` なら非金属、`metallic = 1` なら金属
- **glTF 2.0 標準**。Unreal Engine、Unity、Blender で採用
- 本章で説明しているのはこちら

### Specular-Glossiness ワークフロー

- パラメータ: `diffuse`, `specular` (= $F_0$ 直指定), `glossiness` (= $1 - \text{roughness}$)
- より細かい制御が可能だが、物理的に不正なパラメータ（エネルギー > 1）を設定しやすい
- レガシーな PBR 実装で使われる

現在は Metallic-Roughness が業界主流です。アーティストにとって直感的で、物理的に不正なパラメータが出にくいのが利点です。

---

## 8.10 実装への対応

| 概念 | ファイル | 関数 |
|------|---------|------|
| Lambert | `chapters/08_shading/pytorch/brdf.py` | `lambert` |
| Fresnel Schlick | 同上 | `fresnel_schlick` |
| GGX NDF | 同上 | `ndf_ggx` |
| Smith G | 同上 | `g_smith_ggx` |
| Cook-Torrance 統合 | 同上 | `cook_torrance` |

### 動作確認

```bash
uv run python chapters/08_shading/pytorch/demo.py
```

`outputs/pbr_grid.png` に 6 パターン（非金属 3 種 x 粗さ、金属 3 種 x 粗さ）の球が並びます。粗さが上がるにつれてハイライトが広がる、金属は色付きの反射になる、といった違いを見てください。

---

## 8.11 つまずきポイント

| # | つまずきポイント | 症状 | 対策 |
|---|-----------------|------|------|
| 1 | **metallic = 1 で拡散が残る** | 金属がプラスチックのように見える | `kd = (1 - F) * (1 - metallic)` で metallic 時に kd = 0 |
| 2 | **roughness = 0 の数値不安定** | GGX の分母が爆発、NaN | $\alpha$ に下限 $10^{-4}$ を設定 |
| 3 | **`dot(n, l) < 0` の扱い** | 裏面から光が当たり負の BRDF | `max(0, dot(n, l))` でクランプ |
| 4 | **分母の $4 N_L \cdot N_V$ を忘れる** | 画像全体が異常に明るい | Cook-Torrance の分母は省略不可 |
| 5 | **ラディアンスと放射照度の混同** | BRDF の単位が合わない | BRDF は $1/\text{sr}$。$\cos\theta$ はレンダリング方程式側 |
| 6 | **ガンマ空間での計算** | 中間トーンが明るすぎる | BRDF は**リニア空間**で計算。sRGB 値を直接使わない |
| 7 | **$F_0$ を金属でも 0.04 にする** | 金属の色味が失われる | 金属の $F_0 = \text{albedo}$。`mix(0.04, albedo, metallic)` |
| 8 | **$\alpha$ と roughness の混同** | 粗さの変化が不自然 | $\alpha = \text{roughness}^2$ が慣習 |

---

## 8.12 演習

### 基礎

1. **Lambert の確認**: 法線と光の内積がそのまま明度になることを単純な 1 光源シーンで確認する。$\rho = 0.5$ のときの半球積分が 0.5 になることを数値積分で検証せよ。

2. **roughness の効果**: 同じ非金属の球を roughness $= 0.1, 0.3, 0.6, 0.9$ でレンダリングし、ハイライトの広がりの違いを観察する。

3. **metallic の境界**: metallic を 0, 0.25, 0.5, 0.75, 1 で変化させ、灰色ベース色の球がどう金属化していくかを見る。

### 応用

4. **GGX vs Beckmann**: 同じ roughness で GGX と Beckmann の $D(\theta_h)$ をプロットし、裾野の長さの違いを可視化せよ。$\alpha = 0.3$ で $\theta_h = 0° \sim 90°$ の範囲。

5. **Fresnel の可視化**: $F_0 = 0.04$（ガラス）と $F_0 = 0.95$（銅）で Schlick 近似をプロットせよ。非金属は角度依存が強く、金属はほぼ一定であることを確認する。

6. **エネルギー保存の検証**: Cook-Torrance BRDF を半球上で数値積分し、任意の入射角に対して $\int f_r \cos\theta\,d\omega \le 1$ を満たすことを roughness $= 0.1, 0.5, 0.9$ で確認せよ。

### 発展

7. **材質辞典の作成**: 上記の材質パラメータ表を使い、鉄、銅、金、プラスチック、ゴムの 5 材質を同一照明条件でレンダリングする球のグリッドを作成せよ。各材質の $F_0$, roughness, metallic を正しく設定し、見た目の違いを説明する短いキャプションを付けよ。

---

## 次章へ

本章は「面がどう光を反射するか」でした。次章は**その光はどこから来るのか** — 光源モデルと環境光、大域照明の話に進みます。点光源、平行光、面光源、IBL（環境マップベース照明）といった実践的なパターンを扱います。

→ [第 9 章 ライティングと大域照明](09_lighting.html)
