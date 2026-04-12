# 高速化ガイド

Python で CG レンダリングを**教材レベルの可読性**と**現実的な実行速度**の両立を目指すための指針です。

## 4 つの高速化レバー

### 1. ベクトル化 (Vectorization)

最初の選択肢は**明示的ループを避け、PyTorch / NumPy のテンソル演算に置き換える**こと。ピクセルループを書かずに (H, W) テンソル単位で処理すれば、C レベルの BLAS / cuDNN が仕事をします。

```python
# 悪い: Python ループ
for y in range(H):
    for x in range(W):
        rays[y, x] = cast(x, y)

# 良い: ベクトル化
ys, xs = torch.meshgrid(torch.arange(H), torch.arange(W), indexing="ij")
rays = cast_vec(xs, ys)  # (H, W, 3)
```

**チェックポイント**: `for` ループが画像の解像度だけ回っていたら危険信号。

### 2. PyTorch の GPU 活用

`device="cuda"` を 1 行追加するだけで、ベクトル化されたコードは GPU で動きます。データとモデルを同じデバイスに揃えるのを忘れないこと。

```python
device = "cuda" if torch.cuda.is_available() else "cpu"
rays = rays.to(device)
```

**GPU を使うべきか**: 解像度 256×256 以下なら CPU でも十分速い。512×512 以上、あるいは大量のサンプリングが必要な章 (07 Monte Carlo, 11 Volume, 13 NeRF, 14 3DGS) は GPU 推奨。

### 3. JIT / コンパイル系

| 手段 | 用途 | 推奨章 |
|------|------|--------|
| `torch.compile` | PyTorch コード全体の JIT | 推論ループ、NeRF 学習 |
| `torch.jit.script` | 軽量な JIT | レガシー、非推奨 |
| `Taichi` kernel | GPU カーネル DSL | 空間加速構造 (10 章)、3DGS (14 章) |
| `Numba @njit` | NumPy コードの JIT | 参考比較 (本リポでは未採用) |

Taichi は「同じ題材を別パラダイムで書くとどうなるか」という**比較学習**の位置づけで、主な高速化手段としてではなく採用しています。

### 4. ボトルネックの計測

推測せず計測する。本リポジトリでは次の 3 つのツールを推奨します。

```python
# (A) 軽量計測 — src.cg_tutorial.utils.timer
from cg_tutorial.utils.timer import timed

with timed("raycast") as t:
    image = render(scene)
print(f"raycast: {t.elapsed:.3f}s")
```

```bash
# (B) プロファイリング — cProfile
uv run python -m cProfile -o profile.out chapters/06_ray_tracing/pytorch/demo.py
uv run python -m pstats profile.out <<< "sort cumulative
stats 20"
```

```python
# (C) PyTorch プロファイラ — GPU カーネル単位
from torch.profiler import profile, ProfilerActivity

with profile(activities=[ProfilerActivity.CPU, ProfilerActivity.CUDA]) as prof:
    render(scene)
print(prof.key_averages().table(sort_by="cuda_time_total"))
```

## 章別の指針

| 章 | ボトルネック | 推奨高速化 |
|----|--------------|----------|
| 04-05 | ピクセルループ | ベクトル化 (PyTorch) |
| 06 | 再帰トレース | ベクトル化 + depth 制限 |
| 07 | サンプル数 | GPU + 大バッチ |
| 10 | 線形探索 | BVH + Taichi |
| 11 | Ray marching ステップ数 | GPU + 粗ステップ |
| 13 | 学習ループ | GPU 必須、`torch.compile` |
| 14 | ガウシアン数 | Taichi カーネル、ソート最適化 |

## 「何が遅いか分からない」ときのチェックリスト

1. `torch.cuda.is_available()` は True か?
2. 入力テンソルは `.to(device)` されているか?
3. `for` ループで画素を回していないか?
4. `torch.no_grad()` で推論しているか?
5. FP16 / BF16 が使えるか (GPU の場合)?
6. `assert` や `print` が hot loop に残っていないか?

## Phase 7 results (2026-04-12)

Phase 7 統合 QA で測った CPU ベースの簡易ベンチマーク. 解像度と
パラメータ数は教材デフォルト. 実行環境: WSL2 Linux, Python 3.11,
`torch.cuda.is_available() == True` だが以下の計測はすべて CPU テンソル.

| 項目 | 設定 | 実測 (1 iter) |
|---|---|---|
| `chapters/04_intersection` `raycast_sphere` | 256x256 (PyTorch, CPU) | 約 4.1 ms |
| `chapters/11_volume_rendering` `VolumeRenderer.render` | 64x64 samples=32 (PyTorch, CPU) | 約 5.3 ms |
| `chapters/14_gaussian_splatting` `render` | 64x64 N=200 ガウシアン (PyTorch, CPU) | 約 18.6 ms |
| `chapters/10_acceleration/pytorch/benchmark.py` 線形探索 | 5,000 点に対する 1 クエリ平均 | 約 0.08 ms |
| `chapters/10_acceleration/pytorch/benchmark.py` k-d tree | 同上 | 約 1.37 ms |
| `chapters/10_acceleration/pytorch/benchmark.py` grid | 同上 | 約 0.04 ms |

### GPU あり / なしの速度比較

章別の `demo.py` は教材用で `device="cuda"` を受け付けない CPU 固定実装が
多数。GPU 対応は以下のエントリで確認推奨:

- 第 13 章 `chapters/13_nerf/pytorch/train.py` : PyTorch optimizer を GPU に
  移すだけで数倍の速度向上.
- 第 14 章 `chapters/14_gaussian_splatting/pytorch/train.py` : FPS ログを
  `outputs/` に残す設計.

簡易計測のため 256x256 以下のデモでは CPU と GPU のオーバーヘッド差が
同程度で GPU に置いても高速化しない。本リポジトリでは **解像度 512 以上や
学習ループ系でのみ GPU 推奨** とする従来の章別指針を維持する。

### ボトルネック計測の所見

- 第 5 章 (ラスタライザ) と第 6 章 (レイトレーサ) は `# (F, ...)` 次元での
  Python ループが支配的。ベクトル化済みの第 4 章 `raycast_sphere` と
  比べると同解像度で ~10-20 倍遅い。大解像度は cProfile で面ごとのコストを
  確認する運用。
- 第 10 章 BVH は教材用再帰 traverse が Python 側で動いており、Taichi 版
  (`chapters/10_acceleration/taichi/bvh.py`) と比べて ~1.3 ms/クエリほど
  オーバーヘッドが残る。`chapters/10_acceleration/pytorch/benchmark.py` 参照.
- 第 11 章 volume の遅さは ray marching のサンプル数に比例。`samples=16`
  なら 16x16 で数 ms、`samples=64` では 64x64 で 200 ms を超えやすい。

詳細の既知課題は `docs/known_issues.md` を参照.
