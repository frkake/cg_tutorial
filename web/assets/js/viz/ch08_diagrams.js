/*
 * ch08_diagrams — 第08章 追加図解 (7件)
 * #1 半ベクトル  #2 マイクロファセット  #3 GGX NDF形状
 * #4 Smith G  #5 CT分解  #6 マテリアルグリッド  #7 Phong vs Blinn-Phong
 *
 * data-viz-mode で個別モード指定可能. 未指定ならボタン切替の従来動作.
 */

/* ── 共通ヘルパ ─────────────────────────────────── */

function drawArrow(g, x1, y1, x2, y2, color, lw) {
  g.strokeStyle = color; g.lineWidth = lw || 2;
  g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
  const a = Math.atan2(y2 - y1, x2 - x1), hl = 10;
  g.fillStyle = color; g.beginPath();
  g.moveTo(x2, y2);
  g.lineTo(x2 - hl * Math.cos(a - 0.4), y2 - hl * Math.sin(a - 0.4));
  g.lineTo(x2 - hl * Math.cos(a + 0.4), y2 - hl * Math.sin(a + 0.4));
  g.fill();
}

function _label(g, txt, x, y, color, font) {
  g.fillStyle = color || "#e6edf3"; g.font = font || "12px sans-serif";
  g.fillText(txt, x, y);
}

/* ── 個別描画関数 ───────────────────────────────── */

function drawHalfVector(g, W, H, state, setStatus) {
  const cx = W * 0.35, cy = H * 0.65, len = 130;
  const wiAngle = Math.PI / 2 + state.angle * 0.6;
  const woAngle = Math.PI / 2 - state.angle * 0.6;

  g.strokeStyle = "#9aa4b2"; g.lineWidth = 2;
  g.beginPath(); g.moveTo(cx - 160, cy); g.lineTo(cx + 160, cy); g.stroke();

  drawArrow(g, cx, cy, cx, cy - len, "#e6edf3", 2);
  g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
  g.fillText("n", cx + 8, cy - len + 5);

  const wix = cx + Math.cos(wiAngle) * len, wiy = cy - Math.sin(wiAngle) * len;
  drawArrow(g, cx, cy, wix, wiy, "#74c0fc", 2.5);
  g.fillStyle = "#74c0fc"; g.fillText("wi", wix - 20, wiy - 8);

  const wox = cx + Math.cos(woAngle) * len, woy = cy - Math.sin(woAngle) * len;
  drawArrow(g, cx, cy, wox, woy, "#ff6b6b", 2.5);
  g.fillStyle = "#ff6b6b"; g.fillText("wo", wox + 8, woy - 8);

  const hx_raw = Math.cos(wiAngle) + Math.cos(woAngle);
  const hy_raw = -Math.sin(wiAngle) + (-Math.sin(woAngle));
  const hlen = Math.sqrt(hx_raw * hx_raw + hy_raw * hy_raw);
  const hx_norm = hx_raw / hlen, hy_norm = hy_raw / hlen;
  const hEndX = cx + hx_norm * len * 0.9, hEndY = cy + hy_norm * len * 0.9;
  drawArrow(g, cx, cy, hEndX, hEndY, "#ffd166", 2.5);
  g.fillStyle = "#ffd166"; g.font = "bold 13px sans-serif";
  g.fillText("h", hEndX + 8, hEndY - 5);

  const hAngle2d = Math.atan2(-hy_norm, hx_norm);
  g.strokeStyle = "#ffd166"; g.lineWidth = 1.5;
  g.beginPath();
  const arcStart = Math.min(-Math.PI / 2, -hAngle2d);
  const arcEnd = Math.max(-Math.PI / 2, -hAngle2d);
  g.arc(cx, cy, 35, arcStart, arcEnd);
  g.stroke();

  const px = W * 0.6, py = 40;
  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
  g.fillText("半ベクトル (Half Vector)", px, py);
  g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText("h = normalize(wi + wo)", px, py + 25);
  g.fillText("スペキュラー反射では", px, py + 65);
  g.fillText("h が n に近いほど強い反射", px, py + 85);

  const nh = Math.abs(Math.cos(hAngle2d - Math.PI / 2));
  g.fillStyle = "#ffd166"; g.font = "bold 14px monospace";
  g.fillText(`n . h = ${nh.toFixed(4)}`, px, py + 115);

  setStatus(`半ベクトル: h = normalize(wi+wo) / n.h = ${nh.toFixed(4)} / スライダーで角度変更`);
}

