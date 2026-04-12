/*
 * viz:projection — 第02章 カメラモデルと投影
 *
 * 同じワイヤーフレーム立方体を、左=透視投影 / 右=正射影 で同時に描画.
 * FOV スライダーで透視投影の画角を変え、正射影との違いを体感する.
 *
 * 参照: chapters/02_camera/pytorch/camera.py (perspective, ortho)
 */

const CUBE_VERTS = [
  [-0.5,-0.5,-0.5], [ 0.5,-0.5,-0.5], [ 0.5, 0.5,-0.5], [-0.5, 0.5,-0.5],
  [-0.5,-0.5, 0.5], [ 0.5,-0.5, 0.5], [ 0.5, 0.5, 0.5], [-0.5, 0.5, 0.5],
];

const CUBE_EDGES = [
  [0,1],[1,2],[2,3],[3,0],
  [4,5],[5,6],[6,7],[7,4],
  [0,4],[1,5],[2,6],[3,7],
];

const CUBE_FACES = [
  { idx: [0,1,2,3], color: "#ef476f" },
  { idx: [4,5,6,7], color: "#06d6a0" },
  { idx: [0,1,5,4], color: "#ffd166" },
  { idx: [2,3,7,6], color: "#118ab2" },
  { idx: [1,2,6,5], color: "#8338ec" },
  { idx: [0,3,7,4], color: "#fb8500" },
];

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;
  const halfW = W / 2;

  const state = {
    fov: 60,
    rotY: 0.7,
    autoRotate: true,
  };

  let raf = 0;
  let last = performance.now();

  function rotateY(p, a) {
    const c = Math.cos(a), s = Math.sin(a);
    return [p[0]*c + p[2]*s, p[1], -p[0]*s + p[2]*c];
  }

  function rotateX(p, a) {
    const c = Math.cos(a), s = Math.sin(a);
    return [p[0], p[1]*c - p[2]*s, p[1]*s + p[2]*c];
  }

  function applyTransform(v) {
    return rotateX(rotateY(v, state.rotY), -0.3);
  }

  function projectPersp(p, cx, cy) {
    const [x, y, z] = p;
    const camZ = 3.5;
    const fovRad = state.fov * Math.PI / 180;
    const f = (H * 0.4) / Math.tan(fovRad / 2);
    const d = camZ - z;
    if (d <= 0.01) return null;
    return [f * x / d + cx, -f * y / d + cy, d];
  }

  function projectOrtho(p, cx, cy) {
    const [x, y, z] = p;
    const sc = H * 0.35;
    return [sc * x + cx, -sc * y + cy, 3.5 - z];
  }

  function drawCube(projFn, cx, cy) {
    const projected = CUBE_VERTS.map(applyTransform).map(v => projFn(v, cx, cy));

    // 面描画（ペインターズアルゴリズム）
    const faces = CUBE_FACES.map(f => {
      const pts = f.idx.map(i => projected[i]).filter(Boolean);
      const zAvg = pts.reduce((s, p) => s + p[2], 0) / pts.length;
      return { face: f, pts, zAvg };
    });
    faces.sort((a, b) => b.zAvg - a.zAvg);
    for (const { face, pts } of faces) {
      if (pts.length < 3) continue;
      g.fillStyle = face.color + "99";
      g.strokeStyle = face.color;
      g.lineWidth = 1;
      g.beginPath();
      g.moveTo(pts[0][0], pts[0][1]);
      for (let i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]);
      g.closePath();
      g.fill();
      g.stroke();
    }

    // エッジ
    g.strokeStyle = "#e6edf3";
    g.lineWidth = 1.2;
    for (const [i, j] of CUBE_EDGES) {
      const a = projected[i], b = projected[j];
      if (!a || !b) continue;
      g.beginPath();
      g.moveTo(a[0], a[1]);
      g.lineTo(b[0], b[1]);
      g.stroke();
    }

    // 頂点
    g.fillStyle = "#7de2c9";
    for (const p of projected) {
      if (!p) continue;
      g.beginPath();
      g.arc(p[0], p[1], 2, 0, Math.PI * 2);
      g.fill();
    }
  }

  function drawFrustumDiagram(cx, cy) {
    // 小さな視錐台の断面図
    const fovRad = state.fov * Math.PI / 180;
    const halfAngle = fovRad / 2;
    const nearLen = 15;
    const farLen = 60;

    g.save();
    g.translate(cx, cy + 60);

    // 錐台
    g.strokeStyle = "rgba(125,226,201,0.5)";
    g.lineWidth = 1;
    g.beginPath();
    g.moveTo(0, 0);
    g.lineTo(-Math.tan(halfAngle) * farLen, -farLen);
    g.moveTo(0, 0);
    g.lineTo(Math.tan(halfAngle) * farLen, -farLen);
    g.stroke();

    // near/far 面
    g.strokeStyle = "#9aa4b2";
    g.setLineDash([2, 2]);
    const nearW = Math.tan(halfAngle) * nearLen;
    const farW = Math.tan(halfAngle) * farLen;
    g.beginPath();
    g.moveTo(-nearW, -nearLen);
    g.lineTo(nearW, -nearLen);
    g.moveTo(-farW, -farLen);
    g.lineTo(farW, -farLen);
    g.stroke();
    g.setLineDash([]);

    // ラベル
    g.fillStyle = "#9aa4b2";
    g.font = "9px sans-serif";
    g.textAlign = "center";
    g.fillText(`FOV=${state.fov}°`, 0, 14);
    g.textAlign = "start";

    g.restore();
  }

  function draw() {
    g.fillStyle = "#0b0f14";
    g.fillRect(0, 0, W, H);

    // 分割線
    g.strokeStyle = "#333";
    g.lineWidth = 1;
    g.beginPath();
    g.moveTo(halfW, 0);
    g.lineTo(halfW, H);
    g.stroke();

    // ラベル
    g.fillStyle = "#e6edf3";
    g.font = "bold 13px sans-serif";
    g.textAlign = "center";
    g.fillText("透視投影 (Perspective)", halfW / 2, 22);
    g.fillText("正射影 (Orthographic)", halfW + halfW / 2, 22);
    g.textAlign = "start";

    // 左: 透視投影
    g.save();
    g.beginPath();
    g.rect(0, 0, halfW, H);
    g.clip();
    drawCube(projectPersp, halfW / 2, H / 2);
    drawFrustumDiagram(halfW / 2, H - 90);
    g.restore();

    // 右: 正射影
    g.save();
    g.beginPath();
    g.rect(halfW, 0, halfW, H);
    g.clip();
    drawCube(projectOrtho, halfW + halfW / 2, H / 2);
    // 平行線ガイド
    g.strokeStyle = "rgba(125,226,201,0.3)";
    g.lineWidth = 1;
    const guideX = halfW + halfW / 2;
    for (const off of [-50, 50]) {
      g.beginPath();
      g.moveTo(guideX + off, H - 30);
      g.lineTo(guideX + off, 30);
      g.stroke();
    }
    g.fillStyle = "#9aa4b2";
    g.font = "9px sans-serif";
    g.textAlign = "center";
    g.fillText("平行光線 → z 除算なし", halfW + halfW / 2, H - 14);
    g.textAlign = "start";
    g.restore();

    // 数式
    g.fillStyle = "#9aa4b2";
    g.font = "11px sans-serif";
    g.fillText("p_screen = f·p/z", 10, H - 8);
    g.fillText("p_screen = s·p", halfW + 10, H - 8);

    setStatus(
      `FOV = ${state.fov}° / 回転 Y = ${(state.rotY * 180 / Math.PI).toFixed(0)}° / ` +
      `透視投影: 遠くの物は小さくなる / 正射影: サイズは距離に依存しない`
    );
  }

  // --- UI ---
  ui.addSlider({
    label: "FOV (画角)", min: 15, max: 120, step: 1, value: state.fov,
    format: (v) => `${v}°`,
    onInput: (v) => { state.fov = v; draw(); },
  });
  ui.addSlider({
    label: "回転 Y", min: -Math.PI, max: Math.PI, step: 0.01, value: state.rotY,
    format: (v) => `${(v * 180 / Math.PI).toFixed(0)}°`,
    onInput: (v) => { state.rotY = v; draw(); },
  });
  ui.addToggle({
    label: "自動回転", checked: state.autoRotate,
    onChange: (v) => {
      state.autoRotate = v;
      if (v) {
        last = performance.now();
        const step = (now) => {
          const dt = (now - last) / 1000;
          last = now;
          state.rotY += dt * 0.4;
          draw();
          if (state.autoRotate) raf = requestAnimationFrame(step);
        };
        raf = requestAnimationFrame(step);
      } else if (raf) {
        cancelAnimationFrame(raf);
      }
    },
  });

  // 自動回転開始
  if (state.autoRotate) {
    const step = (now) => {
      const dt = (now - last) / 1000;
      last = now;
      state.rotY += dt * 0.4;
      draw();
      if (state.autoRotate) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
  }

  draw();
}
