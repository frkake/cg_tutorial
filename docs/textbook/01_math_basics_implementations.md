# 第1章 数学基礎 — 実装ガイド

## この章の実装を読む前に

CG に必要な数学 (ベクトル演算・変換行列・クォータニオン) を 3 系統で実装しています。数学そのものは同じですが、フレームワークごとに「バッチ処理」「型システム」「API 設計」の思想が大きく異なります。この章でフレームワーク間の違いに慣れておくと、後の章のコードがスムーズに読めます。

---

## PyTorch 実装

### アプローチの特徴

PyTorch 版は **バッチ対応のテンソル演算** で書かれています。すべての関数が `(..., 3)` のような任意バッチ形状を受け取れるため、1 本のベクトルでも 1000 本のベクトルでも同じコードで処理できます。これは後の章でメッシュの全頂点を一括変換する際に威力を発揮します。

変換行列は **列ベクトル規約** (`M @ p`) で、左から行列を掛けます。`compose(T, R, S)` は `T @ R @ S` になり、右から順に適用されます。

### コードの読み方

1. **`vectors.py`** — 内積・外積・正規化・反射。最も基本的な演算が揃っている
2. **`transforms.py`** — 4×4 同次変換行列の構築と適用。`compose` で行列合成
3. **`quaternions.py`** — クォータニオンによる回転。`slerp` が応用的
4. **`demo.py`** — 単位キューブに 6 種の変換を適用して描画

### 注目ポイント

**バッチ対応の正規化** (`vectors.py`):

```python
def normalize(v: torch.Tensor, eps: float = EPS) -> torch.Tensor:
    n = length(v).clamp_min(eps).unsqueeze(-1)  # ゼロ除算防止
    return v / n
```

`length(v)` は `(...,)` を返すので、`unsqueeze(-1)` で `(..., 1)` にして割り算をブロードキャスト。この「次元を揃えてブロードキャスト」パターンは PyTorch コード全体を通じて頻出します。

**行列合成** (`transforms.py`):

```python
def compose(*mats: torch.Tensor) -> torch.Tensor:
    out = mats[0]
    for m in mats[1:]:
        out = out @ m        # 左から順に掛ける
    return out
```

`compose(T, R, S)` → `T @ R @ S`。ポイントに適用するときは右端の `S` が最初に効きます (Scale → Rotate → Translate の順)。

---

## Taichi 実装

### アプローチの特徴

Taichi 版は `vectors.py` のみの最小実装で、**`@ti.kernel` で正規化を並列実行する**ことに焦点を当てています。PyTorch 版のような豊富な関数群はありませんが、「GPU カーネルで数学演算を書くとはどういうことか」を体験できます。

### コードの読み方

**`vectors.py`** — `normalize_field` カーネルと `normalize_numpy` ラッパーの 2 関数だけ。

### 注目ポイント

**明示的なスカラーループ** (`vectors.py`):

```python
@ti.kernel
def normalize_field(v: ti.types.ndarray(dtype=ti.f32, ndim=2)):
    for i in range(v.shape[0]):          # 各ベクトルが 1 スレッド
        s = ti.sqrt(v[i, 0] ** 2 + v[i, 1] ** 2 + v[i, 2] ** 2) + 1e-8
        v[i, 0] /= s
        v[i, 1] /= s
        v[i, 2] /= s
```

PyTorch 版では `torch.linalg.norm` + ブロードキャスト除算の 2 行で書ける処理が、Taichi 版では要素を 1 つずつ取り出して計算しています。冗長に見えますが、GPU カーネルでは各スレッドが `v[i]` 1 本だけを処理するので、この書き方が自然です。

**in-place 更新**: PyTorch 版が新しいテンソルを返すのに対し、Taichi 版は入力配列を直接書き換えます。カーネル内では新しい配列の確保がコストになるため、in-place が基本です。

---

## PyTorch3D 実装

### アプローチの特徴

PyTorch3D 版は `transforms.py` のみで、**`Transform3d` オブジェクト**を使った宣言的な変換合成を示しています。行列を直接触る代わりに、`Translate()`, `Rotate()`, `Scale()` のオブジェクトを `.compose()` で連結します。

重要な違いとして、PyTorch3D は **行ベクトル規約** (`p @ M`) を採用しています。PyTorch 版の `M @ p` とは転置の関係にあります。

### コードの読み方

**`transforms.py`** — `AVAILABLE` フラグで PyTorch3D の有無を判定し、利用可能な場合のみ動作する設計。

### 注目ポイント

**オブジェクト指向の変換合成**:

```python
def compose(*ts: Transform3d) -> Transform3d:
    out = Transform3d()
    for t in ts:
        out = out.compose(t)
    return out
```

行列の `@` 演算子の代わりに `.compose()` メソッドを使います。内部では行列が管理されていますが、ユーザはそれを意識しません。

**規約の違い** — PyTorch 版で `M @ p` と書く操作が、PyTorch3D 版では `transform.transform_points(p)` で `p @ M^T` 相当になります。同じ回転を表現しても内部の行列が転置されている点に注意が必要です。

---

## 3 系統の対比

### ベクトル正規化

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 入力 | `(..., 3)` 任意バッチ | `(N, 3)` 固定 | N/A (ベクトル演算なし) |
| 実装 | `v / length(v)` | 要素ごとに `v[i,j] /= s` | — |
| 更新方式 | 新テンソル返却 | in-place | — |
| 並列化 | 暗黙 (PyTorch 内部) | 明示 (`for i in range`) | — |

### 変換行列の合成

| | PyTorch | Taichi | PyTorch3D |
|--|---------|--------|-----------|
| 表現 | `(4, 4)` テンソル | N/A | `Transform3d` オブジェクト |
| 合成 | `A @ B` (演算子) | — | `.compose()` (メソッド) |
| 規約 | 列ベクトル `M @ p` | — | 行ベクトル `p @ M` |
| 逆変換 | `invert_rigid` (手動) | — | `.inverse()` (自動) |

---

## パラメータチューニング

この章は数学関数の実装なので、レンダリング品質に直結するパラメータは少ないですが、後の章に影響する設定があります。

### 正規化のイプシロン (eps)

- **デフォルト**: `1e-8`
- **役割**: ゼロベクトルの除算を防ぐ安全弁
- **変更する場面**: 通常は変更不要。`float16` で計算する場合は `1e-4` 程度に緩める

### 変換の合成順序

`compose(T, R, S)` は **Scale → Rotate → Translate** の順で適用されます。順序を変えると結果が大きく変わります。

```python
# 原点で 2 倍に拡大 → 回転 → 移動 (期待通り)
M1 = compose(translate((2, 0, 0)), rotate_y(0.5), scale(2.0))

# 移動 → 回転 → 拡大 (原点から離れた位置で拡大される)
M2 = compose(scale(2.0), rotate_y(0.5), translate((2, 0, 0)))
```

### demo.py でより見やすい結果を得るには

- `demo.py` は matplotlib の 3D プロットを使用。カメラアングルは `ax.view_init(elev=25, azim=45)` で調整可能
- 線の太さ: `ax.plot3D(..., linewidth=2)` で視認性向上

---

## まとめ

PyTorch 版はバッチ対応のテンソル演算で「数式がそのままコードになる」感覚を掴めます。Taichi 版は正規化 1 つだけですが、GPU カーネルの「1 スレッド = 1 ベクトル」思考を体験できます。PyTorch3D 版は `Transform3d` オブジェクトの合成で「行列を直接触らない世界」を示し、行ベクトル規約の違いも学べます。