function drawMicrofacets(g, W, H, state, setStatus) {
  const cx = W * 0.5, cy = H * 0.3;

  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
  g.fillText("マクロスケール (滑らか)", 30, 30);
  g.strokeStyle = "#74c0fc"; g.lineWidth = 3;
  g.beginPath(); g.moveTo(60, cy); g.lineTo(W - 60, cy); g.stroke();
  drawArrow(g, W * 0.5, cy, W * 0.5, cy - 60, "#e6edf3", 1.5);
  g.fillStyle = "#e6edf3"; g.font = "11px sans-serif"; g.fillText("n", W * 0.5 + 5, cy - 55);

  g.fillStyle = "#9aa4b2"; g.font = "bold 24px sans-serif";
  g.fillText("↓ ズーム", W * 0.42, cy + 40);

  const my = H * 0.65;
  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
  g.fillText("マイクロスケール (粗い)", 30, my - 50);

  const rough = state.alpha;
  const facetCount = 30;
  const fw = (W - 120) / facetCount;
  g.strokeStyle = "#06d6a0"; g.lineWidth = 2;

  const seed = 12345;
  function pseudoRand(i) { return ((Math.sin(i * seed * 0.001 + i * 3.7) * 43758.5453) % 1 + 1) % 1; }

  let prevX = 60, prevY = my;
  for (let i = 0; i < facetCount; i++) {
    const angle = (pseudoRand(i) - 0.5) * rough * Math.PI * 0.8;
    const nx2 = prevX + fw;
    const ny2 = my + Math.sin(angle) * fw * 0.5 * (pseudoRand(i + 50) - 0.3);
    g.beginPath(); g.moveTo(prevX, prevY); g.lineTo(nx2, ny2); g.stroke();

    const midX = (prevX + nx2) / 2, midY = (prevY + ny2) / 2;
    const facetAngle = Math.atan2(ny2 - prevY, nx2 - prevX);
    const nAngle = facetAngle - Math.PI / 2;
    const nLen = 15;
    g.strokeStyle = "#ffd166"; g.lineWidth = 1;
    g.beginPath();
    g.moveTo(midX, midY);
    g.lineTo(midX + Math.cos(nAngle) * nLen, midY + Math.sin(nAngle) * nLen);
    g.stroke();
    g.strokeStyle = "#06d6a0"; g.lineWidth = 2;

    prevX = nx2; prevY = ny2;
  }

  const px = W * 0.68, py2 = my + 40;
  g.fillStyle = "#9aa4b2"; g.font = "12px sans-serif";
  g.fillText(`ラフネス α = ${rough.toFixed(2)}`, px, py2);
  g.fillText("α 小 → 法線が揃う → 鏡面的", px, py2 + 20);
  g.fillText("α 大 → 法線がばらつく → 拡散的", px, py2 + 40);

  const gx2 = px, gy2 = py2 + 70, gw2 = 150, gh2 = 50;
  g.strokeStyle = "#333"; g.lineWidth = 0.5; g.strokeRect(gx2, gy2, gw2, gh2);
  g.strokeStyle = "#ffd166"; g.lineWidth = 1.5; g.beginPath();
  for (let i = 0; i <= gw2; i++) {
    const t = (i / gw2 - 0.5) * Math.PI;
    const a2 = rough * rough;
    const cosT = Math.cos(t);
    const val = a2 / (Math.PI * Math.pow(cosT * cosT * (a2 - 1) + 1, 2));
    const px3 = gx2 + i, py3 = gy2 + gh2 - val / (a2 / (Math.PI)) * gh2 * 0.8;
    i === 0 ? g.moveTo(px3, Math.max(gy2, py3)) : g.lineTo(px3, Math.max(gy2, py3));
  }
  g.stroke();
  g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
  g.fillText("法線分布 D(h)", gx2, gy2 + gh2 + 12);

  setStatus(`マイクロファセット: α=${rough.toFixed(2)} / 表面を拡大すると微小面の集合 / αスライダーで変更`);
}

