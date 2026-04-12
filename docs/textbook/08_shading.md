# 第8章 シェーディングと反射モデル — BRDF の世界

> **この章のゴール**
> - BRDF(双方向反射分布関数)が入出射方向の 2 変数関数であることを理解する。
> - Lambert、Blinn-Phong、Cook-Torrance(GGX)の 3 モデルの違いを説明できる。
> - マイクロファセット理論の 3 要素(D, G, F)の役割を語れる。

前章では BRDF を「何らかの関数」として扱ってきました。本章ではその中身に踏み込みます。面がどうやって光を跳ね返すかを数式化したものが**反射モデル**で、CG の絵のリアルさはほぼこれで決まります。

---

## 8.1 BRDF とは何か

**BRDF** (Bidirectional Reflectance Distribution Function、双方向反射分布関数)は、ある点 $\mathbf{x}$ における反射の振る舞いを表す関数です:

$$f_r(\omega_i, \omega_o)$$

- $\omega_i$: 入射方向(光源から面に向かう向きの逆、つまり面から光源へ)
- $\omega_o$: 出射方向(面からカメラへ)

返す値は「入射から来た単位ラディアンス$\omega_i$ のうち、どれくらいの割合が $\omega_o$ に出ていくか」を表す密度です。単位は $1/\text{sr}$(ステラジアンの逆数)。

BRDF が満たすべき物理的な性質:

1. **非負性**: $f_r \ge 0$(負の光は存在しない)
2. **ヘルムホルツの相反性**: $f_r(\omega_i, \omega_o) = f_r(\omega_o, \omega_i)$(入射と出射を入れ替えても同じ)
3. **エネルギー保存**: $\int_\Omega f_r(\omega_i, \omega_o) (\mathbf{n}\cdot\omega_o) d\omega_o \le 1$(反射する光は入ってくる光を超えない)

---

## 8.2 Lambert 反射 — 完全拡散の理想

最も単純な BRDF は、定数です:

$$f_\text{Lambert}(\omega_i, \omega_o) = \frac{\rho}{\pi}$$

$\rho$ はアルベド(反射率、色)で $[0, 1]$ の値。定数ということは、**出射方向に関係なくどの方向にも同じ強さで反射する**という意味で、理想的な拡散反射を表します。紙、つや消しペンキ、布などのモデル化に使われます。

### なぜ $\pi$ で割るのか?

エネルギー保存を確認してみましょう。入射光が法線方向に強度 1 で入るとき、全半球への出射の合計は:

$$\int_\Omega \frac{\rho}{\pi} \cos\theta\, d\omega = \frac{\rho}{\pi} \int_0^{2\pi}\int_0^{\pi/2} \cos\theta \sin\theta\,d\theta\,d\phi = \frac{\rho}{\pi} \cdot \pi = \rho$$

ぴったり $\rho$ になります。アルベド 1 なら入射を全部反射、0.5 なら半分、という直感通り。$\pi$ で割る正規化はエネルギー保存のための調整です。

---

## 8.3 Phong と Blinn-Phong — 鏡面ハイライトの近似

Lambert は拡散しかできないので、プラスチックや磨かれた金属の**鏡面ハイライト**を表せません。最初期の解法が 1975 年の Phong モデル:

$$f_\text{Phong}(\omega_i, \omega_o) = k_d\frac{\rho}{\pi} + k_s\frac{(\mathbf{r}\cdot\omega_o)^n}{\text{正規化}}$$

$\mathbf{r}$ は入射方向の反射方向、$n$ は「尖り具合」の指数。$n$ が大きいほど鋭いハイライトになります。

Blinn による改良版は、反射方向 $\mathbf{r}$ の代わりに**ハーフベクトル** $\mathbf{h} = \widehat{\omega_i + \omega_o}$ を使います:

$$f_\text{Blinn}(\omega_i, \omega_o) = k_d\frac{\rho}{\pi} + k_s(\mathbf{n}\cdot\mathbf{h})^n$$

ハーフベクトルは「入射と出射の二等分線方向」で、この向きが表面法線と一致するほどハイライトが強くなります。このハーフベクトルの考え方は Cook-Torrance でも使われ、現代の PBR に引き継がれています。

### Phong の限界

Phong / Blinn-Phong は**経験則**のモデルで、エネルギー保存や相反性を厳密には満たしません。リアルタイムゲームで長年使われてきましたが、2010 年代以降は物理ベースの Cook-Torrance に置き換わっています。

---

## 8.4 マイクロファセット理論 — 表面を無数の小さな鏡の集まりと見る

現代の PBR の基本思想はこうです:

> 「肉眼では滑らかに見える面でも、顕微鏡レベルでは無数の小さな平面(ファセット)が並んでいる。各ファセットは完全な鏡で反射する。表面の**粗さ**は、ファセットの法線分布で決まる。」

```mermaid
flowchart LR
    Smooth[滑らかな面] -->|顕微鏡| Facets[無数の小さな鏡]
    Facets --> Stats[法線分布 D]
    Facets --> Shadow[相互遮蔽 G]
    Facets --> Fresnel[エッジ反射 F]
```

入射光 $\omega_i$ を $\omega_o$ に反射させられるのは、法線がハーフベクトル $\mathbf{h}$ に一致するファセットだけです。それがどれくらい存在するかを統計的に扱うのが**マイクロファセット BRDF**で、Cook-Torrance モデルは次の形をしています:

