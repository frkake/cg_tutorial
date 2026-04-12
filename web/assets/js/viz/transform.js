/*
 * viz:transform — 第01章 数学・幾何の基礎
 *
 * 立方体を (回転 R × スケール S) で変形し、固定カメラ (透視投影) でプロットする.
 * 式: p' = R_y(θ_y) · R_x(θ_x) · S(scale) · p
 * スライダーで θ_x, θ_y, scale を操作できる.
 */

const CUBE_VERTS = [
  [-0.5, -0.5, -0.5],
  [ 0.5, -0.5, -0.5],
  [ 0.5,  0.5, -0.5],
  [-0.5,  0.5, -0.5],
  [-0.5, -0.5,  0.5],
  [ 0.5, -0.5,  0.5],
  [ 0.5,  0.5,  0.5],
  [-0.5,  0.5,  0.5],
];

const CUBE_EDGES = [
  [0, 1], [1, 2], [2, 3], [3, 0],
  [4, 5], [5, 6], [6, 7], [7, 4],
  [0, 4], [1, 5], [2, 6], [3, 7],
];

const CUBE_FACES = [
  { idx: [0, 1, 2, 3], color: "#ef476f" }, // -Z
  { idx: [4, 5, 6, 7], color: "#06d6a0" }, // +Z
  { idx: [0, 1, 5, 4], color: "#ffd166" }, // -Y
  { idx: [2, 3, 7, 6], color: "#118ab2" }, // +Y
  { idx: [1, 2, 6, 5], color: "#8338ec" }, // +X
  { idx: [0, 3, 7, 4], color: "#fb8500" }, // -X
];

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");

  const state = {
    rotX: 0.4,
    rotY: 0.7,
    scale: 1.0,
    showEdges: true,
    showFaces: true,
  };

  ui.addSlider({
    label: "θ_x (回転 X)",
    min: -Math.PI, max: Math.PI, step: 0.01, value: state.rotX,
    format: (v) => `${(v * 180 / Math.PI).toFixed(0)}°`,
    onInput: (v) => { state.rotX = v; draw(); },
  });
  ui.addSlider({
    label: "θ_y (回転 Y)",
    min: -Math.PI, max: Math.PI, step: 0.01, value: state.rotY,
    format: (v) => `${(v * 180 / Math.PI).toFixed(0)}°`,
    onInput: (v) => { state.rotY = v; draw(); },
  });
  ui.addSlider({
    label: "scale",
    min: 0.2, max: 2.0, step: 0.01, value: state.scale,
    format: (v) => `${v.toFixed(2)}×`,
    onInput: (v) => { state.scale = v; draw(); },
  });
  ui.addToggle({
    label: "面を塗る", checked: state.showFaces,
    onChange: (v) => { state.showFaces = v; draw(); },
  });
  ui.addToggle({
    label: "エッジ表示", checked: state.showEdges,
    onChange: (v) => { state.showEdges = v; draw(); },
  });
  ui.addButton({
    label: "リセット",
    onClick: () => {
      state.rotX = 0.4; state.rotY = 0.7; state.scale = 1.0;
      // スライダーの値を追従させるには再マウントが簡単なのでフルリロード
      location.reload();
    },
  });

  // 自動回転オプション: スペース or ボタンでトグル
  let autoRotate = false;
  let raf = 0;
  let last = performance.now();
  ui.addButton({
    label: "自動回転",
    onClick: () => {
      autoRotate = !autoRotate;
      if (autoRotate) {
        last = performance.now();
        const step = (now) => {
          const dt = (now - last) / 1000;
          last = now;
          state.rotY += dt * 0.6;
          draw();
          if (autoRotate) raf = requestAnimationFrame(step);
        };
        raf = requestAnimationFrame(step);
      } else if (raf) {
        cancelAnimationFrame(raf);
      }
    },
  });

  function applyTransform([x, y, z]) {
    const s = state.scale;
    let X = x * s, Y = y * s, Z = z * s;
    // Rx
    const cx = Math.cos(state.rotX), sx = Math.sin(state.rotX);
    const y1 = Y * cx - Z * sx;
    const z1 = Y * sx + Z * cx;
    Y = y1; Z = z1;
    // Ry
    const cy = Math.cos(state.rotY), sy = Math.sin(state.rotY);
    const x2 = X * cy + Z * sy;
    const z2 = -X * sy + Z * cy;
    X = x2; Z = z2;
    return [X, Y, Z];
  }

  function project(p) {
    const [x, y, z] = p;
    const camZ = 4.0;
    const f = 380;
    const denom = camZ - z;
    if (denom <= 0.01) return null;
    const sx = (f * x) / denom + canvas.width / 2;
    const sy = -(f * y) / denom + canvas.height / 2;
    return [sx, sy, denom];
  }

  function draw() {
    g.fillStyle = "#0b0f14";
    g.fillRect(0, 0, canvas.width, canvas.height);

    // グリッド (y = -0.5 平面)
    g.strokeStyle = "rgba(154, 164, 178, 0.25)";
    g.lineWidth = 1;
    for (let i = -2; i <= 2; i++) {
      const a = project(applyTransformNoModel([i * 0.5, -0.75, -1]));
      const b = project(applyTransformNoModel([i * 0.5, -0.75,  1]));
      if (a && b) drawLine(a, b);
      const c = project(applyTransformNoModel([-1, -0.75, i * 0.5]));
      const d = project(applyTransformNoModel([ 1, -0.75, i * 0.5]));
      if (c && d) drawLine(c, d);
    }

    const projected = CUBE_VERTS.map(applyTransform).map(project);

    if (state.showFaces) {
      const faces = CUBE_FACES.map((f) => {
        const pts = f.idx.map((i) => projected[i]).filter(Boolean);
        const zAvg = pts.reduce((s, p) => s + p[2], 0) / pts.length;
        return { face: f, pts, zAvg };
      });
      faces.sort((a, b) => b.zAvg - a.zAvg);
      for (const { face, pts } of faces) {
        if (pts.length < 3) continue;
        g.fillStyle = face.color + "cc";
        g.strokeStyle = face.color;
        g.lineWidth = 1.2;
        g.beginPath();
        g.moveTo(pts[0][0], pts[0][1]);
        for (let i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]);
        g.closePath();
        g.fill();
        g.stroke();
      }
    }

    if (state.showEdges) {
      g.strokeStyle = "#e6edf3";
      g.lineWidth = 1.6;
      for (const [i, j] of CUBE_EDGES) {
        const a = projected[i], b = projected[j];
        if (a && b) drawLine(a, b);
      }
      g.fillStyle = "#7de2c9";
      for (const p of projected) {
        if (!p) continue;
        g.beginPath();
        g.arc(p[0], p[1], 2.5, 0, Math.PI * 2);
        g.fill();
      }
    }

    // 軸ラベル
    drawAxes();
    setStatus(
      `θ_x = ${(state.rotX * 180 / Math.PI).toFixed(0)}° / ` +
      `θ_y = ${(state.rotY * 180 / Math.PI).toFixed(0)}° / ` +
      `scale = ${state.scale.toFixed(2)}  —  式: p' = R_y · R_x · S · p`
    );
  }

  function applyTransformNoModel(p) {
    // グリッドはオブジェクト変換を受けない (ワールド固定)
    // ただし Ry だけカメラ方向に合わせて回しておくと見栄えが良い
    return p;
  }

  function drawLine(a, b) {
    g.beginPath();
    g.moveTo(a[0], a[1]);
    g.lineTo(b[0], b[1]);
    g.stroke();
  }

  function drawAxes() {
    const origin = project(applyTransform([0, 0, 0]));
    const axes = [
      { end: applyTransform([1, 0, 0]), color: "#ff6b6b", label: "x" },
      { end: applyTransform([0, 1, 0]), color: "#51cf66", label: "y" },
      { end: applyTransform([0, 0, 1]), color: "#74c0fc", label: "z" },
    ];
    if (!origin) return;
    for (const a of axes) {
      const e = project(a.end);
      if (!e) continue;
      g.strokeStyle = a.color;
      g.lineWidth = 2;
      drawLine(origin, e);
      g.fillStyle = a.color;
      g.font = "12px sans-serif";
      g.fillText(a.label, e[0] + 4, e[1] - 4);
    }
  }

  draw();
}
