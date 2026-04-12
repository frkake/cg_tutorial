/*
 * ch12_diagrams — 第12章 Differentiable Rendering 追加図解 (4件)
 * #1 sigmoid τ  #2 勾配場  #3 カメラ最適化  #4 テクスチャ最適化
 *
 * data-viz-mode で個別モード指定可能. 未指定ならボタン切替の従来動作.
 */

/* ── 共通ヘルパ ─────────────────────────────────── */

function drawArrow12(g, x1, y1, x2, y2, color, lw) {
  g.strokeStyle = color; g.lineWidth = lw || 2;
  g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
  const a = Math.atan2(y2 - y1, x2 - x1), hl = 8;
  g.fillStyle = color; g.beginPath();
  g.moveTo(x2, y2);
  g.lineTo(x2 - hl * Math.cos(a - 0.4), y2 - hl * Math.sin(a - 0.4));
  g.lineTo(x2 - hl * Math.cos(a + 0.4), y2 - hl * Math.sin(a + 0.4));
  g.fill();
}

function plotCurve12(g, ox, oy, w, h, fn, color, lw) {
  g.strokeStyle = color; g.lineWidth = lw || 2; g.beginPath();
  for (let i = 0; i <= w; i++) {
    const t = i / w, v = fn(t);
    const px = ox + i, py = oy + h - v * h;
    i === 0 ? g.moveTo(px, py) : g.lineTo(px, py);
  }
  g.stroke();
}

function drawAxes12(g, ox, oy, w, h, xlabel, ylabel) {
  g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
  g.beginPath(); g.moveTo(ox, oy); g.lineTo(ox, oy + h); g.lineTo(ox + w, oy + h); g.stroke();
  g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
  if (xlabel) g.fillText(xlabel, ox + w - 20, oy + h + 14);
  if (ylabel) { g.save(); g.translate(ox - 8, oy + 15); g.rotate(-Math.PI / 2); g.fillText(ylabel, 0, 0); g.restore(); }
}

/* ── 個別描画関数 ───────────────────────────────── */

function drawSigmoidTau(g, W, H, state, setStatus) {
  g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
  g.fillText("Sigmoid 境界関数と τ の影響", 20, 30);

  const ox = 80, oy = 50, pw = 350, ph = 220;
  drawAxes12(g, ox, oy, pw, ph, "d (距離)", "σ(d)");
  g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
  g.fillText("1.0", ox - 25, oy + 5);
  g.fillText("0.0", ox - 25, oy + ph + 4);
  g.setLineDash([3, 3]); g.strokeStyle = "rgba(154,164,178,0.2)"; g.lineWidth = 1;
  g.beginPath(); g.moveTo(ox + pw / 2, oy); g.lineTo(ox + pw / 2, oy + ph); g.stroke();
  g.setLineDash([]);
  g.fillText("boundary", ox + pw / 2 - 15, oy + ph + 14);

  const taus = [
    { v: 5, color: "#06d6a0", label: "τ=5 (非常にソフト)" },
    { v: 50, color: "#74c0fc", label: "τ=50 (中間)" },
    { v: 200, color: "#ffd166", label: "τ=200 (シャープ)" },
    { v: 10000, color: "#ef476f", label: "τ→∞ (ステップ関数)" },
  ];

  for (const tau of taus) {
    plotCurve12(g, ox, oy, pw, ph, t => {
      const x = (t - 0.5) * 10;
      return 1 / (1 + Math.exp(-tau.v * x / 100));
    }, tau.color, tau.v === 10000 ? 1.5 : 2);
  }

  const curTau = state.tau;
  plotCurve12(g, ox, oy, pw, ph, t => {
    const x = (t - 0.5) * 10;
    return 1 / (1 + Math.exp(-curTau * x / 100));
  }, "#ffffff", 3);

  const lx = ox + pw + 15, ly = oy + 10;
  for (let i = 0; i < taus.length; i++) {
    g.fillStyle = taus[i].color;
    g.fillRect(lx, ly + i * 20, 10, 10);
    g.fillStyle = "#e6edf3"; g.font = "10px sans-serif";
    g.fillText(taus[i].label, lx + 15, ly + i * 20 + 9);
  }
  g.fillStyle = "#ffffff"; g.fillRect(lx, ly + taus.length * 20, 10, 10);
  g.fillStyle = "#e6edf3"; g.fillText(`τ=${curTau} (現在)`, lx + 15, ly + taus.length * 20 + 9);

  g.fillStyle = "#e6edf3"; g.font = "12px sans-serif";
  g.fillText("σ(d) = sigmoid(τ · d) : 境界をソフトに近似", 20, H - 50);
  g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
  g.fillText("τ 小: 広い領域で勾配あり → 最適化しやすい (ぼやけた境界)", 20, H - 30);
  g.fillText("τ 大: 境界がシャープ → 勾配がほぼゼロ (微分不可能に近い)", 20, H - 12);

  setStatus(`sigmoid τ: τ=${curTau} — ソフト境界で微分可能性を確保`);
}

