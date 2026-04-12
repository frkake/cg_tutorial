/*
 * viz:intersection — 第04章 可視性と交差判定
 *
 * 2D でレイと三角形の交差判定を可視化.
 * Möller–Trumbore アルゴリズムの各ステップ（エッジベクトル、行列式、
 * バリセントリック座標 u, v）をリアルタイムで表示.
 *
 * 参照: chapters/04_intersection/pytorch/triangle.py
 */

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;

  // 三角形と点は 2D 空間 (ピクセル座標)
  const tri = {
    a: { x: 200, y: 280 },
    b: { x: 500, y: 260 },
    c: { x: 340, y: 60 },
  };

  const state = {
    rayOriginX: 50,
    rayOriginY: 320,
    rayAngle: -0.6,  // ラジアン
    showSteps: true,
    showBary: true,
  };

  let dragging = null; // "a"|"b"|"c"|"ray"

  // --- 2D レイ交差 (Möller–Trumbore 的) ---
  // 2D 版: レイ P(t) = O + tD と三角形 A + u*E1 + v*E2 の交差
  // レイ上の点のバリセントリック座標 u(t), v(t) は t の一次関数:
  //   u(t) = (1/det) * (S×E2 + t·D×E2)
  //   v(t) = (1/det) * (E1×S + t·E1×D)
  // u≥0, v≥0, u+v≤1 を満たす t の範囲が交差区間
  function rayTriangle2D() {
    const ox = state.rayOriginX;
    const oy = state.rayOriginY;
    const dx = Math.cos(state.rayAngle);
    const dy = Math.sin(state.rayAngle);

    // 辺ベクトル
    const e1x = tri.b.x - tri.a.x, e1y = tri.b.y - tri.a.y;
    const e2x = tri.c.x - tri.a.x, e2y = tri.c.y - tri.a.y;

    // 三角形の行列式: E1 × E2
    const det = e1x * e2y - e1y * e2x;

    if (Math.abs(det) < 1e-6) {
      return { hit: false, det, t: 0, u: 0, v: 0, msg: "det ≈ 0 (縮退)" };
    }

    // S = O - A
    const sx = ox - tri.a.x;
    const sy = oy - tri.a.y;

    // 2D 外積 (z 成分)
    const sXe2  = sx * e2y - sy * e2x;
    const dXe2  = dx * e2y - dy * e2x;
    const e1Xs  = e1x * sy - e1y * sx;
    const e1Xd  = e1x * dy - e1y * dx;

    // u(t), v(t) の各制約 (sign*(a + b·t) >= 0) から t の範囲を求める
    const sign = det > 0 ? 1 : -1;
    let tEnter = -Infinity;
    let tExit  = Infinity;

    function clip(a, b) {
      const sb = sign * b;
      if (Math.abs(sb) < 1e-10) {
        if (sign * a < -1e-10) tEnter = Infinity; // 解なし
        return;
      }
      const bound = -a / b;
      if (sb > 0) tEnter = Math.max(tEnter, bound);
      else        tExit  = Math.min(tExit,  bound);
    }

    clip(sXe2, dXe2);                                        // u >= 0
    clip(e1Xs, e1Xd);                                        // v >= 0
    clip(det - sXe2 - e1Xs, -(dXe2 + e1Xd));                // u+v <= 1

    tEnter = Math.max(tEnter, 0);                             // t >= 0

    const hit = tEnter <= tExit + 1e-6 && isFinite(tEnter);
    const t = hit ? tEnter : 0;
    const invDet = 1.0 / det;
    const u = invDet * (sXe2 + t * dXe2);
    const v = invDet * (e1Xs + t * e1Xd);
    const w = 1 - u - v;

    return { hit, det, t, u, v, w, msg: hit ? "" : "交差なし" };
  }

  function draw() {
    g.fillStyle = "#0b0f14";
    g.fillRect(0, 0, W, H);

    const result = rayTriangle2D();

    // 三角形面
    g.fillStyle = result.hit ? "rgba(81,207,102,0.15)" : "rgba(154,164,178,0.08)";
    g.beginPath();
    g.moveTo(tri.a.x, tri.a.y);
    g.lineTo(tri.b.x, tri.b.y);
    g.lineTo(tri.c.x, tri.c.y);
    g.closePath();
    g.fill();

    // 三角形エッジ
    g.strokeStyle = "#e6edf3";
    g.lineWidth = 1.5;
    g.beginPath();
    g.moveTo(tri.a.x, tri.a.y);
    g.lineTo(tri.b.x, tri.b.y);
    g.lineTo(tri.c.x, tri.c.y);
    g.closePath();
    g.stroke();

    // エッジベクトル表示
    if (state.showSteps) {
      // E1 = B - A
      drawArrow(tri.a.x, tri.a.y, tri.b.x, tri.b.y, "#ef476f", "E₁");
      // E2 = C - A
      drawArrow(tri.a.x, tri.a.y, tri.c.x, tri.c.y, "#06d6a0", "E₂");
    }

    // レイ
    const ox = state.rayOriginX;
    const oy = state.rayOriginY;
    const dx = Math.cos(state.rayAngle);
    const dy = Math.sin(state.rayAngle);
    const rayLen = 700;
    const rex = ox + dx * rayLen;
    const rey = oy + dy * rayLen;

    g.strokeStyle = "#ffd166";
    g.lineWidth = 2;
    g.beginPath();
    g.moveTo(ox, oy);
    g.lineTo(rex, rey);
    g.stroke();

    // レイ原点
    g.fillStyle = "#ffd166";
    g.beginPath();
    g.arc(ox, oy, 5, 0, Math.PI * 2);
    g.fill();
    g.fillStyle = "#e6edf3";
    g.font = "11px sans-serif";
    g.fillText("O (レイ原点)", ox + 8, oy - 6);

    // 交差点
    if (result.hit && result.t > 0) {
      const hx = ox + dx * result.t;
      const hy = oy + dy * result.t;

      g.fillStyle = "#ff6b6b";
      g.beginPath();
      g.arc(hx, hy, 7, 0, Math.PI * 2);
      g.fill();
      g.strokeStyle = "#0b0f14";
      g.lineWidth = 2;
      g.stroke();

      g.fillStyle = "#e6edf3";
      g.font = "bold 11px sans-serif";
      g.fillText(`t = ${result.t.toFixed(1)}`, hx + 12, hy - 8);

      // バリセントリック座標の可視化
      if (state.showBary) {
        g.fillStyle = "#e6edf3";
        g.font = "12px sans-serif";
        g.fillText(`u = ${result.u.toFixed(3)}`, hx + 12, hy + 8);
        g.fillText(`v = ${result.v.toFixed(3)}`, hx + 12, hy + 22);
        g.fillText(`w = ${result.w.toFixed(3)}`, hx + 12, hy + 36);
      }
    }

    // 頂点ハンドル
    drawVertex(tri.a.x, tri.a.y, "A", "#ff6b6b");
    drawVertex(tri.b.x, tri.b.y, "B", "#51cf66");
    drawVertex(tri.c.x, tri.c.y, "C", "#74c0fc");

    // 右側: ステップ情報パネル
    if (state.showSteps) {
      const px = W - 180;
      let py = 30;
      g.fillStyle = "rgba(22,27,34,0.9)";
      g.fillRect(px - 10, py - 18, 185, 180);

      g.font = "bold 12px sans-serif";
      g.fillStyle = "#7de2c9";
      g.fillText("Möller–Trumbore", px, py);
      py += 20;

      g.font = "11px monospace";
      g.fillStyle = "#e6edf3";
      g.fillText(`det = ${result.det.toFixed(2)}`, px, py); py += 16;
      g.fillStyle = Math.abs(result.det) < 1e-6 ? "#ff6b6b" : "#51cf66";
      g.fillText(Math.abs(result.det) < 1e-6 ? "→ 平行 (skip)" : "→ det ≠ 0 ✓", px, py); py += 20;

      g.fillStyle = "#e6edf3";
      g.fillText(`u = ${result.u.toFixed(4)}`, px, py); py += 16;
      g.fillStyle = result.u >= 0 ? "#51cf66" : "#ff6b6b";
      g.fillText(result.u >= 0 ? "→ u ≥ 0 ✓" : "→ u < 0 ✗", px, py); py += 20;

      g.fillStyle = "#e6edf3";
      g.fillText(`v = ${result.v.toFixed(4)}`, px, py); py += 16;
      g.fillStyle = result.v >= 0 ? "#51cf66" : "#ff6b6b";
      g.fillText(result.v >= 0 ? "→ v ≥ 0 ✓" : "→ v < 0 ✗", px, py); py += 20;

      g.fillStyle = "#e6edf3";
      g.fillText(`u+v = ${(result.u + result.v).toFixed(4)}`, px, py); py += 16;
      g.fillStyle = (result.u + result.v) <= 1 ? "#51cf66" : "#ff6b6b";
      g.fillText((result.u + result.v) <= 1 ? "→ u+v ≤ 1 ✓" : "→ u+v > 1 ✗", px, py); py += 20;
    }

    // ステータス
    setStatus(
      result.hit
        ? `交差あり / t=${result.t.toFixed(2)} / u=${result.u.toFixed(3)}, v=${result.v.toFixed(3)}, w=${result.w.toFixed(3)} / 頂点・レイ原点をドラッグ可能`
        : `交差なし${result.msg ? ": " + result.msg : ""} / 頂点・レイ原点をドラッグ可能`
    );
  }

  function drawArrow(x1, y1, x2, y2, color, label) {
    // 中点に向けて短い矢印
    const mx = (x1 + x2) / 2;
    const my = (y1 + y2) / 2;
    g.strokeStyle = color;
    g.lineWidth = 1.5;
    g.setLineDash([4, 4]);
    g.beginPath();
    g.moveTo(x1, y1);
    g.lineTo(x2, y2);
    g.stroke();
    g.setLineDash([]);

    // ラベル
    g.fillStyle = color;
    g.font = "bold 12px sans-serif";
    const offX = -(y2 - y1) * 0.05;
    const offY = (x2 - x1) * 0.05;
    g.fillText(label, mx + offX, my + offY);
  }

  function drawVertex(x, y, label, color) {
    g.fillStyle = color;
    g.beginPath();
    g.arc(x, y, 7, 0, Math.PI * 2);
    g.fill();
    g.strokeStyle = "#0b0f14";
    g.lineWidth = 2;
    g.stroke();
    g.fillStyle = "#e6edf3";
    g.font = "bold 12px sans-serif";
    g.fillText(label, x + 10, y + 4);
  }

  // --- インタラクション ---
  canvas.addEventListener("pointerdown", (ev) => {
    const rect = canvas.getBoundingClientRect();
    const mx = (ev.clientX - rect.left) / rect.width * W;
    const my = (ev.clientY - rect.top) / rect.height * H;

    const thresh = 15;
    if (Math.hypot(mx - tri.a.x, my - tri.a.y) < thresh) dragging = "a";
    else if (Math.hypot(mx - tri.b.x, my - tri.b.y) < thresh) dragging = "b";
    else if (Math.hypot(mx - tri.c.x, my - tri.c.y) < thresh) dragging = "c";
    else if (Math.hypot(mx - state.rayOriginX, my - state.rayOriginY) < thresh) dragging = "ray";
    else dragging = null;

    if (dragging) canvas.setPointerCapture(ev.pointerId);
  });

  canvas.addEventListener("pointermove", (ev) => {
    if (!dragging) return;
    const rect = canvas.getBoundingClientRect();
    const mx = (ev.clientX - rect.left) / rect.width * W;
    const my = (ev.clientY - rect.top) / rect.height * H;

    if (dragging === "a") { tri.a.x = mx; tri.a.y = my; }
    else if (dragging === "b") { tri.b.x = mx; tri.b.y = my; }
    else if (dragging === "c") { tri.c.x = mx; tri.c.y = my; }
    else if (dragging === "ray") { state.rayOriginX = mx; state.rayOriginY = my; }
    draw();
  });

  canvas.addEventListener("pointerup", () => { dragging = null; });
  canvas.addEventListener("pointercancel", () => { dragging = null; });

  // --- UI ---
  ui.addSlider({
    label: "レイ角度", min: -Math.PI, max: Math.PI, step: 0.01, value: state.rayAngle,
    format: (v) => `${(v * 180 / Math.PI).toFixed(0)}°`,
    onInput: (v) => { state.rayAngle = v; draw(); },
  });
  ui.addToggle({
    label: "計算ステップ表示", checked: state.showSteps,
    onChange: (v) => { state.showSteps = v; draw(); },
  });
  ui.addToggle({
    label: "バリセントリック座標表示", checked: state.showBary,
    onChange: (v) => { state.showBary = v; draw(); },
  });

  draw();
}
