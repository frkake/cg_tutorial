/*
 * viz:light — 第09章 ライティングと大域照明
 *
 * 上面図の 2D シーンで点光源/平行光源/面光源の減衰パターンを比較.
 * 障害物に対するシャドウレイの可視化.
 *
 * 参照: chapters/09_lighting/pytorch/lights.py
 */

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;

  const state = {
    lightType: "point",  // "point" | "directional" | "area"
    lightX: W * 0.5,
    lightY: H * 0.25,
    intensity: 1.5,
    showShadows: true,
    showRays: true,
  };

  let dragging = false;

  // 障害物（矩形）
  const obstacles = [
    { x: 180, y: 140, w: 60, h: 20 },
    { x: 400, y: 180, w: 20, h: 80 },
    { x: 280, y: 260, w: 80, h: 15 },
  ];

  // 地面サンプル点
  const FLOOR_Y = 320;
  const SAMPLE_COUNT = 80;

  // 平行光源の「光へ向かう」方向ベクトル（全点共通）
  function directionalLightDir() {
    const refX = W * 0.5;
    const refY = FLOOR_Y;
    let dx = state.lightX - refX;
    let dy = state.lightY - refY;
    const len = Math.hypot(dx, dy);
    if (len < 1e-6) return { x: 0, y: -1 };
    return { x: dx / len, y: dy / len };
  }

  function isOccluded(x1, y1, x2, y2) {
    // 線分が障害物と交差するか（簡易 2D 判定）
    for (const ob of obstacles) {
      if (lineRectIntersect(x1, y1, x2, y2, ob.x, ob.y, ob.w, ob.h)) {
        return true;
      }
    }
    return false;
  }

  function lineRectIntersect(x1, y1, x2, y2, rx, ry, rw, rh) {
    // 4辺との交差判定
    return (
      lineLineIntersect(x1,y1,x2,y2, rx,ry,rx+rw,ry) ||
      lineLineIntersect(x1,y1,x2,y2, rx+rw,ry,rx+rw,ry+rh) ||
      lineLineIntersect(x1,y1,x2,y2, rx,ry+rh,rx+rw,ry+rh) ||
      lineLineIntersect(x1,y1,x2,y2, rx,ry,rx,ry+rh)
    );
  }

  function lineLineIntersect(x1,y1,x2,y2,x3,y3,x4,y4) {
    const denom = (x1-x2)*(y3-y4) - (y1-y2)*(x3-x4);
    if (Math.abs(denom) < 1e-6) return false;
    const t = ((x1-x3)*(y3-y4) - (y1-y3)*(x3-x4)) / denom;
    const u = -((x1-x2)*(y1-y3) - (y1-y2)*(x1-x3)) / denom;
    return t > 0.01 && t < 0.99 && u > 0.01 && u < 0.99;
  }

  function computeLight(px, py) {
    const lx = state.lightX;
    const ly = state.lightY;

    switch (state.lightType) {
      case "point": {
        if (state.showShadows && isOccluded(px, py, lx, ly)) return 0;
        const dx = px - lx, dy = py - ly;
        const dist2 = dx * dx + dy * dy;
        return state.intensity / (1 + dist2 * 0.0001);
      }
      case "directional": {
        // 平行光: 全点から同一方向に遮蔽判定
        const dir = directionalLightDir();
        if (state.showShadows) {
          const farX = px + dir.x * 2000;
          const farY = py + dir.y * 2000;
          if (isOccluded(px, py, farX, farY)) return 0;
        }
        return state.intensity * 0.8;
      }
      case "area": {
        // 面光源: 複数サンプル点からの寄与平均
        const areaW = 80;
        const numSamples = 5;
        let total = 0;
        for (let i = 0; i < numSamples; i++) {
          const slx = lx - areaW / 2 + (i / (numSamples - 1)) * areaW;
          const sly = ly;
          if (state.showShadows && isOccluded(px, py, slx, sly)) continue;
          const dx = px - slx, dy = py - sly;
          const dist2 = dx * dx + dy * dy;
          total += state.intensity / (1 + dist2 * 0.0001);
        }
        return total / numSamples;
      }
    }
    return 0;
  }

  function draw() {
    g.fillStyle = "#0b0f14";
    g.fillRect(0, 0, W, H);

    // 地面の明るさ計算
    const floorBrightness = [];
    for (let i = 0; i < SAMPLE_COUNT; i++) {
      const px = (i + 0.5) / SAMPLE_COUNT * W;
      const brightness = computeLight(px, FLOOR_Y);
      floorBrightness.push(brightness);
    }

    // 最大値で正規化
    const maxB = Math.max(...floorBrightness, 0.01);

    // 光の放射を視覚化（ラジアルグラデーション）
    if (state.lightType === "point") {
      const grad = g.createRadialGradient(state.lightX, state.lightY, 0, state.lightX, state.lightY, 300);
      grad.addColorStop(0, "rgba(255,209,102,0.15)");
      grad.addColorStop(1, "rgba(255,209,102,0)");
      g.fillStyle = grad;
      g.fillRect(0, 0, W, H);
    } else if (state.lightType === "directional") {
      // 平行光線（光の方向に沿った等間隔の平行線）
      const dir = directionalLightDir();
      g.strokeStyle = "rgba(255,209,102,0.1)";
      g.lineWidth = 1;
      for (let x = 20; x < W; x += 40) {
        g.beginPath();
        g.moveTo(x, FLOOR_Y);
        g.lineTo(x + dir.x * 500, FLOOR_Y + dir.y * 500);
        g.stroke();
      }
    } else if (state.lightType === "area") {
      const areaW = 80;
      g.fillStyle = "rgba(255,209,102,0.2)";
      g.fillRect(state.lightX - areaW / 2, state.lightY - 4, areaW, 8);
    }

    // シャドウレイ表示
    if (state.showRays) {
      const dir = state.lightType === "directional" ? directionalLightDir() : null;
      const areaW = 80;
      const areaNumSamples = 5;
      for (let i = 0; i < SAMPLE_COUNT; i += 4) {
        const px = (i + 0.5) / SAMPLE_COUNT * W;
        if (dir) {
          // 平行光: 全レイが同一方向（平行）
          const targetX = px + dir.x * 500;
          const targetY = FLOOR_Y + dir.y * 500;
          const occluded = state.showShadows && isOccluded(px, FLOOR_Y, targetX, targetY);
          g.strokeStyle = occluded ? "rgba(255,107,107,0.15)" : "rgba(125,226,201,0.12)";
          g.lineWidth = 0.5;
          g.beginPath();
          g.moveTo(px, FLOOR_Y);
          g.lineTo(targetX, targetY);
          g.stroke();
        } else if (state.lightType === "area") {
          // 面光源: 各サンプル点へのレイを個別に描画
          for (let j = 0; j < areaNumSamples; j++) {
            const slx = state.lightX - areaW / 2 + (j / (areaNumSamples - 1)) * areaW;
            const sly = state.lightY;
            const occluded = state.showShadows && isOccluded(px, FLOOR_Y, slx, sly);
            g.strokeStyle = occluded ? "rgba(255,107,107,0.10)" : "rgba(125,226,201,0.08)";
            g.lineWidth = 0.5;
            g.beginPath();
            g.moveTo(px, FLOOR_Y);
            g.lineTo(slx, sly);
            g.stroke();
          }
        } else {
          // 点光源
          const occluded = state.showShadows && isOccluded(px, FLOOR_Y, state.lightX, state.lightY);
          g.strokeStyle = occluded ? "rgba(255,107,107,0.15)" : "rgba(125,226,201,0.12)";
          g.lineWidth = 0.5;
          g.beginPath();
          g.moveTo(px, FLOOR_Y);
          g.lineTo(state.lightX, state.lightY);
          g.stroke();
        }
      }
    }

    // 障害物
    g.fillStyle = "#333842";
    g.strokeStyle = "#9aa4b2";
    g.lineWidth = 1;
    for (const ob of obstacles) {
      g.fillRect(ob.x, ob.y, ob.w, ob.h);
      g.strokeRect(ob.x, ob.y, ob.w, ob.h);
    }

    // 地面の明るさ描画
    const segW = W / SAMPLE_COUNT;
    for (let i = 0; i < SAMPLE_COUNT; i++) {
      const b = floorBrightness[i] / maxB;
      const r = Math.round(40 + b * 200);
      const gc = Math.round(40 + b * 180);
      const blue = Math.round(50 + b * 120);
      g.fillStyle = `rgb(${r},${gc},${blue})`;
      g.fillRect(i * segW, FLOOR_Y, segW + 1, 30);
    }
    g.strokeStyle = "#9aa4b2";
    g.lineWidth = 0.5;
    g.strokeRect(0, FLOOR_Y, W, 30);

    // 光源マーカー
    if (state.lightType === "area") {
      g.fillStyle = "#ffd166";
      g.fillRect(state.lightX - 40, state.lightY - 3, 80, 6);
      g.fillStyle = "#e6edf3";
      g.font = "10px sans-serif";
      g.textAlign = "center";
      g.fillText("面光源", state.lightX, state.lightY - 10);
    } else {
      g.fillStyle = "#ffd166";
      g.beginPath();
      g.arc(state.lightX, state.lightY, 8, 0, Math.PI * 2);
      g.fill();
      g.fillStyle = "#e6edf3";
      g.font = "10px sans-serif";
      g.textAlign = "center";
      g.fillText(state.lightType === "point" ? "点光源" : "平行光源", state.lightX, state.lightY - 14);
    }
    g.textAlign = "start";

    // 減衰式ラベル
    g.fillStyle = "#9aa4b2";
    g.font = "11px sans-serif";
    const formulas = {
      point: "I(r) = I₀ / r² (逆二乗則)",
      directional: "I = I₀ (距離に依存しない)",
      area: "I(r) = ∫ I₀/r² dA (面上の積分)",
    };
    g.fillText(formulas[state.lightType], 10, H - 8);

    // 地面ラベル
    g.fillStyle = "#9aa4b2";
    g.font = "10px sans-serif";
    g.fillText("← 地面の明るさ →", 10, FLOOR_Y + 44);

    const dragHint = state.lightType === "directional" ? "ドラッグで方向を変更" : "光源をドラッグで移動可能";
    setStatus(
      `ライティング / ${state.lightType === "point" ? "点光源" : state.lightType === "directional" ? "平行光源" : "面光源"} / ` +
      `強度=${state.intensity.toFixed(1)} / ${dragHint}`
    );
  }

  // --- インタラクション ---
  canvas.addEventListener("pointerdown", (ev) => {
    const rect = canvas.getBoundingClientRect();
    const mx = (ev.clientX - rect.left) / rect.width * W;
    const my = (ev.clientY - rect.top) / rect.height * H;
    if (Math.hypot(mx - state.lightX, my - state.lightY) < 30) {
      dragging = true;
      canvas.setPointerCapture(ev.pointerId);
    }
  });
  canvas.addEventListener("pointermove", (ev) => {
    if (!dragging) return;
    const rect = canvas.getBoundingClientRect();
    state.lightX = (ev.clientX - rect.left) / rect.width * W;
    state.lightY = (ev.clientY - rect.top) / rect.height * H;
    draw();
  });
  canvas.addEventListener("pointerup", () => { dragging = false; });
  canvas.addEventListener("pointercancel", () => { dragging = false; });

  // --- UI ---
  ui.addButton({ label: "点光源", onClick: () => { state.lightType = "point"; draw(); } });
  ui.addButton({ label: "平行光源", onClick: () => { state.lightType = "directional"; draw(); } });
  ui.addButton({ label: "面光源", onClick: () => { state.lightType = "area"; draw(); } });
  ui.addSlider({
    label: "強度", min: 0.1, max: 5.0, step: 0.1, value: state.intensity,
    format: (v) => v.toFixed(1),
    onInput: (v) => { state.intensity = v; draw(); },
  });
  ui.addToggle({
    label: "影を計算", checked: state.showShadows,
    onChange: (v) => { state.showShadows = v; draw(); },
  });
  ui.addToggle({
    label: "レイを表示", checked: state.showRays,
    onChange: (v) => { state.showRays = v; draw(); },
  });

  draw();
}