function drawGradientField(g, W, H, state, setStatus) {
  g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
  g.fillText("勾配場 ∂L/∂(x,y)", 20, 30);

  const cx = W / 2, cy = H / 2 + 10;
  const targetR = 50;

  g.strokeStyle = "#ef476f"; g.lineWidth = 2.5;
  g.beginPath(); g.arc(cx, cy, targetR, 0, Math.PI * 2); g.stroke();
  g.fillStyle = "rgba(239,71,111,0.1)";
  g.beginPath(); g.arc(cx, cy, targetR, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#ef476f"; g.font = "11px sans-serif";
  g.fillText("ターゲット", cx + targetR + 5, cy - 5);

  const gridStep = 45;
  const margin = 40;
  for (let x = margin; x < W - margin; x += gridStep) {
    for (let y = 60; y < H - 30; y += gridStep) {
      const dx = cx - x, dy = cy - y;
      const dist = Math.sqrt(dx * dx + dy * dy);
      if (dist < targetR * 0.8 || dist < 5) continue;

      const mag = Math.min(18, 400 / dist);
      const nx = dx / dist, ny = dy / dist;
      const alpha = Math.min(1, 200 / dist);

      const nearness = Math.max(0, 1 - dist / 250);
      const r = Math.floor(116 + nearness * 139);
      const gv = Math.floor(192 - nearness * 120);
      const b = Math.floor(252 - nearness * 200);
      const col = `rgba(${r},${gv},${b},${alpha})`;

      drawArrow12(g, x, y, x + nx * mag, y + ny * mag, col, 1.5);
    }
  }

  g.fillStyle = "#e6edf3"; g.font = "12px sans-serif";
  g.fillText("各点の矢印 = ∂L/∂(x,y): パラメータの更新方向", 20, H - 35);
  g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
  g.fillText("勾配はターゲットに向かう → SGD でパラメータが収束", 20, H - 15);

  setStatus("勾配場: 各位置での ∂L/∂(x,y) がターゲットへの方向を示す");
}

function drawCameraOptimization(g, W, H, state, setStatus) {
  const iter = state.iter;
  const maxI = state.maxIter;
  g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
  g.fillText("カメラ位置の最適化", 20, 30);

  const objX = W * 0.45, objY = H * 0.4;
  const targetCX = W * 0.7, targetCY = H * 0.25;
  const startCX = W * 0.15, startCY = H * 0.7;

  const t = Math.min(1, iter / maxI);
  const ease = 1 - Math.pow(1 - t, 3);
  const camX = startCX + (targetCX - startCX) * ease;
  const camY = startCY + (targetCY - startCY) * ease;

  g.fillStyle = "rgba(116,192,252,0.15)";
  g.beginPath(); g.arc(objX, objY, 30, 0, Math.PI * 2); g.fill();
  g.strokeStyle = "#74c0fc"; g.lineWidth = 2;
  g.beginPath(); g.arc(objX, objY, 30, 0, Math.PI * 2); g.stroke();
  g.fillStyle = "#74c0fc"; g.font = "11px sans-serif";
  g.fillText("シーン", objX - 15, objY + 45);

  drawCamera12(g, targetCX, targetCY, objX, objY, "#06d6a0", "ターゲット視点");

  g.setLineDash([3, 3]); g.strokeStyle = "rgba(255,209,102,0.3)"; g.lineWidth = 1;
  g.beginPath(); g.moveTo(startCX, startCY);
  for (let i = 1; i <= 20; i++) {
    const ti = i / 20;
    const ei = 1 - Math.pow(1 - ti, 3);
    g.lineTo(startCX + (targetCX - startCX) * ei, startCY + (targetCY - startCY) * ei);
  }
  g.stroke(); g.setLineDash([]);

  drawCamera12(g, camX, camY, objX, objY, "#ffd166", `iter=${iter}`);

  const lox = 20, loy = H - 130, lw = 180, lh = 80;
  g.fillStyle = "#e6edf3"; g.font = "bold 11px sans-serif";
  g.fillText("Loss", lox, loy - 5);
  drawAxes12(g, lox, loy, lw, lh, "iter", "");
  plotCurve12(g, lox, loy, lw, lh, frac => {
    const i = frac * maxI;
    return Math.max(0.02, Math.exp(-i / 15));
  }, "#ef476f", 2);
  const lossVal = Math.exp(-iter / 15);
  const dotX = lox + (iter / maxI) * lw;
  const dotY = loy + lh - Math.max(0.02, lossVal) * lh;
  g.fillStyle = "#ffd166"; g.beginPath(); g.arc(dotX, dotY, 4, 0, Math.PI * 2); g.fill();

  g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
  g.fillText(`Loss = ${lossVal.toFixed(3)}`, lox + lw + 10, loy + lh / 2);

  setStatus(`カメラ最適化: iter=${iter}/${maxI} — Loss=${lossVal.toFixed(3)}`);
}

function drawCamera12(g, cx, cy, lookX, lookY, color, label) {
  const angle = Math.atan2(lookY - cy, lookX - cx);
  const fov = 0.5, fLen = 40;

  g.strokeStyle = color; g.lineWidth = 1.5;
  g.beginPath();
  g.moveTo(cx, cy);
  g.lineTo(cx + Math.cos(angle - fov) * fLen, cy + Math.sin(angle - fov) * fLen);
  g.moveTo(cx, cy);
  g.lineTo(cx + Math.cos(angle + fov) * fLen, cy + Math.sin(angle + fov) * fLen);
  g.stroke();
  g.beginPath();
  g.arc(cx, cy, fLen, angle - fov, angle + fov);
  g.stroke();
  g.fillStyle = color; g.beginPath(); g.arc(cx, cy, 5, 0, Math.PI * 2); g.fill();
  g.fillStyle = color; g.font = "10px sans-serif"; g.fillText(label, cx - 15, cy - 10);
}

function drawTextureOptimization(g, W, H, state, setStatus) {
  const iter = state.iter;
  const maxI = state.maxIter;
  g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
  g.fillText("テクスチャ最適化", 20, 30);

  const gridSize = 8, cellSize = 20;
  const t = Math.min(1, iter / maxI);
  const ease = 1 - Math.pow(1 - t, 3);

  let seed = 7;
  function prand() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }

  const targetColors = [];
  seed = 123;
  for (let i = 0; i < gridSize * gridSize; i++) {
    targetColors.push([
      Math.floor(prand() * 180 + 50),
      Math.floor(prand() * 180 + 50),
      Math.floor(prand() * 180 + 50),
    ]);
  }

  const tx = 40, ty = 65;
  g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
  g.fillText("ターゲット画像", tx, ty - 8);
  for (let r = 0; r < gridSize; r++) {
    for (let c = 0; c < gridSize; c++) {
      const col = targetColors[r * gridSize + c];
      g.fillStyle = `rgb(${col[0]},${col[1]},${col[2]})`;
      g.fillRect(tx + c * cellSize, ty + r * cellSize, cellSize - 1, cellSize - 1);
    }
  }

  const ex = 260, ey = 65;
  g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
  g.fillText(`現在の推定 (iter=${iter})`, ex, ey - 8);
  seed = 999;
  for (let r = 0; r < gridSize; r++) {
    for (let c = 0; c < gridSize; c++) {
      const tgt = targetColors[r * gridSize + c];
      const startR = Math.floor(prand() * 255);
      const startG = Math.floor(prand() * 255);
      const startB = Math.floor(prand() * 255);
      const cr = Math.floor(startR + (tgt[0] - startR) * ease);
      const cg = Math.floor(startG + (tgt[1] - startG) * ease);
      const cb = Math.floor(startB + (tgt[2] - startB) * ease);
      g.fillStyle = `rgb(${cr},${cg},${cb})`;
      g.fillRect(ex + c * cellSize, ey + r * cellSize, cellSize - 1, cellSize - 1);
    }
  }

  drawArrow12(g, tx + gridSize * cellSize + 10, ty + gridSize * cellSize / 2,
        ex - 15, ey + gridSize * cellSize / 2, "#ffd166", 2);
  g.fillStyle = "#ffd166"; g.font = "10px sans-serif";
  g.fillText("最適化", tx + gridSize * cellSize + 15, ty + gridSize * cellSize / 2 - 8);

  const dx = 480, dy = 65;
  g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
  g.fillText("差分 |T-E|", dx, dy - 8);
  seed = 999;
  for (let r = 0; r < gridSize; r++) {
    for (let c = 0; c < gridSize; c++) {
      const tgt = targetColors[r * gridSize + c];
      const startR = Math.floor(prand() * 255);
      const startG = Math.floor(prand() * 255);
      const startB = Math.floor(prand() * 255);
      const cr = Math.floor(startR + (tgt[0] - startR) * ease);
      const cg = Math.floor(startG + (tgt[1] - startG) * ease);
      const cb = Math.floor(startB + (tgt[2] - startB) * ease);
      const diff = (Math.abs(tgt[0] - cr) + Math.abs(tgt[1] - cg) + Math.abs(tgt[2] - cb)) / 3;
      const v = Math.min(255, diff * 2);
      g.fillStyle = `rgb(${v},${Math.floor(v * 0.3)},${Math.floor(v * 0.3)})`;
      g.fillRect(dx + c * (cellSize * 0.75), dy + r * (cellSize * 0.75), cellSize * 0.75 - 1, cellSize * 0.75 - 1);
    }
  }

  const lox = 40, loy = H - 100, lw = 250, lh = 70;
  g.fillStyle = "#e6edf3"; g.font = "bold 11px sans-serif";
  g.fillText("L2 Loss", lox, loy - 5);
  drawAxes12(g, lox, loy, lw, lh, "iter", "");
  plotCurve12(g, lox, loy, lw, lh, frac => {
    return Math.max(0.01, Math.exp(-frac * maxI / 12));
  }, "#ef476f", 2);
  const lossVal = Math.exp(-iter / 12);
  const ldx = lox + (iter / maxI) * lw;
  const ldy = loy + lh - Math.max(0.01, lossVal) * lh;
  g.fillStyle = "#ffd166"; g.beginPath(); g.arc(ldx, ldy, 4, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
  g.fillText(`Loss = ${lossVal.toFixed(3)}`, lox + lw + 15, loy + lh / 2);

  setStatus(`テクスチャ最適化: iter=${iter}/${maxI} — 各ピクセルの色を勾配降下で更新`);
}

/* ── モード設定 ──────────────────────────────────── */

const MODE_CONFIG = {
  camera_optimization: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "イテレーション", min: 0, max: 60, step: 1, value: state.iter,
        format: v => `${Math.round(v)}`,
        onInput: v => { state.iter = Math.round(v); draw(); }
      });
    },
    draw: drawCameraOptimization,
  },
  texture_optimization: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "イテレーション", min: 0, max: 60, step: 1, value: state.iter,
        format: v => `${Math.round(v)}`,
        onInput: v => { state.iter = Math.round(v); draw(); }
      });
    },
    draw: drawTextureOptimization,
  },
};

const MODE_KEYS = Object.keys(MODE_CONFIG);
const MODE_LABELS = ["sigmoid τ", "勾配場", "カメラ最適化", "テクスチャ最適化"];
const MODE_DRAW = [drawSigmoidTau, drawGradientField, drawCameraOptimization, drawTextureOptimization];

/* ── mount ────────────────────────────────────────── */

export default async function mount(ctx) {
  const { canvas, ui, setStatus, vizMode } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const state = { iter: 0, maxIter: 60, tau: 50 };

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
    ui.addSlider({ label: "イテレーション", min: 0, max: 60, step: 1, value: state.iter,
      format: v => `${Math.round(v)}`,
      onInput: v => { state.iter = Math.round(v); draw(); }
    });
    ui.addSlider({ label: "τ", min: 1, max: 300, step: 1, value: state.tau,
      format: v => `${Math.round(v)}`,
      onInput: v => { state.tau = Math.round(v); draw(); }
    });
    draw();
  }
}
