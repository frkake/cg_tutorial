"""CG Tutorial の学習用 Web サイトを docs/ から生成する静的サイトビルダー.

設計ドキュメント: web/web_page.md §8 を参照.

責務:
  - docs/*.md / docs/textbook/*.md を HTML に変換する
  - web/index.html, curriculum.html, compare.html, setup.html,
    glossary.html, playground.html を生成する
  - web/chapters/NN_*.html を生成する (docs/textbook 本文を埋め込む)
  - web/assets/ は別途手書きで管理する (このスクリプトは触らない)

実行:
    uv run python scripts/build_site.py

Markdown のサブセット (自前コンバータ):
  - 見出し (# ~ ######)
  - 段落
  - 箇条書き (- / *) と番号付きリスト (1.)
  - フェンス付きコードブロック (```lang ... ```)
  - インラインコード `code`
  - 太字 **bold** / 斜体 *italic*
  - リンク [text](url)
  - 表 (| a | b | + |---|---|)
  - 引用 (> ...)
  - 水平線 (---)
  - LaTeX ($...$ / $$...$$) は MathJax に任せるため原文保持

依存を増やさないための最小実装。複雑な Markdown 機能 (ネスト引用, 定義リスト,
footnote 等) はサポートしない。必要になったら docs 側の記法を揃えることで対応する.
"""
from __future__ import annotations

import ast
import html
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
WEB = ROOT / "web"
CHAPTERS_OUT = WEB / "chapters"
CHAPTERS_DIR = ROOT / "chapters"
ASSETS_OUTPUTS = WEB / "assets" / "outputs"  # chapters/NN/outputs/*.png をここへコピー
BACKENDS: list[tuple[str, str, str]] = [
    ("pytorch", "PyTorch", "tag-common"),
    ("taichi", "Taichi", "tag-library"),
    ("pytorch3d", "PyTorch3D", "tag-specific"),
]
MAX_CODE_LINES = 400  # 1 ファイルで表示する最大行数 (超過したら末尾にメッセージ)


# ---------------------------------------------------------------------------
# Markdown → HTML 変換 (最小実装)
# ---------------------------------------------------------------------------

_INLINE_CODE = re.compile(r"`([^`]+)`")
_BOLD = re.compile(r"\*\*([^*]+)\*\*")
_ITALIC = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)")
_IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_MATH_INLINE = re.compile(r"(?<!\$)\$(?!\$)([^$\n]+?)(?<!\$)\$(?!\$)")


def _protect_math(text: str, store: list[str]) -> str:
    """$...$ / $$...$$ を一旦プレースホルダに退避して他の変換から守る."""
    def repl_block(m: re.Match[str]) -> str:
        store.append(m.group(0))
        return f"\x00M{len(store) - 1}\x00"

    # ブロック数式 $$...$$ (複数行対応)
    text = re.sub(r"\$\$(.+?)\$\$", repl_block, text, flags=re.DOTALL)
    # インライン数式 $...$
    text = _MATH_INLINE.sub(repl_block, text)
    return text


def _restore_math(text: str, store: list[str]) -> str:
    def repl(m: re.Match[str]) -> str:
        return store[int(m.group(1))]

    return re.sub(r"\x00M(\d+)\x00", repl, text)


def _inline(text: str) -> str:
    """インライン記法の変換. text は HTML エスケープ済み前提ではない."""
    math_store: list[str] = []
    text = _protect_math(text, math_store)
    # コードは先に退避してエスケープ
    code_store: list[str] = []

    def save_code(m: re.Match[str]) -> str:
        code_store.append(html.escape(m.group(1)))
        return f"\x00C{len(code_store) - 1}\x00"

    text = _INLINE_CODE.sub(save_code, text)
    text = html.escape(text, quote=False)
    text = _BOLD.sub(r"<strong>\1</strong>", text)
    text = _ITALIC.sub(r"<em>\1</em>", text)
    text = _IMAGE.sub(r'<img src="\2" alt="\1" loading="lazy" />', text)
    text = _LINK.sub(r'<a href="\2">\1</a>', text)

    def restore_code(m: re.Match[str]) -> str:
        return f"<code>{code_store[int(m.group(1))]}</code>"

    text = re.sub(r"\x00C(\d+)\x00", restore_code, text)
    text = _restore_math(text, math_store)
    return text


@dataclass
class Heading:
    level: int
    text: str
    slug: str


def _slugify(text: str) -> str:
    slug = re.sub(r"[^\w\s一-龥ぁ-んァ-ン-]", "", text)
    slug = re.sub(r"\s+", "-", slug.strip())
    return slug.lower() or "section"


def md_to_html(md: str) -> tuple[str, list[Heading]]:
    """Markdown を HTML 断片に変換し、目次用の見出し一覧を返す."""
    lines = md.splitlines()
    out: list[str] = []
    headings: list[Heading] = []
    i = 0
    in_paragraph: list[str] = []

    def flush_paragraph() -> None:
        if in_paragraph:
            joined = " ".join(in_paragraph).strip()
            if joined:
                out.append(f"<p>{_inline(joined)}</p>")
            in_paragraph.clear()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # フェンスコード
        if stripped.startswith("```"):
            flush_paragraph()
            lang = stripped[3:].strip()
            i += 1
            buf: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1  # closing ```
            if lang == "mermaid":
                # Mermaid はエスケープせず <div class="mermaid"> に直接出力
                out.append(f'<div class="mermaid">\n{chr(10).join(buf)}\n</div>')
            else:
                code_html = html.escape("\n".join(buf))
                cls = f' class="lang-{lang}"' if lang else ""
                out.append(f"<pre><code{cls}>{code_html}</code></pre>")
            continue

        # 水平線
        if re.match(r"^-{3,}\s*$", stripped):
            flush_paragraph()
            out.append("<hr />")
            i += 1
            continue

        # 見出し
        m = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if m:
            flush_paragraph()
            level = len(m.group(1))
            text = m.group(2).strip()
            slug = _slugify(text)
            headings.append(Heading(level=level, text=text, slug=slug))
            out.append(f'<h{level} id="{slug}">{_inline(text)}</h{level}>')
            i += 1
            continue

        # 引用
        if stripped.startswith(">"):
            flush_paragraph()
            buf = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            inner, _ = md_to_html("\n".join(buf))
            out.append(f"<blockquote>{inner}</blockquote>")
            continue

        # テーブル
        if "|" in stripped and i + 1 < len(lines) and re.match(
            r"^\s*\|?\s*:?-{2,}", lines[i + 1]
        ):
            flush_paragraph()
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2  # header + separator
            rows: list[list[str]] = []
            while i < len(lines) and "|" in lines[i]:
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            thead = "".join(f"<th>{_inline(c)}</th>" for c in header_cells)
            tbody = "".join(
                "<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in row) + "</tr>"
                for row in rows
            )
            out.append(
                f"<table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table>"
            )
            continue

        # 箇条書き
        if re.match(r"^\s*[-*]\s+", line):
            flush_paragraph()
            buf = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                buf.append(re.sub(r"^\s*[-*]\s+", "", lines[i]))
                i += 1
            items = "".join(f"<li>{_inline(b)}</li>" for b in buf)
            out.append(f"<ul>{items}</ul>")
            continue

        # 番号付きリスト
        if re.match(r"^\s*\d+\.\s+", line):
            flush_paragraph()
            buf = []
            while i < len(lines) and re.match(r"^\s*\d+\.\s+", lines[i]):
                buf.append(re.sub(r"^\s*\d+\.\s+", "", lines[i]))
                i += 1
            items = "".join(f"<li>{_inline(b)}</li>" for b in buf)
            out.append(f"<ol>{items}</ol>")
            continue

        # 空行 → 段落確定
        if not stripped:
            flush_paragraph()
            i += 1
            continue

        in_paragraph.append(stripped)
        i += 1

    flush_paragraph()
    return "\n".join(out), headings


# ---------------------------------------------------------------------------
# ページレイアウト
# ---------------------------------------------------------------------------

