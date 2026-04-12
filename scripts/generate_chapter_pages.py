"""第03〜14章の Web ページ stub を一括生成するスクリプト.

既存の 01, 02 のようなフルページではなく、各章ごとに
  - TL;DR
  - 学習目標
  - 入出力
  - 処理フロー (テキスト擬似コード)
  - 3 系統実装へのリンク
  - 出力画像 (もし outputs/ にあれば)
のミニマルなページを生成する.

実行:
    uv run python scripts/generate_chapter_pages.py
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "chapters"
OUT.mkdir(parents=True, exist_ok=True)


CHAPTERS: list[dict] = [
    {
        "nn": "03", "slug": "03_scene_representation", "title": "シーン表現と幾何表現",
        "phase": "基礎",
        "tldr": "メッシュ / 点群 / ボクセル / SDF — 4 つの代表表現の性質と使い分けを掴む.",
        "goals": [
            "三角形メッシュの頂点・面・法線・UV の関係を説明できる",
            "ボクセルと SDF の符号で物体の内外を判定できる",
            "表現間の変換 (メッシュ↔ボクセル↔点群) の方向性を理解する",
        ],
        "why": "CG の入力は多様で、同じ物体でも用途に応じて最適な表現が異なる. 後続章ではレイトレが三角形を、NeRF/3DGS が点群を前提にする.",
        "flow": "OBJ ─▶ mesh(V, F, N, UV)\npoints ─▶ PointCloud\ngrid   ─▶ Voxel (B, H, W, D)\nφ(x)  ─▶ SDF (sign(φ) で内外判定)",
        "quiz": "SDF の符号が負のとき、点は物体の内側か外側か?",
    },
    {
        "nn": "04", "slug": "04_intersection", "title": "可視性判定と交差判定",
        "phase": "画像形成",
        "tldr": "レイと球・平面・三角形との交差判定, Möller–Trumbore でバリセントリック座標も同時に得る.",
        "goals": [
            "レイ = origin + t · direction の定義から t の解を導ける",
            "Möller–Trumbore アルゴリズムの幾何的意味を説明できる",
            "バリセントリック座標による属性補間ができる",
        ],
        "why": "レイトレの最内ループに来る処理. ここが遅いとレンダラ全体が遅い.",
        "flow": "ray (o, d) × triangle (v0, v1, v2)\n  ▶ edge1, edge2 = v1-v0, v2-v0\n  ▶ pvec = cross(d, edge2)\n  ▶ det  = dot(edge1, pvec)\n  ▶ (u, v, t) を逆行列で解く",
        "quiz": "det が 0 に近いとき、レイと三角形はどういう関係?",
    },
    {
        "nn": "05", "slug": "05_rasterization", "title": "ラスタライズ",
        "phase": "画像形成",
        "tldr": "頂点を画素に落とし、エッジ関数で三角形内部を判定、Z バッファで前後を解決する.",
        "goals": [
            "エッジ関数が三角形の内外判定を 3 つの符号で決める仕組みを理解する",
            "深度バッファの更新順序と Z ファイティングの関係を説明できる",
            "透視補正補間の必要性を理解する",
        ],
        "why": "GPU ハードウェア (OpenGL/Vulkan/Metal) がまさにやっている処理. 速度と実装のシンプルさが魅力.",
        "flow": "頂点 (M) ──▶ NDC ──▶ スクリーン (F,3,2)\n  ▶ bounding box でピクセル走査\n  ▶ edge function で内外\n  ▶ 透視補正で属性補間\n  ▶ Z バッファ更新",
        "quiz": "透視補正補間を省略すると UV がどう歪むか?",
    },
    {
        "nn": "06", "slug": "06_ray_tracing", "title": "レイトレーシングの基礎",
        "phase": "光輸送",
        "tldr": "Whitted-style: シャドウレイ + 反射/屈折レイを再帰的に辿る.",
        "goals": [
            "ピンホールから 1 本のレイを飛ばすまでの座標系を追える",
            "鏡面反射ベクトルと Snell 則による屈折ベクトルを計算できる",
            "再帰の深度制限の意味を理解する",
        ],
        "why": "大域照明の根源. ラスタライズではできない「反射に映る反射」がシンプルに書ける.",
        "flow": "for pixel:\n  ray = camera.ray_through(pixel)\n  color = trace(ray, depth=5)\n\ntrace(ray, depth):\n  hit = intersect(scene, ray)\n  direct = shade_with_shadow(hit)\n  refl = trace(reflect(ray), depth-1)\n  return direct + Kr * refl",
        "quiz": "再帰深度 1 のとき、鏡の中に映るものは描画されるか?",
    },
    {
        "nn": "07", "slug": "07_monte_carlo", "title": "モンテカルロレンダリング",
        "phase": "光輸送",
        "tldr": "光輸送方程式を確率積分で解く. サンプル数 √N で誤差が減る.",
        "goals": [
            "モンテカルロ積分の基本不偏推定量を書ける",
            "コサイン重み付きサンプリングの pdf を導ける",
            "重要度サンプリングが分散を減らす理由を説明できる",
        ],
        "why": "物理ベースレンダリングの主力. NEE / MIS / パストレーサの土台.",
        "flow": "for sample in N:\n  ω_i ~ pdf(ω)\n  L   += f(x, ω_o, ω_i) * L_i(x, ω_i) * cosθ / pdf(ω)\nreturn L / N",
        "quiz": "サンプル数を 4 倍にするとノイズ (標準偏差) はどうなる?",
    },
    {
        "nn": "08", "slug": "08_shading", "title": "シェーディングと反射モデル",
        "phase": "光輸送",
        "tldr": "Lambert / Phong / GGX の BRDF を数式で押さえ、PBR マテリアルに組み上げる.",
        "goals": [
            "Lambert BRDF が 1/π である理由を説明できる",
            "GGX NDF と Smith G の役割を区別できる",
            "Fresnel の境界値 (0° で F0, 90° で 1) を確認できる",
        ],
        "why": "同じレンダラでも見た目の「質感」を決めるのはここ. 金属・プラスチック・肌の差は BRDF の差.",
        "flow": "BRDF(ωi, ωo) = kd/π + (D·G·F) / (4·(n·ωi)·(n·ωo))",
        "quiz": "roughness=0 のとき Phong は何に退化する?",
    },
    {
        "nn": "09", "slug": "09_lighting", "title": "ライティングと大域照明",
        "phase": "光輸送",
        "tldr": "光源の種類 (点 / 平行 / 面 / 環境) と、IBL・AO・GI の実装戦略.",
        "goals": [
            "点光源の逆二乗則を説明できる",
            "IBL が環境光を方向付きで扱う仕組みを理解する",
            "アンビエントオクルージョンが幾何的遮蔽の近似であることを説明できる",
        ],
        "why": "シーンのリアリティは光源設計で決まる. パストレだけでなく IBL + GI の組み合わせが実用の主力.",
        "flow": "L_o = ∫ f · L_i · cosθ dω\n     ≈ direct(sample lights)\n     + indirect(BRDF sampling)\n     + IBL environment",
        "quiz": "面光源を点光源で近似するとき、失われる効果は何?",
    },
    {
        "nn": "10", "slug": "10_acceleration", "title": "空間加速構造",
        "phase": "高速化",
        "tldr": "AABB + BVH で O(log N) の交差判定を実現する. SAH による分割がカギ.",
        "goals": [
            "AABB とレイの slab 交差判定を書ける",
            "BVH の中点分割と SAH 分割の違いを説明できる",
            "加速構造の探索がなぜブルートフォースと一致するかを言語化できる",
        ],
        "why": "100 万三角形を扱う現実のシーンでは必須. これがないとパストレは数分で終わらない.",
        "flow": "build: BVH(primitives) → tree of AABB\ntraverse: stack-based descend, prune by ray-AABB",
        "quiz": "SAH がランダム分割より速い根拠は?",
    },
    {
        "nn": "11", "slug": "11_volume_rendering", "title": "ボリュームレンダリング",
        "phase": "高速化",
        "tldr": "Beer-Lambert で透過率を積分し、ray marching で離散化する. NeRF/3DGS の土台.",
        "goals": [
            "σ(x) から透過率 T(t) = exp(-∫σ) を導ける",
            "ray marching のステップ数と精度のトレードオフを理解する",
            "emission-absorption 積分の離散版を書ける",
        ],
        "why": "雲・煙・ソリッドでないものの見た目の基本. 13 章 (NeRF) の前提.",
        "flow": "for sample t_i along ray:\n  σ_i, c_i = density(t_i), color(t_i)\n  T_i = Π_{j<i} exp(-σ_j · Δ)\n  L  += T_i · (1 - exp(-σ_i·Δ)) · c_i",
        "quiz": "密度を 2 倍にすると透過率はどう変わる?",
    },
    {
        "nn": "12", "slug": "12_differentiable", "title": "微分可能レンダリング",
        "phase": "ニューラル",
        "tldr": "レンダラ全体を PyTorch 計算グラフに載せ、画像から 3D パラメータを逆解きする.",
        "goals": [
            "レンダリング損失の勾配がカメラ/頂点に伝播する仕組みを説明できる",
            "ラスタライズ境界の不連続性と対応 (soft rasterization) を理解する",
        ],
        "why": "3D 復元・ポーズ推定・ニューラル表現の共通基盤.",
        "flow": "image_gt ←→ diff_renderer(params) = image_pred\nloss = MSE(image_pred, image_gt)\nparams -= lr · ∂loss/∂params",
        "quiz": "ラスタライザを直接微分したとき生じる勾配ゼロ問題の原因は?",
    },
    {
        "nn": "13", "slug": "13_nerf", "title": "NeRF",
        "phase": "ニューラル",
        "tldr": "シーンを MLP(x, d) → (σ, RGB) で表し、ボリュームレンダリングで学習する.",
        "goals": [
            "位置エンコーディングが高周波表現を可能にする理由を説明できる",
            "coarse/fine の階層サンプリングの必要性を理解する",
            "学習に必要な最小データ (ポーズ付き画像) を言える",
        ],
        "why": "暗黙的表現のブレイクスルー. ボリューム + ニューラル + 微分可能レンダリングの合流点.",
        "flow": "for ray in batch:\n  x = sample_points(ray)\n  γ(x), γ(d) ─▶ MLP ─▶ σ, c\n  C(ray) = Σ T_i · α_i · c_i\n  loss = || C(ray) - gt ||²",
        "quiz": "γ(x) に周期関数を使う目的は?",
    },
    {
        "nn": "14", "slug": "14_gaussian_splatting", "title": "3D Gaussian Splatting",
        "phase": "ニューラル",
        "tldr": "3D ガウシアンで陽にシーンを表現し、画面に投影してアルファブレンドする.",
        "goals": [
            "3D 共分散を 2D に投影する線形近似を理解する",
            "スプラッティングの描画順 (depth ソート) がなぜ必要か説明できる",
            "密度化 (densification) と剪定 (pruning) の役割を区別できる",
        ],
        "why": "NeRF に対するリアルタイム派. 学習後の描画が 100 FPS 可能.",
        "flow": "3D Gaussians (μ, Σ, c, α)\n  ─▶ screen-space (μ₂, Σ₂)\n  ─▶ sort by z\n  ─▶ αblend over pixels",
        "quiz": "ガウシアンの α を高くしすぎると何が起こる?",
    },
]

NAV = """
      <nav class=\"prevnext\">
        <a href=\"./{prev}.html\">← {prev_title}</a>
        <a href=\"./{next}.html\">{next_title} →</a>
      </nav>"""

TEMPLATE = """<!doctype html>
<html lang=\"ja\">
  <head>
    <meta charset=\"utf-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
    <title>第{nn}章 {title} — CG Tutorial</title>
    <link rel=\"stylesheet\" href=\"../assets/css/style.css\" />
  </head>
  <body data-chapter=\"chapters/{slug}.html\">
    <header class=\"navbar\">
      <span class=\"brand\">CG Tutorial</span>
      <nav aria-label=\"メインナビ\">
        <a href=\"../index.html\">ホーム</a>
        <a href=\"../curriculum.html\">カリキュラム</a>
        <a href=\"../compare.html\">3 系統比較</a>
        <a href=\"../glossary.html\">用語集</a>
        <a href=\"../playground.html\">プレイグラウンド</a>
      </nav>
    </header>

    <div class=\"layout\">
      <nav class=\"toc\">
        <h2>ページ内目次</h2>
        <ol>
          <li><a href=\"#goal\">学習目標</a></li>
          <li><a href=\"#why\">なぜ必要か</a></li>
          <li><a href=\"#flow\">処理フロー</a></li>
          <li><a href=\"#impl\">3 系統実装</a></li>
          <li><a href=\"#quiz\">理解確認</a></li>
        </ol>
      </nav>

      <main class=\"content\">
        <p class=\"breadcrumbs\">
          <a href=\"../index.html\">CG Tutorial</a><span>/</span>
          <a href=\"../curriculum.html\">{phase}</a><span>/</span>
          {nn} {title}
        </p>
        <h1>第{nn}章 {title}</h1>

        <div class=\"tldr\"><strong>TL;DR</strong>: {tldr}</div>

        <section id=\"goal\" class=\"section\">
          <span class=\"label\">学習目標</span>
          <ul>{goals_html}</ul>
        </section>

        <section id=\"why\">
          <h2>なぜ必要か</h2>
          <p>{why}</p>
        </section>

        <section id=\"flow\">
          <h2>処理フロー</h2>
          <pre>{flow}</pre>
        </section>

        <section id=\"impl\">
          <h2>3 系統実装との対応</h2>
          <p>
            実装は <code>chapters/{slug}/pytorch/</code>,
            <code>chapters/{slug}/taichi/</code>,
            <code>chapters/{slug}/pytorch3d/</code> に分かれています。
            ドキュメントは <code>docs/chapters/{slug}.md</code> を参照してください。
          </p>
          <div class=\"compare-grid\">
            <div class=\"pane tag-common\"><h4>PyTorch</h4><p>読みやすさと学習用途を最優先。</p></div>
            <div class=\"pane tag-specific\"><h4>Taichi</h4><p>カーネル並列と JIT で速度を体感。</p></div>
            <div class=\"pane tag-library\"><h4>PyTorch3D</h4><p>確立された API で差分を比較。</p></div>
          </div>
        </section>

        <section id=\"quiz\" class=\"section\">
          <span class=\"label\">理解確認</span>
          <ol><li>{quiz}</li></ol>
        </section>
{nav}
      </main>

      <aside class=\"figures\"></aside>
    </div>

    <script src=\"../assets/js/nav.js\"></script>
  </body>
