/*
 * ch13_diagrams — 第13章 NeRF 追加図解 (5件)
 * #1 PE効果  #2 MLP構造  #3 新視点
 * #4 view-dependent色  #5 訓練収束
 */
export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const modes = [
    "PE効果","MLP構造","新視点","view-dependent色","訓練収束"
  ];
  let mode = 0;
  const state = { viewAngle: 0, epoch: 500 };

  // Simple seeded random (ui.addSlider が draw() を即座に呼ぶため、宣言を先に)
  let _seed = 42;
  function srand(s) { _seed = s; }
  function prand() { _seed = (_seed * 16807) % 2147483647; return _seed / 2147483647; }

  for (const m of modes) {
    ui.addButton({ label: m, onClick: () => { mode = modes.indexOf(m); draw(); }});
  }
  ui.addSlider({ label: "視点角度", min: 0, max: Math.PI * 2, step: 0.05, value: state.viewAngle,
    format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
    onInput: v => { state.viewAngle = v; draw(); }
  });
  ui.addSlider({ label: "エポック", min: 0, max: 1000, step: 10, value: state.epoch,
    format: v => `${Math.round(v)}`,
    onInput: v => { state.epoch = Math.round(v); draw(); }
  });

  function draw() {
    g.fillStyle = "#0b0f14"; g.fillRect(0, 0, W, H);
    switch (mode) {
      case 0: drawPEEffect(); break;
      case 1: drawMLPStructure(); break;
      case 2: drawNovelView(); break;
      case 3: drawViewDependent(); break;
      case 4: drawTrainingConvergence(); break;
    }
  }

  /* ---------- helpers ---------- */
  function arrow(x1, y1, x2, y2, color, lw) {
    g.strokeStyle = color; g.lineWidth = lw || 2;
    g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
    const a = Math.atan2(y2 - y1, x2 - x1), hl = 8;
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

  function drawAxes(ox, oy, w, h) {
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
    g.beginPath(); g.moveTo(ox, oy); g.lineTo(ox, oy + h); g.lineTo(ox + w, oy + h); g.stroke();
  }

  /* ---------- #1 PE効果 ---------- */
  function drawPEEffect() {
    g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
    g.fillText("Positional Encoding の効果", 20, 30);

    const panelW = 250, panelH = 200;
    const py = 60;

    // Left: without PE (blurry)
    const lx = 30;
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("PE なし (低周波のみ)", lx, py - 5);
    g.strokeStyle = "#333"; g.lineWidth = 1; g.strokeRect(lx, py, panelW, panelH);

    // Draw blurry shape - smooth gradients
    srand(55);
    for (let y = 0; y < panelH; y += 4) {
      for (let x = 0; x < panelW; x += 4) {
        const nx = x / panelW, ny = y / panelH;
        const v = 0.5 + 0.3 * Math.sin(nx * 3) * Math.cos(ny * 2.5);
        const r = Math.floor(v * 120 + 50);
        const gv = Math.floor(v * 100 + 80);
        const b = Math.floor(v * 160 + 60);
        g.fillStyle = `rgb(${r},${gv},${b})`;
        g.fillRect(lx + x, py + y, 4, 4);
      }
    }

    // Right: with PE (sharp)
    const rx = 330;
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("PE あり L=6 (高周波まで)", rx, py - 5);
    g.strokeStyle = "#333"; g.lineWidth = 1; g.strokeRect(rx, py, panelW, panelH);

    srand(55);
    for (let y = 0; y < panelH; y += 2) {
      for (let x = 0; x < panelW; x += 2) {
        const nx = x / panelW, ny = y / panelH;
        // High frequency detail
        let v = 0.5 + 0.3 * Math.sin(nx * 3) * Math.cos(ny * 2.5);
        v += 0.1 * Math.sin(nx * 12 + 0.5) * Math.cos(ny * 10);
        v += 0.06 * Math.sin(nx * 25) * Math.sin(ny * 20 + 1);
        v += 0.03 * Math.cos(nx * 50 + 2) * Math.sin(ny * 45);
        v = Math.max(0, Math.min(1, v));
        const r = Math.floor(v * 120 + 50);
        const gv = Math.floor(v * 100 + 80);
        const b = Math.floor(v * 160 + 60);
        g.fillStyle = `rgb(${r},${gv},${b})`;
        g.fillRect(rx + x, py + y, 2, 2);
      }
    }

    // PE formula
    g.fillStyle = "#e6edf3"; g.font = "12px monospace";
    g.fillText("γ(p) = [sin(2⁰πp), cos(2⁰πp), ..., sin(2^{L-1}πp), cos(2^{L-1}πp)]", 30, H - 60);
    g.fillStyle = "#ffd166"; g.font = "11px sans-serif";
    g.fillText("入力次元 3 → 3 + 3×2L 次元 (L=6 で 39次元) に拡張", 30, H - 38);
    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText("高周波成分により細部のテクスチャ・エッジを表現可能に", 30, H - 18);

    setStatus("PE効果: Positional Encoding で高周波の詳細を学習可能に");
  }

  /* ---------- #2 MLP構造 ---------- */
  function drawMLPStructure() {
    g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
    g.fillText("NeRF MLP アーキテクチャ", 20, 30);

    const layers = [
      { name: "入力\n(x,y,z)+PE", w: 63, color: "#74c0fc", nodes: 6 },
      { name: "隠れ層1\n256", w: 256, color: "#8338ec", nodes: 10 },
      { name: "隠れ層2\n256", w: 256, color: "#8338ec", nodes: 10 },
      { name: "隠れ層3\n256", w: 256, color: "#8338ec", nodes: 10 },
      { name: "隠れ層4\n256", w: 256, color: "#8338ec", nodes: 10 },
      { name: "σ + feat", w: 257, color: "#ffd166", nodes: 8 },
      { name: "+方向\n(d)+PE", w: 27, color: "#06d6a0", nodes: 5 },
      { name: "隠れ層5\n128", w: 128, color: "#8338ec", nodes: 7 },
      { name: "RGB出力", w: 3, color: "#ef476f", nodes: 3 },
    ];

    const startX = 20, startY = 60, layerSpacing = 68;
    const maxNodes = 10, nodeR = 5, layerH = 240;

    for (let l = 0; l < layers.length; l++) {
      const lx = startX + l * layerSpacing;
      const layer = layers[l];
      const nNodes = layer.nodes;

      // Draw nodes
      for (let n = 0; n < nNodes; n++) {
        const ny = startY + 40 + (n / (nNodes - 1 || 1)) * (layerH - 80);
        g.fillStyle = layer.color; g.globalAlpha = 0.8;
        g.beginPath(); g.arc(lx + 25, ny, nodeR, 0, Math.PI * 2); g.fill();
        g.globalAlpha = 1;
      }

      // Connections to next layer
      if (l < layers.length - 1 && !(l === 4)) { // Skip connection gap at sigma output
        const nextL = layers[l + 1];
        const nlx = startX + (l + 1) * layerSpacing;
        g.strokeStyle = `rgba(154,164,178,0.12)`;
        g.lineWidth = 0.5;
        for (let n1 = 0; n1 < Math.min(nNodes, 5); n1++) {
          const y1 = startY + 40 + (n1 / (nNodes - 1 || 1)) * (layerH - 80);
          for (let n2 = 0; n2 < Math.min(nextL.nodes, 5); n2++) {
            const y2 = startY + 40 + (n2 / (nextL.nodes - 1 || 1)) * (layerH - 80);
            g.beginPath(); g.moveTo(lx + 25 + nodeR, y1); g.lineTo(nlx + 25 - nodeR, y2); g.stroke();
          }
        }
      }

      // Skip connection at layer 4 → sigma
      if (l === 4) {
        // Sigma output
        arrow(lx + 25 + nodeR + 2, startY + 60, startX + 5 * layerSpacing + 25 - nodeR - 2, startY + 60, "#ffd166", 1.5);
        // Feature vector continues
        g.setLineDash([3, 3]);
        g.strokeStyle = "#8338ec"; g.lineWidth = 1.5;
        g.beginPath();
        g.moveTo(lx + 25 + nodeR, startY + 40 + layerH - 100);
        g.lineTo(startX + 5 * layerSpacing + 25, startY + 40 + layerH - 100);
        g.stroke();
        g.setLineDash([]);
      }

      // Layer label
      g.fillStyle = layer.color; g.font = "9px sans-serif"; g.textAlign = "center";
      const labelLines = layer.name.split("\n");
      for (let li = 0; li < labelLines.length; li++) {
        g.fillText(labelLines[li], lx + 25, startY + layerH + li * 12);
      }
    }
    g.textAlign = "start";

    // Annotations
    const annY = H - 50;
    g.fillStyle = "#ffd166"; g.font = "bold 11px sans-serif";
    g.fillText("σ (密度): 位置のみに依存", 20, annY);
    g.fillStyle = "#ef476f";
    g.fillText("RGB (色): 位置 + 視線方向に依存 → view-dependent", 20, annY + 18);
    g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
    g.fillText("Skip connection: 入力を中間層に再注入して勾配消失を防ぐ", 20, annY + 36);

    setStatus("MLP構造: 位置→密度σ / 位置+方向→色RGB の2段階出力");
  }

  /* ---------- #3 新視点 ---------- */
  function drawNovelView() {
    const angle = state.viewAngle;
    g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
    g.fillText("新視点合成 (Novel View Synthesis)", 20, 30);

    const cx = W * 0.35, cy = H * 0.5;
    const orbitR = 100;
    const nCams = 12;

    // Object at center
    g.fillStyle = "rgba(116,192,252,0.2)";
    g.beginPath(); g.arc(cx, cy, 25, 0, Math.PI * 2); g.fill();
    g.strokeStyle = "#74c0fc"; g.lineWidth = 2;
    g.beginPath(); g.arc(cx, cy, 25, 0, Math.PI * 2); g.stroke();
    // Simple object detail
    g.fillStyle = "#74c0fc";
    g.fillRect(cx - 10, cy - 15, 20, 30);
    g.fillStyle = "#118ab2";
    g.beginPath(); g.moveTo(cx - 12, cy - 15); g.lineTo(cx, cy - 30); g.lineTo(cx + 12, cy - 15); g.fill();

    // Orbit circle
    g.strokeStyle = "rgba(154,164,178,0.2)"; g.lineWidth = 1;
    g.beginPath(); g.arc(cx, cy, orbitR, 0, Math.PI * 2); g.stroke();

    // Training cameras
    for (let i = 0; i < nCams; i++) {
      const a = (i / nCams) * Math.PI * 2;
      const camX = cx + Math.cos(a) * orbitR;
      const camY = cy + Math.sin(a) * orbitR;
      g.fillStyle = "rgba(154,164,178,0.5)";
      g.beginPath(); g.arc(camX, camY, 4, 0, Math.PI * 2); g.fill();
    }

    // Current (novel) camera
    const selX = cx + Math.cos(angle) * orbitR;
    const selY = cy + Math.sin(angle) * orbitR;

    // Frustum
    const fLen = 35, fov = 0.4;
    const toObj = Math.atan2(cy - selY, cx - selX);
    g.strokeStyle = "#ffd166"; g.lineWidth = 2;
    g.beginPath();
    g.moveTo(selX, selY);
    g.lineTo(selX + Math.cos(toObj - fov) * fLen, selY + Math.sin(toObj - fov) * fLen);
    g.moveTo(selX, selY);
    g.lineTo(selX + Math.cos(toObj + fov) * fLen, selY + Math.sin(toObj + fov) * fLen);
    g.stroke();

    g.fillStyle = "#ffd166"; g.beginPath(); g.arc(selX, selY, 6, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#ffd166"; g.font = "10px sans-serif";
    g.fillText("新視点", selX + 10, selY - 8);

    // Rendered view (right panel)
    const vx = W * 0.6, vy = 55, vw = 200, vh = 140;
    g.strokeStyle = "#ffd166"; g.lineWidth = 1.5; g.strokeRect(vx, vy, vw, vh);
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("レンダリング結果", vx, vy - 8);

    // Simulated view - object appearance changes with angle
    const viewBias = angle;
    srand(Math.floor(viewBias * 10) + 1);
    for (let y = 0; y < vh; y += 4) {
      for (let x = 0; x < vw; x += 4) {
        const nx = x / vw - 0.5, ny = y / vh - 0.5;
        const dist = Math.sqrt(nx * nx + ny * ny);
        if (dist < 0.35) {
          const shade = 0.5 + 0.3 * Math.cos(viewBias + nx * 4) + 0.2 * Math.sin(ny * 5 + viewBias);
          const v = Math.max(0, Math.min(1, shade));
          g.fillStyle = `rgb(${Math.floor(80 + v * 140)},${Math.floor(120 + v * 80)},${Math.floor(180 + v * 60)})`;
        } else {
          g.fillStyle = "#0b0f14";
        }
        g.fillRect(vx + x, vy + y, 4, 4);
      }
    }

    // Info
    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText(`角度: ${(angle * 180 / Math.PI).toFixed(0)}°`, vx, vy + vh + 20);
    g.fillText("灰色: 訓練カメラ  黄色: 新しい視点", 20, H - 30);
    g.fillText("NeRF は任意の視点からのレンダリングを可能にする", 20, H - 10);

    setStatus(`新視点合成: 角度=${(angle * 180 / Math.PI).toFixed(0)}° — スライダーで視点を回転`);
  }

  /* ---------- #4 view-dependent色 ---------- */
  function drawViewDependent() {
    g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
    g.fillText("View-Dependent Color (視線依存の色)", 20, 30);

    const angles = [0, Math.PI / 4, Math.PI / 2, Math.PI * 3 / 4];
    const labels = ["正面 (0°)", "斜め (45°)", "横 (90°)", "反対 (135°)"];
    const sphereR = 40;
    const startX = 50, startY = 90, spacing = 145;

    for (let i = 0; i < 4; i++) {
      const cx = startX + i * spacing + sphereR;
      const cy = startY + sphereR + 10;
      const viewA = angles[i];

      // Draw sphere with specular highlight that moves with view angle
      for (let y = -sphereR; y <= sphereR; y += 2) {
        for (let x = -sphereR; x <= sphereR; x += 2) {
          const dist = Math.sqrt(x * x + y * y);
          if (dist > sphereR) continue;

          // Surface normal
          const nz = Math.sqrt(Math.max(0, sphereR * sphereR - x * x - y * y)) / sphereR;
          const nx = x / sphereR, ny = y / sphereR;

          // Diffuse
          const lightDir = [0.3, -0.5, 0.8];
          const lLen = Math.sqrt(lightDir[0] ** 2 + lightDir[1] ** 2 + lightDir[2] ** 2);
          const diff = Math.max(0, (nx * lightDir[0] + ny * lightDir[1] + nz * lightDir[2]) / lLen);

          // Specular highlight (moves with view angle)
          const vx = Math.cos(viewA), vz = Math.sin(viewA);
          const halfX = (lightDir[0] / lLen + vx) / 2;
          const halfZ = (lightDir[2] / lLen + vz) / 2;
          const halfY = (lightDir[1] / lLen) / 2;
          const hLen = Math.sqrt(halfX * halfX + halfY * halfY + halfZ * halfZ) + 1e-6;
          const spec = Math.pow(Math.max(0, (nx * halfX + ny * halfY + nz * halfZ) / hLen), 20);

          const baseR = 70, baseG = 130, baseB = 200;
          const r = Math.min(255, Math.floor(baseR * (0.2 + 0.6 * diff) + 255 * spec));
          const gv = Math.min(255, Math.floor(baseG * (0.2 + 0.6 * diff) + 255 * spec));
          const b = Math.min(255, Math.floor(baseB * (0.2 + 0.6 * diff) + 255 * spec));
          g.fillStyle = `rgb(${r},${gv},${b})`;
          g.fillRect(cx + x, cy + y, 2, 2);
        }
      }

      // View direction arrow
      const arrLen = 25;
      const arrX = cx + Math.cos(viewA) * (sphereR + 10);
      const arrY = cy;
      arrow(arrX + Math.cos(viewA) * arrLen, arrY, arrX, arrY, "#ffd166", 1.5);
      g.fillStyle = "#ffd166"; g.font = "9px sans-serif";
      g.fillText("eye", arrX + Math.cos(viewA) * (arrLen + 5) - 5, arrY - 5);

      // Label
      g.fillStyle = "#e6edf3"; g.font = "10px sans-serif"; g.textAlign = "center";
      g.fillText(labels[i], cx, cy + sphereR + 22);
    }
    g.textAlign = "start";

    // Highlight that specular moves
    g.fillStyle = "#e6edf3"; g.font = "12px sans-serif";
    g.fillText("同じ表面点でも視線方向が変わるとスペキュラーハイライトが移動", 20, H - 50);
    g.fillStyle = "#ffd166"; g.font = "11px sans-serif";
    g.fillText("→ NeRF は色を (位置 + 視線方向) の関数として学習", 20, H - 30);
    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText("密度 σ は位置のみ依存 / 色 c は位置+方向に依存 (Lambertian + Specular)", 20, H - 10);

    setStatus("View-Dependent色: 視線方向でスペキュラーハイライトの位置が変化");
  }

  /* ---------- #5 訓練収束 ---------- */
  function drawTrainingConvergence() {
    const epoch = state.epoch;
    g.fillStyle = "#e6edf3"; g.font = "bold 15px sans-serif";
    g.fillText("NeRF 訓練の収束過程", 20, 30);

    // Loss curve
    const lox = 40, loy = 50, lw = 350, lh = 120;
    g.fillStyle = "#e6edf3"; g.font = "bold 11px sans-serif";
    g.fillText("PSNR / Loss", lox, loy - 5);
    drawAxes(lox, loy, lw, lh);
    g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
    g.fillText("0", lox - 10, loy + lh + 12);
    g.fillText("1000", lox + lw - 15, loy + lh + 12);
    g.fillText("epoch", lox + lw / 2 - 15, loy + lh + 14);

    // Loss curve (decreasing)
    plotCurve(lox, loy, lw, lh, t => {
      const e = t * 1000;
      return Math.max(0.03, 0.9 * Math.exp(-e / 150) + 0.1 * Math.exp(-e / 500));
    }, "#ef476f", 2);

    // PSNR curve (increasing) - inverted axis
    plotCurve(lox, loy, lw, lh, t => {
      const e = t * 1000;
      return 1 - Math.max(0.03, 0.9 * Math.exp(-e / 150) + 0.1 * Math.exp(-e / 500));
    }, "#06d6a0", 2);

    // Current epoch marker
    const markerX = lox + (epoch / 1000) * lw;
    g.setLineDash([3, 3]); g.strokeStyle = "#ffd166"; g.lineWidth = 1;
    g.beginPath(); g.moveTo(markerX, loy); g.lineTo(markerX, loy + lh); g.stroke();
    g.setLineDash([]);
    g.fillStyle = "#ffd166"; g.font = "10px sans-serif";
    g.fillText(`epoch=${epoch}`, markerX - 20, loy - 3);

    // Legend
    g.fillStyle = "#ef476f"; g.fillRect(lox + lw + 15, loy + 10, 10, 10);
    g.fillStyle = "#e6edf3"; g.font = "10px sans-serif";
    g.fillText("Loss", lox + lw + 30, loy + 19);
    g.fillStyle = "#06d6a0"; g.fillRect(lox + lw + 15, loy + 28, 10, 10);
    g.fillStyle = "#e6edf3"; g.fillText("PSNR", lox + lw + 30, loy + 37);

    // Rendered images at different epochs
    const epochs = [0, 100, 500, 1000];
    const labels = ["epoch 0", "epoch 100", "epoch 500", "epoch 1000"];
    const imgW = 120, imgH = 90, imgY = loy + lh + 40;

    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("レンダリング結果の変化:", 20, imgY - 8);

    for (let p = 0; p < 4; p++) {
      const ix = 30 + p * (imgW + 20);
      const ep = epochs[p];
      const quality = Math.min(1, ep / 500); // 0 to 1

      g.strokeStyle = ep <= epoch ? "#ffd166" : "#333";
      g.lineWidth = ep <= epoch ? 1.5 : 0.5;
      g.strokeRect(ix, imgY, imgW, imgH);

      // Render quality simulation
      srand(42);
      const blockSize = Math.max(2, Math.floor(12 - quality * 10));
      for (let y = 0; y < imgH; y += blockSize) {
        for (let x = 0; x < imgW; x += blockSize) {
          const nx = x / imgW - 0.5, ny = y / imgH - 0.5;
          const dist = Math.sqrt(nx * nx + ny * ny);

          if (dist < 0.35) {
            // Object
            const baseV = 0.5 + 0.3 * Math.cos(nx * 5) * Math.sin(ny * 4);
            const noise = (1 - quality) * (prand() - 0.5) * 0.8;
            const v = Math.max(0, Math.min(1, baseV * quality + noise + (1 - quality) * 0.3));
            const r = Math.floor(60 + v * 140);
            const gv = Math.floor(100 + v * 100);
            const b = Math.floor(150 + v * 80);
            g.fillStyle = `rgb(${r},${gv},${b})`;
          } else {
            // Background noise at early epochs
            const bgNoise = (1 - quality) * prand() * 0.15;
            g.fillStyle = `rgb(${Math.floor(11 + bgNoise * 50)},${Math.floor(15 + bgNoise * 40)},${Math.floor(20 + bgNoise * 30)})`;
          }
          g.fillRect(ix + x, imgY + y, Math.min(blockSize, imgW - x), Math.min(blockSize, imgH - y));
        }
      }

      // Label
      g.fillStyle = ep <= epoch ? "#ffd166" : "#9aa4b2";
      g.font = "10px sans-serif"; g.textAlign = "center";
      g.fillText(labels[p], ix + imgW / 2, imgY + imgH + 14);
    }
    g.textAlign = "start";

    setStatus(`訓練収束: epoch=${epoch} — 低解像度ノイズ → 高品質レンダリングへ`);
  }

  draw();
}
