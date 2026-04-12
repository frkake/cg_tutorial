/*
 * ch14_diagrams — 第14章 3D Gaussian Splatting 追加図解 (6件)
 * #1 共分散投影  #2 固有値分解  #3 Densification
 * #4 異方性比較  #5 SH色  #6 訓練曲線
 *
 * data-viz-mode で個別モード指定可能. 未指定ならボタン切替の従来動作.
 */

/* ── 共通ヘルパ ─────────────────────────────────── */

let _seed14 = 42;
function srand14(s) { _seed14 = s; }
function prand14() { _seed14 = (_seed14 * 16807) % 2147483647; return _seed14 / 2147483647; }

function drawArrow14(g, x1, y1, x2, y2, color, lw) {
  g.strokeStyle = color; g.lineWidth = lw || 2;
  g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
  const a = Math.atan2(y2 - y1, x2 - x1), hl = 8;
  g.fillStyle = color; g.beginPath();
  g.moveTo(x2, y2);
  g.lineTo(x2 - hl * Math.cos(a - 0.4), y2 - hl * Math.sin(a - 0.4));
  g.lineTo(x2 - hl * Math.cos(a + 0.4), y2 - hl * Math.sin(a + 0.4));
  g.fill();
}

function drawEllipse14(g, cx, cy, a, b, rot, color, lw, fill) {
  g.save(); g.translate(cx, cy); g.rotate(rot);
  if (fill) { g.fillStyle = fill; g.beginPath(); g.ellipse(0, 0, a, b, 0, 0, Math.PI * 2); g.fill(); }
  g.strokeStyle = color; g.lineWidth = lw || 2;
  g.beginPath(); g.ellipse(0, 0, a, b, 0, 0, Math.PI * 2); g.stroke();
  g.restore();
}

function plotCurve14(g, ox, oy, w, h, fn, color, lw) {
  g.strokeStyle = color; g.lineWidth = lw || 2; g.beginPath();
  for (let i = 0; i <= w; i++) {
    const t = i / w, v = fn(t);
    const px = ox + i, py = oy + h - v * h;
    i === 0 ? g.moveTo(px, py) : g.lineTo(px, py);
  }
  g.stroke();
}

function drawAxes14(g, ox, oy, w, h) {
  g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
  g.beginPath(); g.moveTo(ox, oy); g.lineTo(ox, oy + h); g.lineTo(ox + w, oy + h); g.stroke();
}

/* ── 個別描画関数 ───────────────────────────────── */