PAGE_LAYOUT = """<!doctype html>
<html lang="ja">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{title} — CG Tutorial</title>
    <link rel="icon" href="{root}favicon.svg" type="image/svg+xml" />
    <link rel="stylesheet" href="{root}assets/css/style.css" />
    <script>
      window.MathJax = {{
        tex: {{ inlineMath: [['$', '$']], displayMath: [['$$', '$$']] }},
        svg: {{ fontCache: 'global' }}
      }};
    </script>
    <script async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js"></script>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/prismjs@1.29.0/themes/prism-tomorrow.min.css" />
    <script defer src="https://cdn.jsdelivr.net/npm/prismjs@1.29.0/components/prism-core.min.js"></script>
    <script defer src="https://cdn.jsdelivr.net/npm/prismjs@1.29.0/plugins/autoloader/prism-autoloader.min.js"></script>
  </head>
  <body data-page="{slug}">
    <header class="navbar">
      <a class="brand" href="{root}index.html">CG Tutorial</a>
      <nav aria-label="メインナビ">
        <div class="nav-dropdown">
          <a href="{root}curriculum.html" class="dd-trigger">章一覧 ▾</a>
          <div class="dropdown-menu">
            <a href="{chapters_root}01_math_basics.html"><span class="dd-nn">01</span>数学・幾何の基礎</a>
            <a href="{chapters_root}02_camera.html"><span class="dd-nn">02</span>カメラモデルと投影</a>
            <a href="{chapters_root}03_scene_representation.html"><span class="dd-nn">03</span>シーン表現と幾何表現</a>
            <a href="{chapters_root}04_intersection.html"><span class="dd-nn">04</span>可視性と交差判定</a>
            <a href="{chapters_root}05_rasterization.html"><span class="dd-nn">05</span>ラスタライズ</a>
            <a href="{chapters_root}06_ray_tracing.html"><span class="dd-nn">06</span>レイトレーシングの基礎</a>
            <a href="{chapters_root}07_monte_carlo.html"><span class="dd-nn">07</span>モンテカルロレンダリング</a>
            <a href="{chapters_root}08_shading.html"><span class="dd-nn">08</span>シェーディングと反射モデル</a>
            <a href="{chapters_root}09_lighting.html"><span class="dd-nn">09</span>ライティングと大域照明</a>
            <a href="{chapters_root}10_acceleration.html"><span class="dd-nn">10</span>空間加速構造</a>
            <a href="{chapters_root}11_volume_rendering.html"><span class="dd-nn">11</span>ボリュームレンダリング</a>
            <a href="{chapters_root}12_differentiable.html"><span class="dd-nn">12</span>微分可能レンダリング</a>
            <a href="{chapters_root}13_nerf.html"><span class="dd-nn">13</span>NeRF</a>
            <a href="{chapters_root}14_gaussian_splatting.html"><span class="dd-nn">14</span>3D Gaussian Splatting</a>
          </div>
        </div>
        <a href="{root}curriculum.html">カリキュラム</a>
        <a href="{root}glossary.html">用語集</a>
        <a href="{root}setup.html">環境構築</a>
      </nav>
    </header>

    <div class="layout">
      {toc}
      <main class="content">
        {breadcrumbs}
        {body}
        {footer}
      </main>
      <aside class="figures"></aside>
    </div>

    <script src="{root}assets/js/nav.js"></script>
    <script type="module" src="{root}assets/js/viz/index.js"></script>
    <script type="module">
      import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
      mermaid.initialize({{
        startOnLoad: true,
        theme: 'dark',
        fontFamily: 'inherit',
        securityLevel: 'loose',
      }});
      await mermaid.run();
    </script>
  </body>
</html>
"""


def render_toc(headings: list[Heading]) -> str:
    items = [h for h in headings if 2 <= h.level <= 3]
    if not items:
        return '<nav class="toc" aria-hidden="true"></nav>'
    lis = []
    for h in items:
        cls = f' class="lv{h.level}"'
        lis.append(f'<li{cls}><a href="#{h.slug}">{html.escape(h.text)}</a></li>')
    return (
        '<nav class="toc" aria-label="ページ内目次">'
        "<h2>目次</h2>"
        f"<ul>{''.join(lis)}</ul>"
        "</nav>"
    )


def render_page(
    *,
    title: str,
    slug: str,
    body: str,
    headings: list[Heading],
    breadcrumbs: str = "",
    footer: str = "",
    in_subdir: bool = False,
) -> str:
    root = "../" if in_subdir else "./"
    chapters_root = "" if in_subdir else "./chapters/"
    return PAGE_LAYOUT.format(
        title=title,
        slug=slug,
        root=root,
        chapters_root=chapters_root,
        toc=render_toc(headings),
        breadcrumbs=breadcrumbs,
        body=body,
        footer=footer,
    )


# ---------------------------------------------------------------------------
# 章メタデータ
# ---------------------------------------------------------------------------

CHAPTERS: list[dict] = [
    {"nn": "01", "slug": "01_math_basics", "title": "数学・幾何の基礎", "phase": "基礎", "viz_ids": ["transform", "ch01_diagrams"]},
    {"nn": "02", "slug": "02_camera", "title": "カメラモデルと投影", "phase": "画像形成", "viz_ids": ["projection", "ch02_diagrams"]},
    {"nn": "03", "slug": "03_scene_representation", "title": "シーン表現と幾何表現", "phase": "表現", "viz_ids": ["sdf_2d", "ch03_diagrams"]},
    {"nn": "04", "slug": "04_intersection", "title": "可視性と交差判定", "phase": "可視性", "viz_ids": ["intersection", "ch04_diagrams"]},
    {"nn": "05", "slug": "05_rasterization", "title": "ラスタライズ", "phase": "画像形成", "viz_ids": ["rasterize", "ch05_diagrams"]},
    {"nn": "06", "slug": "06_ray_tracing", "title": "レイトレーシングの基礎", "phase": "光輸送", "viz_ids": ["raycast", "ch06_diagrams"]},
    {"nn": "07", "slug": "07_monte_carlo", "title": "モンテカルロレンダリング", "phase": "光輸送", "viz_ids": ["sampling", "ch07_diagrams"]},
    {"nn": "08", "slug": "08_shading", "title": "シェーディングと反射モデル", "phase": "光輸送", "viz_ids": ["brdf_lobe", "ch08_diagrams"]},
    {"nn": "09", "slug": "09_lighting", "title": "ライティングと大域照明", "phase": "光輸送", "viz_ids": ["light", "ch09_diagrams"]},
    {"nn": "10", "slug": "10_acceleration", "title": "空間加速構造", "phase": "高速化", "viz_ids": ["bvh", "ch10_diagrams"]},
    {"nn": "11", "slug": "11_volume_rendering", "title": "ボリュームレンダリング", "phase": "表現", "viz_ids": ["volume", "ch11_diagrams"]},
    {"nn": "12", "slug": "12_differentiable", "title": "微分可能レンダリング", "phase": "最適化", "viz_ids": ["diff_render", "ch12_diagrams"]},
    {"nn": "13", "slug": "13_nerf", "title": "NeRF", "phase": "最適化", "viz_ids": ["nerf_march", "ch13_diagrams"]},
    {"nn": "14", "slug": "14_gaussian_splatting", "title": "3D Gaussian Splatting", "phase": "最適化", "viz_ids": ["gs_splat", "ch14_diagrams"]},
]