function drawGGXNDF(g, W, H, state, setStatus) {
  const px = 60, py = 40, pw = W - 120, ph = H - 100;

  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
  g.fillText("GGX (Trowbridge-Reitz) NDF: D(h)", px, 30);

  g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
  g.beginPath(); g.moveTo(px, py + ph); g.lineTo(px + pw, py + ph); g.stroke();
  g.beginPath(); g.moveTo(px, py); g.lineTo(px, py + ph); g.stroke();
  g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
  g.fillText("cos(theta_h)", px + pw / 2 - 30, py + ph + 15);
  g.fillText("D(h)", px - 5, py - 5);
  g.fillText("0", px - 10, py + ph + 12);
  g.fillText("1", px + pw + 5, py + ph + 12);

  const alphas = [0.1, 0.3, 0.5, 0.7, 1.0];
  const colors = ["#ef476f", "#ffd166", "#06d6a0", "#74c0fc", "#8338ec"];

  function ggxD(cosTheta, alpha) {
    const a2 = alpha * alpha;
    const cos2 = cosTheta * cosTheta;
    const denom = cos2 * (a2 - 1) + 1;
    return a2 / (Math.PI * denom * denom);
  }

  const maxD = ggxD(1.0, 0.1);

  for (let ai = 0; ai < alphas.length; ai++) {
    const a = alphas[ai];
    g.strokeStyle = colors[ai]; g.lineWidth = a === alphas.find(v => Math.abs(v - state.alpha) < 0.06) ? 3 : 1.5;
    g.beginPath();
    for (let i = 0; i <= pw; i++) {
      const cosH = i / pw;
      const d = ggxD(cosH, a);
      const x = px + i;
      const y = py + ph - (d / maxD) * ph * 0.9;
      i === 0 ? g.moveTo(x, y) : g.lineTo(x, y);
    }
    g.stroke();

    g.fillStyle = colors[ai]; g.font = "11px sans-serif";
    g.fillText(`α=${a.toFixed(1)}`, px + pw - 60, py + 15 + ai * 16);
  }

  g.strokeStyle = "#fb8500"; g.lineWidth = 2.5; g.setLineDash([4, 3]);
  g.beginPath();
  for (let i = 0; i <= pw; i++) {
    const cosH = i / pw;
    const d = ggxD(cosH, state.alpha);
    const x = px + i;
    const y = py + ph - (d / maxD) * ph * 0.9;
    i === 0 ? g.moveTo(x, y) : g.lineTo(x, y);
  }
  g.stroke(); g.setLineDash([]);
  g.fillStyle = "#fb8500"; g.font = "bold 11px sans-serif";
  g.fillText(`current α=${state.alpha.toFixed(2)}`, px + 10, py + 15);

  setStatus(`GGX NDF: α=${state.alpha.toFixed(2)} / 低αでピークが鋭い(鏡面)、高αで広い(拡散)`);
}