function drawCovarianceProjection(g, W, H, state, setStatus) {
  g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
  g.fillText("3D Gaussian → 2D 投影 (Splatting)", 20, 30);

  const rot = state.angle;

  const cx3 = 160, cy3 = 180;
  g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
  g.fillText("3D 楕円体 (Σ₃D)", 90, 55);

  const a3 = 80, b3 = 40, c3 = 55;
  g.strokeStyle = "rgba(116,192,252,0.4)"; g.lineWidth = 1;
  for (let lat = -2; lat <= 2; lat++) {
    const v = lat / 3;
    const yr = v * b3;
    const rr = Math.sqrt(Math.max(0, 1 - v * v));
    g.beginPath();
    for (let i = 0; i <= 60; i++) {
      const theta = (i / 60) * Math.PI * 2;
      const x = rr * a3 * Math.cos(theta);
      const z = rr * c3 * Math.sin(theta);
      const xr = x * Math.cos(rot) - z * Math.sin(rot);
      const zr = x * Math.sin(rot) + z * Math.cos(rot);
      const px = cx3 + xr - zr * 0.2;
      const py = cy3 - yr + zr * 0.15;
      i === 0 ? g.moveTo(px, py) : g.lineTo(px, py);
    }
    g.stroke();
  }
  for (let lon = 0; lon < 6; lon++) {
    const phi = (lon / 6) * Math.PI * 2;
    g.beginPath();
    for (let i = 0; i <= 30; i++) {
      const v = (i / 30) * 2 - 1;
      const rr = Math.sqrt(Math.max(0, 1 - v * v));
      const x = rr * a3 * Math.cos(phi);
      const z = rr * c3 * Math.sin(phi);
      const yr = v * b3;
      const xr = x * Math.cos(rot) - z * Math.sin(rot);
      const zr = x * Math.sin(rot) + z * Math.cos(rot);
      const px = cx3 + xr - zr * 0.2;
      const py = cy3 - yr + zr * 0.15;
      i === 0 ? g.moveTo(px, py) : g.lineTo(px, py);
    }
    g.stroke();
  }

  g.fillStyle = "#74c0fc"; g.beginPath(); g.arc(cx3, cy3, 4, 0, Math.PI * 2); g.fill();

  drawArrow14(g, 280, 180, 350, 180, "#ffd166", 2);
  g.fillStyle = "#ffd166"; g.font = "11px monospace";
  g.fillText("J·Σ₃D·Jᵀ", 290, 170);

  const cx2 = 460, cy2 = 180;
  g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
  g.fillText("2D 楕円 (Σ₂D)", 400, 55);

  const projA = 50 + 20 * Math.abs(Math.cos(rot));
  const projB = 30 + 15 * Math.abs(Math.sin(rot));
  const projRot = rot * 0.3;
  drawEllipse14(g, cx2, cy2, projA, projB, projRot, "#06d6a0", 2, "rgba(6,214,160,0.15)");
  g.fillStyle = "#06d6a0"; g.beginPath(); g.arc(cx2, cy2, 4, 0, Math.PI * 2); g.fill();

  g.fillStyle = "#e6edf3"; g.font = "12px monospace";
  g.fillText("Σ₂D = J · W · Σ₃D · Wᵀ · Jᵀ", 20, H - 60);
  g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
  g.fillText("J: ヤコビアン (射影変換の局所線形近似)", 20, H - 38);
  g.fillText("W: ワールド→カメラ変換 / 3D共分散を2Dに投影", 20, H - 18);

  setStatus("共分散投影: Σ₂D = J·W·Σ₃D·Wᵀ·Jᵀ — 角度スライダーで回転");
}

