/*
 * viz:sdf_2d — 第03章 シーン表現と幾何表現
 *
 * 2D 断面の SDF (Signed Distance Field) をヒートマップで表示.
 * 円とボックスの 2 プリミティブにブーリアン演算（和/積/差）を適用し、
 * 距離場がどう変化するかをリアルタイムで確認できる.
 *
 * 参照: chapters/03_scene_representation/pytorch/sdf.py
 */

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;

  const GRID_W = 160;
  const GRID_H = 90;

  const state = {
    circleX: 0.1,
    circleY: 0.0,
    circleR: 0.35,
    boxX: -0.15,
    boxY: 0.0,
    boxHalf: 0.3,
    operation: "union",  // "union" | "intersection" | "subtraction"
    showContour: true,
  };

  let dragging = null; // "circle" | "box" | null

  // --- SDF 関数 ---
  function sdfCircle(px, py) {
    const dx = px - state.circleX;
    const dy = py - state.circleY;
    return Math.sqrt(dx * dx + dy * dy) - state.circleR;
  }

  function sdfBox(px, py) {
    const dx = Math.abs(px - state.boxX) - state.boxHalf;
    const dy = Math.abs(py - state.boxY) - state.boxHalf;
    const outside = Math.sqrt(Math.max(dx, 0) ** 2 + Math.max(dy, 0) ** 2);
    const inside = Math.min(Math.max(dx, dy), 0);
    return outside + inside;
  }

  function sdfCombined(px, py) {
    const a = sdfCircle(px, py);
    const b = sdfBox(px, py);
    switch (state.operation) {
      case "union":        return Math.min(a, b);
      case "intersection": return Math.max(a, b);
      case "subtraction":  return Math.max(a, -b);
      default:             return Math.min(a, b);
    }
  }

  // --- 色マッピング ---
  function distToColor(d) {
    if (d < 0) {
      // 内部: 青系
      const t = Math.min(1, -d / 0.6);
      return [
        Math.round(20 + (40 - 20) * t),
        Math.round(60 + (100 - 60) * t),
        Math.round(140 + (220 - 140) * t),
      ];
    } else {
      // 外部: 赤系
      const t = Math.min(1, d / 0.6);
      return [
        Math.round(60 + (220 - 60) * t),
        Math.round(40 + (50 - 40) * t),
        Math.round(40 + (30 - 40) * t),
      ];
    }
  }

  // --- 座標変換 ---
  // キャンバス座標 → SDF 空間 (-1..1 x -aspect..aspect)
  const aspect = W / H;
  function canvasToSDF(cx, cy) {
    return [
      (cx / W - 0.5) * 2.0 * aspect * 0.55,
      (0.5 - cy / H) * 2.0 * 0.55,
    ];
  }
  function sdfToCanvas(sx, sy) {
    return [
      (sx / (2.0 * aspect * 0.55) + 0.5) * W,
      (0.5 - sy / (2.0 * 0.55)) * H,
    ];
  }

  // --- 描画 ---
  function draw() {
    // 低解像度で SDF 評価
    const img = g.createImageData(GRID_W, GRID_H);
    const sdfValues = new Float32Array(GRID_W * GRID_H);

    for (let row = 0; row < GRID_H; row++) {
      for (let col = 0; col < GRID_W; col++) {
        const cx = (col + 0.5) / GRID_W * W;
        const cy = (row + 0.5) / GRID_H * H;
        const [sx, sy] = canvasToSDF(cx, cy);
        const d = sdfCombined(sx, sy);
        sdfValues[row * GRID_W + col] = d;
        const [r, gc, b] = distToColor(d);
        const off = (row * GRID_W + col) * 4;
        img.data[off]     = r;
        img.data[off + 1] = gc;
        img.data[off + 2] = b;
        img.data[off + 3] = 255;
      }
    }

    // 拡大表示
    const off = document.createElement("canvas");
    off.width = GRID_W;
    off.height = GRID_H;
    off.getContext("2d").putImageData(img, 0, 0);
    g.imageSmoothingEnabled = true;
    g.drawImage(off, 0, 0, W, H);

    // 等値線 (d ≈ 0)
    if (state.showContour) {
      // ゼロ等値線
      drawContour(sdfValues, 0, "#ffffff", 2.0);
      // 追加等値線
      for (const level of [-0.2, -0.1, 0.1, 0.2]) {
        const alpha = 0.35;
        const color = level < 0
          ? `rgba(100,180,255,${alpha})`
          : `rgba(255,140,100,${alpha})`;
        drawContour(sdfValues, level, color, 0.8);
      }
    }

    // プリミティブのハンドル
    drawHandle(state.circleX, state.circleY, "○", "#74c0fc");
    drawHandle(state.boxX, state.boxY, "□", "#ffd166");

    // 演算ラベル
    g.fillStyle = "#e6edf3";
    g.font = "bold 14px sans-serif";
    g.textAlign = "center";
    const opLabel = state.operation === "union" ? "和 (Union): min(A, B)"
      : state.operation === "intersection" ? "積 (Intersection): max(A, B)"
      : "差 (Subtraction): max(A, −B)";
    g.fillText(opLabel, W / 2, 22);
    g.textAlign = "start";

    // 凡例
    g.font = "11px sans-serif";
    g.fillStyle = "#4080cc";
    g.fillText("● 内部 (d < 0)", 10, H - 26);
    g.fillStyle = "#cc5030";
    g.fillText("● 外部 (d > 0)", 10, H - 10);
    g.fillStyle = "#ffffff";
    g.fillText("— d = 0 (表面)", 130, H - 10);

    setStatus(
      `SDF 2D / 演算: ${state.operation} / ` +
      `円: 半径=${state.circleR.toFixed(2)} / ボックス: 半辺=${state.boxHalf.toFixed(2)} / ` +
      `ドラッグでプリミティブ移動`
    );
  }

  function drawContour(sdfValues, level, color, width) {
    g.strokeStyle = color;
    g.lineWidth = width;
    // マーチングスクエアの簡易版: 隣接セルの符号変化を検出して点を打つ
    for (let row = 0; row < GRID_H - 1; row++) {
      for (let col = 0; col < GRID_W - 1; col++) {
        const v00 = sdfValues[row * GRID_W + col] - level;
        const v10 = sdfValues[row * GRID_W + col + 1] - level;
        const v01 = sdfValues[(row + 1) * GRID_W + col] - level;
        const v11 = sdfValues[(row + 1) * GRID_W + col + 1] - level;

        const edges = [];
        // 上辺
        if (v00 * v10 < 0) {
          const t = v00 / (v00 - v10);
          edges.push([(col + t) / GRID_W * W, row / GRID_H * H]);
        }
        // 下辺
        if (v01 * v11 < 0) {
          const t = v01 / (v01 - v11);
          edges.push([(col + t) / GRID_W * W, (row + 1) / GRID_H * H]);
        }
        // 左辺
        if (v00 * v01 < 0) {
          const t = v00 / (v00 - v01);
          edges.push([col / GRID_W * W, (row + t) / GRID_H * H]);
        }
        // 右辺
        if (v10 * v11 < 0) {
          const t = v10 / (v10 - v11);
          edges.push([(col + 1) / GRID_W * W, (row + t) / GRID_H * H]);
        }

        // 2 点以上あれば線を引く
        if (edges.length >= 2) {
          g.beginPath();
          g.moveTo(edges[0][0], edges[0][1]);
          g.lineTo(edges[1][0], edges[1][1]);
          g.stroke();
          if (edges.length === 4) {
            g.beginPath();
            g.moveTo(edges[2][0], edges[2][1]);
            g.lineTo(edges[3][0], edges[3][1]);
            g.stroke();
          }
        }
      }
    }
  }

  function drawHandle(sx, sy, label, color) {
    const [cx, cy] = sdfToCanvas(sx, sy);
    g.strokeStyle = color;
    g.lineWidth = 2;
    g.beginPath();
    g.arc(cx, cy, 10, 0, Math.PI * 2);
    g.stroke();
    g.fillStyle = color;
    g.font = "bold 14px sans-serif";
    g.textAlign = "center";
    g.fillText(label, cx, cy + 5);
    g.textAlign = "start";
  }

  // --- インタラクション ---
  canvas.addEventListener("pointerdown", (ev) => {
    const rect = canvas.getBoundingClientRect();
    const mx = (ev.clientX - rect.left) / rect.width * W;
    const my = (ev.clientY - rect.top) / rect.height * H;

    const [ccx, ccy] = sdfToCanvas(state.circleX, state.circleY);
    const [bcx, bcy] = sdfToCanvas(state.boxX, state.boxY);

    const dcircle = Math.hypot(mx - ccx, my - ccy);
    const dbox = Math.hypot(mx - bcx, my - bcy);

    if (dcircle < 20) dragging = "circle";
    else if (dbox < 20) dragging = "box";
    else dragging = null;

    if (dragging) canvas.setPointerCapture(ev.pointerId);
  });

  canvas.addEventListener("pointermove", (ev) => {
    if (!dragging) return;
    const rect = canvas.getBoundingClientRect();
    const mx = (ev.clientX - rect.left) / rect.width * W;
    const my = (ev.clientY - rect.top) / rect.height * H;
    const [sx, sy] = canvasToSDF(mx, my);

    if (dragging === "circle") {
      state.circleX = sx;
      state.circleY = sy;
    } else {
      state.boxX = sx;
      state.boxY = sy;
    }
    draw();
  });

  canvas.addEventListener("pointerup", () => { dragging = null; });
  canvas.addEventListener("pointercancel", () => { dragging = null; });

  // --- UI ---
  ui.addSlider({
    label: "円の半径", min: 0.05, max: 0.6, step: 0.01, value: state.circleR,
    format: (v) => v.toFixed(2),
    onInput: (v) => { state.circleR = v; draw(); },
  });
  ui.addSlider({
    label: "ボックスの半辺", min: 0.05, max: 0.6, step: 0.01, value: state.boxHalf,
    format: (v) => v.toFixed(2),
    onInput: (v) => { state.boxHalf = v; draw(); },
  });
  ui.addButton({ label: "Union", onClick: () => { state.operation = "union"; draw(); } });
  ui.addButton({ label: "Intersection", onClick: () => { state.operation = "intersection"; draw(); } });
  ui.addButton({ label: "Subtraction", onClick: () => { state.operation = "subtraction"; draw(); } });
  ui.addToggle({
    label: "等値線表示", checked: state.showContour,
    onChange: (v) => { state.showContour = v; draw(); },
  });

  draw();
}