function drawSmithG(g, W, H, state, setStatus) {
  const px = 80, py = 40, pw = W - 160, ph = H - 120;

  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
  g.fillText("Smith G1 幾何減衰関数", px, 30);

  g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
  g.beginPath(); g.moveTo(px, py + ph); g.lineTo(px + pw, py + ph); g.stroke();
  g.beginPath(); g.moveTo(px, py); g.lineTo(px, py + ph); g.stroke();
  g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
  g.fillText("cos theta", px + pw / 2 - 20, py + ph + 15);
  g.fillText("G1", px - 20, py - 5);
  g.fillText("0", px - 10, py + ph + 12);
  g.fillText("1.0", px + pw + 5, py + ph + 12);
  g.fillText("1.0", px - 25, py + 5);

  const alphas = [0.1, 0.3, 0.5, 0.7, 1.0];
  const colors = ["#ef476f", "#ffd166", "#06d6a0", "#74c0fc", "#8338ec"];

  function smithG1(cosTheta, alpha) {
    if (cosTheta <= 0) return 0;
    const a2 = alpha * alpha;
    const cos2 = cosTheta * cosTheta;
    return (2 * cosTheta) / (cosTheta + Math.sqrt(a2 + (1 - a2) * cos2));
  }

  for (let ai = 0; ai < alphas.length; ai++) {
    const a = alphas[ai];
    g.strokeStyle = colors[ai]; g.lineWidth = 1.8;
    g.beginPath();
    for (let i = 1; i <= pw; i++) {
      const cosT = i / pw;
      const gv = smithG1(cosT, a);
      const x = px + i;
      const y = py + ph - gv * ph;
      i === 1 ? g.moveTo(x, y) : g.lineTo(x, y);
    }
    g.stroke();
    g.fillStyle = colors[ai]; g.font = "11px sans-serif";
    g.fillText(`α=${a.toFixed(1)}`, px + pw - 60, py + 15 + ai * 16);
  }

  const mx = px + pw * 0.15, my2 = py + ph + 35;
  g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
  g.fillText("低 α → G1 ≈ 1 (遮蔽なし)  |  高 α → G1 低下 (マイクロファセットが光を遮蔽)", mx, my2);

  const dx2 = W * 0.05, dy2 = py + ph * 0.35;
  g.strokeStyle = "#06d6a0"; g.lineWidth = 1.5;
  const facets = [[0, 0], [12, -8], [24, 2], [36, -6], [48, 0], [60, -10], [72, 3]];
  for (let i = 0; i < facets.length - 1; i++) {
    g.beginPath(); g.moveTo(dx2 + facets[i][0], dy2 + facets[i][1]);
    g.lineTo(dx2 + facets[i + 1][0], dy2 + facets[i + 1][1]); g.stroke();
  }
  g.strokeStyle = "#ff6b6b"; g.lineWidth = 1; g.setLineDash([3, 3]);
  g.beginPath(); g.moveTo(dx2 + 36, dy2 - 6); g.lineTo(dx2 + 60, dy2 - 30); g.stroke();
  g.setLineDash([]);
  g.fillStyle = "#ff6b6b"; g.font = "9px sans-serif";
  g.fillText("遮蔽", dx2 + 50, dy2 - 32);

  setStatus("Smith G1: 低ラフネスではほぼ1 / 高ラフネスではマイクロファセットが互いを遮蔽");
}

function drawCTDecomposition(g, W, H, state, setStatus) {
  const pw = W / 2 - 20, ph = H / 2 - 30;
  const panels = [
    { x: 10, y: 25, label: "D(h) — NDF", color: "#ef476f" },
    { x: W / 2 + 10, y: 25, label: "G(l,v) — 幾何減衰", color: "#06d6a0" },
    { x: 10, y: H / 2 + 10, label: "F(h,v) — フレネル", color: "#74c0fc" },
    { x: W / 2 + 10, y: H / 2 + 10, label: "Combined f_r", color: "#ffd166" },
  ];

  const alpha = state.alpha;
  const cosTheta = Math.cos(state.angle);

  function ggxD(cosH) {
    const a2 = alpha * alpha, cos2 = cosH * cosH;
    const d = cos2 * (a2 - 1) + 1;
    return a2 / (Math.PI * d * d);
  }
  function smithG(cosT) {
    if (cosT <= 0) return 0;
    const a2 = alpha * alpha, cos2 = cosT * cosT;
    return (2 * cosT) / (cosT + Math.sqrt(a2 + (1 - a2) * cos2));
  }
  function schlickF(cosT, f0) {
    return f0 + (1 - f0) * Math.pow(1 - cosT, 5);
  }

  const maxD = ggxD(1.0);

  for (let pi = 0; pi < 4; pi++) {
    const p = panels[pi];
    g.strokeStyle = "#333"; g.lineWidth = 1;
    g.strokeRect(p.x, p.y, pw, ph);
    g.fillStyle = p.color; g.font = "bold 11px sans-serif";
    g.fillText(p.label, p.x + 5, p.y + 14);

    const gx = p.x + 25, gy = p.y + 25, gw = pw - 40, gh = ph - 40;
    g.strokeStyle = p.color; g.lineWidth = 2; g.beginPath();
    for (let i = 1; i <= gw; i++) {
      const t = i / gw;
      let val = 0;
      if (pi === 0) val = ggxD(t) / maxD;
      else if (pi === 1) { const g1 = smithG(t); val = g1 * g1; }
      else if (pi === 2) val = schlickF(t, 0.04);
      else {
        const d = ggxD(t) / maxD;
        const g1 = smithG(t); const gv = g1 * g1;
        const f = schlickF(t, 0.04);
        const denom = Math.max(4 * t * t, 0.001);
        val = Math.min(1, d * gv * f / denom);
      }
      const x = gx + i, y = gy + gh - val * gh;
      i === 1 ? g.moveTo(x, Math.max(gy, y)) : g.lineTo(x, Math.max(gy, y));
    }
    g.stroke();

    g.fillStyle = "#9aa4b2"; g.font = "8px sans-serif";
    g.fillText("0", gx - 8, gy + gh + 8); g.fillText("1", gx + gw, gy + gh + 8);
  }

  g.fillStyle = "#e6edf3"; g.font = "10px monospace";
  g.fillText(`f_r = D * G * F / (4 * cos_i * cos_o)  |  alpha=${alpha.toFixed(2)}`, 10, H - 5);

  setStatus(`Cook-Torrance分解: D*G*F/(4*cos_i*cos_o) / α=${alpha.toFixed(2)}`);
}

