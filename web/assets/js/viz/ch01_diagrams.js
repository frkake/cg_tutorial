/*
 * ch01_diagrams — 第01章 追加図解 (8件)
 * #1 内積と角度  #2 外積と右手の法則  #3 面法線計算
 * #4 同次座標 w=1/0  #5 変換合成の順序  #6 ジンバルロック
 * #7 SLERP補間  #8 軸-角度表現
 *
 * data-viz-mode で個別モード指定可能. 未指定ならボタン切替の従来動作.
 */

/* ── 共通ヘルパ ─────────────────────────────────── */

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

/* ── 個別描画関数 ───────────────────────────────── */

function drawDotProduct(g, W, H, state, setStatus) {
  const cx = W * 0.35, cy = H * 0.55, len = 120;
  const ax = Math.cos(0) * len, ay = -Math.sin(0) * len;
  const bx = Math.cos(state.angle) * len, by = -Math.sin(state.angle) * len;
  const dotVal = Math.cos(state.angle);

  drawArrow(g, cx, cy, cx + ax, cy + ay, "#ff6b6b", 2.5);
  drawArrow(g, cx, cy, cx + bx, cy + by, "#74c0fc", 2.5);

  g.strokeStyle = "#ffd166"; g.lineWidth = 1.5;
  g.beginPath(); g.arc(cx, cy, 30, -state.angle, 0); g.stroke();

  g.fillStyle = "#e6edf3"; g.font = "bold 13px sans-serif";
  g.fillText("a", cx + ax + 8, cy + ay); g.fillText("b", cx + bx + 8, cy + by);
  g.fillStyle = "#ffd166"; g.font = "13px sans-serif";
  g.fillText(`θ = ${(state.angle * 180 / Math.PI).toFixed(0)}°`, cx + 35, cy - 10);

  const px = W * 0.65, py = 40;
  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
  g.fillText("内積 (Dot Product)", px, py);
  g.font = "13px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText(`a · b = |a||b| cos θ`, px, py + 25);
  g.fillText(`= 1 × 1 × cos(${(state.angle * 180 / Math.PI).toFixed(0)}°)`, px, py + 45);
  g.fillStyle = dotVal > 0 ? "#51cf66" : dotVal < -0.01 ? "#ff6b6b" : "#ffd166";
  g.font = "bold 16px monospace";
  g.fillText(`= ${dotVal.toFixed(4)}`, px, py + 70);

  g.font = "12px sans-serif"; g.fillStyle = "#9aa4b2";
  const meaning = dotVal > 0.01 ? "鋭角 → 同じ方向寄り" :
                  dotVal < -0.01 ? "鈍角 → 反対方向寄り" : "直交 (90°)";
  g.fillText(meaning, px, py + 95);

  const gx = px, gy = py + 120, gw = 200, gh = 100;
  g.strokeStyle = "#333"; g.lineWidth = 0.5;
  g.strokeRect(gx, gy, gw, gh);
  g.strokeStyle = "rgba(154,164,178,0.3)"; g.beginPath();
  g.moveTo(gx, gy + gh / 2); g.lineTo(gx + gw, gy + gh / 2); g.stroke();
  g.strokeStyle = "#51cf66"; g.lineWidth = 1.5; g.beginPath();
  for (let i = 0; i <= gw; i++) {
    const t = i / gw * Math.PI * 2, v = Math.cos(t);
    const px2 = gx + i, py2 = gy + gh / 2 - v * gh / 2;
    i === 0 ? g.moveTo(px2, py2) : g.lineTo(px2, py2);
  } g.stroke();
  const mx = gx + (state.angle / (Math.PI * 2)) * gw, my = gy + gh / 2 - dotVal * gh / 2;
  g.fillStyle = "#ffd166"; g.beginPath(); g.arc(mx, my, 5, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
  g.fillText("0°", gx, gy + gh + 12); g.fillText("180°", gx + gw / 2 - 10, gy + gh + 12); g.fillText("360°", gx + gw - 15, gy + gh + 12);
  setStatus(`内積: a·b = cos(${(state.angle * 180 / Math.PI).toFixed(0)}°) = ${dotVal.toFixed(4)}`);
}

function drawCrossProduct(g, W, H, state, setStatus) {
  const cx = W * 0.4, cy = H * 0.5;
  const a = [Math.cos(0.3), Math.sin(0.3), 0], b = [Math.cos(state.angle), Math.sin(state.angle), 0.3];
  const cross = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const s = 100;

  const proj = (v) => [cx + v[0] * s - v[2] * s * 0.3, cy - v[1] * s + v[2] * s * 0.2];
  const pa = proj(a), pb = proj(b), pc = proj(cross);

  drawArrow(g, cx, cy, pa[0], pa[1], "#ff6b6b", 2.5);
  drawArrow(g, cx, cy, pb[0], pb[1], "#74c0fc", 2.5);
  drawArrow(g, cx, cy, pc[0], pc[1], "#51cf66", 2.5);

  g.fillStyle = "rgba(255,209,102,0.1)"; g.beginPath();
  g.moveTo(cx, cy); g.lineTo(pa[0], pa[1]);
  g.lineTo(pa[0] + (pb[0] - cx), pa[1] + (pb[1] - cy)); g.lineTo(pb[0], pb[1]);
  g.closePath(); g.fill();

  g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
  g.fillText("a", pa[0] + 5, pa[1] - 5); g.fillText("b", pb[0] + 5, pb[1] - 5);
  g.fillStyle = "#51cf66"; g.fillText("a × b", pc[0] + 5, pc[1] - 5);

  const mag = Math.sqrt(cross[0] ** 2 + cross[1] ** 2 + cross[2] ** 2);
  const px = W * 0.7; g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
  g.fillText("外積 (Cross Product)", px, 40);
  g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText(`|a × b| = ${mag.toFixed(3)}`, px, 65);
  g.fillText("= |a||b| sin θ", px, 85);
  g.fillText("方向: 右��の法則", px, 110);
  g.fillText("a, b に垂直", px, 130);
  g.fillStyle = "#51cf66"; g.fillText(`= (${cross[0].toFixed(2)}, ${cross[1].toFixed(2)}, ${cross[2].toFixed(2)})`, px, 155);
  setStatus(`外積: |a×b| = ${mag.toFixed(3)} / 結果ベクトルは a, b の両方に垂直 (右手の法則)`);
}

function drawFaceNormal(g, W, H, state, setStatus) {
  const cx = W * 0.35, cy = H * 0.5;
  const verts = [[0, 0], [1.5, 0.2], [0.7, 1.2]];
  const s = 120; const off = [cx - 80, cy + 40];
  const pts = verts.map(v => [off[0] + v[0] * s, off[1] - v[1] * s]);

  g.fillStyle = "rgba(116,192,252,0.15)"; g.beginPath();
  pts.forEach((p, i) => i === 0 ? g.moveTo(p[0], p[1]) : g.lineTo(p[0], p[1]));
  g.closePath(); g.fill(); g.strokeStyle = "#74c0fc"; g.lineWidth = 1.5; g.stroke();

  const e1 = [verts[1][0] - verts[0][0], verts[1][1] - verts[0][1]];
  const e2 = [verts[2][0] - verts[0][0], verts[2][1] - verts[0][1]];
  drawArrow(g, pts[0][0], pts[0][1], pts[1][0], pts[1][1], "#ef476f", 1.5);
  drawArrow(g, pts[0][0], pts[0][1], pts[2][0], pts[2][1], "#06d6a0", 1.5);

  const nz = e1[0] * e2[1] - e1[1] * e2[0];
  const centroid = [(pts[0][0] + pts[1][0] + pts[2][0]) / 3, (pts[0][1] + pts[1][1] + pts[2][1]) / 3];
  const nDir = nz > 0 ? -1 : 1;
  drawArrow(g, centroid[0], centroid[1], centroid[0], centroid[1] + nDir * 60, "#ffd166", 2.5);

  g.fillStyle = "#ef476f"; g.font = "bold 12px sans-serif"; g.fillText("E₁", pts[0][0] + (pts[1][0] - pts[0][0]) * 0.5 - 15, pts[0][1] + (pts[1][1] - pts[0][1]) * 0.5 - 8);
  g.fillStyle = "#06d6a0"; g.fillText("E₂", pts[0][0] + (pts[2][0] - pts[0][0]) * 0.5 - 20, pts[0][1] + (pts[2][1] - pts[0][1]) * 0.5);
  g.fillStyle = "#ffd166"; g.fillText("n = E₁×E₂", centroid[0] + 8, centroid[1] - 35);

  for (let i = 0; i < 3; i++) { g.fillStyle = ["#ff6b6b", "#51cf66", "#74c0fc"][i]; g.beginPath(); g.arc(pts[i][0], pts[i][1], 5, 0, Math.PI * 2); g.fill(); g.fillStyle = "#e6edf3"; g.font = "11px sans-serif"; g.fillText(["A", "B", "C"][i], pts[i][0] + 8, pts[i][1] + 4); }

  const px = W * 0.6; g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("面法線の計��", px, 40);
  g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText("E₁ = B - A", px, 65); g.fillText("E₂ = C - A", px, 85);
  g.fillText("n = E₁ × E₂", px, 110); g.fillText("n̂ = n / |n|  (正規化)", px, 135);
  g.fillText(`|E₁×E₂| の z = ${nz.toFixed(2)}`, px, 165);
  setStatus("面法線: n = E₁ × E₂ で三角形の表裏を決定");
}

function drawHomogeneous(g, W, H, state, setStatus) {
  const cx = W * 0.5, cy = H * 0.4;
  const tx = 80, ty = 0;

  const pointBefore = [50, 0]; const pointAfter = [50 + tx, ty];
  const dirBefore = [50, 0]; const dirAfter = [50, 0];

  const s = 2;
  const bx = cx - 200, by = cy;

  g.fillStyle = "#e6edf3"; g.font = "bold 13px sans-serif"; g.fillText("点 (w = 1): 平行移動の影響を受ける", bx, 50);
  g.fillStyle = "#74c0fc"; g.beginPath(); g.arc(bx + pointBefore[0] * s, by, 8, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#e6edf3"; g.font = "11px sans-serif"; g.fillText("(x,y,z,1)", bx + pointBefore[0] * s - 15, by - 15);
  drawArrow(g, bx + pointBefore[0] * s + 15, by, bx + pointAfter[0] * s - 15, by, "#ffd166", 2);
  g.fillStyle = "#ffd166"; g.font = "10px sans-serif"; g.fillText("+T", bx + (pointBefore[0] + pointAfter[0]) * s / 2 - 5, by - 10);
  g.fillStyle = "#51cf66"; g.beginPath(); g.arc(bx + pointAfter[0] * s, by, 8, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#e6edf3"; g.fillText("(x+tx,y+ty,z+tz,1)", bx + pointAfter[0] * s - 25, by - 15);

  const by2 = by + 120;
  g.fillStyle = "#e6edf3"; g.font = "bold 13px sans-serif"; g.fillText("方向 (w = 0): ��行移動の影響を受けない", bx, by2 - 50);
  drawArrow(g, bx + 20, by2, bx + 20 + dirBefore[0] * s, by2, "#74c0fc", 2.5);
  g.fillStyle = "#e6edf3"; g.font = "11px sans-serif"; g.fillText("(dx,dy,dz,0)", bx + 20 + dirBefore[0] * s + 5, by2 - 8);
  drawArrow(g, bx + 20 + 180, by2, bx + 20 + 180 + dirAfter[0] * s, by2, "#51cf66", 2.5);
  g.fillStyle = "#ffd166"; g.font = "10px sans-serif"; g.fillText("+T → 変化なし!", bx + 20 + dirBefore[0] * s + 30, by2 - 8);

  const mx = W * 0.6, my = 180;
  g.fillStyle = "#e6edf3"; g.font = "bold 13px sans-serif"; g.fillText("4×4 平行移動行列", mx, my);
  g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText("⎡1 0 0 tx⎤", mx, my + 25); g.fillText("⎢0 1 0 ty⎥", mx, my + 42);
  g.fillText("⎢0 0 1 tz⎥", mx, my + 59); g.fillText("⎣0 0 0  1⎦", mx, my + 76);
  g.fillStyle = "#ffd166"; g.font = "11px sans-serif";
  g.fillText("w=1 → tx が足される", mx, my + 100); g.fillText("w=0 → tx×0 = 0 (不変)", mx, my + 118);
  setStatus("同次座標: w=1 の点は平行���動の影響を受けるが、w=0 の方向ベクトルは不変");
}

function drawTransformOrder(g, W, H, state, setStatus) {
  const s = 60;
  function applyTRS(p) {
    let [x, y] = p; x *= 1.5; y *= 0.5;
    const c = Math.cos(0.5), sn = Math.sin(0.5); const rx = x * c - y * sn, ry = x * sn + y * c;
    return [rx + 1.5, ry + 0.5];
  }
  function applySRT(p) {
    let [x, y] = p; x += 1.5; y += 0.5;
    const c = Math.cos(0.5), sn = Math.sin(0.5); const rx = x * c - y * sn, ry = x * sn + y * c;
    return [rx * 1.5, ry * 0.5];
  }

  const cube = [[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]];
  function drawQuad(pts, ox, oy, color, label) {
    g.strokeStyle = color; g.lineWidth = 2; g.beginPath();
    pts.forEach((p, i) => { const px = ox + p[0] * s, py = oy - p[1] * s; i === 0 ? g.moveTo(px, py) : g.lineTo(px, py); });
    g.closePath(); g.stroke();
    g.fillStyle = color + "66"; g.fill();
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif"; g.textAlign = "center";
    g.fillText(label, ox, oy + s + 25); g.textAlign = "start";
  }

  const oy = H * 0.45;
  drawQuad(cube, 100, oy, "#9aa4b2", "元の四角形");
  drawQuad(cube.map(applyTRS), W * 0.38, oy, "#51cf66", "S → R → T (正しい順)");
  drawQuad(cube.map(applySRT), W * 0.7, oy, "#ff6b6b", "T → R → S (逆順)");

  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("変換合成の順序依存性", 20, 30);
  g.font = "12px sans-serif"; g.fillStyle = "#9aa4b2";
  g.fillText("行列の積は非可換: M₁·M₂ ≠ M₂·M₁", 20, H - 20);
  g.fillText("正しい順序: p' = T · R · S · p  (右から適用: まず Scale, 次に Rotate, 最後に Translate)", 20, H - 40);
  setStatus("変換順序: S→R→T と T→R→S で結果が異なる / 行列の積は非可換");
}

function drawGimbalLock(g, W, H, state, setStatus) {
  const cx = W * 0.35, cy = H * 0.5, r = 100;
  const pitch = state.angle;

  const rings = [
    { color: "#ff6b6b", label: "Yaw (Y)", rx: r, ry: r * 0.3 },
    { color: "#51cf66", label: "Pitch (X)", rx: r * 0.8, ry: r * 0.8 * 0.3 },
    { color: "#74c0fc", label: "Roll (Z)", rx: r * 0.6, ry: r * 0.6 * 0.3 },
  ];

  const isPitchLocked = Math.abs(pitch - Math.PI / 2) < 0.15;

  for (let i = 0; i < 3; i++) {
    const ri = rings[i];
    const tilt = i === 1 ? pitch : (i === 2 ? pitch : 0);
    const ey = ri.ry * Math.cos(tilt);
    g.strokeStyle = ri.color; g.lineWidth = 2.5;
    g.beginPath(); g.ellipse(cx, cy, ri.rx, Math.max(3, Math.abs(ey)), 0, 0, Math.PI * 2); g.stroke();
    g.fillStyle = ri.color; g.font = "11px sans-serif";
    g.fillText(ri.label, cx + ri.rx + 5, cy - 5 + i * 16);
  }

  if (isPitchLocked) {
    g.fillStyle = "#ff6b6b"; g.font = "bold 16px sans-serif"; g.textAlign = "center";
    g.fillText("⚠ ジンバルロック!", cx, cy + r + 30);
    g.font = "12px sans-serif"; g.fillText("Yaw と Roll が同一軸上に!", cx, cy + r + 50);
    g.textAlign = "start";
  }

  const px = W * 0.6;
  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("ジンバルロッ���", px, 40);
  g.font = "12px sans-serif"; g.fillStyle = "#9aa4b2";
  g.fillText(`Pitch = ${(pitch * 180 / Math.PI).toFixed(0)}°`, px, 65);
  g.fillText("Pitch = ±90° のとき:", px, 90);
  g.fillText("→ Yaw と Roll が同じ軸で回転", px, 110);
  g.fillText("→ 自由度が 3→2 に減少", px, 130);
  g.fillText("→ クォータニオンなら回避可能", px, 155);
  setStatus(`ジンバルロッ���: Pitch=${(pitch * 180 / Math.PI).toFixed(0)}° / 90°付近でYawとRollが縮退`);
}

function drawSlerp(g, W, H, state, setStatus) {
  const t = state.t;
  const cx = W * 0.5, cy = H * 0.55, r = 120;

  const a1 = 0.2, a2 = state.angle;
  const lerped = a1 + (a2 - a1) * t;
  const omega = Math.abs(a2 - a1);
  const slerped = omega > 0.01 ? (Math.sin((1 - t) * omega) / Math.sin(omega)) * a1 + (Math.sin(t * omega) / Math.sin(omega)) * a2 : lerped;

  g.strokeStyle = "rgba(154,164,178,0.3)"; g.lineWidth = 1;
  g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.stroke();

  const draw_pt = (angle, color, label) => {
    const px = cx + Math.cos(angle) * r, py = cy - Math.sin(angle) * r;
    g.fillStyle = color; g.beginPath(); g.arc(px, py, 6, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#e6edf3"; g.font = "11px sans-serif"; g.fillText(label, px + 10, py);
  };

  draw_pt(a1, "#74c0fc", "q₀ (start)");
  draw_pt(a2, "#ff6b6b", "q₁ (end)");

  const lx = cx + Math.cos(lerped) * r, ly = cy - Math.sin(lerped) * r;
  g.fillStyle = "#ffd166"; g.beginPath(); g.arc(lx, ly, 5, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#ffd166"; g.font = "10px sans-serif"; g.fillText("lerp", lx + 8, ly - 5);

  const sx = cx + Math.cos(slerped) * r, sy = cy - Math.sin(slerped) * r;
  g.fillStyle = "#51cf66"; g.beginPath(); g.arc(sx, sy, 5, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#51cf66"; g.fillText("slerp", sx + 8, sy + 12);

  g.strokeStyle = "#51cf66"; g.lineWidth = 2; g.beginPath();
  g.arc(cx, cy, r, -a1, -a2, a2 < a1); g.stroke();

  const l0x = cx + Math.cos(a1) * r, l0y = cy - Math.sin(a1) * r;
  const l1x = cx + Math.cos(a2) * r, l1y = cy - Math.sin(a2) * r;
  g.strokeStyle = "#ffd166"; g.lineWidth = 1.5; g.setLineDash([4, 4]);
  g.beginPath(); g.moveTo(l0x, l0y); g.lineTo(l1x, l1y); g.stroke(); g.setLineDash([]);

  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("SLERP vs Lerp", 20, 30);
  g.font = "12px sans-serif"; g.fillStyle = "#9aa4b2";
  g.fillText(`t = ${t.toFixed(2)}`, 20, 55);
  g.fillText("緑: SLERP (大円上、等速)", 20, H - 40);
  g.fillText("黄: Lerp (���線、不等速)", 20, H - 20);
  setStatus(`SLERP: t=${t.toFixed(2)} / 大円上の等速補間 vs 線形補間の直線パス`);
}

function drawAxisAngle(g, W, H, state, setStatus) {
  const cx = W * 0.4, cy = H * 0.5, s = 100;
  const axisAngle = state.angle;
  const axis = [0, 1, 0.3]; const len = Math.sqrt(axis[0] ** 2 + axis[1] ** 2 + axis[2] ** 2);
  const na = axis.map(v => v / len);

  const proj = v => [cx + v[0] * s - v[2] * s * 0.3, cy - v[1] * s + v[2] * s * 0.15];
  const pa = proj(na);
  drawArrow(g, cx, cy, pa[0], pa[1], "#ffd166", 2.5);
  g.fillStyle = "#ffd166"; g.font = "11px sans-serif"; g.fillText("回転軸 k̂", pa[0] + 8, pa[1] - 5);

  g.strokeStyle = "#74c0fc"; g.lineWidth = 2;
  g.beginPath(); g.arc(cx, cy, 50, -0.3, -0.3 - axisAngle, axisAngle > 0); g.stroke();
  g.fillStyle = "#74c0fc"; g.font = "11px sans-serif"; g.fillText(`θ=${(axisAngle * 180 / Math.PI).toFixed(0)}°`, cx + 55, cy - 20);

  const pt = [1, 0, 0];
  const c = Math.cos(axisAngle), sn = Math.sin(axisAngle);
  const dotKP = na[0] * pt[0] + na[1] * pt[1] + na[2] * pt[2];
  const rotated = [
    pt[0] * c + (na[1] * pt[2] - na[2] * pt[1]) * sn + na[0] * dotKP * (1 - c),
    pt[1] * c + (na[2] * pt[0] - na[0] * pt[2]) * sn + na[1] * dotKP * (1 - c),
    pt[2] * c + (na[0] * pt[1] - na[1] * pt[0]) * sn + na[2] * dotKP * (1 - c),
  ];
  const pp = proj(pt), pr = proj(rotated);
  g.fillStyle = "#ff6b6b"; g.beginPath(); g.arc(pp[0], pp[1], 5, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#51cf66"; g.beginPath(); g.arc(pr[0], pr[1], 5, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#ff6b6b"; g.font = "10px sans-serif"; g.fillText("p", pp[0] + 8, pp[1]);
  g.fillStyle = "#51cf66"; g.fillText("p'", pr[0] + 8, pr[1]);

  const px = W * 0.65;
  g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("軸-角度表現", px, 40);
  g.font = "12px monospace"; g.fillStyle = "#9aa4b2";
  g.fillText("p' = p·cosθ", px, 70);
  g.fillText("   + (k̂×p)·sinθ", px, 90);
  g.fillText("   + k̂(k̂·p)(1-cosθ)", px, 110);
  g.fillText("(Rodrigues の公式)", px, 135);
  g.fillText(`q = (cos(θ/2), k̂·sin(θ/2))`, px, 165);
  g.fillText("→ クォータニオンへ変換可能", px, 185);
  setStatus(`軸-角度: 軸k̂の周りにθ=${(axisAngle * 180 / Math.PI).toFixed(0)}°回転 / Rodrigues公式`);
}

/* ── モード設定 ──────────────────────────────────── */

const MODE_CONFIG = {
  dot_product: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "角度 θ", min: 0, max: Math.PI * 2, step: 0.01, value: state.angle,
        format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle = v; draw(); }
      });
    },
    draw: drawDotProduct,
  },
  cross_product: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "角度 θ", min: 0, max: Math.PI * 2, step: 0.01, value: state.angle,
        format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle = v; draw(); }
      });
    },
    draw: drawCrossProduct,
  },
  face_normal: {
    controls: () => {},
    draw: drawFaceNormal,
  },
  homogeneous: {
    controls: () => {},
    draw: drawHomogeneous,
  },
  transform_order: {
    controls: () => {},
    draw: drawTransformOrder,
  },
  gimbal_lock: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "Pitch 角", min: 0, max: Math.PI, step: 0.01, value: state.angle,
        format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle = v; draw(); }
      });
    },
    draw: drawGimbalLock,
  },
  slerp: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "補間 t", min: 0, max: 1, step: 0.01, value: state.t,
        format: v => v.toFixed(2),
        onInput: v => { state.t = v; draw(); }
      });
      ui.addSlider({ label: "目標角度 θ", min: 0, max: Math.PI * 2, step: 0.01, value: state.angle,
        format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle = v; draw(); }
      });
    },
    draw: drawSlerp,
  },
  axis_angle: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "回転角 θ", min: 0, max: Math.PI * 2, step: 0.01, value: state.angle,
        format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle = v; draw(); }
      });
    },
    draw: drawAxisAngle,
  },
};