# viz メタデータ (docs/visualizations.md と揃える)
VIZ_META: dict[str, dict] = {
    "transform": {
        "title": "インタラクティブ可視化: 回転・スケール行列",
        "desc": "スライダーで回転角とスケールを変え、単位立方体がリアルタイムで変形する様子を確認できます. WebGPU 非対応環境では生成済みの PNG を表示します.",
        "fallback_png": "01_math_basics/outputs/transforms_demo.png",
    },
    "rasterize": {
        "title": "インタラクティブ可視化: 三角形ラスタライズ",
        "desc": "三角形の 3 頂点をドラッグし、エッジ関数と barycentric 補間で塗られていく過程を 1 画素単位で観察できます.",
        "fallback_png": "05_rasterization/outputs/rasterize_cube.png",
    },
    "raycast": {
        "title": "インタラクティブ可視化: レイキャスト",
        "desc": "3 つの球と地面に対して、カメラ位置と光源方向をドラッグして変更できます. 各ピクセルで最近傍交差を取り、Lambert 反射でシェーディングした結果を描画します.",
        "fallback_png": "06_ray_tracing/outputs/whitted.png",
    },
    "projection": {
        "title": "インタラクティブ可視化: 透視投影 vs 正射影",
        "desc": "同じ立方体を透視投影と正射影で並べて比較します. FOV スライダーで画角を変えると透視投影の変化を体感できます.",
        "fallback_png": "02_camera/outputs/wireframe.png",
    },
    "sdf_2d": {
        "title": "インタラクティブ可視化: SDF ブーリアン演算",
        "desc": "2D 距離場をヒートマップで表示し、円とボックスにブーリアン演算 (和/積/差) を適用した結果をリアルタイムで確認できます. プリミティブをドラッグで移動可能.",
        "fallback_png": "03_scene_representation/outputs/sdf_boolean.png",
    },
    "intersection": {
        "title": "インタラクティブ可視化: レイ-三角形交差判定",
        "desc": "Möller–Trumbore アルゴリズムの各ステップ (行列式, バリセントリック座標 u, v) をリアルタイムで表示. 三角形頂点とレイ原点をドラッグで操作可能.",
        "fallback_png": "04_intersection/outputs/depth.png",
    },
    "sampling": {
        "title": "インタラクティブ可視化: モンテカルロサンプリング",
        "desc": "π の推定 (乱数点による面積推定) と半球サンプリング比較 (一様 vs コサイン重み付き) の 2 モードで、モンテカルロ法と収束を体験できます.",
        "fallback_png": "07_monte_carlo/outputs/pathtrace.png",
    },
    "brdf_lobe": {
        "title": "インタラクティブ可視化: BRDF ローブ",
        "desc": "Lambert / Phong / Cook-Torrance (GGX) の BRDF ローブ形状を極座標プロットで比較. roughness, metallic, 入射角を操作して反射特性の変化を観察.",
        "fallback_png": "08_shading/outputs/brdf_lobes.png",
    },
    "light": {
        "title": "インタラクティブ可視化: 光源タイプと影",
        "desc": "点光源/平行光源/面光源の減衰パターンを 2D 上面図で比較. 障害物によるシャドウレイの遮蔽も可視化. 光源をドラッグで移動可能.",
        "fallback_png": "09_lighting/outputs/point_light.png",
    },
    "bvh": {
        "title": "インタラクティブ可視化: 空間加速構造",
        "desc": "BVH / KD-tree / 一様グリッドの空間分割を 3D ワイヤーフレームで表示. レイ探索のステップアニメーションとスラブテスト図解も収録. カメラをドラッグで回転.",
        "fallback_png": "10_acceleration/outputs/bvh_vis.png",
    },
    "volume": {
        "title": "インタラクティブ可視化: ボリュームレンダリング",
        "desc": "レイマーチングのサンプル点と、密度 σ(t) / 透過率 T(t) グラフを同期表示. サンプル数・密度パラメータで離散近似の精度変化を体感.",
        "fallback_png": "11_volume_rendering/outputs/volume_render.png",
    },
    "diff_render": {
        "title": "インタラクティブ可視化: 微分可能レンダリング",
        "desc": "ソフトラスタライゼーションによる最適化の収束過程を可視化. Hard vs Soft の比較、勾配ヒートマップ、パラメータ軌跡を確認できます.",
        "fallback_png": "12_differentiable/outputs/after.png",
    },
    "nerf_march": {
        "title": "インタラクティブ可視化: NeRF 階層サンプリング",
        "desc": "粗サンプル → 重み計算 → 細サンプル → 統合の 4 ステップを段階的に表示. ポジショナルエンコーディングの周波数可視化も収録.",
        "fallback_png": "13_nerf/outputs/novel_view.png",
    },
    "gs_splat": {
        "title": "インタラクティブ可視化: 3D Gaussian Splatting",
        "desc": "2D ガウシアン楕円のアルファブレンド合成を可視化. 深度ソート順、個別寄与と合成結果の切替、合成式 (T_i·α_i·c_i) の図解パネルを搭載.",
        "fallback_png": "14_gaussian_splatting/outputs/render.png",
    },
    "ch01_diagrams": {
        "title": "図解: 内積・外積・同次座標・変換順序・クォータニオン",
        "desc": "内積と角度の関係、外積と右手の法則、面法線計算、同次座標 (w=1/0)、変換合成の順序依存性、ジンバルロック、SLERP 補間、軸-角度表現の 8 つの図解をボタンで切替.",
        "fallback_png": "01_math_basics/outputs/transforms_demo.png",
    },
    "ch02_diagrams": {
        "title": "図解: ピンホールカメラ・座標パイプライン・ガンマ補正",
        "desc": "ピンホールカメラモデル、5 段階座標系パイプライン、ビュー行列構築、視錐台、NDC→ピクセル変換、ガンマ補正カーブ、アスペクト比の 7 つの図解.",
        "fallback_png": "02_camera/outputs/wireframe.png",
    },
    "ch03_diagrams": {
        "title": "図解: 4 表現比較・法線・点群密度・レイマーチ・ボクセル",
        "desc": "メッシュ/点群/SDF/ボクセルの 4 表現比較、メッシュ構造、面 vs 頂点法線、点群密度、SDF レイマーチング、ボクセル解像度、SDF プリミティブの 7 つの図解.",
        "fallback_png": "03_scene_representation/outputs/sdf_boolean.png",
    },
    "ch04_diagrams": {
        "title": "図解: レイパラメータ・球交差・平面交差・ε回避・属性補間",
        "desc": "レイのパラメータ表現、レイ-球交差の判別式、レイ-平面交差、自己交差回避 (ε オフセット)、バリセントリック属性補間の 5 つの図解.",
        "fallback_png": "04_intersection/outputs/depth.png",
    },
    "ch05_diagrams": {
        "title": "図解: Z バッファ・透視補正・テクスチャフィルタ・カリング・AA",
        "desc": "Z バッファ深度競合、透視補正補間、テクスチャフィルタリング比較、バックフェースカリング、SSAA アンチエイリアス、ラスタライズパイプライン全体の 6 つの図解.",
        "fallback_png": "05_rasterization/outputs/rasterize_cube.png",
    },
    "ch06_diagrams": {
        "title": "図解: 反射・屈折・レイツリー・再帰深度・フレネル",
        "desc": "反射レイ計算、屈折レイ (スネルの法則)、Whitted 再帰レイツリー、再帰深度の影響、フレネル効果の 5 つの図解.",
        "fallback_png": "06_ray_tracing/outputs/whitted.png",
    },
    "ch07_diagrams": {
        "title": "図解: レンダリング方程式・パストレース・IS・NEE・MIS・SPP・接空間",
        "desc": "レンダリング方程式分解、パストレース 1 バウンス、重要度サンプリング比較、NEE vs ナイーブ、MIS 重み、SPP 収束、接空間構築の 7 つの図解.",
        "fallback_png": "07_monte_carlo/outputs/pathtrace.png",
    },
    "ch08_diagrams": {
        "title": "図解: 半ベクトル・マイクロファセット・GGX・Smith・CT 分解・マテリアルグリッド",
        "desc": "半ベクトル構成、マイクロファセット理論、GGX NDF 形状、Smith G 遮蔽、Cook-Torrance D·G·F 分解、roughness×metallic グリッド、Phong vs Blinn-Phong の 7 つの図解.",
        "fallback_png": "08_shading/outputs/brdf_lobes.png",
    },
    "ch09_diagrams": {
        "title": "図解: 逆二乗則・面光源 MC・ペナンブラ・シャドウマップ・IBL・SSAO・間接光",
        "desc": "逆二乗則グラフ、面光源サンプリング、ペナンブラ (半影)、シャドウマッピング 2 パス、IBL 環境マップ、SSAO、間接照明パスの 7 つの図解.",
        "fallback_png": "09_lighting/outputs/point_light.png",
    },
    "ch10_diagrams": {
        "title": "図解: 計算量・BVH 構築・SAH・近傍優先・KD 軸・グリッド密度",
        "desc": "O(N) vs O(log N) 計算量グラフ、BVH 構築ステップ、SAH 比較、近傍優先探索、KD-tree 軸サイクル、一様グリッド密度ヒートマップの 6 つの図解.",
        "fallback_png": "10_acceleration/outputs/bvh_vis.png",
    },
    "ch11_diagrams": {
        "title": "図解: Beer-Lambert・σ 比較・バンディング・cumsum・サンプリング比較",
        "desc": "Beer-Lambert 則導出、σ 値別透過率比較、離散化バンディング、exclusive vs inclusive cumsum、一様/層化/重要度サンプリング比較の 5 つの図解.",
        "fallback_png": "11_volume_rendering/outputs/volume_render.png",
    },
    "ch12_diagrams": {
        "title": "図解: sigmoid τ・勾配場・カメラ最適化・テクスチャ最適化",
        "desc": "sigmoid sharpness τ の効果、勾配場の矢印可視化、カメラパラメータ最適化軌跡、テクスチャ逆レンダリング最適化の 4 つの図解.",
        "fallback_png": "12_differentiable/outputs/after.png",
    },
    "ch13_diagrams": {
        "title": "図解: PE 効果・MLP 構造・新視点・view-dependent 色・訓練収束",
        "desc": "ポジショナルエンコーディング効果、MLP ネットワーク構造図、新視点合成、view-dependent 色変化、訓練収束過程の 5 つの図解.",
        "fallback_png": "13_nerf/outputs/novel_view.png",
    },
    "ch14_diagrams": {
        "title": "図解: 共分散投影・固有値分解・Densification・異方性・SH・訓練曲線",
        "desc": "3D→2D 共分散投影 (ヤコビアン)、固有値分解による楕円パラメータ、Densification 戦略 (クローン/スプリット/プルーニング)、異方性比較、球面調和関数、訓練曲線の 6 つの図解.",
        "fallback_png": "14_gaussian_splatting/outputs/render.png",
    },
}

