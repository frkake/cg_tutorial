/*
 * ch04_diagrams — 第04章 交差判定 追加図解 (5件)
 * #1 レイパラメータ  #2 レイ-球交差  #3 レイ-平面交差
 * #4 ε回避  #5 属性補間
 */
export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const modes = [
    "レイパラメータ","レイ-球交差","レイ-平面交差",
    "ε回避","属性補間"
  ];
  let mode = 0;
  const state = { t: 0.5, rayOff: 0.5, baryX: 0.33, baryY: 0.33, showEps: true };

  for (const m of modes) {
    ui.addButton({ label: m, onClick: () => { mode = modes.indexOf(m); draw(); }});
  }
  ui.addSlider({ label: "パラメータ1", min: 0, max: 1, step: 0.01, value: 0.5,
    format: v => {
      if (mode === 0) return `t=${(v * 5).toFixed(2)}`;
      if (mode === 1) return `offset=${(v * 200 - 100).toFixed(0)}`;
      if (mode === 4) return `u=${v.toFixed(2)}`;
      return v.toFixed(2);
    },
    onInput: v => {
      if (mode === 0) state.t = v;
      else if (mode === 1) state.rayOff = v;
      else if (mode === 4) state.baryX = v;
      draw();
    }
  });
  ui.addSlider({ label: "パラメータ2", min: 0, max: 1, step: 0.01, value: 0.33,
    format: v => {
      if (mode === 4) return `v=${v.toFixed(2)}`;
      return v.toFixed(2);
    },
    onInput: v => {
      if (mode === 4) state.baryY = v;
      draw();
    }
  });
  ui.addToggle({ label: "ε offset", checked: true,
    onChange: v => { state.showEps = v; draw(); }
  });

  function draw() {
    g.fillStyle = "#0b0f14"; g.fillRect(0, 0, W, H);
    switch (mode) {
      case 0: drawRayParam(); break;
      case 1: drawRaySphere(); break;
      case 2: drawRayPlane(); break;
      case 3: drawEpsilon(); break;
      case 4: drawBaryInterp(); break;
    }
  }

  function arrow(x1, y1, x2, y2, color, lw) {
    g.strokeStyle = color; g.lineWidth = lw || 2;
    g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
    const a = Math.atan2(y2 - y1, x2 - x1), hl = 9;
    g.fillStyle = color; g.beginPath();
    g.moveTo(x2, y2);
    g.lineTo(x2 - hl * Math.cos(a - 0.4), y2 - hl * Math.sin(a - 0.4));
    g.lineTo(x2 - hl * Math.cos(a + 0.4), y2 - hl * Math.sin(a + 0.4));
    g.fill();
  }

  /* ── #1 レイパラメータ ─────────────────────── */
  function drawRayParam() {
    const t = state.t * 5;
    const ox = 80, oy = H * 0.55;
    const dx = 1, dy = -0.15;
    const scale = 90;

    // ray line (extended)
    g.strokeStyle = "#9aa4b244"; g.lineWidth = 1;
    g.beginPath();
    g.moveTo(ox - 20, oy + 20 * dy / dx);
    g.lineTo(ox + 5.5 * scale * dx, oy + 5.5 * scale * dy);
    g.stroke();

    // direction arrow from origin
    arrow(ox, oy, ox + scale * dx, oy + scale * dy, "#74c0fc", 2);
    g.fillStyle = "#74c0fc"; g.font = "bold 12px sans-serif";
    g.fillText("d", ox + scale * dx + 5, oy + scale * dy - 8);

    // origin point
    g.fillStyle = "#ffd166"; g.beginPath(); g.arc(ox, oy, 6, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#ffd166"; g.font = "bold 12px sans-serif"; g.fillText("o (origin)", ox + 10, oy + 20);

    // t-ticks on ray
    for (let i = 0; i <= 5; i++) {
      const tx = ox + i * scale * dx, ty = oy + i * scale * dy;
      g.strokeStyle = "#9aa4b244"; g.lineWidth = 1;
      g.beginPath(); g.moveTo(tx, ty - 6); g.lineTo(tx, ty + 6); g.stroke();
      g.fillStyle = "#9aa4b2"; g.font = "9px monospace";
      g.fillText(`${i}`, tx - 3, ty + 18);
    }

    // moving point at t
    const ptX = ox + t * scale * dx, ptY = oy + t * scale * dy;
    g.fillStyle = "#ef476f"; g.beginPath(); g.arc(ptX, ptY, 7, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#ef476f"; g.font = "bold 12px sans-serif";
    g.fillText(`r(${t.toFixed(2)})`, ptX + 10, ptY - 10);

    // formula
    const fx = W * 0.6, fy = 50;
    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("レイの定義", fx, fy);
    g.font = "14px monospace"; g.fillStyle = "#74c0fc";
    g.fillText("r(t) = o + t * d", fx, fy + 30);

    g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
    g.fillText(`o = (${ox.toFixed(0)}, ${oy.toFixed(0)})`, fx, fy + 60);
    g.fillText(`d = (${dx.toFixed(1)}, ${dy.toFixed(2)})`, fx, fy + 80);
    g.fillText(`t = ${t.toFixed(2)}`, fx, fy + 100);

    g.fillStyle = "#ef476f"; g.font = "bold 13px monospace";
    g.fillText(`r(t) = (${ptX.toFixed(1)}, ${ptY.toFixed(1)})`, fx, fy + 130);

    g.fillStyle = "#9aa4b2"; g.font = "12px sans-serif";
    g.fillText("t < 0: レイの背後", fx, fy + 165);
    g.fillText("t = 0: 原点", fx, fy + 185);
    g.fillText("t > 0: レイの前方", fx, fy + 205);

    setStatus(`レイパラメータ: r(t)=o+td, t=${t.toFixed(2)} / スライダーでtを変更`);
  }

  /* ── #2 レイ-球交差 ─────────────────────── */
  function drawRaySphere() {
    const sphereX = 350, sphereY = H * 0.5, sphereR = 70;
    const rayOy = sphereY + (state.rayOff * 200 - 100);
    const rayOx = 50;

    // compute intersection analytically
    // ray: p = (rayOx + t, rayOy)  direction (1, 0)
    const ocX = rayOx - sphereX, ocY = rayOy - sphereY;
    const a = 1; // d.d
    const b = 2 * ocX; // 2*(oc.d)
    const c = ocX * ocX + ocY * ocY - sphereR * sphereR;
    const disc = b * b - 4 * a * c;

    // draw sphere
    g.strokeStyle = "#74c0fc"; g.lineWidth = 2;
    g.beginPath(); g.arc(sphereX, sphereY, sphereR, 0, Math.PI * 2); g.stroke();
    g.fillStyle = "#74c0fc15";
    g.beginPath(); g.arc(sphereX, sphereY, sphereR, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#74c0fc"; g.font = "11px sans-serif";
    g.fillText("Circle (r=70)", sphereX - 30, sphereY - sphereR - 10);

    // draw ray
    g.strokeStyle = disc > 0 ? "#06d6a0" : disc === 0 ? "#ffd166" : "#ef476f";
    g.lineWidth = 2;
    g.beginPath(); g.moveTo(rayOx, rayOy); g.lineTo(W - 20, rayOy); g.stroke();

    // origin
    g.fillStyle = "#ffd166"; g.beginPath(); g.arc(rayOx, rayOy, 5, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#ffd166"; g.font = "10px sans-serif"; g.fillText("o", rayOx - 15, rayOy + 4);

    // intersection points
    if (disc >= 0) {
      const sqrtDisc = Math.sqrt(Math.max(0, disc));
      const t1 = (-b - sqrtDisc) / (2 * a);
      const t2 = (-b + sqrtDisc) / (2 * a);
      const hit1x = rayOx + t1, hit2x = rayOx + t2;

      g.fillStyle = "#ef476f"; g.beginPath(); g.arc(hit1x, rayOy, 5, 0, Math.PI * 2); g.fill();
      g.fillStyle = "#ef476f"; g.font = "10px monospace"; g.fillText(`t₁=${t1.toFixed(1)}`, hit1x - 15, rayOy - 12);

      if (disc > 0.1) {
        g.fillStyle = "#ef476f"; g.beginPath(); g.arc(hit2x, rayOy, 5, 0, Math.PI * 2); g.fill();
        g.fillText(`t₂=${t2.toFixed(1)}`, hit2x - 15, rayOy - 12);
      }
    }

    // discriminant display
    const fx = 20, fy = 40;
    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("レイ-球 交差判定", fx, fy);
    g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
    g.fillText("(o + td - c)² = r²", fx, fy + 25);
    g.fillText("at² + bt + c = 0", fx, fy + 45);

    g.fillText(`a = ${a}`, fx, fy + 72);
    g.fillText(`b = ${b.toFixed(1)}`, fx, fy + 89);
    g.fillText(`c = ${c.toFixed(0)}`, fx, fy + 106);

    // discriminant with color coding
    const discColor = disc > 0.1 ? "#06d6a0" : disc < -0.1 ? "#ef476f" : "#ffd166";
    g.fillStyle = discColor; g.font = "bold 13px monospace";
    g.fillText(`D = b²-4ac = ${disc.toFixed(1)}`, fx, fy + 133);

    const caseLabel = disc > 0.1 ? "D > 0: 2点で交差" :
                      disc < -0.1 ? "D < 0: 交差なし (Miss)" : "D = 0: 接線 (Tangent)";
    g.font = "bold 12px sans-serif";
    g.fillText(caseLabel, fx, fy + 158);

    // visual indicator
    g.fillStyle = "#161b22"; g.fillRect(fx, fy + 170, 140, 60);
    g.strokeStyle = discColor; g.lineWidth = 2; g.strokeRect(fx, fy + 170, 140, 60);
    g.fillStyle = discColor; g.font = "bold 18px sans-serif"; g.textAlign = "center";
    const emoji = disc > 0.1 ? "2 Hits" : disc < -0.1 ? "Miss" : "Tangent";
    g.fillText(emoji, fx + 70, fy + 207); g.textAlign = "start";

    setStatus(`レイ-球交差: D=${disc.toFixed(1)} → ${caseLabel} / スライダーでレイ位置を調整`);
  }

  /* ── #3 レイ-平面交差 ─────────────────────── */
  function drawRayPlane() {
    const planeY = H * 0.55;

    // draw plane (horizontal line)
    g.strokeStyle = "#74c0fc"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(30, planeY); g.lineTo(W - 30, planeY); g.stroke();
    g.fillStyle = "#74c0fc"; g.font = "11px sans-serif"; g.fillText("Plane", W - 70, planeY - 10);

    // plane normal
    arrow(W * 0.5, planeY, W * 0.5, planeY - 50, "#ffd166", 1.5);
    g.fillStyle = "#ffd166"; g.font = "11px sans-serif"; g.fillText("n", W * 0.5 + 8, planeY - 45);

    // Two rays: one hitting, one parallel
    // Ray 1: hits the plane
    const r1ox = 100, r1oy = planeY - 120;
    const r1dx = 1, r1dy = 0.4;
    const r1len = Math.sqrt(r1dx * r1dx + r1dy * r1dy);
    const r1ndx = r1dx / r1len, r1ndy = r1dy / r1len;

    // compute t for ray-plane intersection (plane at y=planeY, normal=(0,-1))
    // t = (planeY - r1oy) / r1dy  (unnormalized direction)
    const t1 = (planeY - r1oy) / (r1ndy * 300);
    const hitX1 = r1ox + r1ndx * t1 * 300;

    g.strokeStyle = "#06d6a0"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(r1ox, r1oy); g.lineTo(r1ox + r1ndx * 350, r1oy + r1ndy * 350); g.stroke();
    g.fillStyle = "#ffd166"; g.beginPath(); g.arc(r1ox, r1oy, 4, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#06d6a0"; g.font = "11px sans-serif"; g.fillText("Ray 1 (hits)", r1ox, r1oy - 10);

    // hit point
    const actualHitX = r1ox + r1ndx * ((planeY - r1oy) / r1ndy);
    g.fillStyle = "#ef476f"; g.beginPath(); g.arc(actualHitX, planeY, 5, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#ef476f"; g.font = "10px sans-serif"; g.fillText("hit", actualHitX + 8, planeY - 8);

    // Ray 2: parallel to plane (no intersection)
    const r2ox = 100, r2oy = planeY - 180;
    g.strokeStyle = "#ef476f"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(r2ox, r2oy); g.lineTo(r2ox + 350, r2oy); g.stroke();
    g.fillStyle = "#ffd166"; g.beginPath(); g.arc(r2ox, r2oy, 4, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#ef476f"; g.font = "11px sans-serif"; g.fillText("Ray 2 (parallel)", r2ox, r2oy - 10);

    // formulas
    const fx = W * 0.6, fy = 40;
    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("レイ-平面 交差判定", fx, fy);
    g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
    g.fillText("n . (o + td - p₀) = 0", fx, fy + 28);
    g.fillText("t = n.(p₀ - o) / (n.d)", fx, fy + 50);

    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("判定条件:", fx, fy + 80);
    g.font = "12px sans-serif"; g.fillStyle = "#9aa4b2";
    g.fillText("n . d = 0 の場合:", fx, fy + 100);
    g.fillStyle = "#ef476f"; g.fillText("  → 平行 (交差なし)", fx, fy + 118);
    g.fillStyle = "#9aa4b2"; g.fillText("n . d != 0 の場合:", fx, fy + 140);
    g.fillStyle = "#06d6a0"; g.fillText("  → t を計算して交差点を取得", fx, fy + 158);

    g.fillStyle = "#9aa4b2"; g.font = "12px sans-serif";
    const ndot1 = r1ndy; // n=(0,-1), d=(r1ndx, r1ndy) -> n.d = -r1ndy
    g.fillText(`Ray 1: n.d = ${(-ndot1).toFixed(3)} (交差)`, fx, fy + 190);
    g.fillText("Ray 2: n.d = 0.000 (平行)", fx, fy + 210);

    setStatus("レイ-平面交差: n.d=0なら平行(miss)、それ以外はt = n.(p0-o)/(n.d) で交差点を求める");
  }

  /* ── #4 ε回避 ─────────────────────── */
  function drawEpsilon() {
    const showEps = state.showEps;

    // surface
    const surfY = H * 0.55;
    g.strokeStyle = "#74c0fc"; g.lineWidth = 3;
    g.beginPath(); g.moveTo(50, surfY); g.lineTo(W - 50, surfY); g.stroke();
    g.fillStyle = "#74c0fc22";
    g.fillRect(50, surfY, W - 100, 40);
    g.fillStyle = "#74c0fc"; g.font = "11px sans-serif"; g.fillText("Surface", W - 110, surfY + 55);

    // incoming ray
    const hitX = W * 0.4;
    const inRayOx = hitX - 120, inRayOy = surfY - 100;
    g.strokeStyle = "#ffd166"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(inRayOx, inRayOy); g.lineTo(hitX, surfY); g.stroke();
    g.fillStyle = "#ffd166"; g.font = "11px sans-serif"; g.fillText("Primary ray", inRayOx - 10, inRayOy - 8);

    // hit point
    g.fillStyle = "#ef476f"; g.beginPath(); g.arc(hitX, surfY, 5, 0, Math.PI * 2); g.fill();

    // surface normal at hit
    arrow(hitX, surfY, hitX, surfY - 40, "#9aa4b2", 1);
    g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif"; g.fillText("n", hitX + 5, surfY - 35);

    // light source
    const lightX = W * 0.75, lightY = surfY - 140;
    g.fillStyle = "#ffd166"; g.beginPath(); g.arc(lightX, lightY, 10, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#ffd166"; g.font = "11px sans-serif"; g.fillText("Light", lightX + 15, lightY);

    if (!showEps) {
      // WITHOUT epsilon: shadow ray starts exactly at surface -> self-intersection
      g.strokeStyle = "#ef476f"; g.lineWidth = 2; g.setLineDash([4, 3]);
      g.beginPath(); g.moveTo(hitX, surfY); g.lineTo(lightX, lightY); g.stroke();
      g.setLineDash([]);

      // self-intersection marker
      g.fillStyle = "#ef476f"; g.beginPath(); g.arc(hitX + 2, surfY - 1, 8, 0, Math.PI * 2); g.fill();
      g.fillStyle = "#0b0f14"; g.font = "bold 10px sans-serif"; g.textAlign = "center";
      g.fillText("X", hitX + 2, surfY + 3); g.textAlign = "start";

      // label
      g.fillStyle = "#ef476f"; g.font = "bold 12px sans-serif";
      g.fillText("Self-intersection!", hitX - 50, surfY + 30);
      g.font = "11px sans-serif"; g.fillStyle = "#9aa4b2";
      g.fillText("シャドウレイが自分自身と交差", hitX - 70, surfY + 48);

      // result: shadow acne
      g.fillStyle = "#ef476f"; g.font = "bold 14px sans-serif"; g.fillText("Shadow Acne", 30, 30);
      g.font = "12px sans-serif"; g.fillStyle = "#9aa4b2";
      g.fillText("ε なし: 浮動小数点誤差で自己交差が発生", 30, 52);
    } else {
      // WITH epsilon: offset shadow ray origin along normal
      const eps = 8; // visual epsilon
      const shadowOx = hitX, shadowOy = surfY - eps;

      // epsilon offset visualization
      g.strokeStyle = "#06d6a0"; g.lineWidth = 1; g.setLineDash([2, 2]);
      g.beginPath(); g.moveTo(hitX - 20, shadowOy); g.lineTo(hitX + 20, shadowOy); g.stroke();
      g.setLineDash([]);
      g.fillStyle = "#06d6a0"; g.font = "9px monospace"; g.fillText("+ epsilon", hitX + 22, shadowOy + 3);

      // offset origin
      g.fillStyle = "#06d6a0"; g.beginPath(); g.arc(shadowOx, shadowOy, 4, 0, Math.PI * 2); g.fill();

      // shadow ray from offset origin to light
      g.strokeStyle = "#06d6a0"; g.lineWidth = 2;
      g.beginPath(); g.moveTo(shadowOx, shadowOy); g.lineTo(lightX, lightY); g.stroke();

      // epsilon bracket
      g.strokeStyle = "#06d6a066"; g.lineWidth = 1;
      g.beginPath(); g.moveTo(hitX + 30, surfY); g.lineTo(hitX + 35, surfY);
      g.lineTo(hitX + 35, shadowOy); g.lineTo(hitX + 30, shadowOy); g.stroke();
      g.fillStyle = "#06d6a0"; g.font = "9px sans-serif"; g.fillText("epsilon", hitX + 38, (surfY + shadowOy) / 2 + 3);

      // result: correct
      g.fillStyle = "#06d6a0"; g.font = "bold 14px sans-serif"; g.fillText("Epsilon Offset", 30, 30);
      g.font = "12px sans-serif"; g.fillStyle = "#9aa4b2";
      g.fillText("epsilon あり: 法線方向にオフセットして自己交差を回避", 30, 52);
    }

    // formula area
    const fx = W * 0.6, fy = H * 0.7;
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif"; g.fillText("Shadow ray origin:", fx, fy);
    g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
    g.fillText("p' = p + epsilon * n", fx, fy + 20);
    g.fillText("epsilon ~ 1e-4 to 1e-3", fx, fy + 40);

    setStatus(`ε回避: ${showEps ? "epsilon オフセットで自己交差を防止" : "epsilon なしだと Shadow Acne が発生"} / トグルで切替`);
  }

  /* ── #5 属性補間 ─────────────────────── */
  function drawBaryInterp() {
    // triangle vertices with colors
    const verts = [
      { x: W * 0.35, y: 60, r: 255, g: 0, b: 0, label: "V0 (Red)" },
      { x: W * 0.1, y: H - 60, r: 0, g: 255, b: 0, label: "V1 (Green)" },
      { x: W * 0.55, y: H - 80, r: 0, g: 0, b: 255, label: "V2 (Blue)" }
    ];

    // barycentric coordinates
    let u = state.baryX, v = state.baryY;
    let w = 1 - u - v;
    // clamp to valid barycentric region
    if (w < 0) { const s = u + v; u /= s; v /= s; w = 0; }

    // interpolated point position
    const px = u * verts[0].x + v * verts[1].x + w * verts[2].x;
    const py = u * verts[0].y + v * verts[1].y + w * verts[2].y;

    // interpolated color
    const cr = Math.round(u * verts[0].r + v * verts[1].r + w * verts[2].r);
    const cg = Math.round(u * verts[0].g + v * verts[1].g + w * verts[2].g);
    const cb = Math.round(u * verts[0].b + v * verts[1].b + w * verts[2].b);

    // draw filled triangle with gradient approximation
    const resolution = 4;
    for (let ix = 0; ix < W * 0.65; ix += resolution) {
      for (let iy = 0; iy < H; iy += resolution) {
        // compute barycentric for this pixel
        const bary = getBary(ix, iy, verts[0], verts[1], verts[2]);
        if (bary && bary[0] >= 0 && bary[1] >= 0 && bary[2] >= 0) {
          const pr = Math.round(bary[0] * verts[0].r + bary[1] * verts[1].r + bary[2] * verts[2].r);
          const pg = Math.round(bary[0] * verts[0].g + bary[1] * verts[1].g + bary[2] * verts[2].g);
          const pb = Math.round(bary[0] * verts[0].b + bary[1] * verts[1].b + bary[2] * verts[2].b);
          g.fillStyle = `rgb(${pr},${pg},${pb})`;
          g.fillRect(ix, iy, resolution, resolution);
        }
      }
    }

    // triangle outline
    g.strokeStyle = "#e6edf3"; g.lineWidth = 2;
    g.beginPath();
    g.moveTo(verts[0].x, verts[0].y);
    g.lineTo(verts[1].x, verts[1].y);
    g.lineTo(verts[2].x, verts[2].y);
    g.closePath(); g.stroke();

    // vertex labels
    for (let i = 0; i < 3; i++) {
      const vt = verts[i];
      const vc = `rgb(${vt.r},${vt.g},${vt.b})`;
      g.fillStyle = vc; g.beginPath(); g.arc(vt.x, vt.y, 6, 0, Math.PI * 2); g.fill();
      g.strokeStyle = "#e6edf3"; g.lineWidth = 1; g.stroke();
      g.fillStyle = "#e6edf3"; g.font = "bold 11px sans-serif";
      const offX = i === 1 ? -60 : 10, offY = i === 0 ? -10 : 15;
      g.fillText(vt.label, vt.x + offX, vt.y + offY);
    }

    // interpolated point
    g.fillStyle = `rgb(${cr},${cg},${cb})`;
    g.beginPath(); g.arc(px, py, 8, 0, Math.PI * 2); g.fill();
    g.strokeStyle = "#e6edf3"; g.lineWidth = 2; g.beginPath(); g.arc(px, py, 8, 0, Math.PI * 2); g.stroke();

    // info panel
    const fx = W * 0.62, fy = 40;
    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("重心座標補間", fx, fy);

    g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
    g.fillText("P = u*V0 + v*V1 + w*V2", fx, fy + 28);
    g.fillText("u + v + w = 1", fx, fy + 48);

    g.fillStyle = "#ff6b6b"; g.fillText(`u = ${u.toFixed(3)}`, fx, fy + 78);
    g.fillStyle = "#51cf66"; g.fillText(`v = ${v.toFixed(3)}`, fx, fy + 96);
    g.fillStyle = "#74c0fc"; g.fillText(`w = ${w.toFixed(3)}`, fx, fy + 114);

    // color result
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif"; g.fillText("補間された色:", fx, fy + 145);
    g.fillStyle = `rgb(${cr},${cg},${cb})`;
    g.fillRect(fx, fy + 155, 80, 25);
    g.strokeStyle = "#e6edf3"; g.lineWidth = 1; g.strokeRect(fx, fy + 155, 80, 25);
    g.fillStyle = "#e6edf3"; g.font = "10px monospace";
    g.fillText(`(${cr}, ${cg}, ${cb})`, fx + 85, fy + 172);

    // applications
    g.fillStyle = "#9aa4b2"; g.font = "12px sans-serif";
    g.fillText("用途: テクスチャ座標, 法線,", fx, fy + 210);
    g.fillText("色, 深度 などの頂点属性を", fx, fy + 228);
    g.fillText("三角形内部で滑らかに補間", fx, fy + 246);

    setStatus(`重心座標補間: u=${u.toFixed(2)} v=${v.toFixed(2)} w=${w.toFixed(2)} → RGB(${cr},${cg},${cb})`);
  }

  function getBary(px, py, v0, v1, v2) {
    const d00 = (v1.x - v0.x) * (v1.x - v0.x) + (v1.y - v0.y) * (v1.y - v0.y);
    const d01 = (v1.x - v0.x) * (v2.x - v0.x) + (v1.y - v0.y) * (v2.y - v0.y);
    const d11 = (v2.x - v0.x) * (v2.x - v0.x) + (v2.y - v0.y) * (v2.y - v0.y);
    const d20 = (px - v0.x) * (v1.x - v0.x) + (py - v0.y) * (v1.y - v0.y);
    const d21 = (px - v0.x) * (v2.x - v0.x) + (py - v0.y) * (v2.y - v0.y);
    const denom = d00 * d11 - d01 * d01;
    if (Math.abs(denom) < 1e-10) return null;
    const bv = (d11 * d20 - d01 * d21) / denom;
    const bw = (d00 * d21 - d01 * d20) / denom;
    const bu = 1 - bv - bw;
    return [bu, bv, bw];
  }

  draw();
}