</html>
"""


def main() -> None:
    all_slugs = ["01_math_basics", "02_camera"] + [c["slug"] for c in CHAPTERS]
    all_titles = ["数学", "カメラ"] + [c["title"] for c in CHAPTERS]
    for i, ch in enumerate(CHAPTERS):
        idx = i + 2  # 01, 02 are hand-written
        prev_slug = all_slugs[idx]
        prev_title = f"第{all_slugs[idx][:2]}章 {all_titles[idx]}"
        if idx + 2 < len(all_slugs):
            next_slug = all_slugs[idx + 2]
            next_title = f"第{next_slug[:2]}章 {all_titles[idx + 2]}"
        else:
            next_slug = "../curriculum"
            next_title = "カリキュラムへ戻る"
        nav_html = NAV.format(
            prev=prev_slug, prev_title=prev_title, next=next_slug, next_title=next_title
        )
        goals_html = "".join(f"<li>{g}</li>" for g in ch["goals"])
        html = TEMPLATE.format(
            nn=ch["nn"],
            slug=ch["slug"],
            title=ch["title"],
            phase=ch["phase"],
            tldr=ch["tldr"],
            goals_html=goals_html,
            why=ch["why"],
            flow=ch["flow"],
            quiz=ch["quiz"],
            nav=nav_html,
        )
        path = OUT / f"{ch['slug']}.html"
        path.write_text(html, encoding="utf-8")
        print(f"✓ wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
