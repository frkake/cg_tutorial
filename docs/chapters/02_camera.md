# 第02章 カメラと画像形成

## 問題設定
3D 空間の点を、どうやって 2D 画像の画素に結びつけるか? 光線と画素の対応を数学的に定義する。

## アルゴリズムの考え方
ピンホールカメラモデルは、シーン内の点を焦点を通る直線で像平面に投影する。この操作は「ワールド座標 → カメラ座標 → クリップ座標 → NDC → 画素座標」という 4 段の変換で表される。

## 数式・処理手順の要点
1. **ビュー変換** `V`: カメラの `eye, target, up` から基底 (r, u, f) を作り、列にする
2. **投影変換** `P`: 垂直 FOV と aspect から 4×4 行列を作る。OpenGL 規約では `z ∈ [-1, 1]`
3. **透視除算**: `(x/w, y/w, z/w)` で NDC に落とす
4. **画素座標変換**: `x_px = (x_ndc + 1)/2 · W`, `y_px = (1 - (y_ndc + 1)/2) · H` (Y 反転)

## 擬似コード
```text
M = P @ V
for p in points:
    clip = M @ [p.x, p.y, p.z, 1]
    ndc = clip[:3] / clip[3]
    pix = ndc_to_pixel(ndc.xy)
```

## 実装への対応関係
| 概念 | 関数 |
|------|------|
| ビュー行列 | `camera.look_at` |
| 投影行列 | `camera.perspective` / `camera.ortho` |
| NDC → 画素 | `camera.ndc_to_pixel` |
| 統合 API | `camera.Camera.project_points` |
| 色空間 | `color.linear_to_srgb` / `color.reinhard` |
| ワイヤーフレーム描画 | `wireframe.render_wireframe` |

完全なコード: `chapters/02_camera/pytorch/`

## データ形状
- カメラ基底: `(3,)` テンソル
- 行列: `(4, 4)`
- 点群: `(N, 3)`
- 画素座標: `(N, 2)`

## つまずきどころ
- **Y の上下反転**: 画像座標は上が 0、数学の座標は下が -1。`ndc_to_pixel` で反転。
- **FOV の単位**: 必ず**ラジアン**。度で渡すと見えない微小な像になる。
- **近クリップ**: `near` を 0 にしてはいけない (割り算で発散)。
- **右手系 vs 左手系**: 本リポジトリは右手系、カメラは -Z 方向を見る。

## 確認方法
- `uv run python chapters/02_camera/pytorch/demo.py` で `outputs/wireframe.png` が生成される。
- キューブが画面内に正しい向きで描画されていれば OK。
- NDC の原点 (0,0) が画面中央 (W/2, H/2) に対応することを `test_ndc_to_pixel_center` で検証。
