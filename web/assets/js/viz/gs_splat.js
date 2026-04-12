/*
 * viz:gs_splat — 第14章 3D Gaussian Splatting
 *
 * 3D ガウシアンの 2D 投影とアルファブレンディング合成を可視化.
 * 左: 投影された 2D ガウシアン楕円のアルファブレンド結果
 * 下: 合成式 T_1·α_1·c_1 + T_2·α_2·c_2 + ... の色バー
 *
 * 参照: chapters/14_gaussian_splatting/pytorch/projection.py, splatting.py
 */

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;

  const state = {
    numGaussians: 6,
    gaussianScale: 1.0,
    showOrder: true,
    showIndividual: false,
    showComposition: true,
  };

  let gaussians = [];
  let dragging = null; // index or null

  const GAUSS_COLORS = [
    [0.95, 0.3, 0.3],   // 赤
    [0.3, 0.85, 0.4],   // 緑
    [0.3, 0.5, 0.95],   // 青
    [0.95, 0.75, 0.2],  // 黄
    [0.8, 0.3, 0.9],    // 紫
    [0.2, 0.85, 0.85],  // シアン
    [0.95, 0.5, 0.2],   // オレンジ
    [0.5, 0.95, 0.7],   // ライム
    [0.7, 0.4, 0.9],    // バイオレット
    [0.9, 0.4, 0.6],    // ピンク
    [0.4, 0.7, 0.9],    // スカイ
    [0.9, 0.8, 0.5],    // ゴールド
    [0.6, 0.9, 0.4],    // ライトグリーン
    [0.9, 0.3, 0.5],    // マゼンタ
    [0.4, 0.9, 0.8],    // ターコイズ
  ];

  function generateGaussians(n) {
    gaussians = [];
    const viewW = W * 0.65;
    const viewH = H - 80;
    for (let i = 0; i < n; i++) {
      gaussians.push({
        // 2D 位置 (画面座標)
        x: 80 + Math.random() * (viewW - 160),
        y: 50 + Math.random() * (viewH - 100),
        // 深度 (奥行き)
        depth: 0.5 + Math.random() * 4,
        // 2D 共分散パラメータ
        scaleX: 20 + Math.random() * 30,
        scaleY: 15 + Math.random() * 25,
        rotation: Math.random() * Math.PI,
        // 色と不透明度
        color: GAUSS_COLORS[i % GAUSS_COLORS.length],
        opacity: 0.4 + Math.random() * 0.5,
      });
    }
    // 深度ソート (back-to-front)
    gaussians.sort((a, b) => b.depth - a.depth);
  }

  // ガウシアン楕円を描画 (2D 共分散)
  function drawGaussianEllipse(ga, alpha) {
    const sx = ga.scaleX * state.gaussianScale;
    const sy = ga.scaleY * state.gaussianScale;

    g.save();
    g.translate(ga.x, ga.y);
    g.rotate(ga.rotation);

    // 外側から内側へのグラデーション
    const grad = g.createRadialGradient(0, 0, 0, 0, 0, Math.max(sx, sy));
    const [r, gc, b] = ga.color;
    grad.addColorStop(0, `rgba(${r*255|0},${gc*255|0},${b*255|0},${alpha})`);
    grad.addColorStop(0.5, `rgba(${r*255|0},${gc*255|0},${b*255|0},${alpha * 0.5})`);
    grad.addColorStop(1, `rgba(${r*255|0},${gc*255|0},${b*255|0},0)`);

    g.fillStyle = grad;
    g.beginPath();
    g.ellipse(0, 0, sx * 2, sy * 2, 0, 0, Math.PI * 2);
    g.fill();

    // 楕円の輪郭（1σ）
    g.strokeStyle = `rgba(${r*255|0},${gc*255|0},${b*255|0},${Math.min(1, alpha * 2)})`;
    g.lineWidth = 1;
    g.beginPath();
    g.ellipse(0, 0, sx, sy, 0, 0, Math.PI * 2);
    g.stroke();

    g.restore();
  }

  function draw() {
    g.fillStyle = "#0b0f14";
    g.fillRect(0, 0, W, H);

    // 深度ソート (back-to-front)
    const sorted = [...gaussians].sort((a, b) => b.depth - a.depth);

    // === メインビュー: アルファブレンド結果 ===
    const viewW = W * 0.65;

    if (state.showIndividual) {
      // 個別表示モード
      const cols = Math.ceil(Math.sqrt(sorted.length));
      const cellW = viewW / cols;
      const cellH = (H - 80) / Math.ceil(sorted.length / cols);
      for (let i = 0; i < sorted.length; i++) {
        const col = i % cols;
        const row = Math.floor(i / cols);
        const cx = col * cellW + cellW / 2;
        const cy = row * cellH + cellH / 2 + 10;

        g.save();
        g.beginPath();
        g.rect(col * cellW, row * cellH + 10, cellW, cellH);
        g.clip();

        const ga = { ...sorted[i], x: cx, y: cy };
        drawGaussianEllipse(ga, sorted[i].opacity);

        g.strokeStyle = "#333";
        g.lineWidth = 0.5;
        g.strokeRect(col * cellW, row * cellH + 10, cellW, cellH);

        g.fillStyle = "#9aa4b2";
        g.font = "9px sans-serif";
        g.fillText(`#${i} d=${sorted[i].depth.toFixed(1)} α=${sorted[i].opacity.toFixed(2)}`,
          col * cellW + 4, row * cellH + 22);
        g.restore();
      }
    } else {
      // 合成モード: back-to-front でアルファブレンド描画
      for (let i = 0; i < sorted.length; i++) {
        drawGaussianEllipse(sorted[i], sorted[i].opacity);
      }

      // 深度順序ラベル
      if (state.showOrder) {
        for (let i = 0; i < sorted.length; i++) {
          const ga = sorted[i];
          g.fillStyle = "#e6edf3";
          g.font = "bold 11px sans-serif";
          g.textAlign = "center";
          g.fillText(`${i + 1}`, ga.x, ga.y - 4);
          g.font = "9px sans-serif";
          g.fillStyle = "#9aa4b2";
          g.fillText(`d=${ga.depth.toFixed(1)}`, ga.x, ga.y + 10);
          g.textAlign = "start";
        }
      }
    }

    // === 右パネル: 合成式図解 ===
    if (state.showComposition) {
      const panelX = viewW + 20;
      const panelW = W - panelX - 10;

      g.fillStyle = "#e6edf3";
      g.font = "bold 11px sans-serif";
      g.fillText("α合成 (front-to-back)", panelX, 22);

      g.font = "10px monospace";
      let py = 40;
      let T = 1.0;
      let accumR = 0, accumG = 0, accumB = 0;

      // front-to-back 順 (深度が小さい順)
      const frontToBack = [...sorted].reverse();

      for (let i = 0; i < Math.min(frontToBack.length, 8); i++) {
        const ga = frontToBack[i];
        const alpha = ga.opacity;
        const weight = T * alpha;

        accumR += weight * ga.color[0];
        accumG += weight * ga.color[1];
        accumB += weight * ga.color[2];

        // 色バー
        const barW = Math.max(2, weight * panelW * 0.8);
        g.fillStyle = `rgb(${ga.color[0]*255|0},${ga.color[1]*255|0},${ga.color[2]*255|0})`;
        g.fillRect(panelX, py, barW, 14);
        g.strokeStyle = "#9aa4b2";
        g.lineWidth = 0.5;
        g.strokeRect(panelX, py, barW, 14);

        // テキスト
        g.fillStyle = "#e6edf3";
        g.font = "9px monospace";
        g.fillText(`T=${T.toFixed(2)}·α=${alpha.toFixed(2)}=${weight.toFixed(3)}`, panelX + barW + 4, py + 11);

        T *= (1 - alpha);
        py += 20;
      }

      // 最終色
      py += 8;
      g.fillStyle = `rgb(${accumR*255|0},${accumG*255|0},${accumB*255|0})`;
      g.fillRect(panelX, py, panelW * 0.6, 20);
      g.strokeStyle = "#9aa4b2";
      g.lineWidth = 1;
      g.strokeRect(panelX, py, panelW * 0.6, 20);
      g.fillStyle = "#e6edf3";
      g.font = "10px sans-serif";
      g.fillText("最終色", panelX + panelW * 0.6 + 6, py + 14);

      // 式
      py += 30;
      g.fillStyle = "#9aa4b2";
      g.font = "9px sans-serif";
      g.fillText("C = Σ T_i·α_i·c_i", panelX, py);
      py += 14;
      g.fillText("T_i = Π(1−α_j)", panelX, py);
      py += 14;
      g.fillText(`残余 T = ${T.toFixed(4)}`, panelX, py);
    }

    // === 下部: ドラッグ操作説明 ===
    g.fillStyle = "#9aa4b2";
    g.font = "10px sans-serif";
    g.fillText("ガウシアンをドラッグで移動可能 / 深度順に back-to-front で合成", 10, H - 8);

    setStatus(
      `3DGS / ガウシアン数=${gaussians.length} / スケール=${state.gaussianScale.toFixed(2)} / ` +
      `式: C = Σ T_i · α_i · c_i (front-to-back)`
    );
  }

  // --- インタラクション ---
  canvas.addEventListener("pointerdown", (ev) => {
    const rect = canvas.getBoundingClientRect();
    const mx = (ev.clientX - rect.left) / rect.width * W;
    const my = (ev.clientY - rect.top) / rect.height * H;

    for (let i = gaussians.length - 1; i >= 0; i--) {
      const ga = gaussians[i];
      const dx = mx - ga.x, dy = my - ga.y;
      if (dx * dx + dy * dy < 900) {
        dragging = i;
        canvas.setPointerCapture(ev.pointerId);
        return;
      }
    }
    dragging = null;
  });

  canvas.addEventListener("pointermove", (ev) => {
    if (dragging === null) return;
    const rect = canvas.getBoundingClientRect();
    gaussians[dragging].x = (ev.clientX - rect.left) / rect.width * W;
    gaussians[dragging].y = (ev.clientY - rect.top) / rect.height * H;
    draw();
  });

  canvas.addEventListener("pointerup", () => { dragging = null; });
  canvas.addEventListener("pointercancel", () => { dragging = null; });

  // --- UI ---
  ui.addSlider({
    label: "ガウシアン数", min: 2, max: 15, step: 1, value: state.numGaussians,
    format: (v) => `${v}`,
    onInput: (v) => { state.numGaussians = v; generateGaussians(v); draw(); },
  });
  ui.addSlider({
    label: "スケール", min: 0.3, max: 2.5, step: 0.1, value: state.gaussianScale,
    format: (v) => `${v.toFixed(1)}×`,
    onInput: (v) => { state.gaussianScale = v; draw(); },
  });
  ui.addToggle({
    label: "深度順序表示", checked: state.showOrder,
    onChange: (v) => { state.showOrder = v; draw(); },
  });
  ui.addToggle({
    label: "個別表示", checked: state.showIndividual,
    onChange: (v) => { state.showIndividual = v; draw(); },
  });
  ui.addToggle({
    label: "合成式パネル", checked: state.showComposition,
    onChange: (v) => { state.showComposition = v; draw(); },
  });
  ui.addButton({
    label: "再生成",
    onClick: () => { generateGaussians(state.numGaussians); draw(); },
  });

  generateGaussians(state.numGaussians);
  draw();
}
