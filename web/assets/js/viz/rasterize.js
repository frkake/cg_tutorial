/*
 * viz:rasterize — 第05章 ラスタライズ
 *
 * 3 頂点の三角形に対して、エッジ関数 E(p) = (p - a) × (b - a) の符号で
 * 内外判定を行い、barycentric 座標で頂点色を補間して塗る.
 * スライダーで「走査の進行度」を変え、画素が左上から順に埋まっていくアニメーションを再現.
 */

const PIXEL_SIZE = 8;   // 1 "画素" のサイズ (粗いグリッドで学習的に見せる)

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;
  const cols = Math.floor(W / PIXEL_SIZE);
  const rows = Math.floor(H / PIXEL_SIZE);

  // 三角形の頂点と色 (インタラクティブに動かせる)
  const tri = {
    a: { x: 0.15, y: 0.85, color: [0.98, 0.44, 0.44] }, // 左下 (赤)
    b: { x: 0.85, y: 0.78, color: [0.32, 0.82, 0.45] }, // 右下 (緑)
    c: { x: 0.50, y: 0.12, color: [0.42, 0.62, 0.98] }, // 上 (青)
  };

  const state = {
    progress: 1.0, // 0: 何も塗らない, 1: 全て塗る
    showGrid: true,
    showBary: true,
  };

  let dragging = null;
  canvas.addEventListener("pointerdown", (ev) => {
    const [px, py] = localNorm(ev);
    const target = pickVertex(px, py);
    if (target) {
      dragging = target;
      canvas.setPointerCapture(ev.pointerId);
    }
  });
  canvas.addEventListener("pointermove", (ev) => {
    if (!dragging) {
      const [px, py] = localNorm(ev);
      const target = pickVertex(px, py);
      canvas.style.cursor = target ? "grab" : "crosshair";
      return;
    }
    const [px, py] = localNorm(ev);
    dragging.x = Math.min(Math.max(px, 0.02), 0.98);
    dragging.y = Math.min(Math.max(py, 0.02), 0.98);
    draw();
  });
  canvas.addEventListener("pointerup", () => { dragging = null; });
  canvas.addEventListener("pointercancel", () => { dragging = null; });

  ui.addSlider({
    label: "走査の進行度", min: 0, max: 1, step: 0.01, value: 1.0,
    format: (v) => `${Math.round(v * 100)}%`,
    onInput: (v) => { state.progress = v; draw(); },
  });
  ui.addToggle({
    label: "画素グリッドを表示", checked: state.showGrid,
    onChange: (v) => { state.showGrid = v; draw(); },
  });
  ui.addToggle({
    label: "barycentric 補間", checked: state.showBary,
    onChange: (v) => { state.showBary = v; draw(); },
  });

  function localNorm(ev) {
    const rect = canvas.getBoundingClientRect();
    const sx = canvas.width / rect.width;
    const sy = canvas.height / rect.height;
    return [
      ((ev.clientX - rect.left) * sx) / W,
      ((ev.clientY - rect.top) * sy) / H,
    ];
  }

  function pickVertex(nx, ny) {
    const R2 = (16 / Math.min(W, H)) ** 2;
    for (const key of ["a", "b", "c"]) {
      const v = tri[key];
      const dx = v.x - nx, dy = v.y - ny;
      if (dx * dx + dy * dy < R2) return v;
    }
    return null;
  }

  function edge(ax, ay, bx, by, cx, cy) {
    // 2D cross: (b - a) × (c - a)
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
  }

  function draw() {
    g.fillStyle = "#0b0f14";
    g.fillRect(0, 0, W, H);

    const Ax = tri.a.x * W, Ay = tri.a.y * H;
    const Bx = tri.b.x * W, By = tri.b.y * H;
    const Cx = tri.c.x * W, Cy = tri.c.y * H;
    const area = edge(Ax, Ay, Bx, By, Cx, Cy);
    const total = cols * rows;
    const cap = Math.floor(total * state.progress);

    let idx = 0;
    let inside = 0;
    for (let row = 0; row < rows; row++) {
      for (let col = 0; col < cols; col++, idx++) {
        if (idx > cap) break;
        const px = col * PIXEL_SIZE + PIXEL_SIZE / 2;
        const py = row * PIXEL_SIZE + PIXEL_SIZE / 2;
        const w0 = edge(Bx, By, Cx, Cy, px, py) / area;
        const w1 = edge(Cx, Cy, Ax, Ay, px, py) / area;
        const w2 = edge(Ax, Ay, Bx, By, px, py) / area;
        if (w0 >= 0 && w1 >= 0 && w2 >= 0) {
          inside++;
          let r, gc, b;
          if (state.showBary) {
            r = w0 * tri.a.color[0] + w1 * tri.b.color[0] + w2 * tri.c.color[0];
            gc = w0 * tri.a.color[1] + w1 * tri.b.color[1] + w2 * tri.c.color[1];
            b = w0 * tri.a.color[2] + w1 * tri.b.color[2] + w2 * tri.c.color[2];
          } else {
            r = 0.8; gc = 0.8; b = 0.8;
          }
          g.fillStyle = `rgb(${r * 255 | 0}, ${gc * 255 | 0}, ${b * 255 | 0})`;
          g.fillRect(col * PIXEL_SIZE, row * PIXEL_SIZE, PIXEL_SIZE - 1, PIXEL_SIZE - 1);
        } else if (idx <= cap && state.showGrid) {
          g.fillStyle = "#161b22";
          g.fillRect(col * PIXEL_SIZE, row * PIXEL_SIZE, PIXEL_SIZE - 1, PIXEL_SIZE - 1);
        }
      }
    }

    // 走査ヘッド: 現在の画素位置
    if (state.progress < 1) {
      const headCol = cap % cols;
      const headRow = Math.floor(cap / cols);
      g.strokeStyle = "#7de2c9";
      g.lineWidth = 1.5;
      g.strokeRect(headCol * PIXEL_SIZE, headRow * PIXEL_SIZE, PIXEL_SIZE, PIXEL_SIZE);
    }

    // 三角形エッジ (上に重ねる)
    g.strokeStyle = "#e6edf3";
    g.lineWidth = 1.5;
    g.beginPath();
    g.moveTo(Ax, Ay);
    g.lineTo(Bx, By);
    g.lineTo(Cx, Cy);
    g.closePath();
    g.stroke();

    // 頂点ハンドル
    for (const [key, color] of [["a", "#ff6b6b"], ["b", "#51cf66"], ["c", "#74c0fc"]]) {
      const v = tri[key];
      g.fillStyle = color;
      g.beginPath();
      g.arc(v.x * W, v.y * H, 6, 0, Math.PI * 2);
      g.fill();
      g.strokeStyle = "#0b0f14";
      g.lineWidth = 2;
      g.stroke();
      g.fillStyle = "#e6edf3";
      g.font = "bold 12px sans-serif";
      g.fillText(key.toUpperCase(), v.x * W + 9, v.y * H + 4);
    }

    setStatus(
      `走査 ${Math.round(state.progress * 100)}% / 内部画素 ${inside} — ` +
      `頂点をドラッグできます (E(p) ≥ 0 を満たす画素が三角形の内部)`
    );
  }

  draw();
}