# mode 別メタデータ: data-viz-mode 指定時のタイトル・説明
# キーは "{viz_id}:{mode}" 形式
VIZ_MODE_META: dict[str, dict] = {
    # Ch01
    "ch01_diagrams:dot_product": {"title": "図解: 内積と角度の関係", "desc": "2 つのベクトルの角度を変えると内積の値がどう変わるかを可視化します."},
    "ch01_diagrams:cross_product": {"title": "図解: 外積と右手の法則", "desc": "2 つのベクトルの外積方向と大きさを可視化します."},
    "ch01_diagrams:face_normal": {"title": "図解: 面法線の計算", "desc": "三角形の 2 辺の外積から面法線を求める過程を可視化します."},
    "ch01_diagrams:homogeneous": {"title": "図解: 同次座標 (w=1 vs w=0)", "desc": "点 (w=1) と方向ベクトル (w=0) で平行移動の効き方が異なることを可視化します."},
    "ch01_diagrams:transform_order": {"title": "図解: 変換の合成順序", "desc": "T·R·S と S·R·T で結果がどう変わるかを比較します."},
    "ch01_diagrams:gimbal_lock": {"title": "図解: ジンバルロック", "desc": "Pitch 角を 90° に近づけると回転の自由度が失われる様子を可視化します."},
    "ch01_diagrams:slerp": {"title": "図解: SLERP 補間", "desc": "クォータニオンの球面線形補間で滑らかに回転が補間される様子を可視化します."},
    "ch01_diagrams:axis_angle": {"title": "図解: 軸-角度表現", "desc": "任意軸まわりの回転を軸ベクトルと角度で表す方法を可視化します."},
    # Ch02
    "ch02_diagrams:pinhole_camera": {"title": "図解: ピンホールカメラモデル", "desc": "焦点距離を変えて画角がどう変わるかを確認できます."},
    "ch02_diagrams:coordinate_pipeline": {"title": "図解: 座標変換パイプライン", "desc": "World→Camera→Clip→NDC→Pixel の 5 段階を段階的に表示します."},
    "ch02_diagrams:view_matrix": {"title": "図解: ビュー行列の構築", "desc": "カメラの位置・方向からビュー行列を作る過程を可視化します."},
    "ch02_diagrams:frustum": {"title": "図解: 視錐台 (フラスタム)", "desc": "FOV を変えてフラスタムの形がどう変わるか観察できます."},
    "ch02_diagrams:ndc_pixel": {"title": "図解: NDC → 画素座標変換", "desc": "NDC 座標が画素座標にどうマッピングされるかを可視化します."},
    "ch02_diagrams:gamma_correction": {"title": "図解: ガンマ補正カーブ", "desc": "ガンマ値を変えて明るさの非線形変換を確認できます."},
    "ch02_diagrams:aspect_ratio": {"title": "図解: アスペクト比", "desc": "アスペクト比による画像の歪みを可視化します."},
    # Ch03
    "ch03_diagrams:mesh_structure": {"title": "図解: メッシュの頂点・面構造", "desc": "三角形メッシュの頂点インデックスと面の関係を可視化します."},
    "ch03_diagrams:face_vertex_normal": {"title": "図解: 面法線 vs 頂点法線", "desc": "フラットシェーディングとスムースシェーディングの違いを可視化します."},
    "ch03_diagrams:sdf_raymarch": {"title": "図解: Sphere Tracing", "desc": "SDF を使った Ray Marching の各ステップを可視化します."},
    "ch03_diagrams:representation_compare": {"title": "図解: 4 つの表現の比較", "desc": "メッシュ・点群・SDF・ボクセルで同じ形状を比較します."},
    # Ch04
    "ch04_diagrams:ray_parameter": {"title": "図解: レイのパラメータ表現", "desc": "パラメータ t を変えてレイ上の点の位置を確認できます."},
    "ch04_diagrams:ray_sphere": {"title": "図解: レイと球の交差", "desc": "レイの位置を変えると交差点の数が変わる様子を確認できます."},
    "ch04_diagrams:ray_plane": {"title": "図解: レイと平面の交差", "desc": "レイと平面の交差を可視化します."},
    "ch04_diagrams:attribute_interpolation": {"title": "図解: バリセントリック補間", "desc": "重心座標 (u, v) による頂点属性の補間を色で可視化します."},
    "ch04_diagrams:epsilon_avoidance": {"title": "図解: 自己交差の回避 (ε オフセット)", "desc": "ε オフセットで自己交差を防ぐ仕組みを可視化します."},
    # Ch05
    "ch05_diagrams:z_buffer": {"title": "図解: Z バッファ (深度テスト)", "desc": "2 つの三角形の深度値を変えて前後判定の仕組みを確認できます."},
    "ch05_diagrams:perspective_correction": {"title": "図解: 透視補正補間", "desc": "素朴な線形補間と透視補正補間の違いを比較します."},
    "ch05_diagrams:texture_filter": {"title": "図解: テクスチャフィルタリング", "desc": "テクスチャ拡大時のフィルタリング手法を比較します."},
    "ch05_diagrams:backface_culling": {"title": "図解: バックフェイスカリング", "desc": "カリングの ON/OFF で裏面ポリゴンの表示を切り替えます."},
    "ch05_diagrams:ssaa": {"title": "図解: SSAA アンチエイリアシング", "desc": "サブピクセルサンプリングによるジャギー軽減を可視化します."},
    # Ch06
    "ch06_diagrams:ray_tree": {"title": "図解: Whitted 再帰レイツリー", "desc": "再帰的に分岐するレイの木構造を可視化します."},
    "ch06_diagrams:reflection": {"title": "図解: 反射ベクトルの計算", "desc": "入射角を変えて反射方向がどう決まるかを確認できます."},
    "ch06_diagrams:refraction": {"title": "図解: 屈折 (スネルの法則)", "desc": "入射角と屈折率を変えて屈折方向と全反射を確認できます."},
    "ch06_diagrams:fresnel": {"title": "図解: フレネル効果", "desc": "入射角による反射率の変化 (Schlick 近似) を可視化します."},
    "ch06_diagrams:recursion_depth": {"title": "図解: 再帰深度の影響", "desc": "最大深度を変えてレイトレース結果がどう変わるか確認できます."},
    # Ch07
    "ch07_diagrams:rendering_equation": {"title": "図解: レンダリング方程式", "desc": "レンダリング方程式の各項を図解します."},
    "ch07_diagrams:path_trace_1bounce": {"title": "図解: パストレーシング 1 バウンス", "desc": "1 回の拡散反射バウンスの流れを可視化します."},
    "ch07_diagrams:importance_sampling": {"title": "図解: 重要度サンプリング", "desc": "一様サンプリングとコサイン重み付きサンプリングを比較します."},
    "ch07_diagrams:nee_vs_naive": {"title": "図解: NEE vs 素朴なサンプリング", "desc": "直接光の明示的サンプリング (NEE) の効果を比較します."},
    "ch07_diagrams:mis_weight": {"title": "図解: MIS (Multiple Importance Sampling)", "desc": "複数のサンプリング戦略の重みづけ合成を可視化します."},
    "ch07_diagrams:spp_convergence": {"title": "図解: SPP と収束", "desc": "サンプル数 (SPP) を増やしたときのノイズ減少を可視化します."},
    "ch07_diagrams:tangent_space": {"title": "図解: 接空間", "desc": "法線基準の接空間座標系を可視化します."},
    # Ch08
    "ch08_diagrams:phong_vs_blinn": {"title": "図解: Phong vs Blinn-Phong", "desc": "反射ベクトル基準 (Phong) とハーフベクトル基準 (Blinn-Phong) の違いを比較します."},
    "ch08_diagrams:half_vector": {"title": "図解: ハーフベクトル", "desc": "入射方向と視線方向のハーフベクトルを可視化します."},
    "ch08_diagrams:microfacet": {"title": "図解: マイクロファセットモデル", "desc": "表面を微小な鏡の集合として見るモデルを可視化します."},
    "ch08_diagrams:ggx_ndf": {"title": "図解: GGX 法線分布関数", "desc": "roughness による NDF のピーク形状と裾野の変化を可視化します."},
    "ch08_diagrams:smith_g": {"title": "図解: Smith 幾何減衰項 G", "desc": "浅い角度でのマスキング・シャドウイング効果を可視化します."},
    "ch08_diagrams:ct_decomposition": {"title": "図解: Cook-Torrance 各項の寄与", "desc": "D·G·F の各項がスペキュラ反射にどう寄与するかを分解表示します."},
    "ch08_diagrams:material_grid": {"title": "図解: roughness × metallic マテリアルグリッド", "desc": "roughness と metallic の 2 軸で材質の見た目の変化を一覧表示します."},
    # Ch09
    "ch09_diagrams:area_light_mc": {"title": "図解: 面光源のモンテカルロ積分", "desc": "面光源からのサンプリングと幾何項を可視化します."},
    "ch09_diagrams:penumbra": {"title": "図解: 半影 (ペナンブラ)", "desc": "面光源による柔らかい影の生成原理を可視化します."},
    "ch09_diagrams:shadow_map": {"title": "図解: シャドウマッピング", "desc": "光源視点からの深度マップと影判定の仕組みを可視化します."},
    "ch09_diagrams:ibl": {"title": "図解: 環境マップ照明 (IBL)", "desc": "環境マップからのサンプリングと Split-sum 近似を可視化します."},
    "ch09_diagrams:ssao": {"title": "図解: 環境光オクルージョン (SSAO)", "desc": "スクリーンスペースでの遮蔽計算を可視化します."},
    "ch09_diagrams:indirect_lighting": {"title": "図解: 間接照明", "desc": "光の多重反射による間接照明の効果を可視化します."},
    # Ch10
    "ch10_diagrams:complexity_graph": {"title": "図解: 交差判定の計算量比較", "desc": "O(N) 全探索 vs O(log N) BVH の計算量をグラフで比較します."},
    "ch10_diagrams:sah_comparison": {"title": "図解: SAH (Surface Area Heuristic)", "desc": "SAH による最適分割と中点分割のコスト比較を可視化します."},
    "ch10_diagrams:nearest_first": {"title": "図解: Nearest-first トラバース", "desc": "レイの進行方向に近い子ノードを先に探索する最適化を可視化します."},
    # Ch11
    "ch11_diagrams:sigma_comparison": {"title": "図解: 密度 σ と透過率の関係", "desc": "密度パラメータを変えて Beer-Lambert 則の減衰カーブを確認できます."},
    "ch11_diagrams:banding": {"title": "図解: バンディングアーティファクト", "desc": "離散化のサンプル数不足によるバンディングを可視化します."},
    "ch11_diagrams:cumsum": {"title": "図解: exclusive cumsum", "desc": "累積和の計算パターンを可視化します."},
    "ch11_diagrams:sampling_comparison": {"title": "図解: サンプリング戦略の比較", "desc": "等間隔・層化・階層的サンプリングの精度とコストを比較します."},
    # Ch12
    "ch12_diagrams:camera_optimization": {"title": "図解: カメラパラメータ最適化", "desc": "カメラ位置・方向の勾配降下による最適化軌跡を可視化します."},
    "ch12_diagrams:texture_optimization": {"title": "図解: テクスチャ逆レンダリング", "desc": "テクスチャの勾配降下による復元過程を可視化します."},
    # Ch13
    "ch13_diagrams:pe_effect": {"title": "図解: 位置エンコーディングの効果", "desc": "エンコーディングの有無で高周波ディテールの学習がどう変わるかを可視化します."},
    "ch13_diagrams:mlp_structure": {"title": "図解: NeRF の MLP アーキテクチャ", "desc": "256 次元 8 層の MLP とスキップ接続の構造を可視化します."},
    "ch13_diagrams:novel_view": {"title": "図解: 新視点合成", "desc": "訓練データにない角度からのレンダリング結果を可視化します."},
    "ch13_diagrams:view_dependent_color": {"title": "図解: 視線方向依存の色", "desc": "同じ点でも見る角度によって色が変わる鏡面反射効果を可視化します."},
    "ch13_diagrams:training_convergence": {"title": "図解: NeRF 学習曲線", "desc": "エポックの進行に伴う PSNR の上昇を可視化します."},
    # Ch14
    "ch14_diagrams:eigenvalue_decomposition": {"title": "図解: 共分散行列の固有値分解", "desc": "固有値が楕円の長軸・短軸に対応する関係を可視化します."},
    "ch14_diagrams:densification": {"title": "図解: Densification (Clone/Split/Prune)", "desc": "ガウシアンの適応的な追加・削除の戦略を可視化します."},
    "ch14_diagrams:anisotropy_comparison": {"title": "図解: 等方性 vs 異方性ガウシアン", "desc": "異方性ガウシアンが少ない数で複雑な形状を近似できることを比較します."},
    "ch14_diagrams:sh_color": {"title": "図解: 球面調和関数による色表現", "desc": "視点角度を変えて SH による方向依存の色変化を観察できます."},
    "ch14_diagrams:training_curve": {"title": "図解: 3DGS 学習曲線", "desc": "イテレーションに伴う PSNR の上昇と densification の関係を可視化します."},
}