function drawMaterialGrid(g, W, H, state, setStatus) {
  const gridSize = 4;
  const startX = 80, startY = 50;
  const cellSize = 65;
  const radius = 25;

  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
  g.fillText("マテリアルグリッド (PBR)", startX + 40, 30);

  g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
  g.fillText("ラフネス →", startX + cellSize * 1.5, startY + cellSize * gridSize + 20);
  g.save(); g.translate(startX - 30, startY + cellSize * 2); g.rotate(-Math.PI / 2);
  g.fillText("メタリック →", 0, 0); g.restore();

  for (let row = 0; row < gridSize; row++) {
    for (let col = 0; col < gridSize; col++) {
      const roughness = (col + 0.5) / gridSize;
      const metallic = 1 - (row + 0.5) / gridSize;
      const cx2 = startX + col * cellSize + cellSize / 2;
      const cy2 = startY + row * cellSize + cellSize / 2;

      const f0 = metallic > 0.5 ? 0.8 : 0.04;
      const baseColor = metallic > 0.5 ? [0.95, 0.7, 0.3] : [0.6, 0.6, 0.6];
      const lightDir = [0.5, -0.7, 0.5];
      const ll = Math.sqrt(lightDir[0] ** 2 + lightDir[1] ** 2 + lightDir[2] ** 2);
      const ld = lightDir.map(v => v / ll);

      for (let py = -radius; py <= radius; py++) {
        for (let px = -radius; px <= radius; px++) {
          const r2 = px * px + py * py;
          if (r2 > radius * radius) continue;
          const nz = Math.sqrt(1 - r2 / (radius * radius));
          const nx = px / radius, ny = py / radius;
          const ndotl = Math.max(0, nx * ld[0] + ny * (-ld[1]) + nz * ld[2]);

          const diff = ndotl * (1 - metallic);
          const hx = ld[0], hy = -ld[1], hz = ld[2] + 1;
          const hl = Math.sqrt(hx * hx + hy * hy + hz * hz);
          const ndoth = Math.max(0, (nx * hx / hl + ny * hy / hl + nz * hz / hl));
          const specPower = 2.0 / (roughness * roughness + 0.001);
          const spec = Math.pow(ndoth, specPower) * (f0 + (1 - f0) * Math.pow(1 - ndoth, 5));

          const r = Math.min(255, (baseColor[0] * diff + spec) * 255);
          const gg = Math.min(255, (baseColor[1] * diff + spec) * 255);
          const b = Math.min(255, (baseColor[2] * diff + spec) * 255);
          g.fillStyle = `rgb(${r | 0},${gg | 0},${b | 0})`;
          g.fillRect(cx2 + px, cy2 + py, 1, 1);
        }
      }

      g.strokeStyle = "#333"; g.lineWidth = 0.5;
      g.beginPath(); g.arc(cx2, cy2, radius + 1, 0, Math.PI * 2); g.stroke();
    }
  }

  g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
  for (let i = 0; i < gridSize; i++) {
    const r = ((i + 0.5) / gridSize).toFixed(1);
    g.fillText(r, startX + i * cellSize + cellSize / 2 - 8, startY + cellSize * gridSize + 12);
    const m = (1 - (i + 0.5) / gridSize).toFixed(1);
    g.fillText(m, startX - 20, startY + i * cellSize + cellSize / 2 + 4);
  }

  const ix = startX + cellSize * gridSize + 30;
  g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
  g.fillText("PBR パラメータ", ix, 60);
  g.font = "11px sans-serif"; g.fillStyle = "#9aa4b2";
  g.fillText("横: ラフネス 0→1", ix, 80);
  g.fillText("縦: メタリック 1→0", ix, 100);
  g.fillText("メタリック高:", ix, 140);
  g.fillStyle = "#ffd166"; g.fillText("  F0大, 着色反射", ix, 158);
  g.fillStyle = "#9aa4b2"; g.fillText("メタリック低:", ix, 178);
  g.fillStyle = "#74c0fc"; g.fillText("  F0小, 白い反射", ix, 196);

  setStatus("マテリアルグリッド: ラフネス(横) x メタリック(縦) / PBR球体のバリエーション");
}

