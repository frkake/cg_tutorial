/*
 * viz:raycast — 第06章 レイトレーシングの基礎
 *
 * 3 つの球 + 無限平面のシーンに対して、各画素からレイを投げ、最近傍交差点で
 * Lambert シェーディングを行う. 画素数は粗めにして CPU でも 30fps を狙う.
 * ドラッグでカメラヨーを変更、光源方向スライダーで影の向きを変えられる.
 * クリックで特定画素のレイ軌跡をオーバーレイ表示.
 */

const RENDER_W = 160;
const RENDER_H = 90;

const SPHERES = [
  { c: [ 0.0, 0.0, 0.0], r: 1.0, col: [0.9, 0.3, 0.3] },
  { c: [-1.4,-0.4, 1.6], r: 0.6, col: [0.3, 0.9, 0.4] },
  { c: [ 1.5, 0.2,-0.4], r: 0.7, col: [0.3, 0.4, 0.95] },
];
const PLANE_Y = -1.0;

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;

  const state = {
    yaw: 0.0,
    pitch: -0.1,
    lightTheta: 0.8,
    lightPhi: 1.2,
    showShadows: true,
    highlightedRay: null, // {x, y} (normalized) or null
  };

  let dragging = false;
  let lastPtr = null;
  canvas.addEventListener("pointerdown", (ev) => {
    if (ev.shiftKey) {
      setRayClick(ev);
    } else {
      dragging = true;
      lastPtr = [ev.clientX, ev.clientY];
      canvas.setPointerCapture(ev.pointerId);
    }
  });
  canvas.addEventListener("pointermove", (ev) => {
    if (!dragging) return;
    const dx = ev.clientX - lastPtr[0];
    const dy = ev.clientY - lastPtr[1];
    lastPtr = [ev.clientX, ev.clientY];
    state.yaw += dx * 0.005;
    state.pitch = Math.max(-1.2, Math.min(1.2, state.pitch + dy * 0.005));
    draw();
  });
  const endDrag = () => { dragging = false; };
  canvas.addEventListener("pointerup", endDrag);
  canvas.addEventListener("pointercancel", endDrag);
  canvas.addEventListener("click", (ev) => {
    if (!dragging) setRayClick(ev);
  });

  function setRayClick(ev) {
    const rect = canvas.getBoundingClientRect();
    state.highlightedRay = {
      x: (ev.clientX - rect.left) / rect.width,
      y: (ev.clientY - rect.top) / rect.height,
    };
    draw();
  }

  ui.addSlider({
    label: "光源 θ (仰角)", min: 0.1, max: Math.PI - 0.1, step: 0.01, value: state.lightTheta,
    format: (v) => `${(v * 180 / Math.PI).toFixed(0)}°`,
    onInput: (v) => { state.lightTheta = v; draw(); },
  });
  ui.addSlider({
    label: "光源 φ (方位角)", min: -Math.PI, max: Math.PI, step: 0.01, value: state.lightPhi,
    format: (v) => `${(v * 180 / Math.PI).toFixed(0)}°`,
    onInput: (v) => { state.lightPhi = v; draw(); },
  });
  ui.addToggle({
    label: "影を計算", checked: state.showShadows,
    onChange: (v) => { state.showShadows = v; draw(); },
  });
  ui.addButton({
    label: "レイを消す",
    onClick: () => { state.highlightedRay = null; draw(); },
  });
  ui.addButton({
    label: "カメラリセット",
    onClick: () => { state.yaw = 0; state.pitch = -0.1; draw(); },
  });

  function cameraBasis() {
    const cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
    const cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
    // forward
    const fwd = [sy * cp, sp, -cy * cp];
    // right
    const right = [cy, 0, sy];
    // up (right × fwd)
    const up = cross(right, fwd);
    return { fwd, right, up };
  }

  function cameraOrigin() {
    return [0, 0.3, 5.0];
  }

  function rayFor(u, v) {
    const origin = cameraOrigin();
    const { fwd, right, up } = cameraBasis();
    const ndcX = (u - 0.5) * 1.6;
    const ndcY = (0.5 - v) * 0.9;
    const dir = normalize([
      fwd[0] + right[0] * ndcX + up[0] * ndcY,
      fwd[1] + right[1] * ndcX + up[1] * ndcY,
      fwd[2] + right[2] * ndcX + up[2] * ndcY,
    ]);
    return { origin, dir };
  }

  function lightDir() {
    const { lightTheta: t, lightPhi: p } = state;
    return normalize([Math.sin(t) * Math.cos(p), Math.cos(t), Math.sin(t) * Math.sin(p)]);
  }

  function intersectScene(origin, dir, ignoreIdx) {
    let best = { t: Infinity };
    for (let i = 0; i < SPHERES.length; i++) {
      if (i === ignoreIdx) continue;
      const s = SPHERES[i];
      const oc = sub(origin, s.c);
      const b = 2 * dot(oc, dir);
      const c = dot(oc, oc) - s.r * s.r;
      const disc = b * b - 4 * c;
      if (disc < 0) continue;
      const sq = Math.sqrt(disc);
      const t1 = (-b - sq) / 2;
      if (t1 > 1e-3 && t1 < best.t) {
        const hit = add(origin, scale(dir, t1));
        best = { t: t1, type: "sphere", idx: i, hit, normal: normalize(sub(hit, s.c)), color: s.col };
      }
    }
    // plane y = PLANE_Y
    if (Math.abs(dir[1]) > 1e-4) {
      const tp = (PLANE_Y - origin[1]) / dir[1];
      if (tp > 1e-3 && tp < best.t) {
        const hit = add(origin, scale(dir, tp));
        // checkered floor
        const chk = (Math.floor(hit[0] * 1.5) + Math.floor(hit[2] * 1.5)) & 1;
        const col = chk ? [0.78, 0.78, 0.82] : [0.42, 0.42, 0.48];
        best = { t: tp, type: "plane", hit, normal: [0, 1, 0], color: col };
      }
    }
    return best.t === Infinity ? null : best;
  }

  function shade(hit) {
    const L = lightDir();
    let diff = Math.max(0, dot(hit.normal, L));
    if (state.showShadows && diff > 0) {
      const shadowOrigin = add(hit.hit, scale(hit.normal, 1e-3));
      const shadow = intersectScene(shadowOrigin, L, hit.type === "sphere" ? hit.idx : -1);
      if (shadow) diff *= 0.15;
    }
    const ambient = 0.18;
    const k = ambient + diff * 0.82;
    return [
      Math.min(1, hit.color[0] * k),
      Math.min(1, hit.color[1] * k),
      Math.min(1, hit.color[2] * k),
    ];
  }

  function draw() {
    // 低解像度バッファへ描画 → 画面全体に拡大
    const img = g.createImageData(RENDER_W, RENDER_H);
    for (let py = 0; py < RENDER_H; py++) {
      for (let px = 0; px < RENDER_W; px++) {
        const u = (px + 0.5) / RENDER_W;
        const v = (py + 0.5) / RENDER_H;
        const { origin, dir } = rayFor(u, v);
        const hit = intersectScene(origin, dir, -1);
        const off = (py * RENDER_W + px) * 4;
        if (hit) {
          const c = shade(hit);
          img.data[off    ] = c[0] * 255 | 0;
          img.data[off + 1] = c[1] * 255 | 0;
          img.data[off + 2] = c[2] * 255 | 0;
          img.data[off + 3] = 255;
        } else {
          // sky gradient
          const t = v;
          img.data[off    ] = (50 + (180 - 50) * t) | 0;
          img.data[off + 1] = (80 + (200 - 80) * t) | 0;
          img.data[off + 2] = (140 + (240 - 140) * t) | 0;
          img.data[off + 3] = 255;
        }
      }
    }
    // Canvas は nearest 拡大
    const off = document.createElement("canvas");
    off.width = RENDER_W; off.height = RENDER_H;
    off.getContext("2d").putImageData(img, 0, 0);
    g.imageSmoothingEnabled = false;
    g.clearRect(0, 0, W, H);
    g.drawImage(off, 0, 0, W, H);

    // レイ軌跡オーバーレイ
    if (state.highlightedRay) {
      const { x: u, y: v } = state.highlightedRay;
      const { origin, dir } = rayFor(u, v);
      const hit = intersectScene(origin, dir, -1);
      // 擬似 3D: 画面中央から該当ピクセルへ線を引き、衝突点を示す
      g.strokeStyle = "#ffd166";
      g.lineWidth = 2;
      g.beginPath();
      g.moveTo(u * W, v * H);
      g.lineTo(W / 2, H * 0.95); // カメラ近似位置
      g.stroke();
      g.fillStyle = "#ffd166";
      g.beginPath();
      g.arc(u * W, v * H, 5, 0, Math.PI * 2);
      g.fill();
      g.strokeStyle = "#0b0f14";
      g.stroke();

      if (hit) {
        setStatus(
          `レイ → ${hit.type === "sphere" ? `sphere #${hit.idx}` : "floor"} / ` +
          `t=${hit.t.toFixed(2)} / normal=(${hit.normal.map((n) => n.toFixed(2)).join(", ")})`
        );
      } else {
        setStatus("レイ → 空 (背景色)");
      }
    } else {
      setStatus(
        "ドラッグでカメラ回転 / クリックでピクセルを選択してレイ情報を確認 / " +
        `yaw=${(state.yaw * 180 / Math.PI).toFixed(0)}° pitch=${(state.pitch * 180 / Math.PI).toFixed(0)}°`
      );
    }
  }

  draw();
}

// ---- vec3 utils ------------------------------------------------------------
function add(a, b) { return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]; }
function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
function scale(a, s) { return [a[0] * s, a[1] * s, a[2] * s]; }
function dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
function cross(a, b) {
  return [
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0],
  ];
}
function normalize(a) {
  const L = Math.sqrt(dot(a, a)) || 1;
  return [a[0] / L, a[1] / L, a[2] / L];
}