# 最適化プロセス可視化メタデータ (章 12-14 用)
OPTIM_PROGRESS_META: dict[str, dict] = {
    "12_differentiable": {
        "title": "最適化の進行を見る",
        "desc": (
            "スライダーを動かすか再生ボタンを押して、ソフト球の位置・色・半径が"
            "ターゲットに近づく過程を観察してください。初期状態では球は左下にあり"
            "小さく青い色ですが、勾配降下により右上の大きな赤橙色の球へ収束していきます。"
        ),
        "fallback_png": "../assets/outputs/12_differentiable/after.png",
    },
    "13_nerf": {
        "title": "最適化の進行を見る",
        "desc": (
            "NeRF の学習が進むにつれ、ノベルビュー (訓練データにない視点) のレンダリング品質が"
            "どう変化するかを観察してください。初期状態ではランダムな色のノイズですが、MLP が"
            "密度場と色場を学習するにつれ球のシルエットと陰影が浮かび上がります。"
        ),
        "fallback_png": "../assets/outputs/13_nerf/novel_view.png",
    },
    "14_gaussian_splatting": {
        "title": "最適化の進行を見る",
        "desc": (
            "3D Gaussian が学習によって球シーンを再構成していく過程を観察してください。"
            "初期状態ではランダムに配置されたガウシアンが散らばっていますが、位置・スケール・"
            "色・不透明度が最適化され、100 イテレーションごとの densification で"
            "適応的にプリミティブ数が増えていきます。"
        ),
        "fallback_png": "../assets/outputs/14_gaussian_splatting/render.png",
    },
}


# ---------------------------------------------------------------------------
# 実行導線: demo.py の import 依存順でファイルを並べる
# ---------------------------------------------------------------------------

ENTRY_FILENAME = "demo.py"