function drawPhongVsBlinn(g, W, H, state, setStatus) {
  const leftCx = W * 0.25, rightCx = W * 0.75, cy = H * 0.5;
  const plotR = 110;

  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
  g.textAlign = "center";
  g.fillText("Phong (反射ベクトル r)", leftCx, 30);
  g.fillText("Blinn-Phong (半ベクトル h)", rightCx, 30);
  g.textAlign = "start";

  const shininess = Math.max(2, Math.round(state.alpha * 100));

  function drawPolar(cx2, cy2, computeIntensity, color) {
    g.strokeStyle = "rgba(154,164,178,0.2)"; g.lineWidth = 0.5;
    g.beginPath(); g.arc(cx2, cy2, plotR, 0, Math.PI * 2); g.stroke();
    g.beginPath(); g.arc(cx2, cy2, plotR * 0.5, 0, Math.PI * 2); g.stroke();

    g.strokeStyle = "#9aa4b2"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(cx2 - plotR - 10, cy2); g.lineTo(cx2 + plotR + 10, cy2); g.stroke();

    drawArrow(g, cx2, cy2, cx2, cy2 - plotR * 0.5, "#e6edf3", 1.5);
    g.fillStyle = "#e6edf3"; g.font = "10px sans-serif";
    g.fillText("n", cx2 + 5, cy2 - plotR * 0.5 - 5);

    const lightAngle = state.angle;
    const lx = cx2 + Math.cos(Math.PI / 2 + lightAngle * 0.5) * plotR * 0.6;
    const ly = cy2 - Math.sin(Math.PI / 2 + lightAngle * 0.5) * plotR * 0.6;
    drawArrow(g, lx, ly, cx2, cy2, "#ffd166", 1.5);
    g.fillStyle = "#ffd166"; g.font = "10px sans-serif";
    g.fillText("L", lx - 15, ly - 5);

    g.strokeStyle = color; g.lineWidth = 2;
    g.fillStyle = color + "33"; g.beginPath();
    for (let i = 0; i <= 180; i++) {
      const theta = (i / 180) * Math.PI;
      const val = computeIntensity(theta);
      const r = val * plotR * 0.9;
      const x = cx2 + Math.cos(-theta) * r;
      const y = cy2 - Math.sin(theta) * r;
      i === 0 ? g.moveTo(x, y) : g.lineTo(x, y);
    }
    g.closePath(); g.fill(); g.stroke();
  }

  const lightTheta = state.angle * 0.5;
  const reflectAngle = lightTheta;

  drawPolar(leftCx, cy,
    (theta) => Math.pow(Math.max(0, Math.cos(theta - reflectAngle)), shininess),
    "#ef476f"
  );

  drawPolar(rightCx, cy,
    (theta) => Math.pow(Math.max(0, Math.cos(theta * 0.5)), shininess * 4),
    "#74c0fc"
  );

  const rx = leftCx + Math.cos(Math.PI / 2 - reflectAngle) * plotR * 0.5;
  const ry = cy - Math.sin(Math.PI / 2 - reflectAngle) * plotR * 0.5;
  drawArrow(g, leftCx, cy, rx, ry, "#ef476f", 1.5);
  g.fillStyle = "#ef476f"; g.font = "10px sans-serif"; g.fillText("r", rx + 5, ry - 5);

  const hAngle = lightTheta * 0.5;
  const hx = rightCx + Math.cos(Math.PI / 2 - hAngle) * plotR * 0.5;
  const hy = cy - Math.sin(Math.PI / 2 - hAngle) * plotR * 0.5;
  drawArrow(g, rightCx, cy, hx, hy, "#74c0fc", 1.5);
  g.fillStyle = "#74c0fc"; g.font = "10px sans-serif"; g.fillText("h", hx + 5, hy - 5);

  g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
  g.fillText(`指数 n = ${shininess}  (αスライダーで変更)`, 20, H - 15);

  setStatus(`Phong vs Blinn-Phong: 指数=${shininess} / Phongはr.v、Blinn-Phongはn.h / ローブ形状の違い`);
}