function drawEigenvalueDecomposition(g, W, H, state, setStatus) {
  g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
  g.fillText("2D 共分散行列の固有値分解", 20, 30);

  const angle = state.angle;
  const sx = 80, sy = 35;
  const c = Math.cos(angle), s = Math.sin(angle);

  const s11 = sx * sx * c * c + sy * sy * s * s;
  const s12 = (sx * sx - sy * sy) * c * s;
  const s22 = sx * sx * s * s + sy * sy * c * c;

  const cx = W * 0.35, cy = H * 0.45;
  drawEllipse14(g, cx, cy, sx, sy, angle, "#8338ec", 2.5, "rgba(131,56,236,0.12)");

  const ev1x = Math.cos(angle), ev1y = Math.sin(angle);
  const ev2x = -Math.sin(angle), ev2y = Math.cos(angle);
  drawArrow14(g, cx, cy, cx + ev1x * sx, cy + ev1y * sx, "#ef476f", 2.5);
  drawArrow14(g, cx, cy, cx + ev2x * sy, cy + ev2y * sy, "#06d6a0", 2.5);

  g.fillStyle = "#ef476f"; g.font = "bold 11px sans-serif";
  g.fillText(`λ₁=${sx.toFixed(0)}`, cx + ev1x * sx + 5, cy + ev1y * sx - 5);
  g.fillStyle = "#06d6a0";
  g.fillText(`λ₂=${sy.toFixed(0)}`, cx + ev2x * sy + 5, cy + ev2y * sy + 15);

  g.fillStyle = "#ffd166"; g.beginPath(); g.arc(cx, cy, 4, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#ffd166"; g.font = "10px sans-serif";
  g.fillText("μ (中心)", cx + 8, cy - 8);

  const mx = W * 0.6, my = 60;
  g.fillStyle = "#e6edf3"; g.font = "bold 13px sans-serif";
  g.fillText("共分散行列 Σ₂D:", mx, my);
  g.font = "13px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText(`⎡${s11.toFixed(0)}  ${s12.toFixed(0)}⎤`, mx, my + 25);
  g.fillText(`⎣${s12.toFixed(0)}  ${s22.toFixed(0)}⎦`, mx, my + 45);

  g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
  g.fillText("= R · Λ · Rᵀ", mx, my + 75);

  g.fillStyle = "#9aa4b2"; g.font = "12px sans-serif";
  g.fillText(`回転角 θ = ${(angle * 180 / Math.PI).toFixed(0)}°`, mx, my + 105);

  g.fillStyle = "#ef476f"; g.font = "12px sans-serif";
  g.fillText(`固有値 λ₁ = ${(sx * sx).toFixed(0)} (長軸²)`, mx, my + 130);
  g.fillStyle = "#06d6a0";
  g.fillText(`固有値 λ₂ = ${(sy * sy).toFixed(0)} (短軸²)`, mx, my + 150);

  g.fillStyle = "#e6edf3"; g.font = "11px sans-serif";
  g.fillText("固有ベクトル → 楕円の向き", mx, my + 180);
  g.fillText("固有値の√ → 半軸の長さ", mx, my + 200);

  g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
  g.fillText("Gaussian の形状は共分散行列の固有値分解で完全に記述される", 20, H - 12);

  setStatus(`固有値分解: θ=${(angle * 180 / Math.PI).toFixed(0)}° — 楕円の向きと大きさ`);
}

function drawDensification(g, W, H, state, setStatus) {
  const steps = ["Clone", "Split", "Prune"];
  const stepIdx = state.densifyStep % 3;

  g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
  g.fillText("Adaptive Density Control (Densification)", 20, 30);

  const panelW = 180, panelH = 220, py = 55;

  for (let p = 0; p < 3; p++) {
    const px = 25 + p * (panelW + 20);
    const isActive = p === stepIdx;

    g.strokeStyle = isActive ? "#ffd166" : "#333";
    g.lineWidth = isActive ? 2 : 1;
    g.strokeRect(px, py, panelW, panelH);
    if (isActive) {
      g.fillStyle = "rgba(255,209,102,0.05)";
      g.fillRect(px, py, panelW, panelH);
    }

    const cx = px + panelW / 2, cy = py + panelH / 2;

    if (p === 0) {
      g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
      g.fillText("Clone (複製)", px + 10, py + 20);

      drawEllipse14(g, cx - 30, cy - 20, 15, 12, 0.3, "#74c0fc", 2, "rgba(116,192,252,0.3)");
      g.fillStyle = "#ef476f"; g.font = "bold 9px sans-serif";
      g.fillText("高勾配", cx - 50, cy - 40);

      drawArrow14(g, cx - 30, cy + 5, cx - 30, cy + 30, "#ffd166", 1.5);
      g.fillStyle = "#ffd166"; g.font = "9px sans-serif";
      g.fillText("複製", cx - 20, cy + 22);

      drawEllipse14(g, cx - 45, cy + 55, 15, 12, 0.3, "#74c0fc", 2, "rgba(116,192,252,0.3)");
      drawEllipse14(g, cx - 5, cy + 60, 15, 12, 0.3, "#06d6a0", 2, "rgba(6,214,160,0.3)");

      g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
      g.fillText("小さい + 高勾配", px + 5, py + panelH - 5);
      g.fillText("→ 同サイズで複製", px + 5, py + panelH + 8);
    }

    if (p === 1) {
      g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
      g.fillText("Split (分割)", px + 10, py + 20);

      drawEllipse14(g, cx, cy - 25, 45, 30, 0.2, "#8338ec", 2, "rgba(131,56,236,0.2)");
      g.fillStyle = "#ef476f"; g.font = "bold 9px sans-serif";
      g.fillText("高勾配", cx + 30, cy - 45);

      drawArrow14(g, cx, cy + 15, cx, cy + 40, "#ffd166", 1.5);

      drawEllipse14(g, cx - 25, cy + 65, 22, 15, 0.2, "#74c0fc", 2, "rgba(116,192,252,0.3)");
      drawEllipse14(g, cx + 25, cy + 65, 22, 15, 0.2, "#06d6a0", 2, "rgba(6,214,160,0.3)");

      g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
      g.fillText("大きい + 高勾配", px + 5, py + panelH - 5);
      g.fillText("→ 2つに分割", px + 5, py + panelH + 8);
    }

    if (p === 2) {
      g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
      g.fillText("Prune (除去)", px + 10, py + 20);

      drawEllipse14(g, cx, cy - 20, 25, 18, -0.3, "rgba(154,164,178,0.4)", 1.5, "rgba(154,164,178,0.08)");
      g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
      g.fillText("低 opacity", cx + 20, cy - 35);

      drawArrow14(g, cx, cy + 10, cx, cy + 40, "#ef476f", 1.5);
      g.fillStyle = "#ef476f"; g.font = "bold 16px sans-serif";
      g.fillText("✕", cx - 8, cy + 70);

      g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
      g.fillText("opacity < ε", px + 5, py + panelH - 5);
      g.fillText("→ 削除してメモリ節約", px + 5, py + panelH + 8);
    }
  }

  g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
  g.fillText("Densification: 訓練中に Gaussian の数を適応的に調整 (500 iter ごと)", 20, H - 12);

  setStatus(`Densification: ${steps[stepIdx]} — 勾配情報に基づく適応的密度制御`);
}

function drawAnisotropyComparison(g, W, H, state, setStatus) {
  g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
  g.fillText("等方性 vs 異方性 Gaussian", 20, 30);

  const panelW = 270, panelH = 230, py = 60;

  function drawTargetOverlay(ox, oy) {
    g.strokeStyle = "rgba(239,71,111,0.5)"; g.lineWidth = 2;
    g.beginPath();
    g.moveTo(ox + 40, oy + 30); g.lineTo(ox + 40, oy + 180);
    g.lineTo(ox + 200, oy + 180);
    g.stroke();
    g.strokeStyle = "rgba(239,71,111,0.3)"; g.lineWidth = 1;
    g.beginPath();
    g.moveTo(ox + 80, oy + 50); g.lineTo(ox + 80, oy + 140);
    g.lineTo(ox + 180, oy + 140);
    g.stroke();
  }

  const lx = 20;
  g.strokeStyle = "#333"; g.lineWidth = 1; g.strokeRect(lx, py, panelW, panelH);
  g.fillStyle = "#74c0fc"; g.font = "bold 12px sans-serif";
  g.fillText("等方性 (Isotropic) — 円のみ", lx, py - 5);

  drawTargetOverlay(lx, py);

  srand14(100);
  for (let i = 0; i < 25; i++) {
    const gx = lx + 30 + prand14() * 210;
    const gy = py + 20 + prand14() * 190;
    const r = 8 + prand14() * 12;
    drawEllipse14(g, gx, gy, r, r, 0, "rgba(116,192,252,0.5)", 1, "rgba(116,192,252,0.1)");
  }

  const rx = 320;
  g.strokeStyle = "#333"; g.lineWidth = 1; g.strokeRect(rx, py, panelW, panelH);
  g.fillStyle = "#06d6a0"; g.font = "bold 12px sans-serif";
  g.fillText("異方性 (Anisotropic) — 楕円", rx, py - 5);

  drawTargetOverlay(rx, py);

  srand14(200);
  for (let i = 0; i < 6; i++) {
    const gx = rx + 40 + prand14() * 8;
    const gy = py + 40 + i * 25;
    drawEllipse14(g, gx, gy, 6, 20, 0, "rgba(6,214,160,0.6)", 1.5, "rgba(6,214,160,0.15)");
  }
  for (let i = 0; i < 6; i++) {
    const gx = rx + 60 + i * 25;
    const gy = py + 178;
    drawEllipse14(g, gx, gy, 20, 6, 0, "rgba(6,214,160,0.6)", 1.5, "rgba(6,214,160,0.15)");
  }
  for (let i = 0; i < 8; i++) {
    const gx = rx + 80 + prand14() * 100;
    const gy = py + 80 + prand14() * 80;
    const a = 10 + prand14() * 15, b = 5 + prand14() * 10;
    const rot = prand14() * Math.PI;
    drawEllipse14(g, gx, gy, a, b, rot, "rgba(6,214,160,0.4)", 1, "rgba(6,214,160,0.08)");
  }

  g.fillStyle = "#e6edf3"; g.font = "12px sans-serif";
  g.fillText("異方性 Gaussian はエッジや面に沿って伸びることで効率的に表現", 20, H - 30);
  g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
  g.fillText("等方性: N 個必要 → 異方性: より少数で高品質な再構成が可能", 20, H - 10);

  setStatus("異方性比較: 等方性(円) vs 異方性(楕円) — エッジ表現の効率");
}

function drawSHColor(g, W, H, state, setStatus) {
  g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
  g.fillText("Spherical Harmonics (球面調和関数) による色表現", 20, 30);

  const sphereR = 40;
  const startY = 65;

  const shBasis = [
    [{ l: 0, m: 0, label: "Y₀₀", fn: () => 0.5 }],
    [
      { l: 1, m: -1, label: "Y₁₋₁", fn: (th, ph) => Math.sin(th) * Math.sin(ph) },
      { l: 1, m: 0, label: "Y₁₀", fn: (th) => Math.cos(th) },
      { l: 1, m: 1, label: "Y₁₁", fn: (th, ph) => Math.sin(th) * Math.cos(ph) },
    ],
    [
      { l: 2, m: -2, label: "Y₂₋₂", fn: (th, ph) => Math.sin(th) * Math.sin(th) * Math.sin(2 * ph) },
      { l: 2, m: -1, label: "Y₂₋₁", fn: (th, ph) => Math.sin(th) * Math.cos(th) * Math.sin(ph) },
      { l: 2, m: 0, label: "Y₂₀", fn: (th) => 3 * Math.cos(th) * Math.cos(th) - 1 },
      { l: 2, m: 1, label: "Y₂₁", fn: (th, ph) => Math.sin(th) * Math.cos(th) * Math.cos(ph) },
      { l: 2, m: 2, label: "Y₂₂", fn: (th, ph) => Math.sin(th) * Math.sin(th) * Math.cos(2 * ph) },
    ],
  ];

  const bandLabels = ["L=0 (定数)", "L=1 (線形)", "L=2 (二次)"];
  const bandColors = ["#06d6a0", "#74c0fc", "#8338ec"];

  for (let band = 0; band < 3; band++) {
    const funcs = shBasis[band];
    const bandY = startY + band * (sphereR * 2 + 30);

    g.fillStyle = bandColors[band]; g.font = "bold 11px sans-serif";
    g.fillText(bandLabels[band], 5, bandY + sphereR);

    for (let f = 0; f < funcs.length; f++) {
      const sh = funcs[f];
      const cx = 100 + f * (sphereR * 2 + 18) + sphereR;
      const cy = bandY + sphereR;

      for (let y = -sphereR; y <= sphereR; y += 2) {
        for (let x = -sphereR; x <= sphereR; x += 2) {
          const dist = x * x + y * y;
          if (dist > sphereR * sphereR) continue;

          const nz = Math.sqrt(Math.max(0, sphereR * sphereR - dist)) / sphereR;
          const nx = x / sphereR, ny = -y / sphereR;

          const theta = Math.acos(ny);
          const phi = Math.atan2(nx, nz);

          const val = sh.fn(theta, phi);
          const absV = Math.min(1, Math.abs(val));
          let r, gv, b;
          if (val >= 0) {
            r = Math.floor(200 + absV * 55);
            gv = Math.floor(100 + absV * 80);
            b = Math.floor(50);
          } else {
            r = Math.floor(50);
            gv = Math.floor(100 + absV * 60);
            b = Math.floor(200 + absV * 55);
          }
          const shade = 0.5 + 0.5 * nz;
          g.fillStyle = `rgb(${Math.floor(r * shade)},${Math.floor(gv * shade)},${Math.floor(b * shade)})`;
          g.fillRect(cx + x, cy + y, 2, 2);
        }
      }

      g.strokeStyle = "rgba(154,164,178,0.3)"; g.lineWidth = 1;
      g.beginPath(); g.arc(cx, cy, sphereR, 0, Math.PI * 2); g.stroke();

      g.fillStyle = "#e6edf3"; g.font = "9px monospace"; g.textAlign = "center";
      g.fillText(sh.label, cx, cy + sphereR + 12);
    }
  }
  g.textAlign = "start";

  g.fillStyle = "#ffd166"; g.font = "11px sans-serif";
  g.fillText("色 = Σ cₗₘ · Yₗₘ(θ,φ) : SH係数の線形結合で視線依存色を表現", 20, H - 30);
  g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
  g.fillText("暖色=正 / 寒色=負 / L が高いほど複雑な角度依存性を表現", 20, H - 10);

  setStatus("SH色: 球面調和関数の基底で view-dependent color を表現");
}

function drawTrainingCurve(g, W, H, state, setStatus) {
  const iter = state.iter;
  g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
  g.fillText("3DGS 訓練曲線", 20, 30);

  const ox = 80, oy = 50, pw = 450, ph = 120;

  g.fillStyle = "#e6edf3"; g.font = "bold 11px sans-serif";
  g.fillText("Gaussian 数", ox - 5, oy - 5);
  drawAxes14(g, ox, oy, pw, ph);
  g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
  g.fillText("0", ox - 15, oy + ph + 12);
  g.fillText("30k", ox + pw - 15, oy + ph + 12);

  function gaussCount(t) {
    const i = t * 30000;
    let count = 0.1;
    if (i < 500) { count = 0.1; }
    else if (i < 5000) { count = 0.1 + 0.6 * ((i - 500) / 4500); }
    else if (i < 7000) { count = 0.7 - 0.15 * ((i - 5000) / 2000); }
    else if (i < 12000) { count = 0.55 + 0.3 * ((i - 7000) / 5000); }
    else if (i < 15000) { count = 0.85 - 0.1 * ((i - 12000) / 3000); }
    else { count = 0.75 + 0.05 * Math.sin((i - 15000) / 3000); }
    return Math.max(0, Math.min(1, count));
  }

  plotCurve14(g, ox, oy, pw, ph, gaussCount, "#74c0fc", 2);

  const phases = [
    { start: 0, end: 500, label: "初期点", color: "#9aa4b2" },
    { start: 500, end: 5000, label: "Densification\n(成長)", color: "#06d6a0" },
    { start: 5000, end: 7000, label: "Prune", color: "#ef476f" },
    { start: 7000, end: 12000, label: "再成長", color: "#06d6a0" },
    { start: 12000, end: 15000, label: "Prune", color: "#ef476f" },
    { start: 15000, end: 30000, label: "収束", color: "#ffd166" },
  ];

  for (const p of phases) {
    const x1 = ox + (p.start / 30000) * pw;
    const x2 = ox + (p.end / 30000) * pw;
    g.fillStyle = p.color + "15";
    g.fillRect(x1, oy, x2 - x1, ph);
    g.fillStyle = p.color; g.font = "8px sans-serif"; g.textAlign = "center";
    const lines = p.label.split("\n");
    for (let li = 0; li < lines.length; li++) {
      g.fillText(lines[li], (x1 + x2) / 2, oy + ph + 22 + li * 10);
    }
  }
  g.textAlign = "start";

  const mx = ox + (iter / 30000) * pw;
  g.setLineDash([3, 3]); g.strokeStyle = "#ffd166"; g.lineWidth = 1;
  g.beginPath(); g.moveTo(mx, oy); g.lineTo(mx, oy + ph); g.stroke();
  g.setLineDash([]);

  const loy = oy + ph + 60, lph = 90;
  g.fillStyle = "#e6edf3"; g.font = "bold 11px sans-serif";
  g.fillText("Loss (PSNR)", ox - 5, loy - 5);
  drawAxes14(g, ox, loy, pw, lph);
  g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
  g.fillText("iter", ox + pw / 2, loy + lph + 14);

  plotCurve14(g, ox, loy, pw, lph, t => {
    const i = t * 30000;
    let loss = 0.85 * Math.exp(-i / 3000) + 0.1 * Math.exp(-i / 15000) + 0.03;
    if (i > 5000 && i < 5500) loss += 0.05;
    if (i > 12000 && i < 12500) loss += 0.03;
    return Math.min(1, loss);
  }, "#ef476f", 2);

  const lmx = ox + (iter / 30000) * pw;
  g.setLineDash([3, 3]); g.strokeStyle = "#ffd166"; g.lineWidth = 1;
  g.beginPath(); g.moveTo(lmx, loy); g.lineTo(lmx, loy + lph); g.stroke();
  g.setLineDash([]);

  const gCount = gaussCount(iter / 30000);
  g.fillStyle = "#ffd166"; g.font = "11px sans-serif";
  g.fillText(`iter=${iter}  Gaussian数: ${Math.floor(gCount * 200000)}`, ox + pw + 10, oy + ph / 2);

  setStatus(`訓練曲線: iter=${iter}/30000 — Densification と Pruning でGaussian数が変動`);
}

/* ── モード設定 ──────────────────────────────────── */

const MODE_CONFIG = {
  eigenvalue_decomposition: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "角度", min: 0, max: Math.PI * 2, step: 0.05, value: state.angle,
        format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle = v; draw(); }
      });
    },
    draw: drawEigenvalueDecomposition,
  },
  densification: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "イテレーション", min: 0, max: 30000, step: 100, value: state.iter,
        format: v => `${Math.round(v)}`,
        onInput: v => { state.iter = Math.round(v); draw(); }
      });
    },
    draw: drawDensification,
  },
  anisotropy_comparison: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "角度", min: 0, max: Math.PI * 2, step: 0.05, value: state.angle,
        format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle = v; draw(); }
      });
    },
    draw: drawAnisotropyComparison,
  },
  sh_color: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "視点角度", min: 0, max: Math.PI * 2, step: 0.05, value: state.angle,
        format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle = v; draw(); }
      });
    },
    draw: drawSHColor,
  },
  training_curve: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "イテレーション", min: 0, max: 30000, step: 100, value: state.iter,
        format: v => `${Math.round(v)}`,
        onInput: v => { state.iter = Math.round(v); draw(); }
      });
    },
    draw: drawTrainingCurve,
  },
};

