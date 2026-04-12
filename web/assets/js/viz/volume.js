/*
 * viz:volume — 第11章 ボリュームレンダリング
 *
 * レイマーチングのサンプル点と透過率 T(t) の対応を可視化.
 * 上部: レイが密度場を通過する側面図。サンプル点を重み T_i·α_i で色分け
 * 下部: 密度 σ(t) グラフと透過率 T(t) グラフ
 *
 * 参照: chapters/11_volume_rendering/pytorch/volume.py
 */

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;

  const state = {
    numSamples: 32,
    sigmaMult: 2.0,
    highlightStep: -1,    // -1 = 全表示
    showContinuous: true,
    showAccumColor: true,
  };

  // 密度場: ガウシアンの和
  const blobs = [
    { mu: 0.3, sigma: 0.08, amp: 3.0 },
    { mu: 0.55, sigma: 0.12, amp: 2.0 },
    { mu: 0.75, sigma: 0.06, amp: 4.0 },
  ];

  // 各ブロブの色
  const blobColors = [
    [0.9, 0.3, 0.3],
    [0.3, 0.8, 0.4],
    [0.3, 0.5, 0.95],
  ];

  function densityAt(t) {
    let d = 0;
    for (const b of blobs) {
      d += b.amp * Math.exp(-((t - b.mu) ** 2) / (2 * b.sigma ** 2));
    }
    return d * state.sigmaMult;
  }

  function colorAt(t) {
    // 密度による重み付き色混合
    let totalW = 0;
    let r = 0, gc = 0, b = 0;
    for (let i = 0; i < blobs.length; i++) {
      const w = blobs[i].amp * Math.exp(-((t - blobs[i].mu) ** 2) / (2 * blobs[i].sigma ** 2));
      r += w * blobColors[i][0];
      gc += w * blobColors[i][1];
      b += w * blobColors[i][2];
      totalW += w;
    }
    if (totalW < 1e-6) return [0.5, 0.5, 0.5];
    return [r / totalW, gc / totalW, b / totalW];
  }

  // --- 描画レイアウト ---
  const SCENE_Y = 10;
  const SCENE_H = 140;
  const GRAPH_Y = 170;
  const GRAPH_H = 80;
  const TRANS_Y = 265;
  const TRANS_H = 80;
  const MARGIN_X = 60;
  const GRAPH_W = W - MARGIN_X * 2;

  function tToX(t) { return MARGIN_X + t * GRAPH_W; }

  function draw() {
    g.fillStyle = "#0b0f14";
    g.fillRect(0, 0, W, H);

    const N = state.numSamples;
    const dt = 1.0 / N;

    // サンプルデータ計算
    const samples = [];
    let T = 1.0;
    let accumR = 0, accumG = 0, accumB = 0;
    for (let i = 0; i < N; i++) {
      const t = (i + 0.5) * dt;
      const sigma = densityAt(t);
      const alpha = 1 - Math.exp(-sigma * dt);
      const weight = T * alpha;
      const col = colorAt(t);
      accumR += weight * col[0];
      accumG += weight * col[1];
      accumB += weight * col[2];
      samples.push({ t, sigma, alpha, T, weight, col, accumR, accumG, accumB });
      T *= (1 - alpha);
    }

    // ===== シーンビュー（上部）=====
    // 密度場の可視化（半透明グラデーション）
    for (let px = 0; px < GRAPH_W; px++) {
      const t = px / GRAPH_W;
      const sigma = densityAt(t);
      const col = colorAt(t);
      const intensity = Math.min(1, sigma / (state.sigmaMult * 5));
      g.fillStyle = `rgba(${col[0]*255|0},${col[1]*255|0},${col[2]*255|0},${intensity * 0.4})`;
      g.fillRect(MARGIN_X + px, SCENE_Y, 1, SCENE_H);
    }

    // レイ（水平線）
    g.strokeStyle = "#ffd166";
    g.lineWidth = 2;
    g.beginPath();
    g.moveTo(MARGIN_X - 10, SCENE_Y + SCENE_H / 2);
    g.lineTo(MARGIN_X + GRAPH_W + 10, SCENE_Y + SCENE_H / 2);
    g.stroke();

    // サンプル点
    for (let i = 0; i < samples.length; i++) {
      const s = samples[i];
      const x = tToX(s.t);
      const y = SCENE_Y + SCENE_H / 2;
      const r = 3 + s.weight * 15;

      const isHighlighted = state.highlightStep === i;
      const showThis = state.highlightStep < 0 || state.highlightStep >= i;
      if (!showThis) continue;

      g.fillStyle = isHighlighted
        ? "#ffffff"
        : `rgba(${s.col[0]*255|0},${s.col[1]*255|0},${s.col[2]*255|0},${0.3 + s.weight * 2})`;
      g.beginPath();
      g.arc(x, y, Math.min(r, 12), 0, Math.PI * 2);
      g.fill();

      if (isHighlighted) {
        g.strokeStyle = "#ffd166";
        g.lineWidth = 2;
        g.stroke();
        // 詳細ラベル
        g.fillStyle = "#e6edf3";
        g.font = "11px monospace";
        g.fillText(`T=${s.T.toFixed(3)}`, x - 20, y - 30);
        g.fillText(`α=${s.alpha.toFixed(3)}`, x - 20, y - 18);
        g.fillText(`w=${s.weight.toFixed(3)}`, x - 20, y + 28);
      }
    }

    // レイラベル
    g.fillStyle = "#ffd166";
    g.font = "11px sans-serif";
    g.fillText("Ray →", MARGIN_X - 10, SCENE_Y + SCENE_H / 2 - 12);

    // ===== 密度グラフ（中段）=====
    g.fillStyle = "#e6edf3";
    g.font = "11px sans-serif";
    g.fillText("σ(t) 密度", 4, GRAPH_Y + 12);

    // 軸
    g.strokeStyle = "#9aa4b2";
    g.lineWidth = 0.5;
    g.beginPath();
    g.moveTo(MARGIN_X, GRAPH_Y);
    g.lineTo(MARGIN_X, GRAPH_Y + GRAPH_H);
    g.lineTo(MARGIN_X + GRAPH_W, GRAPH_Y + GRAPH_H);
    g.stroke();

    // 連続密度曲線
    if (state.showContinuous) {
      g.strokeStyle = "rgba(116,192,252,0.6)";
      g.lineWidth = 1;
      g.beginPath();
      for (let px = 0; px <= GRAPH_W; px++) {
        const t = px / GRAPH_W;
        const sigma = densityAt(t);
        const y = GRAPH_Y + GRAPH_H - (sigma / (state.sigmaMult * 5)) * GRAPH_H;
        if (px === 0) g.moveTo(MARGIN_X + px, y);
        else g.lineTo(MARGIN_X + px, y);
      }
      g.stroke();

      // 塗り
      g.fillStyle = "rgba(116,192,252,0.1)";
      g.lineTo(MARGIN_X + GRAPH_W, GRAPH_Y + GRAPH_H);
      g.lineTo(MARGIN_X, GRAPH_Y + GRAPH_H);
      g.closePath();
      g.fill();
    }

    // 離散サンプルのバー
    for (let i = 0; i < samples.length; i++) {
      const s = samples[i];
      const x = tToX(s.t);
      const barH = (s.sigma / (state.sigmaMult * 5)) * GRAPH_H;
      const isHL = state.highlightStep === i;
      g.fillStyle = isHL ? "#ffd166" : "rgba(255,209,102,0.4)";
      g.fillRect(x - 1.5, GRAPH_Y + GRAPH_H - barH, 3, barH);
    }

    // ===== 透過率グラフ（下段）=====
    g.fillStyle = "#e6edf3";
    g.font = "11px sans-serif";
    g.fillText("T(t) 透過率", 4, TRANS_Y + 12);

    g.strokeStyle = "#9aa4b2";
    g.lineWidth = 0.5;
    g.beginPath();
    g.moveTo(MARGIN_X, TRANS_Y);
    g.lineTo(MARGIN_X, TRANS_Y + TRANS_H);
    g.lineTo(MARGIN_X + GRAPH_W, TRANS_Y + TRANS_H);
    g.stroke();

    // T=1 ライン
    g.strokeStyle = "rgba(154,164,178,0.3)";
    g.setLineDash([3, 3]);
    g.beginPath();
    g.moveTo(MARGIN_X, TRANS_Y);
    g.lineTo(MARGIN_X + GRAPH_W, TRANS_Y);
    g.stroke();
    g.setLineDash([]);
    g.fillStyle = "#9aa4b2";
    g.font = "9px sans-serif";
    g.fillText("1.0", MARGIN_X - 22, TRANS_Y + 4);
    g.fillText("0.0", MARGIN_X - 22, TRANS_Y + TRANS_H + 4);

    // 連続透過率 (Beer-Lambert)
    if (state.showContinuous) {
      g.strokeStyle = "rgba(81,207,102,0.6)";
      g.lineWidth = 1.5;
      g.beginPath();
      const steps = 200;
      let accumSigma = 0;
      for (let px = 0; px <= steps; px++) {
        const t = px / steps;
        const sigma = densityAt(t);
        accumSigma += sigma * (1.0 / steps);
        const Tc = Math.exp(-accumSigma);
        const x = tToX(t);
        const y = TRANS_Y + TRANS_H - Tc * TRANS_H;
        if (px === 0) g.moveTo(x, y); else g.lineTo(x, y);
      }
      g.stroke();
    }

    // 離散透過率 (ステップ関数)
    g.strokeStyle = "#51cf66";
    g.lineWidth = 2;
    g.beginPath();
    g.moveTo(MARGIN_X, TRANS_Y);
    for (let i = 0; i < samples.length; i++) {
      const s = samples[i];
      const x = tToX(s.t);
      const y = TRANS_Y + TRANS_H - s.T * TRANS_H;
      g.lineTo(x, y);

      // ドット
      const isHL = state.highlightStep === i;
      g.fillStyle = isHL ? "#ffd166" : "#51cf66";
      g.fillRect(x - 2, y - 2, 4, 4);
    }
    g.stroke();

    // ===== 累積色バー =====
    if (state.showAccumColor) {
      const barY = TRANS_Y + TRANS_H + 8;
      const barH = 16;
      g.fillStyle = "#9aa4b2";
      g.font = "10px sans-serif";
      g.fillText("累積色 →", 4, barY + 12);

      for (let i = 0; i < samples.length; i++) {
        const s = samples[i];
        const x = tToX(s.t) - GRAPH_W / N / 2;
        const w = GRAPH_W / N;
        g.fillStyle = `rgb(${s.accumR*255|0},${s.accumG*255|0},${s.accumB*255|0})`;
        g.fillRect(x, barY, w, barH);
      }
      g.strokeStyle = "#9aa4b2";
      g.lineWidth = 0.5;
      g.strokeRect(MARGIN_X, barY, GRAPH_W, barH);
    }

    // t 軸ラベル
    g.fillStyle = "#9aa4b2";
    g.font = "9px sans-serif";
    g.textAlign = "center";
    g.fillText("t = 0", MARGIN_X, TRANS_Y + TRANS_H + 34);
    g.fillText("t = 1", MARGIN_X + GRAPH_W, TRANS_Y + TRANS_H + 34);
    g.textAlign = "start";

    // ステータス
    const finalR = samples.length > 0 ? samples[samples.length-1].accumR : 0;
    const finalG = samples.length > 0 ? samples[samples.length-1].accumG : 0;
    const finalB = samples.length > 0 ? samples[samples.length-1].accumB : 0;
    const finalT = T;
    setStatus(
      `ボリュームレンダリング / N=${N} サンプル / σ倍率=${state.sigmaMult.toFixed(1)} / ` +
      `最終 T=${finalT.toFixed(4)} / 式: T(t) = exp(−∫σ dt), α = 1−exp(−σΔt)`
    );
  }

  // --- UI ---
  ui.addSlider({
    label: "サンプル数", min: 4, max: 128, step: 1, value: state.numSamples,
    format: (v) => `${v}`,
    onInput: (v) => { state.numSamples = v; state.highlightStep = -1; draw(); },
  });
  ui.addSlider({
    label: "密度 σ 倍率", min: 0.1, max: 5.0, step: 0.1, value: state.sigmaMult,
    format: (v) => v.toFixed(1),
    onInput: (v) => { state.sigmaMult = v; draw(); },
  });
  ui.addSlider({
    label: "ステップ表示", min: -1, max: 127, step: 1, value: -1,
    format: (v) => v < 0 ? "全表示" : `${v}`,
    onInput: (v) => { state.highlightStep = v; draw(); },
  });
  ui.addToggle({
    label: "連続曲線 (参考)", checked: state.showContinuous,
    onChange: (v) => { state.showContinuous = v; draw(); },
  });
  ui.addToggle({
    label: "累積色バー", checked: state.showAccumColor,
    onChange: (v) => { state.showAccumColor = v; draw(); },
  });

  draw();
}