def _parse_local_imports(py_path: Path) -> list[str]:
    """py_path の AST から、同じディレクトリの兄弟モジュール import を出現順に返す.

    例: `import transforms as T` → ["transforms"]
        `from whitted import render` → ["whitted"]
    """
    try:
        tree = ast.parse(py_path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return []
    siblings = {
        p.stem
        for p in py_path.parent.glob("*.py")
        if p.name not in {ENTRY_FILENAME, "__init__.py"}
    }
    seen: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.name.split(".")[0]
                if name in siblings and name not in seen:
                    seen.append(name)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            if node.module:
                name = node.module.split(".")[0]
                if name in siblings and name not in seen:
                    seen.append(name)
    return seen


def _ordered_pytorch_filenames(slug: str) -> list[str]:
    """pytorch/ 内のファイルを demo 起点の import 順で並べた filename リスト.

    demo.py → demo が import する兄弟 → 残り (ABC 順) の順.
    """
    base = CHAPTERS_DIR / slug / "pytorch"
    if not base.is_dir():
        return []
    demo = base / ENTRY_FILENAME
    ordered: list[str] = []
    if demo.is_file():
        ordered.append(ENTRY_FILENAME)
        for mod in _parse_local_imports(demo):
            fname = f"{mod}.py"
            if (base / fname).is_file() and fname not in ordered:
                ordered.append(fname)
    for p in sorted(base.glob("*.py")):
        if p.name == "__init__.py" or p.name in ordered:
            continue
        ordered.append(p.name)
    return ordered


def _role_for(filename: str) -> str:
    if filename == ENTRY_FILENAME:
        return "entry"
    if filename.startswith("test_"):
        return "test"
    return "module"


ROLE_LABELS = {
    "entry": ("エントリー", "entry"),
    "module": ("モジュール", "module"),
    "test": ("テスト", "test"),
}


def breadcrumbs_for(phase: str, nn: str, title: str) -> str:
    return (
        '<p class="breadcrumbs">'
        '<a href="../index.html">CG Tutorial</a><span>/</span>'
        f'<a href="../curriculum.html">{html.escape(phase)}</a><span>/</span>'
        f"第{nn}章 {html.escape(title)}"
        "</p>"
    )


def prevnext_for(idx: int) -> str:
    parts = ['<nav class="prevnext">']
    if idx > 0:
        prev = CHAPTERS[idx - 1]
        parts.append(
            f'<a class="prev" href="./{prev["slug"]}.html">'
            f'← 第{prev["nn"]}章 {html.escape(prev["title"])}</a>'
        )
    else:
        parts.append('<a class="prev" href="../curriculum.html">← カリキュラム</a>')
    if idx < len(CHAPTERS) - 1:
        nxt = CHAPTERS[idx + 1]
        parts.append(
            f'<a class="next" href="./{nxt["slug"]}.html">'
            f'第{nxt["nn"]}章 {html.escape(nxt["title"])} →</a>'
        )
    else:
        parts.append('<a class="next" href="../curriculum.html">カリキュラムへ戻る →</a>')
    parts.append("</nav>")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# 各ページ生成
# ---------------------------------------------------------------------------

INDEX_INTRO = """
<section class="hero">
  <h1>CG Tutorial</h1>
  <p class="lead">
    古典的ラスタライズから 3D Gaussian Splatting まで、
    <strong>14 章</strong>で体系的に CG レンダリングを学ぶチュートリアル集。
    PyTorch / Taichi / PyTorch3D の <strong>3 系統実装</strong>で同じアルゴリズムを見比べられます。
  </p>
  <p class="cta">
    <a class="button primary" href="./chapters/01_math_basics.html">第1章から始める</a>
    <a class="button" href="./curriculum.html">カリキュラムを見る</a>
  </p>
</section>
"""

INDEX_DEPENDENCY_MAP = """
<section class="dependency-map">
<h2>章の依存関係</h2>
<p class="dep-lead">各章の前提知識と学習パスを示します。矢印は「先に学ぶ必要がある」関係です。</p>
<div class="mermaid">
flowchart TD
    C01["01 数学・幾何"]
    C02["02 カメラ"]
    C03["03 シーン表現"]
    C04["04 交差判定"]
    C05["05 ラスタライズ"]
    C06["06 レイトレーシング"]
    C07["07 モンテカルロ"]
    C08["08 シェーディング"]
    C09["09 ライティング"]
    C10["10 加速構造"]
    C11["11 ボリューム"]
    C12["12 微分可能"]
    C13["13 NeRF"]
    C14["14 3DGS"]

    C01 --> C02
    C01 --> C03
    C02 --> C05
    C02 --> C04
    C04 --> C06
    C06 --> C07
    C07 --> C09
    C06 --> C08
    C04 --> C10
    C03 --> C11
    C03 --> C12
    C11 --> C13
    C12 --> C13
    C11 --> C14
    C12 --> C14

    click C01 href "./chapters/01_math_basics.html"
    click C02 href "./chapters/02_camera.html"
    click C03 href "./chapters/03_scene_representation.html"
    click C04 href "./chapters/04_intersection.html"
    click C05 href "./chapters/05_rasterization.html"
    click C06 href "./chapters/06_ray_tracing.html"
    click C07 href "./chapters/07_monte_carlo.html"
    click C08 href "./chapters/08_shading.html"
    click C09 href "./chapters/09_lighting.html"
    click C10 href "./chapters/10_acceleration.html"
    click C11 href "./chapters/11_volume_rendering.html"
    click C12 href "./chapters/12_differentiable.html"
    click C13 href "./chapters/13_nerf.html"
    click C14 href "./chapters/14_gaussian_splatting.html"
</div>
</section>
"""

# フェーズ別グループ定義
CARD_GROUPS: list[tuple[str, list[str]]] = [
    ("基礎", ["01"]),
    ("画像形成・可視性", ["02", "03", "04", "05"]),
    ("光輸送", ["06", "07", "08", "09"]),
    ("高速化", ["10"]),
    ("表現と最適化", ["11", "12", "13", "14"]),
]


def build_index() -> None:
    body = INDEX_INTRO
    # 章カード (フェーズ別グループ)
    cards = ['<section class="cards"><h2>全 14 章</h2>']
    ch_by_nn = {ch["nn"]: ch for ch in CHAPTERS}
    for group_title, nns in CARD_GROUPS:
        cards.append(f'<h3 class="card-group-title">{html.escape(group_title)}</h3>')
        cards.append('<div class="card-grid">')
        for nn in nns:
            ch = ch_by_nn[nn]
            cards.append(
                f'<a class="card" href="./chapters/{ch["slug"]}.html">'
                f'<span class="nn">第{ch["nn"]}章</span>'
                f'<span class="title">{html.escape(ch["title"])}</span>'
                f'<span class="phase">{html.escape(ch["phase"])}</span>'
                "</a>"
            )
        cards.append("</div>")
    cards.append("</section>")
    body += "\n" + "\n".join(cards)
    body += INDEX_DEPENDENCY_MAP
    html_doc = render_page(
        title="CG Tutorial", slug="index", body=body, headings=[]
    )
    (WEB / "index.html").write_text(html_doc, encoding="utf-8")
    print("✓ wrote web/index.html")


def build_simple_page(md_path: Path, out_path: Path, title: str, slug: str) -> None:
    if not md_path.exists():
        body = f"<p><em>{html.escape(md_path.name)} が存在しないため未生成です.</em></p>"
        headings: list[Heading] = []
    else:
        body, headings = md_to_html(md_path.read_text(encoding="utf-8"))
    html_doc = render_page(title=title, slug=slug, body=body, headings=headings)
    out_path.write_text(html_doc, encoding="utf-8")
    print(f"✓ wrote {out_path.relative_to(ROOT)}")


def _list_backend_files(slug: str, backend: str) -> dict[str, Path]:
    """chapters/<slug>/<backend>/ 以下の .py ファイルを {filename: path} で返す."""
    base = CHAPTERS_DIR / slug / backend
    if not base.is_dir():
        return {}
    out: dict[str, Path] = {}
    for p in sorted(base.rglob("*.py")):
        if "__pycache__" in p.parts or p.name == "__init__.py":
            continue
        out[p.name] = p
    return out


def collect_file_groups(slug: str) -> list[dict]:
    """3 バックエンド間で同名ファイルをグループ化し、demo.py 起点の実行順に並べる.

    並び順:
      1. demo.py (エントリーポイント)
      2. demo.py が直接 import している兄弟モジュール (ソース出現順)
      3. 残りのモジュール (ABC 順)
      4. test_*.py (ABC 順)

    各 group に `role` ("entry" / "module" / "test") を付与する.
    """
    by_backend = {b: _list_backend_files(slug, b) for b, _, _ in BACKENDS}
    all_names = {name for files in by_backend.values() for name in files}
    if not all_names:
        return []

    ordered_entry_module = _ordered_pytorch_filenames(slug)
    ordered: list[str] = []
    for name in ordered_entry_module:
        if name in all_names and name not in ordered:
            ordered.append(name)
    # pytorch 以外にしかないモジュール
    for name in sorted(all_names - set(ordered)):
        if not name.startswith("test_"):
            ordered.append(name)
    # テスト類を末尾に
    for name in sorted(all_names - set(ordered)):
        ordered.append(name)

    groups: list[dict] = []
    for name in ordered:
        files = {b: by_backend[b].get(name) for b, _, _ in BACKENDS}
        groups.append(
            {
                "name": name,
                "files": files,
                "count": sum(1 for f in files.values() if f is not None),
                "role": _role_for(name),
            }
        )
    return groups


def _read_code(path: Path) -> tuple[str, bool]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    truncated = False
    if len(lines) > MAX_CODE_LINES:
        lines = lines[:MAX_CODE_LINES]
        truncated = True
    return "\n".join(lines), truncated


def render_implementation_guide(slug: str) -> tuple[str, list[Heading]]:
    """docs/textbook/{slug}_implementations.md があれば HTML に変換して返す.

    戻り値: (html, headings). ファイルがなければ ("", []).
    """
    md_path = DOCS / "textbook" / f"{slug}_implementations.md"
    if not md_path.exists():
        return ("", [])
    body_html, headings = md_to_html(md_path.read_text(encoding="utf-8"))
    out = (
        '<section class="implementation-guide" id="impl-guide">\n'
        f"{body_html}\n"
        "</section>"
    )
    return (out, headings)


def render_compare_section(slug: str) -> tuple[str, bool]:
    """章ディレクトリから 3 系統のコードを抽出し、タブ + 3 カラムで並べる HTML を返す.

    戻り値: (html, has_code). has_code=False の場合は「未実装」メッセージを呼び出し元が描画.
    """
    groups = collect_file_groups(slug)
    if not groups:
        return ("", False)

    out: list[str] = []
    out.append('<section class="chapter-compare" id="impl">')
    out.append("<h2>3 系統実装の見比べ</h2>")
    out.append(
        '<p class="compare-note">'
        "上の <strong>実装ガイド</strong> で各フレームワークの考え方を把握してから、"
        "以下のソースコードを読むと理解が深まります. "
        "タブは <strong>実行の流れ</strong> に沿って並んでいます: "
        "まず <code>demo.py</code> (エントリーポイント) → それが呼び出すモジュール → "
        "テストの順です. 上のタブを切り替えると、対応する "
        "<strong>PyTorch</strong> / <strong>Taichi</strong> / <strong>PyTorch3D</strong> "
        "の 3 系統実装が縦に並びます."
        "</p>"
    )

    # タブバー (demo → module → test の実行順で並ぶ)
    out.append('<div class="compare-tabs" role="tablist">')
    for i, g in enumerate(groups):
        active = " active" if i == 0 else ""
        label = html.escape(g["name"])
        role = g["role"]
        role_label, role_cls = ROLE_LABELS[role]
        out.append(
            f'<button class="compare-tab{active} role-{role_cls}" role="tab" '
            f'data-compare-target="cmp-{slug}-{i}">'
            f'<span class="role-badge">{role_label}</span>'
            f'<span class="tab-filename">{label}</span>'
            f'</button>'
        )
    out.append("</div>")

    # 各グループのパネル
    for i, g in enumerate(groups):
        hidden = "" if i == 0 else ' hidden'
        out.append(
            f'<div class="compare-panel" id="cmp-{slug}-{i}" role="tabpanel"{hidden}>'
        )
        out.append('<div class="compare-columns">')
        for backend_id, label, tag in BACKENDS:
            path: Path | None = g["files"].get(backend_id)
            rel = (
                str(path.relative_to(ROOT)) if path is not None else None
            )
            out.append(f'<div class="compare-col {tag}">')
            out.append(
                '<div class="compare-col-head">'
                f'<span class="backend-label">{label}</span>'
                + (
                    f'<code class="filepath">{html.escape(rel)}</code>'
                    if rel
                    else '<span class="missing">(未実装)</span>'
                )
                + "</div>"
            )
            if path is not None:
                code, truncated = _read_code(path)
                escaped = html.escape(code)
                out.append(
                    '<pre class="code-block"><code class="language-python">'
                    f"{escaped}</code></pre>"
                )
                if truncated:
                    out.append(
                        f'<p class="truncated-note">...最初の {MAX_CODE_LINES} 行のみ表示. '
                        f'完全なコードは <code>{html.escape(rel)}</code> を参照.</p>'
                    )
            else:
                out.append(
                    '<div class="compare-empty">'
                    f'このファイルは {label} 実装には存在しません.'
                    "</div>"
                )
            out.append("</div>")
        out.append("</div>")  # compare-columns
        out.append("</div>")  # compare-panel

    out.append("</section>")
    return ("\n".join(out), True)


def copy_chapter_outputs() -> dict[str, list[str]]:
    """chapters/NN/outputs/*.png を web/assets/outputs/NN/ にコピー.

    戻り値: {slug: [filename, ...]} — 章ごとの配置済みファイル名リスト.
    ローカル http サーバーが web/ を docroot にする前提で、docroot 外に
    参照が出ないよう一箇所に集めておく.
    """
    ASSETS_OUTPUTS.mkdir(parents=True, exist_ok=True)
    placed: dict[str, list[str]] = {}
    for ch in CHAPTERS:
        slug = ch["slug"]
        src = CHAPTERS_DIR / slug / "outputs"
        dst = ASSETS_OUTPUTS / slug
        names: list[str] = []
        if src.is_dir():
            dst.mkdir(parents=True, exist_ok=True)
            for img in sorted(src.glob("*.png")):
                shutil.copy2(img, dst / img.name)
                names.append(img.name)
            # progress/ サブディレクトリ (最適化中間フレーム) もコピー
            progress_src = src / "progress"
            if progress_src.is_dir():
                progress_dst = dst / "progress"
                progress_dst.mkdir(parents=True, exist_ok=True)
                for f in sorted(progress_src.iterdir()):
                    shutil.copy2(f, progress_dst / f.name)
        placed[slug] = names
    return placed


def render_run_section(ch: dict) -> str:
    """章ページ冒頭の「実行のしかた」セクションを生成.

    - 出力画像 (chapters/NN/outputs/*.png) を最大 2 枚
    - 実行コマンド (uv run python chapters/NN/pytorch/demo.py)
    - コールグラフ (demo.py → imported modules)
    - 読み順ガイド 3 ステップ
    """
    slug = ch["slug"]
    chapter_root = CHAPTERS_DIR / slug
    pytorch_dir = chapter_root / "pytorch"
    demo_path = pytorch_dir / ENTRY_FILENAME
    outputs_dir = chapter_root / "outputs"

    out: list[str] = []
    out.append('<div class="run-entry" id="run">')
    out.append('<h2>実行のしかた (デモ起点で読む)</h2>')
    out.append(
        '<p class="run-lead">'
        "この章は 3 系統 (PyTorch / Taichi / PyTorch3D) で実装されています. "
        "下のコマンドで実行すると出力画像が <code>outputs/</code> に保存されます."
        "</p>"
    )

    # 出力画像プレビュー (web/assets/outputs/<slug>/ に配置済み)
    if outputs_dir.is_dir():
        images = sorted(outputs_dir.glob("*.png"))[:2]
        if images:
            out.append('<div class="run-preview">')
            for img in images:
                rel = f"../assets/outputs/{slug}/{img.name}"
                out.append(
                    f'<figure class="run-image">'
                    f'<img src="{rel}" alt="{html.escape(img.stem)}" loading="lazy" />'
                    f'<figcaption>{html.escape(img.name)}</figcaption>'
                    '</figure>'
                )
            out.append('</div>')

    # 3 系統の実行コマンド
    run_cmds: list[tuple[str, str, str]] = []  # (label, cmd, callgraph)
    for backend_dir, backend_label, _css in BACKENDS:
        backend_path = chapter_root / backend_dir
        if not backend_path.is_dir():
            continue
        # demo.py があればそれを使う。なければ最初の .py ファイル
        entry = backend_path / ENTRY_FILENAME
        if not entry.is_file():
            candidates = sorted(
                p for p in backend_path.glob("*.py")
                if p.name not in ("__init__.py",) and not p.name.startswith("_")
            )
            entry = candidates[0] if candidates else None
        if entry is None:
            continue
        cmd = f"uv run python chapters/{slug}/{backend_dir}/{entry.name}"
        # コールグラフ (PyTorch のみ — 他は省略)
        chain = ""
        if backend_dir == "pytorch":
            imports = _parse_local_imports(entry)
            if imports:
                chain = " → ".join([entry.name, *[f"{m}.py" for m in imports]])
        run_cmds.append((backend_label, cmd, chain))

    if run_cmds:
        out.append('<div class="run-commands">')
        for label, cmd, chain in run_cmds:
            out.append(
                f'<div class="run-command">'
                f'<span class="run-label">{html.escape(label)}</span>'
                f'<code>{html.escape(cmd)}</code>'
                '</div>'
            )
        out.append('</div>')
        # PyTorch のコールグラフだけ表示
        for label, cmd, chain in run_cmds:
            if chain:
                out.append(
                    '<div class="run-callgraph">'
                    '<span class="run-label">呼び出しの流れ</span>'
                    f'<code>{html.escape(chain)}</code>'
                    '</div>'
                )
                break

    # 読み順ガイド
    out.append(
        '<ol class="run-guide">'
        "<li><strong>まず出力画像</strong>を見て、何を作ろうとしているかを把握する</li>"
        "<li><strong>下の <em>エントリー</em> タブ</strong> (demo.py) を開き、処理の骨組みを追う</li>"
        "<li>呼び出されている <strong>モジュール</strong> のタブを 1 つずつ開き、"
        "分からない数式や関数は章本文に戻って確認する</li>"
        '</ol>'
    )
    out.append('</div>')
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Inline viz marker expansion
# ---------------------------------------------------------------------------

# md_to_html() が HTML コメントをエスケープするため、2 パターンで検出:
# 1. 生の HTML コメント (直接 HTML を差し込んだ場合)
# 2. エスケープされた形 <p>&lt;!-- viz: ... --&gt;</p> (md_to_html 経由)
_VIZ_MARKER = re.compile(
    r"(?:<p>)?&lt;!--\s*viz:\s*(\S+)(?:\s+(.+?))?\s*--&gt;(?:</p>)"
    r"|<!--\s*viz:\s*(\S+)(?:\s+(.+?))?\s*-->"
)


def _viz_fallback_path(meta: dict) -> str:
    """VIZ_META の fallback_png からブラウザ用の相対パスを構築."""
    parts_png = meta["fallback_png"].split("/outputs/", 1)
    if len(parts_png) == 2:
        slug_png, fname_png = parts_png
        return f"../assets/outputs/{slug_png}/{fname_png}"
    return f"../assets/outputs/{meta['fallback_png']}"


def _render_inline_viz(viz_id: str, opts: dict, ch: dict) -> str:
    """1 つの viz を cg-viz-inline figure として返す."""
    if viz_id == "optim_progress":
        slug = opts.get("chapter", ch["slug"])
        meta = OPTIM_PROGRESS_META.get(slug)
        if meta is None:
            return f"<!-- optim_progress not found for {slug} -->"
        progress_dir = CHAPTERS_DIR / slug / "outputs" / "progress"
        if not progress_dir.is_dir():
            return f"<!-- optim_progress dir not found: {progress_dir} -->"
        return (
            '<figure class="cg-viz-wrap cg-viz-inline">'
            f'<figcaption class="cg-viz-title">{html.escape(meta["title"])}</figcaption>'
            f'<p class="cg-viz-desc">{html.escape(meta["desc"])}</p>'
            f'<div class="cg-viz" data-viz="optim_progress" '
            f'data-chapter="{html.escape(slug)}" '
            f'data-fallback-png="{html.escape(meta["fallback_png"])}">'
            '</div></figure>'
        )

    meta = VIZ_META.get(viz_id)
    if meta is None:
        return f"<!-- viz not found: {viz_id} -->"

    fallback_rel = _viz_fallback_path(meta)
    mode = opts.get("mode", "")
    mode_attr = f' data-viz-mode="{html.escape(mode)}"' if mode else ""

    # mode 指定時は mode 別のタイトル・説明を使う
    if mode:
        mode_key = f"{viz_id}:{mode}"
        mode_meta = VIZ_MODE_META.get(mode_key, {})
        title = mode_meta.get("title", mode.replace("_", " ").title())
        desc = mode_meta.get("desc", meta["desc"])
    else:
        title = meta["title"]
        desc = meta["desc"]

    return (
        '<figure class="cg-viz-wrap cg-viz-inline">'
        f'<figcaption class="cg-viz-title">{html.escape(title)}</figcaption>'
        f'<p class="cg-viz-desc">{html.escape(desc)}</p>'
        f'<div class="cg-viz" data-viz="{html.escape(viz_id)}"{mode_attr} '
        f'data-fallback-png="{fallback_rel}" '
        'data-interactive="true" role="figure" tabindex="0">'
        f'<noscript><img src="{fallback_rel}" alt="{html.escape(viz_id)}" /></noscript>'
        '</div></figure>'
    )


def _expand_viz_markers(text: str, ch: dict) -> str:
    """textbook HTML 内の <!-- viz: xxx --> を実際の viz figure HTML に置換."""
    def replacer(m: re.Match[str]) -> str:
        # エスケープ形式 (group 1,2) または生 HTML (group 3,4) のどちらかにマッチ
        viz_id = m.group(1) or m.group(3)
        params = m.group(2) or m.group(4) or ""
        opts = dict(kv.split("=", 1) for kv in params.split() if "=" in kv)
        return _render_inline_viz(viz_id, opts, ch)
    return _VIZ_MARKER.sub(replacer, text)


def render_viz_section(ch: dict) -> str:
    """章メタデータの viz_ids に基づき、インタラクティブ可視化プレースホルダを生成."""
    viz_ids: list[str] = ch.get("viz_ids", []) or []
    if not viz_ids:
        return ""
    out: list[str] = []
    out.append('<section class="viz-section" id="viz">')
    out.append('<h2>インタラクティブ可視化</h2>')
    out.append(
        '<p class="viz-lead">'
        "ブラウザ上で直接操作して、パラメータを変えたときに結果がどう変わるかを確認できます. "
        "WebGPU 非対応のブラウザでは静止画にフォールバックします."
        "</p>"
    )
    for viz_id in viz_ids:
        meta = VIZ_META.get(viz_id)
        if meta is None:
            continue
        # meta['fallback_png'] は "01_math_basics/outputs/transforms_demo.png" 形式
        parts_png = meta["fallback_png"].split("/outputs/", 1)
        if len(parts_png) == 2:
            slug_png, fname_png = parts_png
            fallback_rel = f"../assets/outputs/{slug_png}/{fname_png}"
        else:
            fallback_rel = f"../assets/outputs/{meta['fallback_png']}"
        out.append(
            '<figure class="cg-viz-wrap">'
            f'<figcaption class="cg-viz-title">{html.escape(meta["title"])}</figcaption>'
            f'<p class="cg-viz-desc">{html.escape(meta["desc"])}</p>'
            f'<div class="cg-viz" data-viz="{html.escape(viz_id)}" '
            f'data-fallback-png="{fallback_rel}" '
            'data-interactive="true" role="figure" tabindex="0">'
            '<noscript>'
            f'<img src="{fallback_rel}" alt="{html.escape(viz_id)} fallback" />'
            '</noscript>'
            '</div>'
            '</figure>'
        )
    out.append('</section>')
    return "\n".join(out)


def render_optim_progress_section(ch: dict) -> str:
    """章 12-14 用: 最適化プロセスの中間フレーム再生セクションを生成."""
    slug = ch["slug"]
    meta = OPTIM_PROGRESS_META.get(slug)
    if meta is None:
        return ""
    # progress/ ディレクトリが存在するか確認
    progress_dir = CHAPTERS_DIR / slug / "outputs" / "progress"
    if not progress_dir.is_dir():
        return ""
    out: list[str] = []
    out.append('<section class="viz-section" id="optim-progress">')
    out.append(f'<h2>{html.escape(meta["title"])}</h2>')
    out.append(f'<p>{html.escape(meta["desc"])}</p>')
    out.append('<div class="cg-viz-wrap">')
    out.append(
        f'  <div class="cg-viz" data-viz="optim_progress" '
        f'data-chapter="{html.escape(slug)}" '
        f'data-fallback-png="{html.escape(meta["fallback_png"])}">'
        f'  </div>'
    )
    out.append('</div>')
    out.append('</section>')
    return "\n".join(out)


def build_chapter_page(idx: int, ch: dict) -> None:
    textbook = DOCS / "textbook" / f"{ch['slug']}.md"
    chapter_md = DOCS / "chapters" / f"{ch['slug']}.md"

    parts: list[str] = []
    all_headings: list[Heading] = []

    # ── 1. textbook セクション (先頭) ──
    parts.append('<section class="textbook">')

    # run-entry を textbook 冒頭に吸収
    run_html = render_run_section(ch)
    if run_html:
        parts.append(run_html)

    if textbook.exists():
        body_html, h2 = md_to_html(textbook.read_text(encoding="utf-8"))
        # MD 内の <!-- viz: ... --> マーカーをインライン viz HTML に展開
        body_html = _expand_viz_markers(body_html, ch)
        parts.append(body_html)
        for h in h2:
            if h.level == 1:
                continue
            all_headings.append(h)
    else:
        parts.append(
            "<blockquote><p><strong>教科書パート準備中</strong> — 本章の解説テキストは執筆中です。"
            "上の章サマリと実装ガイドで学習を進められます。コードは "
            f"<code>chapters/{ch['slug']}/</code> を参照してください。"
            "</p></blockquote>"
        )

    parts.append("</section>")

    # ── 2. chapter-summary (textbook の後、振り返り用) ──
    if chapter_md.exists():
        summary_html, h1 = md_to_html(chapter_md.read_text(encoding="utf-8"))
        parts.append('<section class="chapter-summary" id="summary">')
        parts.append('<h2>章サマリ</h2>')
        parts.append(summary_html)
        parts.append("</section>")
        all_headings.append(Heading(level=2, text="章サマリ", slug="summary"))

    # 実装ガイド (docs/textbook/{slug}_implementations.md)
    impl_guide_html, impl_headings = render_implementation_guide(ch["slug"])
    if impl_guide_html:
        parts.append(impl_guide_html)
        all_headings.append(
            Heading(level=2, text="実装ガイド", slug="impl-guide")
        )
        for h in impl_headings:
            if h.level <= 2:
                continue
            all_headings.append(h)

    # 3 系統実装のコード埋め込み
    compare_html, has_code = render_compare_section(ch["slug"])
    if has_code:
        parts.append(compare_html)
        all_headings.append(Heading(level=2, text="3 系統実装の見比べ", slug="impl"))
    else:
        parts.append(
            '<section class="chapter-compare" id="impl">'
            "<h2>3 系統実装の見比べ</h2>"
            '<p class="compare-note"><em>'
            f"第{ch['nn']}章 ({ch['slug']}) は現時点で 3 系統のコードがまだ存在しません. "
            "実装が追加されると、このセクションに自動で並びます."
            "</em></p></section>"
        )
        all_headings.append(Heading(level=2, text="3 系統実装の見比べ", slug="impl"))

    body = "\n".join(parts)
    title = f"第{ch['nn']}章 {ch['title']}"
    html_doc = render_page(
        title=title,
        slug=ch["slug"],
        body=body,
        headings=all_headings,
        breadcrumbs=breadcrumbs_for(ch["phase"], ch["nn"], ch["title"]),
        footer=prevnext_for(idx),
        in_subdir=True,
    )
    out = CHAPTERS_OUT / f"{ch['slug']}.html"
    out.write_text(html_doc, encoding="utf-8")
    print(f"✓ wrote {out.relative_to(ROOT)}")


GLOSSARY_BODY = """
<h1>用語集</h1>
<p>各章で登場する主要な用語を五十音順にまとめています. 将来的には <code>docs/glossary.md</code> を一次ソースに切り替える予定です.</p>
<dl class="glossary">
  <dt>BRDF (Bidirectional Reflectance Distribution Function)</dt>
  <dd>ある方向から入射した光が、別の方向に反射する割合を表す関数. 第8章.</dd>
  <dt>BVH (Bounding Volume Hierarchy)</dt>
  <dd>AABB を木構造に組んで交差判定を O(log N) にする空間加速構造. 第10章.</dd>
  <dt>MIS (Multiple Importance Sampling)</dt>
  <dd>複数のサンプリング戦略を重み付きで混ぜ、分散を下げるテクニック. 第7章.</dd>
  <dt>NeRF (Neural Radiance Fields)</dt>
  <dd>MLP で放射輝度場を表現し、ボリュームレンダリングで学習する. 第13章.</dd>
  <dt>3DGS (3D Gaussian Splatting)</dt>
  <dd>3D ガウシアンを陽に持ち、投影してアルファブレンドする高速表現. 第14章.</dd>
  <dt>SDF (Signed Distance Function)</dt>
  <dd>空間の各点から表面までの符号付き距離. 第3章.</dd>
</dl>
"""

PLAYGROUND_BODY = """
<h1>プレイグラウンド</h1>
<p>
  ブラウザ上で CG アルゴリズムを自由に試せる WebGPU サンドボックスを提供予定です.
  本ページは現在設計段階 (<a href="./index.html">web_page.md §3.4</a>) で、
  以下のコンポーネントが整ったタイミングで公開されます.
</p>
<ul>
  <li><code>gpu:transform</code> — カメラ行列の可視化 (第01・02章)</li>
  <li><code>gpu:raycast</code> — レイのシーン内軌跡 (第04・06章)</li>
  <li><code>gpu:rasterize</code> — 三角形のエッジ関数 (第05章)</li>
  <li><code>gpu:sampling</code> — 半球サンプルと収束 (第07章)</li>
  <li><code>gpu:brdf_lobe</code> — BRDF ローブの 3D 極座標表示 (第08章)</li>
  <li><code>gpu:volume</code> — 密度場と透過率 (第11章)</li>
  <li><code>gpu:nerf_march</code> — 階層サンプリング (第13章)</li>
  <li><code>gpu:3dgs_splat</code> — ガウシアン投影とαブレンド (第14章)</li>
</ul>
<p>WebGPU 非対応ブラウザでは各章の <code>outputs/</code> にある静止画にフォールバックします.</p>
"""


def build_glossary_and_playground() -> None:
    for title, body, filename, slug in [
        ("用語集", GLOSSARY_BODY, "glossary.html", "glossary"),
        ("プレイグラウンド", PLAYGROUND_BODY, "playground.html", "playground"),
    ]:
        html_doc = render_page(title=title, slug=slug, body=body, headings=[])
        (WEB / filename).write_text(html_doc, encoding="utf-8")
        print(f"✓ wrote web/{filename}")


def main() -> None:
    WEB.mkdir(parents=True, exist_ok=True)
    CHAPTERS_OUT.mkdir(parents=True, exist_ok=True)

    placed = copy_chapter_outputs()
    # docs/textbook/figures/ を web/chapters/figures/ にコピー
    src_figs = DOCS / "textbook" / "figures"
    dst_figs = CHAPTERS_OUT / "figures"
    if src_figs.is_dir():
        if dst_figs.exists():
            shutil.rmtree(dst_figs)
        shutil.copytree(src_figs, dst_figs)
        fig_count = sum(1 for _ in dst_figs.rglob("*.png"))
        print(f"✓ copied {fig_count} textbook figures to web/chapters/figures/")
    total = sum(len(v) for v in placed.values())
    print(f"✓ copied {total} output images to web/assets/outputs/")

    build_index()
    build_simple_page(DOCS / "curriculum.md", WEB / "curriculum.html", "カリキュラム", "curriculum")
    build_simple_page(DOCS / "comparison.md", WEB / "compare.html", "3 系統比較", "compare")
    build_simple_page(DOCS / "setup.md", WEB / "setup.html", "環境構築", "setup")
    build_simple_page(DOCS / "performance.md", WEB / "performance.html", "パフォーマンス", "performance")
    build_simple_page(DOCS / "visualizations.md", WEB / "visualizations.html", "インタラクティブ可視化一覧", "visualizations")
    if (DOCS / "known_issues.md").exists():
        build_simple_page(DOCS / "known_issues.md", WEB / "known_issues.html", "Known Issues", "known_issues")
    build_glossary_and_playground()

    for i, ch in enumerate(CHAPTERS):
        build_chapter_page(i, ch)

    print("\nDone. `uv run python -m http.server 8000 -d web` で確認できます.")


if __name__ == "__main__":
    main()
