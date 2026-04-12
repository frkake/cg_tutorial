/*
 * viz:nerf_march — 第13章 NeRF (Neural Radiance Fields)
 *
 * 階層サンプリング (coarse → fine) の仕組みを可視化.
 * - 水平レイ上に密度プロファイル曲線
 * - 粗サンプル（青点）→ 重み分布 → 細サンプル（橙点）→ 統合
 * - 下部: ポジショナルエンコーディングの周波数可視化
 *
 * 参照: chapters/13_nerf/pytorch/hierarchical_sampling.py
 */

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;

  const state = {
    coarseSamples: 16,
    fineSamples: 32,
    showWeights: true,
    deterministic: false,
    step: 3,   // 0=coarse, 1=weights, 2=fine, 3=merged
    seed: 0,
  };

  // 合成密度プロファイル
  const densityPeaks = [
    { mu: 0.25, sigma: 0.04, amp: 0.8 },
    { mu: 0.5, sigma: 0.08, amp: 1.0 },
    { mu: 0.72, sigma: 0.03, amp: 0.6 },
  ];

  function densityAt(t) {
    let d = 0;
    for (const p of densityPeaks) {
      d += p.amp * Math.exp(-((t - p.mu) ** 2) / (2 * p.sigma ** 2));
    }
    return d;
  }

  // サンプル生成
  let coarseTs = [];
  let coarseWeights = [];
  let fineTs = [];
  let mergedTs = [];

  function pseudoRandom(seed, i) {
    // 簡易シード付き乱数
    let x = Math.sin(seed * 127.1 + i * 311.7) * 43758.5453;
    return x - Math.floor(x);
  }

  function generateSamples() {
    const Nc = state.coarseSamples;
    const Nf = state.fineSamples;

    // 粗サンプル: 等間隔 + 揺らぎ
    coarseTs = [];
    for (let i = 0; i < Nc; i++) {
      const base = (i + 0.5) / Nc;
      const jitter = state.deterministic ? 0 : (pseudoRandom(state.seed, i) - 0.5) * 0.8 / Nc;
      coarseTs.push(Math.max(0.01, Math.min(0.99, base + jitter)));
    }
    coarseTs.sort((a, b) => a - b);

    // 各粗サンプルの密度 → 重み (T_i * alpha_i)
    coarseWeights = [];
    let T = 1.0;
    for (let i = 0; i < Nc; i++) {
      const dt = i < Nc - 1 ? coarseTs[i + 1] - coarseTs[i] : 1 / Nc;
      const sigma = densityAt(coarseTs[i]);
      const alpha = 1 - Math.exp(-sigma * dt * 10);
      coarseWeights.push(T * alpha);
      T *= (1 - alpha);
    }

    // 重みを正規化
    const wSum = coarseWeights.reduce((s, w) => s + w, 0) || 1;
    const normalizedWeights = coarseWeights.map(w => w / wSum);

    // CDF からサンプリング (inverse CDF)
    const cdf = [0];
    for (let i = 0; i < Nc; i++) {
      cdf.push(cdf[i] + normalizedWeights[i]);
    }

    fineTs = [];
    for (let i = 0; i < Nf; i++) {
      const u = state.deterministic
        ? (i + 0.5) / Nf
        : pseudoRandom(state.seed + 100, i);

      // CDF を二分探索
      let lo = 0, hi = Nc;
      while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (cdf[mid + 1] < u) lo = mid + 1;
        else hi = mid;
      }
      const below = cdf[lo];
      const above = cdf[Math.min(lo + 1, Nc)];
      const frac = (above - below) > 1e-6 ? (u - below) / (above - below) : 0;
      const tLo = lo < Nc ? coarseTs[lo] : 0.99;
      const tHi = lo + 1 < Nc ? coarseTs[lo + 1] : 1.0;
      fineTs.push(tLo + frac * (tHi - tLo));
    }
    fineTs.sort((a, b) => a - b);

    // 統合
    mergedTs = [...coarseTs, ...fineTs].sort((a, b) => a - b);
  }

  // --- 描画レイアウト ---
  const MARGIN = 50;
  const RAY_Y = 90;
  const DENSITY_Y = 20;
  const DENSITY_H = 60;
  const WEIGHT_Y = 130;
  const WEIGHT_H = 55;
  const PE_Y = 215;
  const PE_H = 130;
  const LINE_W = W - MARGIN * 2;

  function tToX(t) { return MARGIN + t * LINE_W; }

  function draw() {
    g.fillStyle = "#0b0f14";
    g.fillRect(0, 0, W, H);

    // === 密度プロファイル ===
    g.fillStyle = "#9aa4b2";
    g.font = "11px sans-serif";
    g.fillText("密度 σ(t)", 4, DENSITY_Y + 12);

    // 密度曲線
    g.strokeStyle = "rgba(116,192,252,0.5)";
    g.lineWidth = 1;
    g.beginPath();
    for (let px = 0; px <= LINE_W; px++) {
      const t = px / LINE_W;
      const d = densityAt(t);
      const y = DENSITY_Y + DENSITY_H - d * DENSITY_H;
      if (px === 0) g.moveTo(MARGIN + px, y);
      else g.lineTo(MARGIN + px, y);
    }
    g.stroke();
    g.fillStyle = "rgba(116,192,252,0.08)";
    g.lineTo(MARGIN + LINE_W, DENSITY_Y + DENSITY_H);
    g.lineTo(MARGIN, DENSITY_Y + DENSITY_H);
    g.closePath();
    g.fill();

    // === レイライン ===
    g.strokeStyle = "#ffd166";
    g.lineWidth = 2;
    g.beginPath();
    g.moveTo(MARGIN - 10, RAY_Y);
    g.lineTo(MARGIN + LINE_W + 10, RAY_Y);
    g.stroke();
    g.fillStyle = "#ffd166";
    g.font = "11px sans-serif";
    g.fillText("Ray →", MARGIN - 10, RAY_Y - 10);

    // === 粗サンプル ===
    if (state.step >= 0) {
      for (const t of coarseTs) {
        const x = tToX(t);
        g.fillStyle = "#74c0fc";
        g.beginPath();
        g.arc(x, RAY_Y, 4, 0, Math.PI * 2);
        g.fill();
        // 密度への縦線
        g.strokeStyle = "rgba(116,192,252,0.2)";
        g.lineWidth = 0.5;
        g.beginPath();
        g.moveTo(x, RAY_Y);
        g.lineTo(x, DENSITY_Y + DENSITY_H);
        g.stroke();
      }
      g.fillStyle = "#74c0fc";
      g.font = "10px sans-serif";
      g.fillText(`粗サンプル (${coarseTs.length})`, MARGIN, RAY_Y + 18);
    }

    // === 重みヒストグラム ===
    if (state.step >= 1 && state.showWeights) {
      g.fillStyle = "#9aa4b2";
      g.font = "11px sans-serif";
      g.fillText("重み w_i = T_i · α_i", 4, WEIGHT_Y + 12);

      const wMax = Math.max(...coarseWeights, 0.01);
      const barW = LINE_W / coarseTs.length;
      for (let i = 0; i < coarseTs.length; i++) {
        const x = tToX(coarseTs[i]) - barW / 2;
        const h = (coarseWeights[i] / wMax) * WEIGHT_H;
        g.fillStyle = "rgba(81,207,102,0.6)";
        g.fillRect(x, WEIGHT_Y + WEIGHT_H - h, barW - 1, h);
      }
      // 軸
      g.strokeStyle = "#9aa4b2";
      g.lineWidth = 0.5;
      g.beginPath();
      g.moveTo(MARGIN, WEIGHT_Y + WEIGHT_H);
      g.lineTo(MARGIN + LINE_W, WEIGHT_Y + WEIGHT_H);
      g.stroke();
    }

    // === 細サンプル ===
    if (state.step >= 2) {
      for (const t of fineTs) {
        const x = tToX(t);
        g.fillStyle = "#ffa94d";
        g.beginPath();
        g.arc(x, RAY_Y - 12, 3, 0, Math.PI * 2);
        g.fill();
      }
      g.fillStyle = "#ffa94d";
      g.font = "10px sans-serif";
      g.fillText(`細サンプル (${fineTs.length})`, MARGIN + 140, RAY_Y + 18);
    }

    // === 統合サンプル ===
    if (state.step >= 3) {
      g.strokeStyle = "rgba(154,164,178,0.3)";
      g.lineWidth = 0.5;
      for (const t of mergedTs) {
        const x = tToX(t);
        g.beginPath();
        g.moveTo(x, RAY_Y + 22);
        g.lineTo(x, RAY_Y + 32);
        g.stroke();
      }
      g.fillStyle = "#e6edf3";
      g.font = "10px sans-serif";
      g.fillText(`統合 (${mergedTs.length})`, MARGIN + 280, RAY_Y + 18);
    }

    // === ポジショナルエンコーディング可視化 ===
    g.fillStyle = "#9aa4b2";
    g.font = "11px sans-serif";
    g.fillText("ポジショナルエンコーディング γ(x)", 4, PE_Y + 12);

    const numLevels = 6;
    const rowH = PE_H / numLevels;
    const peColors = ["#ef476f","#ffd166","#06d6a0","#118ab2","#8338ec","#74c0fc"];

    for (let L = 0; L < numLevels; L++) {
      const freq = Math.pow(2, L);
      const y = PE_Y + 16 + L * rowH;

      // sin 波形
      g.strokeStyle = peColors[L];
      g.lineWidth = 1.2;
      g.beginPath();
      for (let px = 0; px <= LINE_W; px++) {
        const t = (px / LINE_W) * 2 * Math.PI;
        const val = Math.sin(freq * t);
        const py = y + rowH / 2 - val * (rowH * 0.35);
        if (px === 0) g.moveTo(MARGIN + px, py);
        else g.lineTo(MARGIN + px, py);
      }
      g.stroke();

      // ラベル
      g.fillStyle = peColors[L];
      g.font = "9px sans-serif";
      g.fillText(`sin(2^${L}·x)`, MARGIN - 48, y + rowH / 2 + 3);
    }

    // t 軸
    g.fillStyle = "#9aa4b2";
    g.font = "9px sans-serif";
    g.textAlign = "center";
    g.fillText("t=0", MARGIN, RAY_Y + 40);
    g.fillText("t=1", MARGIN + LINE_W, RAY_Y + 40);
    g.textAlign = "start";

    const stepLabels = ["粗サンプリング", "重み計算", "細サンプリング (重みに基づくCDF)", "統合"];
    setStatus(
      `NeRF 階層サンプリング / ステップ: ${stepLabels[state.step]} / ` +
      `粗=${coarseTs.length} + 細=${fineTs.length} = 合計 ${mergedTs.length}`
    );
  }

  // --- UI ---
  ui.addSlider({
    label: "粗サンプル数", min: 4, max: 64, step: 1, value: state.coarseSamples,
    format: (v) => `${v}`,
    onInput: (v) => { state.coarseSamples = v; generateSamples(); draw(); },
  });
  ui.addSlider({
    label: "細サンプル数", min: 4, max: 128, step: 1, value: state.fineSamples,
    format: (v) => `${v}`,
    onInput: (v) => { state.fineSamples = v; generateSamples(); draw(); },
  });
  ui.addSlider({
    label: "ステップ", min: 0, max: 3, step: 1, value: state.step,
    format: (v) => ["粗サンプル", "重み", "+細サンプル", "統合"][v],
    onInput: (v) => { state.step = v; draw(); },
  });
  ui.addToggle({
    label: "重みヒストグラム", checked: state.showWeights,
    onChange: (v) => { state.showWeights = v; draw(); },
  });
  ui.addToggle({
    label: "決定的サンプリング", checked: state.deterministic,
    onChange: (v) => { state.deterministic = v; generateSamples(); draw(); },
  });
  ui.addButton({
    label: "リサンプル",
    onClick: () => { state.seed++; generateSamples(); draw(); },
  });

  generateSamples();
  draw();
}
