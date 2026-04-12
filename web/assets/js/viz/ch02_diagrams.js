/*
 * ch02_diagrams — 第02章 カメラ 追加図解 (7件)
 * #1 ピンホールカメラ  #2 座標パイプライン  #3 ビュー行列
 * #4 視錐台  #5 NDC→ピクセル  #6 ガンマ補正  #7 アスペクト比
 *
 * MODE_CONFIG pattern: each mode is independently mountable via data-viz-mode.
 */

/* ── shared helper ─────────────────────── */
function drawArrow(g, x1, y1, x2, y2, color, lw) {
  g.strokeStyle = color; g.lineWidth = lw || 2;
  g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
  const a = Math.atan2(y2 - y1, x2 - x1), hl = 10;
  g.fillStyle = color; g.beginPath();
  g.moveTo(x2, y2);
  g.lineTo(x2 - hl * Math.cos(a - 0.4), y2 - hl * Math.sin(a - 0.4));
  g.lineTo(x2 - hl * Math.cos(a + 0.4), y2 - hl * Math.sin(a + 0.4));
  g.fill();
}

/* ── #1 ピンホールカメラ ─────────────────────── */
function drawPinhole(g, W, H, state, setStatus) {
  const f = state.focalLen;
  const apX = W * 0.5, apY = H * 0.5;
  const objX = apX - f - 60, objTopY = apY - 70, objBotY = apY + 30;
  g.strokeStyle = "#74c0fc"; g.lineWidth = 3;
  g.beginPath(); g.moveTo(objX, objTopY); g.lineTo(objX, objBotY); g.stroke();
  g.fillStyle = "#74c0fc"; g.beginPath();
  g.moveTo(objX, objTopY); g.lineTo(objX - 6, objTopY + 12); g.lineTo(objX + 6, objTopY + 12); g.fill();
  g.fillStyle = "#e6edf3"; g.font = "12px sans-serif"; g.fillText("物体", objX - 15, objBotY + 18);
  g.strokeStyle = "#9aa4b2"; g.lineWidth = 2;
  g.beginPath(); g.moveTo(apX, apY - 100); g.lineTo(apX, apY - 6); g.stroke();
  g.beginPath(); g.moveTo(apX, apY + 6); g.lineTo(apX, apY + 100); g.stroke();
  g.fillStyle = "#ffd166"; g.beginPath(); g.arc(apX, apY, 4, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#ffd166"; g.font = "11px sans-serif"; g.fillText("ピンホール", apX - 25, apY + 115);
  const imgX = apX + f * 0.6;
  g.strokeStyle = "#9aa4b2"; g.lineWidth = 1; g.setLineDash([4, 4]);
  g.beginPath(); g.moveTo(imgX, apY - 90); g.lineTo(imgX, apY + 90); g.stroke();
  g.setLineDash([]);
  g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif"; g.fillText("像面", imgX + 5, apY - 80);
  const rays = [
    { sy: objTopY, color: "#ef476f" },
    { sy: apY - 20, color: "#06d6a0" },
    { sy: apY + 30, color: "#118ab2" }
  ];
  for (const r of rays) {
    g.strokeStyle = r.color; g.lineWidth = 1.5;
    g.beginPath(); g.moveTo(objX, r.sy); g.lineTo(apX, apY); g.stroke();
    const dy = apY - r.sy;
    const imgY = apY + dy * 0.6;
    g.beginPath(); g.moveTo(apX, apY); g.lineTo(imgX, imgY); g.stroke();
    g.fillStyle = r.color; g.beginPath(); g.arc(imgX, imgY, 3, 0, Math.PI * 2); g.fill();
  }
  g.strokeStyle = "#ffd166"; g.lineWidth = 1;
  const annY = apY + 130;
  g.beginPath(); g.moveTo(apX, annY); g.lineTo(imgX, annY); g.stroke();
  g.beginPath(); g.moveTo(apX, annY - 5); g.lineTo(apX, annY + 5); g.stroke();
  g.beginPath(); g.moveTo(imgX, annY - 5); g.lineTo(imgX, annY + 5); g.stroke();
  g.fillStyle = "#ffd166"; g.font = "bold 12px sans-serif";
  g.fillText(`f = ${(f / 100).toFixed(2)}`, (apX + imgX) / 2 - 20, annY - 8);
  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("ピンホールカメラモデル", 15, 25);
  g.font = "12px sans-serif"; g.fillStyle = "#9aa4b2";
  g.fillText("像は上下反転する", 15, 45);
  g.fillText("焦点距離が長い → 拡大 (望遠)", 15, 65);
  setStatus(`ピンホールカメラ: f=${(f/100).toFixed(2)} / 光線は小孔を通り像面に倒立像を形成`);
}

/* ── #2 座標パイプライン ─────────────────────── */
function drawPipeline(g, W, H, state, setStatus) {
  const stages = ["World", "Camera", "Clip", "NDC", "Pixel"];
  const labels = ["ワールド座標", "カメラ座標", "クリップ座標", "NDC座標", "ピクセル座標"];
  const transforms = ["View (V)", "Proj (P)", "w除算", "Viewport"];
  const active = Math.floor(state.stageT);
  const bw = 90, bh = 40, gap = 25, startX = 30, cy = H * 0.35;
  const sampleVals = [
    "(3.0, 1.5, -5.0)",
    "(1.2, 1.5, 5.0)",
    "(0.8, 1.3, 4.8, 5.0)",
    "(0.16, 0.26, 0.96)",
    "(371, 133)"
  ];
  for (let i = 0; i < stages.length; i++) {
    const x = startX + i * (bw + gap);
    const isActive = i === active;
    g.fillStyle = isActive ? "#118ab2" : "#161b22";
    g.strokeStyle = isActive ? "#74c0fc" : "#9aa4b2";
    g.lineWidth = isActive ? 2.5 : 1;
    g.beginPath(); g.roundRect(x, cy - bh / 2, bw, bh, 6); g.fill(); g.stroke();
    g.fillStyle = isActive ? "#e6edf3" : "#9aa4b2";
    g.font = isActive ? "bold 12px sans-serif" : "12px sans-serif";
    g.textAlign = "center";
    g.fillText(stages[i], x + bw / 2, cy + 5);
    g.fillStyle = isActive ? "#74c0fc" : "#9aa4b2";
    g.font = "10px sans-serif";
    g.fillText(labels[i], x + bw / 2, cy + bh / 2 + 16);
    g.fillStyle = isActive ? "#ffd166" : "#9aa4b233";
    g.font = "10px monospace";
    g.fillText(sampleVals[i], x + bw / 2, cy - bh / 2 - 10);
    if (i < stages.length - 1) {
      const ax1 = x + bw + 2, ax2 = x + bw + gap - 2;
      drawArrow(g, ax1, cy, ax2, cy, i === active ? "#ffd166" : "#9aa4b244", 1.5);
      g.fillStyle = i === active ? "#ffd166" : "#9aa4b244";
      g.font = "9px sans-serif";
      g.fillText(transforms[i], (ax1 + ax2) / 2, cy - 12);
    }
  }
  g.textAlign = "start";
  const fy = H * 0.7;
  g.fillStyle = "#e6edf3"; g.font = "bold 13px sans-serif";
  g.fillText("パイプライン全体:", 30, fy);
  g.font = "13px monospace"; g.fillStyle = "#74c0fc";
  g.fillText("p_pixel = Viewport( Proj(V * p_world) / w )", 30, fy + 25);
  const details = [
    "ワールド空間: シーン全体の共通座標系",
    "カメラ空間: カメラを原点に、前方を-Z方向に変換",
    "クリップ空間: 透視投影行列で視錐台を直方体に変換",
    "NDC空間: w で除算して [-1,1]³ に正規化",
    "ピクセル空間: ビューポート変換で画面座標に変換"
  ];
  g.fillStyle = "#06d6a0"; g.font = "12px sans-serif";
  g.fillText(details[active], 30, fy + 55);
  setStatus(`座標パイプライン: ${stages[active]} 空間 (${labels[active]}) / スライダーでステージ切替`);
}

/* ── #3 ビュー行列 ─────────────────────── */
function drawViewMatrix(g, W, H, state, setStatus) {
  const cx = W * 0.35, cy = H * 0.5;
  const eye = [2, 1.5, 3];
  const target = [0, 0, 0];
  const up = [0, 1, 0];
  const fwd = [target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]];
  const fwdLen = Math.sqrt(fwd[0] ** 2 + fwd[1] ** 2 + fwd[2] ** 2);
  const f = fwd.map(v => v / fwdLen);
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const r = cross(f, up);
  const rLen = Math.sqrt(r[0] ** 2 + r[1] ** 2 + r[2] ** 2);
  const right = r.map(v => v / rLen);
  const u = cross(right, f);
  const proj = v => [cx + v[0] * 50 - v[2] * 25, cy - v[1] * 50 + v[2] * 15];
  const eyeP = proj(eye);
  const s = 1.2;
  const rEnd = proj([eye[0] + right[0] * s, eye[1] + right[1] * s, eye[2] + right[2] * s]);
  const uEnd = proj([eye[0] + u[0] * s, eye[1] + u[1] * s, eye[2] + u[2] * s]);
  const fEnd = proj([eye[0] + f[0] * s, eye[1] + f[1] * s, eye[2] + f[2] * s]);
  g.fillStyle = "#ffd166"; g.beginPath(); g.arc(eyeP[0], eyeP[1], 6, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#ffd166"; g.font = "11px sans-serif"; g.fillText("Eye", eyeP[0] + 10, eyeP[1] - 5);
  const tgtP = proj(target);
  g.fillStyle = "#ef476f"; g.beginPath(); g.arc(tgtP[0], tgtP[1], 5, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#ef476f"; g.font = "11px sans-serif"; g.fillText("Target", tgtP[0] + 10, tgtP[1] - 5);
  g.strokeStyle = "#9aa4b244"; g.lineWidth = 1; g.setLineDash([4, 4]);
  g.beginPath(); g.moveTo(eyeP[0], eyeP[1]); g.lineTo(tgtP[0], tgtP[1]); g.stroke();
  g.setLineDash([]);
  drawArrow(g, eyeP[0], eyeP[1], rEnd[0], rEnd[1], "#ff6b6b", 2.5);
  drawArrow(g, eyeP[0], eyeP[1], uEnd[0], uEnd[1], "#51cf66", 2.5);
  drawArrow(g, eyeP[0], eyeP[1], fEnd[0], fEnd[1], "#74c0fc", 2.5);
  g.fillStyle = "#ff6b6b"; g.font = "bold 12px sans-serif"; g.fillText("Right (R)", rEnd[0] + 5, rEnd[1]);
  g.fillStyle = "#51cf66"; g.fillText("Up (U)", uEnd[0] + 5, uEnd[1]);
  g.fillStyle = "#74c0fc"; g.fillText("Forward (F)", fEnd[0] + 5, fEnd[1]);
  const px = W * 0.6, py = 30;
  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("ビュー行列 (LookAt)", px, py);
  g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText("F = normalize(target - eye)", px, py + 28);
  g.fillText("R = normalize(F x up)", px, py + 48);
  g.fillText("U = R x F", px, py + 68);
  g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
  g.fillText("View行列:", px, py + 100);
  g.font = "11px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText("| Rx  Ry  Rz -R.eye |", px, py + 120);
  g.fillText("| Ux  Uy  Uz -U.eye |", px, py + 137);
  g.fillText("|-Fx -Fy -Fz  F.eye |", px, py + 154);
  g.fillText("|  0   0   0    1    |", px, py + 171);
  g.fillStyle = "#06d6a0"; g.font = "12px sans-serif";
  g.fillText(`Eye = (${eye.join(", ")})`, px, py + 200);
  g.fillText(`Target = (${target.join(", ")})`, px, py + 218);
  g.fillText(`Up = (${up.join(", ")})`, px, py + 236);
  setStatus("ビュー行列: Eye/Target/Up から正規直交基底 R,U,F を構築し View 行列を生成");
}

/* ── #4 視錐台 ─────────────────────── */
function drawFrustum(g, W, H, state, setStatus) {
  const fov = state.fov;
  const near = state.near, far = state.far;
  const cx = W * 0.35, cy = H * 0.5;
  const fovRad = fov * Math.PI / 180;
  const scale = 50;
  const nearD = near * scale, farD = far * scale;
  const nearH = Math.tan(fovRad / 2) * nearD;
  const farH = Math.tan(fovRad / 2) * farD;
  g.fillStyle = "#ffd166"; g.beginPath(); g.arc(cx, cy, 5, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#ffd166"; g.font = "11px sans-serif"; g.fillText("Camera", cx - 15, cy + 20);
  g.strokeStyle = "#9aa4b244"; g.lineWidth = 1; g.setLineDash([3, 3]);
  g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + farD + 20, cy - farH - 10); g.stroke();
  g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + farD + 20, cy + farH + 10); g.stroke();
  g.setLineDash([]);
  g.strokeStyle = "#06d6a0"; g.lineWidth = 2;
  g.beginPath(); g.moveTo(cx + nearD, cy - nearH); g.lineTo(cx + nearD, cy + nearH); g.stroke();
  g.fillStyle = "#06d6a0"; g.font = "10px sans-serif";
  g.fillText("Near", cx + nearD - 12, cy - nearH - 8);
  g.strokeStyle = "#ef476f"; g.lineWidth = 2;
  g.beginPath(); g.moveTo(cx + farD, cy - farH); g.lineTo(cx + farD, cy + farH); g.stroke();
  g.fillStyle = "#ef476f"; g.font = "10px sans-serif";
  g.fillText("Far", cx + farD - 8, cy - farH - 8);
  g.fillStyle = "rgba(116,192,252,0.08)";
  g.beginPath();
  g.moveTo(cx + nearD, cy - nearH); g.lineTo(cx + farD, cy - farH);
  g.lineTo(cx + farD, cy + farH); g.lineTo(cx + nearD, cy + nearH);
  g.closePath(); g.fill();
  g.strokeStyle = "#74c0fc"; g.lineWidth = 1.5;
  g.beginPath();
  g.moveTo(cx + nearD, cy - nearH); g.lineTo(cx + farD, cy - farH);
  g.moveTo(cx + nearD, cy + nearH); g.lineTo(cx + farD, cy + farH);
  g.stroke();
  g.strokeStyle = "#ffd166"; g.lineWidth = 1.5;
  const arcR = 35;
  g.beginPath();
  const topAngle = Math.atan2(-nearH, nearD);
  const botAngle = Math.atan2(nearH, nearD);
  g.arc(cx, cy, arcR, topAngle, botAngle); g.stroke();
  g.fillStyle = "#ffd166"; g.font = "11px sans-serif";
  g.fillText(`FOV=${fov.toFixed(0)}°`, cx + arcR + 5, cy + 4);
  const ppx = W * 0.65, ppy = 30;
  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("視錐台 (View Frustum)", ppx, ppy);
  g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText(`FOV    = ${fov.toFixed(1)}°`, ppx, ppy + 30);
  g.fillText(`Near   = ${near.toFixed(2)}`, ppx, ppy + 50);
  g.fillText(`Far    = ${far.toFixed(2)}`, ppx, ppy + 70);
  g.fillText(`Aspect = ${state.aspect.toFixed(2)}`, ppx, ppy + 90);
  g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
  g.fillText("透視投影行列:", ppx, ppy + 125);
  g.font = "11px monospace"; g.fillStyle = "#9aa4b2";
  const fVal = 1 / Math.tan(fovRad / 2);
  g.fillText(`f = 1/tan(FOV/2) = ${fVal.toFixed(2)}`, ppx, ppy + 145);
  g.fillText("| f/a  0    0      0    |", ppx, ppy + 170);
  g.fillText("|  0   f    0      0    |", ppx, ppy + 187);
  g.fillText("|  0   0  -(f+n)/(f-n) -1|", ppx, ppy + 204);
  g.fillText("|  0   0  -2fn/(f-n)    0|", ppx, ppy + 221);
  setStatus(`視錐台: FOV=${fov.toFixed(0)}° near=${near.toFixed(2)} far=${far.toFixed(2)} / スライダーで調整`);
}

/* ── #5 NDC→ピクセル ─────────────────────── */
function drawNDCPixel(g, W, H, state, setStatus) {
  const ndcX = 180, ndcY = 60, ndcW = 160, ndcH = 160;
  const pixX = 380, pixY = 60, pixW = 200, pixH = 150;
  g.strokeStyle = "#74c0fc"; g.lineWidth = 2;
  g.strokeRect(ndcX, ndcY, ndcW, ndcH);
  g.fillStyle = "#e6edf3"; g.font = "bold 13px sans-serif";
  g.fillText("NDC 空間", ndcX + ndcW / 2 - 30, ndcY - 10);
  g.font = "10px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText("(-1, 1)", ndcX - 38, ndcY + 10);
  g.fillText("(1, 1)", ndcX + ndcW + 5, ndcY + 10);
  g.fillText("(-1,-1)", ndcX - 38, ndcY + ndcH + 5);
  g.fillText("(1,-1)", ndcX + ndcW + 5, ndcY + ndcH + 5);
  g.strokeStyle = "#9aa4b244"; g.lineWidth = 1; g.setLineDash([3, 3]);
  g.beginPath();
  g.moveTo(ndcX + ndcW / 2, ndcY); g.lineTo(ndcX + ndcW / 2, ndcY + ndcH);
  g.moveTo(ndcX, ndcY + ndcH / 2); g.lineTo(ndcX + ndcW, ndcY + ndcH / 2);
  g.stroke(); g.setLineDash([]);
  drawArrow(g, ndcX + ndcW / 2, ndcY + ndcH / 2, ndcX + ndcW / 2, ndcY + 15, "#51cf66", 1.5);
  g.fillStyle = "#51cf66"; g.font = "10px sans-serif"; g.fillText("Y+", ndcX + ndcW / 2 + 5, ndcY + 20);
  g.strokeStyle = "#ef476f"; g.lineWidth = 2;
  g.strokeRect(pixX, pixY, pixW, pixH);
  g.fillStyle = "#e6edf3"; g.font = "bold 13px sans-serif";
  g.fillText("ピクセル空間", pixX + pixW / 2 - 40, pixY - 10);
  g.font = "10px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText("(0, 0)", pixX - 30, pixY + 10);
  g.fillText(`(${pixW}, 0)`, pixX + pixW + 5, pixY + 10);
  g.fillText(`(0, ${pixH})`, pixX - 35, pixY + pixH + 5);
  g.fillText(`(${pixW}, ${pixH})`, pixX + pixW + 5, pixY + pixH + 5);
  drawArrow(g, pixX + 15, pixY + 10, pixX + 15, pixY + pixH - 10, "#ff6b6b", 1.5);
  g.fillStyle = "#ff6b6b"; g.font = "10px sans-serif"; g.fillText("Y+", pixX + 20, pixY + pixH - 15);
  g.strokeStyle = "#9aa4b222"; g.lineWidth = 0.5;
  const gStep = 25;
  for (let x = pixX; x <= pixX + pixW; x += gStep) {
    g.beginPath(); g.moveTo(x, pixY); g.lineTo(x, pixY + pixH); g.stroke();
  }
  for (let y = pixY; y <= pixY + pixH; y += gStep) {
    g.beginPath(); g.moveTo(pixX, y); g.lineTo(pixX + pixW, y); g.stroke();
  }
  drawArrow(g, ndcX + ndcW + 15, ndcY + ndcH / 2, pixX - 15, pixY + pixH / 2, "#ffd166", 2);
  g.fillStyle = "#ffd166"; g.font = "10px sans-serif";
  g.fillText("Viewport", ndcX + ndcW + 18, ndcY + ndcH / 2 - 12);
  g.fillText("変換", ndcX + ndcW + 25, ndcY + ndcH / 2 + 15);
  const sNdcX = 0.3, sNdcY = 0.5;
  const spxNdc = [ndcX + (sNdcX + 1) / 2 * ndcW, ndcY + (1 - sNdcY) / 2 * ndcH];
  const spxPix = [pixX + (sNdcX + 1) / 2 * pixW, pixY + (1 - sNdcY) / 2 * pixH];
  g.fillStyle = "#8338ec"; g.beginPath(); g.arc(spxNdc[0], spxNdc[1], 5, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#8338ec"; g.beginPath(); g.arc(spxPix[0], spxPix[1], 5, 0, Math.PI * 2); g.fill();
  const fy = ndcY + ndcH + 40;
  g.fillStyle = "#e6edf3"; g.font = "bold 13px sans-serif"; g.fillText("ビューポート変換:", 30, fy);
  g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText("px = (ndc_x + 1) / 2 * W", 30, fy + 22);
  g.fillText("py = (1 - ndc_y) / 2 * H    ← Y軸反転!", 30, fy + 42);
  g.fillStyle = "#ff6b6b"; g.font = "bold 11px sans-serif";
  g.fillText("注意: NDC は Y-up, ピクセルは Y-down", 30, fy + 68);
  setStatus("NDC→ピクセル: [-1,1] を [0,W]x[0,H] にマップ / Y軸が反転する点に注意");
}

/* ── #6 ガンマ補正 ─────────────────────── */
function drawGamma(g, W, H, state, setStatus) {
  const gamma = state.gamma;
  const invGamma = 1.0 / gamma;
  const px = 60, py = 50, pw = 220, ph = 200;
  g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
  g.beginPath(); g.moveTo(px, py + ph); g.lineTo(px + pw, py + ph); g.stroke();
  g.beginPath(); g.moveTo(px, py + ph); g.lineTo(px, py); g.stroke();
  g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
  g.fillText("0", px - 10, py + ph + 12); g.fillText("1", px + pw - 3, py + ph + 12);
  g.fillText("1", px - 12, py + 5); g.fillText("Linear", px + pw + 5, py + ph);
  g.fillText("Encoded", px - 8, py - 8);
  g.strokeStyle = "#9aa4b244"; g.lineWidth = 1; g.setLineDash([4, 4]);
  g.beginPath(); g.moveTo(px, py + ph); g.lineTo(px + pw, py); g.stroke();
  g.setLineDash([]);
  g.strokeStyle = "#06d6a0"; g.lineWidth = 2.5; g.beginPath();
  for (let i = 0; i <= pw; i++) {
    const t = i / pw;
    const v = Math.pow(t, invGamma);
    const x = px + i, y = py + ph - v * ph;
    i === 0 ? g.moveTo(x, y) : g.lineTo(x, y);
  }
  g.stroke();
  g.strokeStyle = "#ef476f"; g.lineWidth = 2.5; g.beginPath();
  for (let i = 0; i <= pw; i++) {
    const t = i / pw;
    const v = Math.pow(t, gamma);
    const x = px + i, y = py + ph - v * ph;
    i === 0 ? g.moveTo(x, y) : g.lineTo(x, y);
  }
  g.stroke();
  const lx = px + pw + 30, ly = py + 20;
  g.fillStyle = "#06d6a0"; g.font = "12px sans-serif";
  g.fillText(`Encode: c^(1/${gamma.toFixed(1)})`, lx, ly);
  g.fillStyle = "#ef476f";
  g.fillText(`Decode: c^${gamma.toFixed(1)}`, lx, ly + 20);
  g.fillStyle = "#9aa4b2";
  g.fillText("-- Linear: c", lx, ly + 40);
  const barY = py + ph + 40, barH = 25, barW = pw;
  g.fillStyle = "#e6edf3"; g.font = "bold 11px sans-serif";
  g.fillText("Linear (物理値そのまま):", px, barY - 5);
  for (let i = 0; i < barW; i++) {
    const t = i / barW;
    const v = Math.round(t * 255);
    g.fillStyle = `rgb(${v},${v},${v})`;
    g.fillRect(px + i, barY, 1, barH);
  }
  const bar2Y = barY + barH + 20;
  g.fillStyle = "#e6edf3"; g.font = "bold 11px sans-serif";
  g.fillText(`sRGB (gamma=${gamma.toFixed(1)} 補正後):`, px, bar2Y - 5);
  for (let i = 0; i < barW; i++) {
    const t = i / barW;
    const v = Math.round(Math.pow(t, invGamma) * 255);
    g.fillStyle = `rgb(${v},${v},${v})`;
    g.fillRect(px + i, bar2Y, 1, barH);
  }
  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("ガンマ補正", lx, ly + 80);
  g.font = "12px sans-serif"; g.fillStyle = "#9aa4b2";
  g.fillText(`gamma = ${gamma.toFixed(2)}`, lx, ly + 102);
  g.fillText("sRGB: gamma ~= 2.2", lx, ly + 122);
  g.fillText("暗部の階調を多く割当て", lx, ly + 142);
  g.fillText("人の知覚に合わせた符号化", lx, ly + 162);
  setStatus(`ガンマ補正: gamma=${gamma.toFixed(2)} / 緑=エンコード 赤=デコード / スライダーで値変更`);
}

/* ── #7 アスペクト比 ─────────────────────── */
function drawAspect(g, W, H, state, setStatus) {
  const aspect = state.aspect;
  const baseFov = 60;
  const hFov = 2 * Math.atan(Math.tan(baseFov * Math.PI / 360) * aspect) * 180 / Math.PI;
  const cy = H * 0.45;
  const refAspect = 1.0;
  const refHFov = 2 * Math.atan(Math.tan(baseFov * Math.PI / 360) * refAspect) * 180 / Math.PI;

  function drawFrustumTop(cx, asp, hfov, color, label) {
    const halfAng = hfov * Math.PI / 360;
    const depth = 120;
    const halfW = Math.tan(halfAng) * depth;
    g.fillStyle = color + "15";
    g.beginPath();
    g.moveTo(cx, cy);
    g.lineTo(cx + halfW, cy - depth);
    g.lineTo(cx - halfW, cy - depth);
    g.closePath(); g.fill();
    g.strokeStyle = color; g.lineWidth = 2;
    g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + halfW, cy - depth); g.stroke();
    g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx - halfW, cy - depth); g.stroke();
    g.beginPath(); g.moveTo(cx - halfW, cy - depth); g.lineTo(cx + halfW, cy - depth); g.stroke();
    g.fillStyle = color; g.beginPath(); g.arc(cx, cy, 4, 0, Math.PI * 2); g.fill();
    g.strokeStyle = "#ffd166"; g.lineWidth = 1.5;
    const arcR = 30;
    const a1 = -Math.PI / 2 - halfAng;
    const a2 = -Math.PI / 2 + halfAng;
    g.beginPath(); g.arc(cx, cy, arcR, a1, a2); g.stroke();
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif"; g.textAlign = "center";
    g.fillText(label, cx, cy + 25);
    g.fillStyle = color; g.font = "11px sans-serif";
    g.fillText(`Aspect=${asp.toFixed(2)}`, cx, cy + 42);
    g.fillText(`H-FOV=${hfov.toFixed(1)}°`, cx, cy + 58);
    g.textAlign = "start";
  }

  drawFrustumTop(W * 0.28, refAspect, refHFov, "#74c0fc", "正方形 (1:1)");
  drawFrustumTop(W * 0.65, aspect, hFov, "#06d6a0", `現在 (${aspect.toFixed(2)}:1)`);

  const rectY = H * 0.7, rectH = 50;
  const refW1 = rectH;
  g.strokeStyle = "#74c0fc"; g.lineWidth = 2;
  g.strokeRect(W * 0.28 - refW1 / 2, rectY, refW1, rectH);
  g.fillStyle = "#74c0fc"; g.font = "10px sans-serif"; g.textAlign = "center";
  g.fillText("1:1", W * 0.28, rectY + rectH + 15); g.textAlign = "start";
  const curW = rectH * aspect;
  g.strokeStyle = "#06d6a0"; g.lineWidth = 2;
  g.strokeRect(W * 0.65 - curW / 2, rectY, curW, rectH);
  g.fillStyle = "#06d6a0"; g.font = "10px sans-serif"; g.textAlign = "center";
  g.fillText(`${aspect.toFixed(2)}:1`, W * 0.65, rectY + rectH + 15); g.textAlign = "start";
  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("アスペクト比と水平FOV", 15, 25);
  g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText(`V-FOV = ${baseFov}° (固定)`, 15, H - 30);
  g.fillText(`H-FOV = 2 * atan(tan(V-FOV/2) * aspect) = ${hFov.toFixed(1)}°`, 15, H - 10);
  setStatus(`アスペクト比: ${aspect.toFixed(2)}:1 → 水平FOV=${hFov.toFixed(1)}° (垂直FOV=${baseFov}°固定)`);
}