/* ── モード設定 ──────────────────────────────────── */

const MODE_CONFIG = {
  half_vector: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "入射角度", min: 0.05, max: Math.PI * 0.95, step: 0.01, value: state.angle,
        format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle = v; draw(); }
      });
    },
    draw: drawHalfVector,
  },
  microfacet: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "ラフネス α", min: 0.05, max: 1.0, step: 0.01, value: state.alpha,
        format: v => v.toFixed(2),
        onInput: v => { state.alpha = v; draw(); }
      });
    },
    draw: drawMicrofacets,
  },
  ggx_ndf: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "ラフネス α", min: 0.05, max: 1.0, step: 0.01, value: state.alpha,
        format: v => v.toFixed(2),
        onInput: v => { state.alpha = v; draw(); }
      });
    },
    draw: drawGGXNDF,
  },
  smith_g: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "ラフネス α", min: 0.05, max: 1.0, step: 0.01, value: state.alpha,
        format: v => v.toFixed(2),
        onInput: v => { state.alpha = v; draw(); }
      });
      ui.addSlider({ label: "角度", min: 0.05, max: Math.PI * 0.95, step: 0.01, value: state.angle,
        format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle = v; draw(); }
      });
    },
    draw: drawSmithG,
  },
  ct_decomposition: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "ラフネス α", min: 0.05, max: 1.0, step: 0.01, value: state.alpha,
        format: v => v.toFixed(2),
        onInput: v => { state.alpha = v; draw(); }
      });
      ui.addSlider({ label: "角度", min: 0.05, max: Math.PI * 0.95, step: 0.01, value: state.angle,
        format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle = v; draw(); }
      });
    },
    draw: drawCTDecomposition,
  },
  material_grid: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "ラフネス α", min: 0.05, max: 1.0, step: 0.01, value: state.alpha,
        format: v => v.toFixed(2),
        onInput: v => { state.alpha = v; draw(); }
      });
    },
    draw: drawMaterialGrid,
  },
  phong_vs_blinn: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "角度", min: 0.05, max: Math.PI * 0.95, step: 0.01, value: state.angle,
        format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle = v; draw(); }
      });
    },
    draw: drawPhongVsBlinn,
  },
};

const MODE_KEYS = Object.keys(MODE_CONFIG);
const MODE_LABELS = ["半ベクトル", "マイクロファセット", "GGX NDF形状", "Smith G", "CT分解", "マテリアルグリッド", "Phong vs Blinn-Phong"];

/* ── mount ────────────────────────────────────────── */

export default async function mount(ctx) {
  const { canvas, ui, setStatus, vizMode } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const state = { angle: 0.8, alpha: 0.3, shininess: 32, samples: 16 };

  if (vizMode && MODE_CONFIG[vizMode]) {
    // 単一モード: インライン配置用
    const cfg = MODE_CONFIG[vizMode];
    const draw = () => { g.fillStyle = "#0b0f14"; g.fillRect(0, 0, W, H); cfg.draw(g, W, H, state, setStatus); };
    cfg.controls(ui, state, draw);
    draw();
  } else {
    // 従来動作: ボタン切替
    let mode = 0;
    const draw = () => {
      g.fillStyle = "#0b0f14"; g.fillRect(0, 0, W, H);
      MODE_CONFIG[MODE_KEYS[mode]].draw(g, W, H, state, setStatus);
    };
    for (let i = 0; i < MODE_LABELS.length; i++) {
      ui.addButton({ label: MODE_LABELS[i], onClick: () => { mode = i; draw(); } });
    }
    ui.addSlider({ label: "角度", min: 0.05, max: Math.PI * 0.95, step: 0.01, value: state.angle,
      format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
      onInput: v => { state.angle = v; draw(); }
    });
    ui.addSlider({ label: "ラフネス α", min: 0.05, max: 1.0, step: 0.01, value: state.alpha,
      format: v => v.toFixed(2),
      onInput: v => { state.alpha = v; draw(); }
    });
    draw();
  }
}
