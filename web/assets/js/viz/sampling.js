/*
 * viz:sampling — 第07章 モンテカルロレンダリング
 *
 * 2 つのモードを切り替えて、モンテカルロ法の基本を体験する.
 *   Mode A: π の推定 — 単位正方形に乱数点を打ち、1/4 円内に入る割合 × 4 で π を推定
 *   Mode B: 半球サンプリング比較 — 一様分布 vs コサイン重み付き分布のドット分布を比較
 *
 * 参照: chapters/07_monte_carlo/pytorch/mc_integration.py, sampling.py
 */

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width;   // 640
  const H = canvas.height;  // 360

  const state = {
    mode: "pi",          // "pi" | "hemisphere"
    sampleCount: 500,
    showConvergence: true,
    showPdf: false,
    seed: 0,
  };

  // 事前生成サンプルキャッシュ
  let piSamples = [];       // [{x, y, inside}]
  let piConvergence = [];    // [{n, estimate}]
  let hemiUniform = [];      // [{x, y, z}]
  let hemiCosine = [];       // [{x, y, z}]

  function generatePiSamples(N) {
    piSamples = [];
    piConvergence = [];
    let insideCount = 0;
    for (let i = 0; i < N; i++) {
      const x = Math.random();
      const y = Math.random();
      const inside = x * x + y * y <= 1.0;
      if (inside) insideCount++;
      piSamples.push({ x, y, inside });
      // 収束グラフ: 一定間隔で記録
      if ((i + 1) % Math.max(1, Math.floor(N / 200)) === 0 || i === N - 1) {
        piConvergence.push({ n: i + 1, estimate: (4.0 * insideCount) / (i + 1) });
      }
    }
  }

  function generateHemisphereSamples(N) {
    hemiUniform = [];
    hemiCosine = [];
    for (let i = 0; i < N; i++) {
      const u1 = Math.random();
      const u2 = Math.random();
      // 一様半球: pdf = 1/(2π)
      const z_u = u1;
      const r_u = Math.sqrt(1.0 - z_u * z_u);
      const phi_u = 2.0 * Math.PI * u2;
      hemiUniform.push({
        x: r_u * Math.cos(phi_u),
        y: r_u * Math.sin(phi_u),
        z: z_u,
      });
    }
    for (let i = 0; i < N; i++) {
      const u1 = Math.random();
      const u2 = Math.random();
      // コサイン重み付き: pdf = cosθ/π
      const r_c = Math.sqrt(u1);
      const phi_c = 2.0 * Math.PI * u2;
      hemiCosine.push({
        x: r_c * Math.cos(phi_c),
        y: r_c * Math.sin(phi_c),
        z: Math.sqrt(Math.max(0, 1.0 - u1)),
      });
    }
  }

  function regenerate() {
    state.seed++;
    generatePiSamples(state.sampleCount);
    generateHemisphereSamples(state.sampleCount);
    draw();
  }

  // --- UI ---
  ui.addButton({
    label: "π 推定モード",
    onClick: () => { state.mode = "pi"; draw(); },
  });
  ui.addButton({
    label: "半球サンプリングモード",
    onClick: () => { state.mode = "hemisphere"; draw(); },
  });

  const sampleSlider = ui.addSlider({
    label: "サンプル数 N",
    min: 1, max: 4, step: 0.01, value: Math.log10(state.sampleCount),
    format: (v) => `${Math.round(Math.pow(10, v))}`,
    onInput: (v) => {
      state.sampleCount = Math.round(Math.pow(10, v));
      regenerate();
    },
  });

  ui.addButton({ label: "リサンプル", onClick: regenerate });

  ui.addToggle({
    label: "収束グラフ表示",
    checked: state.showConvergence,
    onChange: (v) => { state.showConvergence = v; draw(); },
  });

  ui.addToggle({
    label: "PDF オーバーレイ",
    checked: state.showPdf,
    onChange: (v) => { state.showPdf = v; draw(); },
  });

  // --- 描画 ---
  function drawPiMode() {
    const margin = 20;
    // 左半分: 点と1/4円
    const sqSize = H - margin * 2;
    const sqX = margin;
    const sqY = margin;

    // 背景
    g.fillStyle = "#161b22";
    g.fillRect(sqX, sqY, sqSize, sqSize);

    // 1/4 円弧
    g.strokeStyle = "#7de2c9";
    g.lineWidth = 2;
    g.beginPath();
    g.arc(sqX, sqY + sqSize, sqSize, -Math.PI / 2, 0);
    g.stroke();

    // 点を描画
    const N = piSamples.length;
    const dotR = N > 2000 ? 1 : N > 500 ? 1.5 : 2.5;
    for (let i = 0; i < N; i++) {
      const s = piSamples[i];
      const px = sqX + s.x * sqSize;
      const py = sqY + (1 - s.y) * sqSize;
      g.fillStyle = s.inside ? "#51cf66" : "#ff6b6b";
      g.fillRect(px - dotR, py - dotR, dotR * 2, dotR * 2);
    }

    // 枠
    g.strokeStyle = "#9aa4b2";
    g.lineWidth = 1;
    g.strokeRect(sqX, sqY, sqSize, sqSize);

    // ラベル
    g.fillStyle = "#e6edf3";
    g.font = "12px sans-serif";
    g.fillText("(0,0)", sqX - 2, sqY + sqSize + 14);
    g.fillText("(1,0)", sqX + sqSize - 20, sqY + sqSize + 14);
    g.fillText("(0,1)", sqX - 2, sqY - 4);

    // 右半分: 収束グラフ
    if (state.showConvergence && piConvergence.length > 1) {
      const gx = sqX + sqSize + 40;
      const gy = margin;
      const gw = W - gx - margin;
      const gh = H - margin * 2;

      // グラフ背景
      g.fillStyle = "#161b22";
      g.fillRect(gx, gy, gw, gh);
      g.strokeStyle = "#9aa4b2";
      g.lineWidth = 1;
      g.strokeRect(gx, gy, gw, gh);

      // π 真値ライン
      const piMin = 2.5;
      const piMax = 4.0;
      const piRange = piMax - piMin;
      const piY = gy + gh - ((Math.PI - piMin) / piRange) * gh;
      g.strokeStyle = "#ffd166";
      g.lineWidth = 1;
      g.setLineDash([4, 4]);
      g.beginPath();
      g.moveTo(gx, piY);
      g.lineTo(gx + gw, piY);
      g.stroke();
      g.setLineDash([]);

      g.fillStyle = "#ffd166";
      g.font = "11px sans-serif";
      g.fillText("π = 3.1416", gx + gw - 72, piY - 4);

      // 収束曲線
      g.strokeStyle = "#74c0fc";
      g.lineWidth = 1.5;
      g.beginPath();
      for (let i = 0; i < piConvergence.length; i++) {
        const d = piConvergence[i];
        const px = gx + (d.n / state.sampleCount) * gw;
        const py = gy + gh - ((Math.min(Math.max(d.estimate, piMin), piMax) - piMin) / piRange) * gh;
        if (i === 0) g.moveTo(px, py);
        else g.lineTo(px, py);
      }
      g.stroke();

      // 軸ラベル
      g.fillStyle = "#9aa4b2";
      g.font = "10px sans-serif";
      g.fillText("N →", gx + gw / 2 - 10, gy + gh + 14);
      g.save();
      g.translate(gx - 6, gy + gh / 2);
      g.rotate(-Math.PI / 2);
      g.fillText("推定値", -15, 0);
      g.restore();
    }

    // ステータス
    const lastEst = piConvergence.length > 0 ? piConvergence[piConvergence.length - 1].estimate : 0;
    const error = Math.abs(lastEst - Math.PI);
    setStatus(
      `π 推定モード / N = ${N} / 推定値 = ${lastEst.toFixed(6)} / ` +
      `誤差 = ${error.toFixed(6)} / 収束速度 ~ 1/√N`
    );
  }

  function drawHemisphereMode() {
    const margin = 20;
    const diskR = (H - margin * 2) / 2 - 10;
    const leftCx = margin + diskR + 20;
    const rightCx = W - margin - diskR - 20;
    const cy = H / 2;

    // 左: 一様サンプリング
    drawHemisphereDisk(leftCx, cy, diskR, hemiUniform, "一様分布", "#74c0fc", "1/(2π)");

    // 右: コサイン重み付き
    drawHemisphereDisk(rightCx, cy, diskR, hemiCosine, "コサイン重み付き", "#51cf66", "cosθ/π");

    // 中央ラベル
    g.fillStyle = "#9aa4b2";
    g.font = "11px sans-serif";
    g.textAlign = "center";
    g.fillText("vs", W / 2, cy + 4);
    g.textAlign = "start";

    setStatus(
      `半球サンプリング比較 / N = ${state.sampleCount} / ` +
      `一様: pdf = 1/(2π) ≈ 0.159 / コサイン重み: pdf = cosθ/π (極付近に集中)`
    );
  }

  function drawHemisphereDisk(cx, cy, R, samples, title, dotColor, pdfLabel) {
    // 円の背景
    g.fillStyle = "#161b22";
    g.beginPath();
    g.arc(cx, cy, R, 0, Math.PI * 2);
    g.fill();

    // PDF オーバーレイ（ラジアルグラデーション）
    if (state.showPdf) {
      if (pdfLabel === "cosθ/π") {
        const grad = g.createRadialGradient(cx, cy, 0, cx, cy, R);
        grad.addColorStop(0, "rgba(81, 207, 102, 0.25)");
        grad.addColorStop(1, "rgba(81, 207, 102, 0.02)");
        g.fillStyle = grad;
      } else {
        g.fillStyle = "rgba(116, 192, 252, 0.08)";
      }
      g.beginPath();
      g.arc(cx, cy, R, 0, Math.PI * 2);
      g.fill();
    }

    // サンプル点（x, y を半球上面から見た投影として表示）
    const N = samples.length;
    const dotR = N > 2000 ? 0.8 : N > 500 ? 1.2 : 2;
    g.fillStyle = dotColor;
    for (let i = 0; i < N; i++) {
      const s = samples[i];
      const px = cx + s.x * R;
      const py = cy - s.y * R;
      g.fillRect(px - dotR, py - dotR, dotR * 2, dotR * 2);
    }

    // 円枠
    g.strokeStyle = "#9aa4b2";
    g.lineWidth = 1;
    g.beginPath();
    g.arc(cx, cy, R, 0, Math.PI * 2);
    g.stroke();

    // 十字ガイド
    g.strokeStyle = "rgba(154, 164, 178, 0.3)";
    g.beginPath();
    g.moveTo(cx - R, cy);
    g.lineTo(cx + R, cy);
    g.moveTo(cx, cy - R);
    g.lineTo(cx, cy + R);
    g.stroke();

    // タイトル
    g.fillStyle = "#e6edf3";
    g.font = "bold 12px sans-serif";
    g.textAlign = "center";
    g.fillText(title, cx, cy - R - 8);
    g.font = "10px sans-serif";
    g.fillStyle = "#9aa4b2";
    g.fillText(`pdf = ${pdfLabel}`, cx, cy + R + 16);
    g.textAlign = "start";
  }

  function draw() {
    g.fillStyle = "#0b0f14";
    g.fillRect(0, 0, W, H);

    if (state.mode === "pi") {
      drawPiMode();
    } else {
      drawHemisphereMode();
    }
  }

  // 初回生成
  regenerate();
}