const MODE_KEYS = Object.keys(MODE_CONFIG);
const MODE_LABELS = [
  "共分散投影", "固有値分解", "Densification",
  "異方性比較", "SH色", "訓練曲線"
];
const MODE_DRAW = [
  drawCovarianceProjection, drawEigenvalueDecomposition, drawDensification,
  drawAnisotropyComparison, drawSHColor, drawTrainingCurve
];

/* ── mount ────────────────────────────────────────── */

export default async function mount(ctx) {
  const { canvas, ui, setStatus, vizMode } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const state = { angle: 0.5, densifyStep: 0, iter: 5000 };

  if (vizMode && MODE_CONFIG[vizMode]) {
    /* 単一モード: インライン配置用 */
    const cfg = MODE_CONFIG[vizMode];
    const draw = () => { g.fillStyle = "#0b0f14"; g.fillRect(0, 0, W, H); cfg.draw(g, W, H, state, setStatus); };
    cfg.controls(ui, state, draw);
    draw();
  } else {
    /* 従来動作: ボタン切替 */
    let mode = 0;
    const draw = () => {
      g.fillStyle = "#0b0f14"; g.fillRect(0, 0, W, H);
      MODE_DRAW[mode](g, W, H, state, setStatus);
    };
    for (let i = 0; i < MODE_LABELS.length; i++) {
      ui.addButton({ label: MODE_LABELS[i], onClick: () => { mode = i; draw(); } });
    }
    ui.addSlider({ label: "角度/パラメータ", min: 0, max: Math.PI * 2, step: 0.05, value: state.angle,
      format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
      onInput: v => { state.angle = v; draw(); }
    });
    ui.addSlider({ label: "イテレーション", min: 0, max: 30000, step: 100, value: state.iter,
      format: v => `${Math.round(v)}`,
      onInput: v => { state.iter = Math.round(v); draw(); }
    });
    draw();
  }
}