/* ── MODE_CONFIG ─────────────────────── */
const MODE_CONFIG = {
  pinhole_camera: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "焦点距離", min: 50, max: 400, step: 1, value: state.focalLen,
        format: v => (v / 100).toFixed(2),
        onInput: v => { state.focalLen = v; draw(); }
      });
    },
    draw: drawPinhole
  },
  coordinate_pipeline: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "ステージ", min: 0, max: 4, step: 1, value: Math.floor(state.stageT),
        format: v => ["World","Camera","Clip","NDC","Pixel"][Math.floor(v)],
        onInput: v => { state.stageT = v; draw(); }
      });
    },
    draw: drawPipeline
  },
  view_matrix: {
    controls: () => {},
    draw: drawViewMatrix
  },
  frustum: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "FOV", min: 20, max: 120, step: 1, value: state.fov,
        format: v => `${v.toFixed(0)}°`,
        onInput: v => { state.fov = v; draw(); }
      });
    },
    draw: drawFrustum
  },
  ndc_pixel: {
    controls: () => {},
    draw: drawNDCPixel
  },
  gamma_correction: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "ガンマ値", min: 1.0, max: 3.0, step: 0.01, value: state.gamma,
        format: v => v.toFixed(2),
        onInput: v => { state.gamma = v; draw(); }
      });
    },
    draw: drawGamma
  },
  aspect_ratio: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "アスペクト比", min: 0.5, max: 2.5, step: 0.01, value: state.aspect,
        format: v => `${v.toFixed(2)}:1`,
        onInput: v => { state.aspect = v; draw(); }
      });
    },
    draw: drawAspect
  }
};

