/*
 * ch11_diagrams — 第11章 Volume Rendering 追加図解 (5件)
 * #1 Beer-Lambert  #2 σ比較  #3 バンディング
 * #4 cumsum  #5 サンプリング比較
 */
export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const modes = [
    "Beer-Lambert","σ比較","バンディング","cumsum","サンプリング比較"
  ];
  let mode = 0;
  const state = { sigma: 1.0, samples: 16, animT: 0, playing: false };

  for (const m of modes) {
    ui.addButton({ label: m, onClick: () => { mode = modes.indexOf(m); draw(); }});
  }
  ui.addSlider({ label: "σ", min: 0.1, max: 5.0, step: 0.1, value: state.sigma,
    format: v => v.toFixed(1),
    onInput: v => { state.sigma = v; draw(); }
  });
  ui.addSlider({ label: "サンプル数", min: 2, max: 64, step: 1, value: state.samples,
    format: v => `${v}`,
    onInput: v => { state.samples = Math.round(v); draw(); }
  });

  function draw() {
    g.fillStyle = "#0b0f14"; g.fillRect(0, 0, W, H);
    switch (mode) {
      case 0: drawBeerLambert(); break;
      case 1: drawSigmaCompare(); break;
      case 2: drawBanding(); break;
      case 3: drawCumsum(); break;
      case 4: drawSamplingCompare(); break;
    }
  }

  /* ---------- helpers ---------- */
  function arrow(x1, y1, x2, y2, color, lw) {
    g.strokeStyle = color; g.lineWidth = lw || 2;
    g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
    const a = Math.atan2(y2 - y1, x2 - x1), hl = 10;
    g.fillStyle = color; g.beginPath();
    g.moveTo(x2, y2);
    g.lineTo(x2 - hl * Math.cos(a - 0.4), y2 - hl * Math.sin(a - 0.4));
    g.lineTo(x2 - hl * Math.cos(a + 0.4), y2 - hl * Math.sin(a + 0.4));
    g.fill();
  }

  function plotCurve(ox, oy, w, h, fn, color, lw) {
    g.strokeStyle = color; g.lineWidth = lw || 2; g.beginPath();
    for (let i = 0; i <= w; i++) {
      const t = i / w, v = fn(t);
      const px = ox + i, py = oy + h - v * h;
      i === 0 ? g.moveTo(px, py) : g.lineTo(px, py);
    }
    g.stroke();
  }

  function drawAxes(ox, oy, w, h, xlabel, ylabel) {
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
    g.beginPath(); g.moveTo(ox, oy); g.lineTo(ox, oy + h); g.lineTo(ox + w, oy + h); g.stroke();
    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText(xlabel, ox + w - 20, oy + h + 15);
    g.save(); g.translate(ox - 8, oy + 15); g.rotate(-Math.PI / 2);
    g.fillText(ylabel, 0, 0); g.restore();
  }

  /* ---------- #1 Beer-Lambert ---------- */
  function drawBeerLambert() {
    const sig = state.sigma;

    // Title and formula
    g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
    g.fillText("Beer-Lambert の法則", 20, 30);
    g.font = "13px monospace"; g.fillStyle = "#9aa4b2";
    g.fillText("dT/dL = -σ · T", 20, 55);
    g.fillText("解: T(L) = e^{-σL}", 20, 75);
    g.fillStyle = "#ffd166"; g.font = "12px sans-serif";
    g.fillText(`σ = ${sig.toFixed(1)} (吸収係数)`, 20, 100);

    // Plot: transmittance curve
    const ox = 60, oy = 50, pw = 250, ph = 200;
    drawAxes(ox, oy, pw, ph, "L (距離)", "T");
    g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
    g.fillText("1.0", ox - 25, oy + 5);
    g.fillText("0.0", ox - 25, oy + ph + 4);

    plotCurve(ox, oy, pw, ph, t => Math.exp(-sig * t * 5), "#06d6a0", 2.5);

    // Mark 50% point
    const halfL = Math.log(2) / sig;
    const halfX = ox + (halfL / 5) * pw;
    if (halfX < ox + pw) {
      g.setLineDash([4, 4]); g.strokeStyle = "#ffd166"; g.lineWidth = 1;
      g.beginPath(); g.moveTo(halfX, oy); g.lineTo(halfX, oy + ph); g.stroke();
      g.setLineDash([]);
      g.fillStyle = "#ffd166"; g.font = "10px sans-serif";
      g.fillText(`T=50% at L=${halfL.toFixed(2)}`, halfX + 4, oy + ph / 2);
    }

    // Fog analogy: right side
    const fx = 370, fy = 40, fw = 240, fh = 120;
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("物理アナロジー: 霧の中の光", fx, fy);

    // Draw light beam through fog
    const beamY = fy + 60;
    for (let i = 0; i < fw; i++) {
      const frac = i / fw;
      const T = Math.exp(-sig * frac * 5);
      const alpha = Math.floor(T * 255);
      g.fillStyle = `rgba(255, 220, 80, ${T * 0.8})`;
      g.fillRect(fx + i, beamY - 8, 1, 16);
    }
    // Fog overlay
    for (let i = 0; i < fw; i++) {
      const frac = i / fw;
      const fogAlpha = 1 - Math.exp(-sig * frac * 3);
      g.fillStyle = `rgba(100, 120, 140, ${fogAlpha * 0.5})`;
      g.fillRect(fx + i, beamY - 30, 1, 60);
    }

    g.fillStyle = "#ffd166"; g.font = "11px sans-serif";
    g.fillText("光源 →", fx - 5, beamY - 18);
    g.fillStyle = "#9aa4b2";
    g.fillText("霧 (σ が大きいほど濃い)", fx + 50, beamY + 45);

    // Accumulated opacity below
    g.fillStyle = "#e6edf3"; g.font = "12px sans-serif";
    g.fillText("透過率 T = 光が遮られずに到達する割合", fx, fy + fh + 30);
    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText("σ 大 → 早く減衰 → 濃い霧", fx, fy + fh + 50);
    g.fillText("σ 小 → ゆっくり減衰 → 薄い霧", fx, fy + fh + 68);

    // Volume rendering integral at bottom
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("Volume Rendering 積分:", 20, H - 50);
    g.font = "12px monospace"; g.fillStyle = "#74c0fc";
    g.fillText("C = ∫ T(t) · σ(t) · c(t) dt", 20, H - 28);
    g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
    g.fillText("T(t): 透過率  σ(t): 密度  c(t): 色", 20, H - 10);

    setStatus("Beer-Lambert: T(L) = e^{-σL} — 媒質中の光の指数減衰");
  }

  /* ---------- #2 σ比較 ---------- */
  function drawSigmaCompare() {
    g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
    g.fillText("σ (吸収係数) の比較", 20, 30);

    const ox = 80, oy = 50, pw = 400, ph = 230;
    drawAxes(ox, oy, pw, ph, "t (距離)", "T(t)");
    g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
    g.fillText("1.0", ox - 25, oy + 5);
    g.fillText("0.5", ox - 25, oy + ph / 2 + 4);
    g.fillText("0.0", ox - 25, oy + ph + 4);
    // Horizontal 0.5 line
    g.setLineDash([3, 3]); g.strokeStyle = "rgba(154,164,178,0.3)"; g.lineWidth = 1;
    g.beginPath(); g.moveTo(ox, oy + ph / 2); g.lineTo(ox + pw, oy + ph / 2); g.stroke();
    g.setLineDash([]);

    const sigmas = [
      { v: 0.5, color: "#06d6a0", label: "σ=0.5 (薄い霧)" },
      { v: 1.0, color: "#74c0fc", label: "σ=1.0" },
      { v: 2.0, color: "#ffd166", label: "σ=2.0" },
      { v: 5.0, color: "#ef476f", label: "σ=5.0 (濃い霧)" },
    ];

    const tMax = 5;
    for (const s of sigmas) {
      plotCurve(ox, oy, pw, ph, t => Math.exp(-s.v * t * tMax), s.color, 2);
    }

    // Legend
    const lx = ox + pw + 20, ly = oy + 20;
    for (let i = 0; i < sigmas.length; i++) {
      g.fillStyle = sigmas[i].color; g.fillRect(lx, ly + i * 22, 12, 12);
      g.fillStyle = "#e6edf3"; g.font = "11px sans-serif";
      g.fillText(sigmas[i].label, lx + 18, ly + i * 22 + 10);
    }

    // Explanation
    g.fillStyle = "#e6edf3"; g.font = "12px sans-serif";
    g.fillText("σ が大きいほど透過率が急速に減衰", 20, H - 35);
    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText("T(t) = e^{-σt} : 距離 t に対する透過率の指数減衰", 20, H - 15);

    setStatus("σ比較: σ=0.5〜5.0 で減衰速度を比較 — 大きいσほど不透明");
  }

  /* ---------- #3 バンディング ---------- */
  function drawBanding() {
    g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
    g.fillText("離散サンプリングによるバンディング", 20, 30);

    const Ns = [4, 16, 64];
    const labels = ["N=4 (激しいバンディング)", "N=16 (軽減)", "N=64 (滑らか)"];
    const colors = ["#ef476f", "#ffd166", "#06d6a0"];
    const panelW = 180, panelH = 200;
    const startX = 30, startY = 60;
    const sig = state.sigma;

    // Density profile: gaussian bump
    const density = t => 2.5 * Math.exp(-((t - 0.5) ** 2) / 0.04) + 0.3;

    for (let p = 0; p < 3; p++) {
      const ox = startX + p * (panelW + 20);
      const N = Ns[p];

      // Panel border
      g.strokeStyle = "#333"; g.lineWidth = 1;
      g.strokeRect(ox, startY, panelW, panelH);

      // Render 1D volume as vertical strip colors
      const stripW = panelW;
      for (let i = 0; i < stripW; i++) {
        const frac = i / stripW;
        // Compute accumulated color using N discrete samples up to frac
        let T = 1, accum = 0;
        const dt = 1 / N;
        for (let s = 0; s < N; s++) {
          const st = (s + 0.5) / N;
          if (st > frac) break;
          const d = density(st);
          const alpha = 1 - Math.exp(-d * dt * sig);
          accum += T * alpha;
          T *= (1 - alpha);
        }
        const val = Math.min(1, accum);
        const r = Math.floor(6 + val * 230);
        const gb = Math.floor(80 * val);
        g.fillStyle = `rgb(${r},${gb + 30},${Math.floor(50 + val * 100)})`;
        g.fillRect(ox + i, startY, 1, panelH);
      }

      // Sample positions
      for (let s = 0; s < N && s < 40; s++) {
        const sx = ox + ((s + 0.5) / N) * stripW;
        g.strokeStyle = "rgba(255,255,255,0.3)"; g.lineWidth = 0.5;
        g.beginPath(); g.moveTo(sx, startY); g.lineTo(sx, startY + panelH); g.stroke();
      }

      // Label
      g.fillStyle = colors[p]; g.font = "bold 11px sans-serif";
      g.fillText(labels[p], ox, startY + panelH + 18);
    }

    // Explanation at bottom
    g.fillStyle = "#e6edf3"; g.font = "12px sans-serif";
    g.fillText("サンプル数が少ないと離散化誤差でバンディング (階段状アーティファクト) が発生", 20, H - 35);
    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText("N↑ で連続積分に近づく → 滑らかな結果", 20, H - 15);

    setStatus(`バンディング: N=4/16/64 のサンプリング比較 — σ=${sig.toFixed(1)}`);
  }

  /* ---------- #4 cumsum ---------- */
  function drawCumsum() {
    g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
    g.fillText("Exclusive vs Inclusive Cumsum", 20, 30);

    const vals = [0.3, 0.5, 0.8, 0.2, 0.6, 0.4];
    const n = vals.length;
    const cellW = 60, cellH = 35;
    const startX = 40;

    // Row 1: σ·δ values
    let ry = 70;
    g.fillStyle = "#9aa4b2"; g.font = "bold 12px sans-serif";
    g.fillText("σᵢ·δᵢ =", startX - 5, ry + 22);
    for (let i = 0; i < n; i++) {
      const x = startX + 70 + i * (cellW + 4);
      g.fillStyle = "#161b22"; g.fillRect(x, ry, cellW, cellH);
      g.strokeStyle = "#74c0fc"; g.lineWidth = 1.5; g.strokeRect(x, ry, cellW, cellH);
      g.fillStyle = "#e6edf3"; g.font = "13px monospace"; g.textAlign = "center";
      g.fillText(vals[i].toFixed(1), x + cellW / 2, ry + 22);
    }
    g.textAlign = "start";

    // Row 2: Inclusive cumsum (wrong)
    ry = 140;
    g.fillStyle = "#ef476f"; g.font = "bold 12px sans-serif";
    g.fillText("Inclusive (誤):", startX - 5, ry + 22);
    let incSum = 0;
    const incVals = [];
    for (let i = 0; i < n; i++) {
      incSum += vals[i];
      incVals.push(incSum);
      const x = startX + 70 + i * (cellW + 4);
      g.fillStyle = "rgba(239,71,111,0.15)"; g.fillRect(x, ry, cellW, cellH);
      g.strokeStyle = "#ef476f"; g.lineWidth = 1.5; g.strokeRect(x, ry, cellW, cellH);
      g.fillStyle = "#ff6b6b"; g.font = "13px monospace"; g.textAlign = "center";
      g.fillText(incSum.toFixed(1), x + cellW / 2, ry + 22);
    }
    g.textAlign = "start";

    // Row 3: Exclusive cumsum (correct)
    ry = 210;
    g.fillStyle = "#06d6a0"; g.font = "bold 12px sans-serif";
    g.fillText("Exclusive (正):", startX - 5, ry + 22);
    let excSum = 0;
    const excVals = [];
    for (let i = 0; i < n; i++) {
      excVals.push(excSum);
      const x = startX + 70 + i * (cellW + 4);
      g.fillStyle = "rgba(6,214,160,0.15)"; g.fillRect(x, ry, cellW, cellH);
      g.strokeStyle = "#06d6a0"; g.lineWidth = 1.5; g.strokeRect(x, ry, cellW, cellH);
      g.fillStyle = "#51cf66"; g.font = "13px monospace"; g.textAlign = "center";
      g.fillText(excSum.toFixed(1), x + cellW / 2, ry + 22);
      excSum += vals[i];
    }
    g.textAlign = "start";

    // Highlight difference for first sample
    const hx = startX + 70, hy1 = 140, hy2 = 210;
    g.strokeStyle = "#ffd166"; g.lineWidth = 2; g.setLineDash([4, 3]);
    g.strokeRect(hx - 2, hy1 - 2, cellW + 4, cellH + 4);
    g.strokeRect(hx - 2, hy2 - 2, cellW + 4, cellH + 4);
    g.setLineDash([]);

    // Explanation
    const ex = 20, ey = 270;
    g.fillStyle = "#ffd166"; g.font = "bold 12px sans-serif";
    g.fillText("差異のポイント:", ex, ey);
    g.font = "12px sans-serif"; g.fillStyle = "#e6edf3";
    g.fillText("Inclusive: T_i = exp(-Σ_{j=0}^{i} σ_j·δ_j)  ← サンプル i 自身の吸収も含む (二重計上)", ex, ey + 22);
    g.fillText("Exclusive: T_i = exp(-Σ_{j=0}^{i-1} σ_j·δ_j)  ← サンプル i の「手前」までの透過率", ex, ey + 44);

    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText("Volume Rendering では「そのサンプルに到達するまでの透過率」が必要 → Exclusive が正しい", ex, ey + 70);

    setStatus("Cumsum: Inclusive (二重計上) vs Exclusive (正しい透過率計算)");
  }

  /* ---------- #5 サンプリング比較 ---------- */
  function drawSamplingCompare() {
    g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
    g.fillText("サンプリング手法の比較", 20, 30);

    const N = state.samples;
    const rowH = 80, startY = 55, profileW = 500, ox = 80;

    // Density profile
    const density = t => 0.3 + 2.0 * Math.exp(-((t - 0.35) ** 2) / 0.01) + 1.5 * Math.exp(-((t - 0.7) ** 2) / 0.02);
    // Normalized CDF for importance sampling
    const nSteps = 200;
    let cdf = [0];
    for (let i = 1; i <= nSteps; i++) {
      cdf.push(cdf[i - 1] + density(i / nSteps));
    }
    const totalDensity = cdf[nSteps];
    cdf = cdf.map(v => v / totalDensity);

    function inverseCDF(u) {
      for (let i = 1; i <= nSteps; i++) {
        if (cdf[i] >= u) {
          const frac = (u - cdf[i - 1]) / (cdf[i] - cdf[i - 1] + 1e-8);
          return (i - 1 + frac) / nSteps;
        }
      }
      return 1;
    }

    // Pseudo-random (seeded) for consistent display
    let seed = 42;
    function pseudoRand() { seed = (seed * 16807 + 0) % 2147483647; return seed / 2147483647; }

    const methods = [
      {
        name: "Uniform (均等)", color: "#74c0fc",
        samples: () => { const pts = []; for (let i = 0; i < N; i++) pts.push((i + 0.5) / N); return pts; }
      },
      {
        name: "Stratified (層化)", color: "#ffd166",
        samples: () => { seed = 42; const pts = []; for (let i = 0; i < N; i++) pts.push((i + pseudoRand()) / N); return pts; }
      },
      {
        name: "Importance (重点)", color: "#06d6a0",
        samples: () => { const pts = []; for (let i = 0; i < N; i++) pts.push(inverseCDF((i + 0.5) / N)); return pts; }
      },
    ];

    for (let r = 0; r < 3; r++) {
      const ry = startY + r * (rowH + 15);
      const m = methods[r];

      // Label
      g.fillStyle = m.color; g.font = "bold 12px sans-serif";
      g.fillText(m.name, 5, ry + 35);

      // Density profile background
      g.fillStyle = "rgba(154,164,178,0.08)";
      g.beginPath(); g.moveTo(ox, ry + rowH);
      for (let i = 0; i <= profileW; i++) {
        const d = density(i / profileW) / 4;
        g.lineTo(ox + i, ry + rowH - d * rowH);
      }
      g.lineTo(ox + profileW, ry + rowH); g.closePath(); g.fill();

      // Density curve
      g.strokeStyle = "rgba(154,164,178,0.3)"; g.lineWidth = 1; g.beginPath();
      for (let i = 0; i <= profileW; i++) {
        const d = density(i / profileW) / 4;
        const py = ry + rowH - d * rowH;
        i === 0 ? g.moveTo(ox + i, py) : g.lineTo(ox + i, py);
      }
      g.stroke();

      // Sample points
      const pts = m.samples();
      for (const t of pts) {
        const sx = ox + t * profileW;
        g.strokeStyle = m.color; g.lineWidth = 1.5;
        g.beginPath(); g.moveTo(sx, ry + 10); g.lineTo(sx, ry + rowH); g.stroke();
        g.fillStyle = m.color; g.beginPath(); g.arc(sx, ry + rowH, 3, 0, Math.PI * 2); g.fill();
      }

      // Bounding box
      g.strokeStyle = "#333"; g.lineWidth = 0.5; g.strokeRect(ox, ry, profileW, rowH);
    }

    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText(`N=${N} サンプル / 重点サンプリングは密度が高い領域に集中`, 80, H - 10);

    setStatus(`サンプリング比較: Uniform / Stratified / Importance — N=${N}`);
  }

  draw();
}