$$f_r(\omega_i, \omega_o) = \frac{D(\mathbf{h})\,G(\omega_i, \omega_o)\,F(\omega_i, \mathbf{h})}{4(\mathbf{n}\cdot\omega_i)(\mathbf{n}\cdot\omega_o)}$$

3 つの関数 $D$, $G$, $F$ がそれぞれ異なる物理現象を表します。

---

## 8.5 法線分布関数 $D$ — GGX

$D(\mathbf{h})$ は、ファセット法線がハーフベクトル $\mathbf{h}$ に揃っている確率密度です。**粗さ** $\alpha$ (0 が鏡、1 がつや消し)で形を制御します。現代の標準は **GGX** (Trowbridge-Reitz):

$$D_\text{GGX}(\mathbf{h}) = \frac{\alpha^2}{\pi((\mathbf{n}\cdot\mathbf{h})^2(\alpha^2 - 1) + 1)^2}$$

GGX は裾野が長い分布で、ハイライトのまわりにゆっくり減衰する光の広がりを表現できます。以前使われていた Beckmann に比べて現実の観測に近い、というのが採用の理由です。

> **$\alpha$ の定義**: 実装では通常 $\alpha = \text{roughness}^2$ と取るのが慣習です。これは ユーザが roughness を線形に動かしたときの見かけの変化を滑らかにするためです。

---

## 8.6 幾何減衰項 $G$ — Smith モデル

$G$ は**ファセットの相互遮蔽**を表します。粗い面では、ある方向から入る光が手前のマイクロ凸凹に遮られたり、反射した光が別の凸凹に遮られたりします。この確率補正が $G$ です。

Smith 近似では、入射側と出射側を独立と仮定して:

$$G(\omega_i, \omega_o) = G_1(\omega_i)\,G_1(\omega_o)$$

各 $G_1$ は GGX と整合した形で:

$$G_1(\omega) = \frac{2(\mathbf{n}\cdot\omega)}{(\mathbf{n}\cdot\omega) + \sqrt{\alpha^2 + (1 - \alpha^2)(\mathbf{n}\cdot\omega)^2}}$$

粗さ $\alpha$ が大きく、角度が浅い(端の方向)ほど $G$ が小さくなり、エッジが暗くなります。

---

## 8.7 フレネル項 $F$ — 斜めから見ると鏡になる

$F$ は**入射角に応じて反射率が変わる**現象です。水面を真上から見ると透明で底が見えますが、浅い角度から見ると空を映す鏡になる、あの現象。

Schlick 近似:

$$F_\text{Schlick}(\omega_i, \mathbf{h}) = F_0 + (1 - F_0)(1 - (\omega_i\cdot\mathbf{h}))^5$$

$F_0$ は**正面から見たときの反射率**で、材質ごとに決まっています:

| 材質 | $F_0$ |
|------|------|
| 水 | 0.02 |
| プラスチック | 0.04 |
| ガラス | 0.04 |
| 金属(銅) | (0.95, 0.64, 0.54) |
| 金属(金) | (1.00, 0.71, 0.29) |

**金属は $F_0$ が色付き**、非金属は $F_0$ が灰色、というのが大きな違いです。これを表す 1 ビットのパラメータが `metallic` で、PBR の UI では metallic と roughness の 2 スライダがお馴染みです。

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

拡散と鏡面の比率はフレネルで自動的にバランスします:鏡面成分が強いほど拡散成分は減る、というエネルギー保存が自然に実現されます。

---

## 8.9 実装への対応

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

`outputs/pbr_grid.png` に 6 パターン(非金属 3 種 × 粗さ、金属 3 種 × 粗さ)の球が並びます。粗さが上がるにつれてハイライトが広がる、金属は色付きの反射になる、といった違いを見てください。

---

## 8.10 つまずきポイント

1. **metallic = 1 の扱い**: $F_0$ が albedo になり、拡散成分がゼロになる(金属は拡散しない)。
2. **roughness = 0 の数値不安定**: GGX の分母が爆発するので、$\alpha$ に下限 $10^{-4}$ 程度を付ける。
3. **`dot(n, l) < 0` の扱い**: 裏面から光が当たるケース。クランプしないと負の BRDF が返ってくる。
4. **ラディアンスと放射照度の混同**: BRDF の単位は $1/\text{sr}$。積分の $\cos\theta$ を忘れないこと(これは BRDF の外側、レンダリング方程式側)。
5. **ガンマ空間での計算**: BRDF は**リニア空間**で計算する。sRGB 値をそのまま突っ込むと間違った結果になる。

---

## 8.11 演習

1. **Lambert の確認**: 法線と光の内積がそのまま明度になることを単純な 1 光源シーンで確認する。
2. **roughness の効果**: 同じ非金属の球を roughness $= 0.1, 0.3, 0.6, 0.9$ でレンダリングし、ハイライトの広がりの違いを観察する。
3. **metallic の境界**: metallic を 0, 0.25, 0.5, 0.75, 1 で変化させ、灰色ベース色の球がどう金属化していくかを見る。

---

## 次章へ

本章は「面がどう光を反射するか」でした。次章は**その光はどこから来るのか** — 光源モデルと環境光、大域照明の話に進みます。点光源、平行光、面光源、IBL(環境マップベース照明)といった実践的なパターンを扱います。

→ 第 9 章 ライティングと大域照明