/* ── mount ─────────────────────── */
export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const state = {
    focalLen: 150, fov: 60, near: 0.5, far: 5.0,
    gamma: 2.2, aspect: 16/9, stageT: 0
  };

  const vizMode = ctx.vizMode || null;

  if (vizMode && MODE_CONFIG[vizMode]) {
    const cfg = MODE_CONFIG[vizMode];
    const draw = () => {
      g.fillStyle = "#0b0f14"; g.fillRect(0, 0, W, H);
      cfg.draw(g, W, H, state, setStatus);
    };
    cfg.controls(ui, state, draw);
    draw();
  } else {
    /* backward-compat: button switching */
    const modes = [
      "ピンホールカメラ","座標パイプライン","ビュー行列","視錐台",
      "NDC→ピクセル","ガンマ補正","アスペクト比"
    ];
    const drawFns = [drawPinhole, drawPipeline, drawViewMatrix, drawFrustum, drawNDCPixel, drawGamma, drawAspect];
    let mode = 0;
    for (const m of modes) {
      ui.addButton({ label: m, onClick: () => { mode = modes.indexOf(m); draw(); }});
    }
    ui.addSlider({ label: "パラメータ1", min: 0.1, max: 5, step: 0.01, value: 1,
      format: v => v.toFixed(2),
      onInput: v => {
        if (mode === 0) { state.focalLen = v * 100; }
        else if (mode === 3) { state.fov = v * 36; }
        else if (mode === 5) { state.gamma = v * 1.1; }
        else if (mode === 6) { state.aspect = v * 0.8 + 0.5; }
        draw();
      }
    });
    ui.addSlider({ label: "パラメータ2", min: 0, max: 1, step: 0.01, value: 0.3,
      format: v => v.toFixed(2),
      onInput: v => {
        if (mode === 1) { state.stageT = v * 4.99; }
        else if (mode === 3) { state.near = v * 2; state.far = state.near + 3 + v * 5; }
        draw();
      }
    });
    function draw() {
      g.fillStyle = "#0b0f14"; g.fillRect(0, 0, W, H);
      drawFns[mode](g, W, H, state, setStatus);
    }
    draw();
  }
}