const MODE_KEYS = Object.keys(MODE_CONFIG);
const MODE_LABELS = ["内積と角度", "外積", "面法線", "同次座標", "変換順序", "ジンバル��ック", "SLERP", "軸-角度"];

/* ── mount ─────��─────────────────────────────────── */

export default async function mount(ctx) {
  const { canvas, ui, setStatus, vizMode } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const state = { angle: 0.8, angle2: 0.4, t: 0.5, rotY: 0.6 };

  if (vizMode && MODE_CONFIG[vizMode]) {
    // 単一モード: インライン配置用
    const cfg = MODE_CONFIG[vizMode];
    const draw = () => { g.fillStyle = "#0b0f14"; g.fillRect(0, 0, W, H); cfg.draw(g, W, H, state, setStatus); };
    cfg.controls(ui, state, draw);
    draw();
  } else {
    // 従来動作: ボタン切替
    let mode = 0;
    const draw = () => {
      g.fillStyle = "#0b0f14"; g.fillRect(0, 0, W, H);
      MODE_CONFIG[MODE_KEYS[mode]].draw(g, W, H, state, setStatus);
    };
    for (let i = 0; i < MODE_LABELS.length; i++) {
      ui.addButton({ label: MODE_LABELS[i], onClick: () => { mode = i; draw(); } });
    }
    ui.addSlider({ label: "パラメータ", min: 0, max: Math.PI * 2, step: 0.01, value: state.angle,
      format: v => `${(v * 180 / Math.PI).toFixed(0)}°`,
      onInput: v => { state.angle = v; draw(); }
    });
    ui.addSlider({ label: "パラメータ2", min: 0, max: 1, step: 0.01, value: state.t,
      format: v => v.toFixed(2),
      onInput: v => { state.t = v; draw(); }
    });
    draw();
  }
}
