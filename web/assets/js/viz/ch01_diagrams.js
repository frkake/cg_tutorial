/*
 * ch01_diagrams — 第01章 インタラクティブ図解
 *
 * data-viz-mode:
 *   point_vector, dot_product, cross_product, face_normal,
 *   homogeneous, transform_order, gimbal_lock, slerp, axis_angle
 *
 * 日本語テキスト: Noto Sans JP (Google Fonts) をHTMLで読み込み済み前提.
 */

const FONT = '"Noto Sans JP", "Hiragino Sans", "Meiryo", sans-serif';
const MONO = '"Courier New", "Consolas", monospace';

/* ── helpers ──────────────────────────────────── */

function arrow(g, x1, y1, x2, y2, color, lw) {
  lw = lw || 2;
  g.strokeStyle = color; g.lineWidth = lw;
  g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
  const a = Math.atan2(y2 - y1, x2 - x1);
  const hl = Math.min(12, lw * 5);
  g.fillStyle = color; g.beginPath();
  g.moveTo(x2, y2);
  g.lineTo(x2 - hl * Math.cos(a - 0.35), y2 - hl * Math.sin(a - 0.35));
  g.lineTo(x2 - hl * Math.cos(a + 0.35), y2 - hl * Math.sin(a + 0.35));
  g.fill();
}

function txt(g, text, x, y, color, size, bold) {
  g.fillStyle = color || "#e6edf3";
  g.font = `${bold ? "bold " : ""}${size || 12}px ${FONT}`;
  g.fillText(text, x, y);
}

function mono(g, text, x, y, color, size) {
  g.fillStyle = color || "#9aa4b2";
  g.font = `${size || 12}px ${MONO}`;
  g.fillText(text, x, y);
}

function clearBg(g, W, H) {
  g.fillStyle = "#0d1117"; g.fillRect(0, 0, W, H);
}

function proj3d(cx, cy, s, x, y, z) {
  return [cx + x * s - z * s * 0.35, cy - y * s + z * s * 0.2];
}

function axes3d(g, cx, cy, s, len) {
  len = len || 2.5;
  const o = proj3d(cx, cy, s, 0, 0, 0);
  g.globalAlpha = 0.35;
  arrow(g, o[0], o[1], proj3d(cx,cy,s,len,0,0)[0], proj3d(cx,cy,s,len,0,0)[1], "#e74c3c", 1.5);
  arrow(g, o[0], o[1], proj3d(cx,cy,s,0,len,0)[0], proj3d(cx,cy,s,0,len,0)[1], "#2ecc71", 1.5);
  arrow(g, o[0], o[1], proj3d(cx,cy,s,0,0,len)[0], proj3d(cx,cy,s,0,0,len)[1], "#3498db", 1.5);
  g.globalAlpha = 1.0;
  const ax = proj3d(cx,cy,s,len,0,0), ay = proj3d(cx,cy,s,0,len,0), az = proj3d(cx,cy,s,0,0,len);
  txt(g, "X", ax[0]+3, ax[1]+4, "#e74c3c", 11, true);
  txt(g, "Y", ay[0]-3, ay[1]-5, "#2ecc71", 11, true);
  txt(g, "Z", az[0]-11, az[1]+3, "#3498db", 11, true);
}

/* ── 点とベクトル ─────────────────────────────── */

function drawPointVector(g, W, H, state) {
  const cx = W * 0.32, cy = H * 0.58, s = 50;
  axes3d(g, cx, cy, s);

  const px = state.px, py = state.py, pz = 1.0;
  const pp = proj3d(cx, cy, s, px, py, pz);
  const o = proj3d(cx, cy, s, 0, 0, 0);

  // 位置ベクトル
  g.strokeStyle = "#74c0fc"; g.lineWidth = 1.5; g.setLineDash([5, 4]);
  g.beginPath(); g.moveTo(o[0], o[1]); g.lineTo(pp[0], pp[1]); g.stroke();
  g.setLineDash([]);
  g.fillStyle = "#74c0fc"; g.beginPath(); g.arc(pp[0], pp[1], 6, 0, Math.PI*2); g.fill();
  txt(g, `P = (${px.toFixed(1)}, ${py.toFixed(1)}, ${pz.toFixed(1)})`, pp[0]+10, pp[1]-8, "#74c0fc", 11, true);

  // 方向ベクトル: 同じベクトル d を 2 つの異なる始点から描画
  const d = [1.2, 0.6, 0.0];  // XY平面上で分かりやすい方向
  const starts = [[1.5, 0.3, 1.8], [-0.2, 1.8, 0.5]];
  for (const st of starts) {
    const a = proj3d(cx, cy, s, st[0], st[1], st[2]);
    const b = proj3d(cx, cy, s, st[0]+d[0], st[1]+d[1], st[2]+d[2]);
    arrow(g, a[0], a[1], b[0], b[1], "#51cf66", 2.2);
  }

  // 解説
  const lx = W * 0.62, ly = 24;
  txt(g, "点とベクトルの違い", lx, ly, "#e6edf3", 14, true);

  g.fillStyle = "#74c0fc"; g.beginPath(); g.arc(lx+6, ly+22, 4, 0, Math.PI*2); g.fill();
  txt(g, "位置ベクトル (point): w = 1", lx+16, ly+26, "#74c0fc", 12);
  txt(g, "  原点からの位置を示す", lx+16, ly+44, "#9aa4b2", 11);

  arrow(g, lx, ly+60, lx+18, ly+60, "#51cf66", 2);
  txt(g, "方向ベクトル (vector): w = 0", lx+24, ly+64, "#51cf66", 12);
  txt(g, "  始点に依存しない同じ矢印", lx+24, ly+82, "#9aa4b2", 11);

  txt(g, "平行移動: 点は動く、方向は不変", lx, ly+110, "#ffd166", 11);
}

/* ── 内積 ─────────────────────────────────────── */

function drawDotProduct(g, W, H, state) {
  const cx = W * 0.32, cy = H * 0.55, len = 110;
  const theta = state.angle;
  const dotVal = Math.cos(theta);

  arrow(g, cx, cy, cx+len, cy, "#ff6b6b", 2.5);
  arrow(g, cx, cy, cx+Math.cos(theta)*len, cy-Math.sin(theta)*len, "#74c0fc", 2.5);
  txt(g, "a", cx+len+8, cy+4, "#ff6b6b", 13, true);
  txt(g, "b", cx+Math.cos(theta)*len+8, cy-Math.sin(theta)*len-4, "#74c0fc", 13, true);

  // 角度弧
  g.strokeStyle = "#ffd166"; g.lineWidth = 1.5;
  g.beginPath();
  if (theta >= 0) g.arc(cx, cy, 28, 0, -theta, true);
  else g.arc(cx, cy, 28, 0, -theta, false);
  g.stroke();
  const mid = theta / 2;
  txt(g, `${(theta*180/Math.PI).toFixed(0)}°`, cx+36*Math.cos(mid), cy-36*Math.sin(mid)+4, "#ffd166", 11);

  // 情報パネル
  const px = W * 0.6, py = 28;
  txt(g, "内積 (Dot Product)", px, py, "#e6edf3", 14, true);
  mono(g, "a · b = |a||b| cos θ", px, py+20, "#9aa4b2", 12);
  mono(g, `= cos(${(theta*180/Math.PI).toFixed(0)}°)`, px, py+38, "#9aa4b2", 12);

  const vc = dotVal > 0.01 ? "#51cf66" : dotVal < -0.01 ? "#ff6b6b" : "#ffd166";
  txt(g, `= ${dotVal.toFixed(4)}`, px, py+60, vc, 16, true);

  const meaning = dotVal > 0.01 ? "鋭角: 同じ方向寄り" :
                  dotVal < -0.01 ? "鈍角: 反対方向寄り" : "直交 (90°)";
  txt(g, meaning, px, py+82, vc, 12);

  // cos グラフ
  const gx = px, gy = py+100, gw = 180, gh = 65;
  g.strokeStyle = "#333"; g.lineWidth = 0.5; g.strokeRect(gx, gy, gw, gh);
  g.strokeStyle = "rgba(154,164,178,0.2)"; g.beginPath();
  g.moveTo(gx, gy+gh/2); g.lineTo(gx+gw, gy+gh/2); g.stroke();
  g.strokeStyle = "#51cf66"; g.lineWidth = 1.5; g.beginPath();
  for (let i = 0; i <= gw; i++) {
    const t = i/gw * Math.PI*2, v = Math.cos(t);
    const x2 = gx+i, y2 = gy+gh/2 - v*gh/2;
    i === 0 ? g.moveTo(x2, y2) : g.lineTo(x2, y2);
  } g.stroke();
  const mx = gx + (theta/(Math.PI*2))*gw;
  const my = gy + gh/2 - dotVal*gh/2;
  g.fillStyle = "#ffd166"; g.beginPath(); g.arc(mx, my, 4, 0, Math.PI*2); g.fill();
  txt(g, "0°", gx-2, gy+gh+12, "#555", 9);
  txt(g, "180°", gx+gw/2-10, gy+gh+12, "#555", 9);
  txt(g, "360°", gx+gw-14, gy+gh+12, "#555", 9);
}

/* ── 外積 ─────────────────────────────────────── */

function drawCrossProduct(g, W, H, state) {
  const cx = W * 0.35, cy = H * 0.55, s = 90;
  const a = [1.0, 0.0, 0.0];
  const bA = state.angle;
  const b = [Math.cos(bA), Math.sin(bA), 0.3];
  const cross = [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
  const mag = Math.sqrt(cross[0]**2 + cross[1]**2 + cross[2]**2);

  const p = v => proj3d(cx, cy, s, v[0], v[1], v[2]);
  const pa = p(a), pb = p(b), pc = p(cross);

  // 平行四辺形
  g.fillStyle = "rgba(255,209,102,0.08)"; g.beginPath();
  g.moveTo(cx, cy); g.lineTo(pa[0], pa[1]);
  g.lineTo(pa[0]+(pb[0]-cx), pa[1]+(pb[1]-cy));
  g.lineTo(pb[0], pb[1]); g.closePath(); g.fill();

  arrow(g, cx, cy, pa[0], pa[1], "#ff6b6b", 2.5);
  arrow(g, cx, cy, pb[0], pb[1], "#74c0fc", 2.5);
  arrow(g, cx, cy, pc[0], pc[1], "#51cf66", 2.5);

  txt(g, "a", pa[0]+6, pa[1]-6, "#ff6b6b", 13, true);
  txt(g, "b", pb[0]+6, pb[1]-6, "#74c0fc", 13, true);
  txt(g, "a × b", pc[0]+6, pc[1]-6, "#51cf66", 13, true);

  const px = W * 0.65, py = 28;
  txt(g, "外積 (Cross Product)", px, py, "#e6edf3", 14, true);
  txt(g, `|a × b| = ${mag.toFixed(3)} (平行四辺形の面積)`, px, py+22, "#9aa4b2", 11);
  txt(g, `結果 = (${cross[0].toFixed(2)}, ${cross[1].toFixed(2)}, ${cross[2].toFixed(2)})`, px, py+44, "#51cf66", 11);
  txt(g, "方向: 右手の法則", px, py+68, "#9aa4b2", 11);
  txt(g, "a, b の両方に垂直", px, py+86, "#9aa4b2", 11);
  txt(g, "反交換性: a×b = -(b×a)", px, py+108, "#9aa4b2", 11);
}

/* ── 面法線 ───────────────────────────────────── */

function drawFaceNormal(g, W, H) {
  const cx = W * 0.32, cy = H * 0.52;
  const verts = [[0,0],[1.6,0.15],[0.6,1.3]];
  const s = 110;
  const pts = verts.map(v => [cx-60+v[0]*s, cy+30-v[1]*s]);

  g.fillStyle = "rgba(116,192,252,0.12)"; g.beginPath();
  pts.forEach((p,i) => i===0 ? g.moveTo(p[0],p[1]) : g.lineTo(p[0],p[1]));
  g.closePath(); g.fill(); g.strokeStyle = "#74c0fc"; g.lineWidth = 1.5; g.stroke();

  arrow(g, pts[0][0], pts[0][1], pts[1][0], pts[1][1], "#ef476f", 1.5);
  arrow(g, pts[0][0], pts[0][1], pts[2][0], pts[2][1], "#06d6a0", 1.5);

  const e1 = [verts[1][0]-verts[0][0], verts[1][1]-verts[0][1]];
  const e2 = [verts[2][0]-verts[0][0], verts[2][1]-verts[0][1]];
  const nz = e1[0]*e2[1] - e1[1]*e2[0];
  const ctr = [(pts[0][0]+pts[1][0]+pts[2][0])/3, (pts[0][1]+pts[1][1]+pts[2][1])/3];
  const nDir = nz > 0 ? -1 : 1;
  arrow(g, ctr[0], ctr[1], ctr[0], ctr[1]+nDir*55, "#ffd166", 2.5);

  const em1 = [(pts[0][0]+pts[1][0])/2, (pts[0][1]+pts[1][1])/2];
  const em2 = [(pts[0][0]+pts[2][0])/2, (pts[0][1]+pts[2][1])/2];
  txt(g, "E₁", em1[0]-8, em1[1]-10, "#ef476f", 11, true);
  txt(g, "E₂", em2[0]-18, em2[1]-4, "#06d6a0", 11, true);
  txt(g, "n = E₁ × E₂", ctr[0]+8, ctr[1]+nDir*28, "#ffd166", 11, true);

  const colors = ["#ff6b6b","#51cf66","#74c0fc"];
  for (let i = 0; i < 3; i++) {
    g.fillStyle = colors[i]; g.beginPath(); g.arc(pts[i][0], pts[i][1], 4, 0, Math.PI*2); g.fill();
    txt(g, `v${i}`, pts[i][0]+6, pts[i][1]+4, colors[i], 10, true);
  }

  const px = W * 0.58, py = 28;
  txt(g, "面法線の計算", px, py, "#e6edf3", 14, true);
  txt(g, "E₁ = v₁ − v₀,  E₂ = v₂ − v₀", px, py+22, "#9aa4b2", 11);
  txt(g, "n = normalize(E₁ × E₂)", px, py+44, "#ffd166", 12);
  txt(g, "反時計回り (CCW) → 外向き法線", px, py+70, "#9aa4b2", 11);
  txt(g, "頂点順を逆にすると法線が反転", px, py+88, "#9aa4b2", 11);
}

/* ── 同次座標 ─────────────────────────────────── */

function drawHomogeneous(g, W, H) {
  const lx = 30, ly = 28;
  txt(g, "同次座標 (Homogeneous Coordinates)", lx, ly, "#e6edf3", 14, true);

  // 点 w=1
  const by1 = ly + 36;
  txt(g, "点 (w = 1): 平行移動の影響を受ける", lx, by1, "#74c0fc", 12, true);
  const px1 = lx+30, py1 = by1+28;
  g.fillStyle = "#74c0fc"; g.beginPath(); g.arc(px1, py1, 6, 0, Math.PI*2); g.fill();
  txt(g, "(x, y, z, 1)", px1+14, py1+4, "#74c0fc", 11);
  arrow(g, px1+100, py1, px1+170, py1, "#ffd166", 2);
  txt(g, "+T", px1+128, py1-10, "#ffd166", 10);
  g.fillStyle = "#51cf66"; g.beginPath(); g.arc(px1+185, py1, 6, 0, Math.PI*2); g.fill();
  txt(g, "(x+tx, y+ty, z+tz, 1)", px1+197, py1+4, "#51cf66", 11);

  // 方向 w=0
  const by2 = by1 + 76;
  txt(g, "方向 (w = 0): 平行移動の影響を受けない", lx, by2, "#51cf66", 12, true);
  const px2 = lx+30, py2 = by2+28;
  arrow(g, px2, py2, px2+55, py2, "#74c0fc", 2);
  txt(g, "(dx, dy, dz, 0)", px2+62, py2+4, "#74c0fc", 11);
  arrow(g, px2+180, py2, px2+235, py2, "#ffd166", 1.5);
  txt(g, "+T", px2+200, py2-10, "#ffd166", 10);
  arrow(g, px2+260, py2, px2+315, py2, "#51cf66", 2);
  txt(g, "不変! (dx, dy, dz, 0)", px2+322, py2+4, "#51cf66", 11);

  // 行列
  const mx = W * 0.6, my = ly + 28;
  txt(g, "4×4 平行移動行列", mx, my, "#e6edf3", 13, true);
  mono(g, "|1  0  0  tx|", mx, my+22, "#9aa4b2", 13);
  mono(g, "|0  1  0  ty|", mx, my+40, "#9aa4b2", 13);
  mono(g, "|0  0  1  tz|", mx, my+58, "#9aa4b2", 13);
  mono(g, "|0  0  0   1|", mx, my+76, "#9aa4b2", 13);

  txt(g, "w=1 → tx が足される", mx, my+100, "#ffd166", 11);
  txt(g, "w=0 → tx × 0 = 0 (不変)", mx, my+118, "#51cf66", 11);
}

/* ── 変換順序 ─────────────────────────────────── */

function drawTransformOrder(g, W, H) {
  const s = 50, cy = H * 0.48;
  const cube = [[-0.5,-0.5],[0.5,-0.5],[0.5,0.5],[-0.5,0.5]];

  function drawQ(pts, ox, oy, color, alpha) {
    g.fillStyle = color; g.globalAlpha = alpha || 0.5; g.beginPath();
    pts.forEach((p,i) => { const x=ox+p[0]*s, y=oy-p[1]*s; i===0?g.moveTo(x,y):g.lineTo(x,y); });
    g.closePath(); g.fill(); g.globalAlpha = 1; g.strokeStyle = color; g.lineWidth = 1.5; g.stroke();
  }

  function applyTRS(p) {
    let x=p[0]*1.5, y=p[1]*0.5;
    const c=Math.cos(0.5), sn=Math.sin(0.5);
    return [x*c-y*sn+1.5, x*sn+y*c+0.5];
  }
  function applySRT(p) {
    let x=p[0]+1.5, y=p[1]+0.5;
    const c=Math.cos(0.5), sn=Math.sin(0.5);
    return [(x*c-y*sn)*1.5, (x*sn+y*c)*0.5];
  }

  drawQ(cube, 80, cy, "#9aa4b2", 0.3);
  drawQ(cube.map(applyTRS), W*0.38, cy, "#51cf66");
  drawQ(cube.map(applySRT), W*0.68, cy, "#ff6b6b");

  g.textAlign = "center";
  txt(g, "元の形", 80, cy+s+20, "#9aa4b2", 11, true);
  txt(g, "S → R → T (正しい順)", W*0.38, cy+s+20, "#51cf66", 11, true);
  txt(g, "T → R → S (逆順)", W*0.68, cy+s+20, "#ff6b6b", 11, true);
  g.textAlign = "start";

  txt(g, "変換合成の順序依存性", 20, 24, "#e6edf3", 14, true);
  txt(g, "p' = T · R · S · p   (右から適用: Scale → Rotate → Translate)", 20, H-22, "#9aa4b2", 11);
  txt(g, "行列の積は非可換: A·B ≠ B·A", 20, H-6, "#9aa4b2", 11);
}

/* ── ジンバルロック ───────────────────────────── */

function drawGimbalLock(g, W, H, state) {
  const cx = W * 0.35, cy = H * 0.5, r = 90;
  const pitch = state.angle;
  const locked = Math.abs(pitch - Math.PI/2) < 0.15;

  const t = Array.from({length: 100}, (_, i) => i/99 * Math.PI * 2);

  // 外リング (Yaw): 常に水平楕円
  g.strokeStyle = "#ff6b6b"; g.lineWidth = 2.5; g.beginPath();
  t.forEach((a, i) => {
    const x = cx + r * Math.cos(a), y = cy + r * 0.3 * Math.sin(a);
    i === 0 ? g.moveTo(x, y) : g.lineTo(x, y);
  }); g.stroke();

  // 中リング (Pitch): 傾く
  const cp = Math.cos(pitch);
  g.strokeStyle = "#51cf66"; g.lineWidth = 2.5; g.beginPath();
  t.forEach((a, i) => {
    const x = cx + r*0.75 * Math.cos(a) * cp;
    const y = cy + r*0.75 * Math.sin(a);
    i === 0 ? g.moveTo(x, y) : g.lineTo(x, y);
  }); g.stroke();

  // 内リング (Roll): ロック時は外リングと同じ面に
  if (locked) {
    g.strokeStyle = "#74c0fc"; g.lineWidth = 2.5; g.setLineDash([6, 4]); g.beginPath();
    t.forEach((a, i) => {
      const x = cx + r*0.55 * Math.cos(a), y = cy + r*0.55 * 0.3 * Math.sin(a);
      i === 0 ? g.moveTo(x, y) : g.lineTo(x, y);
    }); g.stroke(); g.setLineDash([]);
  } else {
    g.strokeStyle = "#74c0fc"; g.lineWidth = 2.5; g.beginPath();
    t.forEach((a, i) => {
      const x = cx + r*0.55 * Math.cos(a) * cp;
      const y = cy + r*0.55 * Math.sin(a);
      i === 0 ? g.moveTo(x, y) : g.lineTo(x, y);
    }); g.stroke();
  }

  // 凡例
  txt(g, "Yaw (Y)", cx+r+10, cy-4, "#ff6b6b", 11, true);
  txt(g, "Pitch (X)", cx+r+10, cy+14, "#51cf66", 11, true);
  txt(g, "Roll (Z)", cx+r+10, cy+32, "#74c0fc", 11, true);

  if (locked) {
    g.textAlign = "center";
    txt(g, "⚠ ジンバルロック発生!", cx, cy+r+28, "#ff6b6b", 14, true);
    txt(g, "Yaw と Roll が同一平面上 → 自由度喪失", cx, cy+r+46, "#ff6b6b", 11);
    g.textAlign = "start";
  }

  const px = W * 0.6, py = 28;
  txt(g, "ジンバルロック", px, py, "#e6edf3", 14, true);
  txt(g, `Pitch = ${(pitch*180/Math.PI).toFixed(0)}°`, px, py+22, "#9aa4b2", 12);
  txt(g, "Pitch = ±90° のとき:", px, py+48, "#9aa4b2", 11);
  txt(g, "  Yaw と Roll が同軸で回転", px, py+66, "#9aa4b2", 11);
  txt(g, "  自由度が 3 → 2 に減少", px, py+84, "#9aa4b2", 11);
  txt(g, "  → クォータニオンなら回避可能", px, py+108, "#51cf66", 11);
}

/* ── SLERP ────────────────────────────────────── */

function drawSlerp(g, W, H, state) {
  const t = state.t;
  const cx = W * 0.42, cy = H * 0.55, r = 110;
  const a1 = 0.15, a2 = state.angle || 1.5;

  // 単位円
  g.strokeStyle = "rgba(154,164,178,0.2)"; g.lineWidth = 1;
  g.beginPath(); g.arc(cx, cy, r, 0, Math.PI*2); g.stroke();

  // Slerp 弧 (大円)
  g.strokeStyle = "#51cf66"; g.lineWidth = 2.5;
  g.beginPath(); g.arc(cx, cy, r, -a1, -a2, a2>a1); g.stroke();

  // Lerp 直線
  const l0x=cx+Math.cos(a1)*r, l0y=cy-Math.sin(a1)*r;
  const l1x=cx+Math.cos(a2)*r, l1y=cy-Math.sin(a2)*r;
  g.strokeStyle = "#ffd166"; g.lineWidth = 1.5; g.setLineDash([5,4]);
  g.beginPath(); g.moveTo(l0x, l0y); g.lineTo(l1x, l1y); g.stroke(); g.setLineDash([]);

  // 端点
  const drawPt = (a, c, lbl, ox, oy) => {
    const x=cx+Math.cos(a)*r, y=cy-Math.sin(a)*r;
    g.fillStyle = c; g.beginPath(); g.arc(x,y,5,0,Math.PI*2); g.fill();
    txt(g, lbl, x+(ox||8), y+(oy||-4), c, 10, true);
  };
  drawPt(a1, "#74c0fc", "q₀ (t=0)", 8, 14);
  drawPt(a2, "#ff6b6b", "q₁ (t=1)");

  // Slerp 点
  const omega = Math.abs(a2-a1);
  let slerpA = a1+(a2-a1)*t;
  if (omega > 0.01) slerpA = (Math.sin((1-t)*omega)/Math.sin(omega))*a1 + (Math.sin(t*omega)/Math.sin(omega))*a2;
  const sx=cx+Math.cos(slerpA)*r, sy=cy-Math.sin(slerpA)*r;
  g.fillStyle = "#51cf66"; g.beginPath(); g.arc(sx, sy, 6, 0, Math.PI*2); g.fill();
  txt(g, "slerp", sx+10, sy+4, "#51cf66", 10, true);

  // Lerp 点 (弦上)
  const lpx=l0x+(l1x-l0x)*t, lpy=l0y+(l1y-l0y)*t;
  g.fillStyle = "#ffd166"; g.beginPath(); g.arc(lpx, lpy, 4, 0, Math.PI*2); g.fill();
  txt(g, "lerp", lpx+8, lpy-6, "#ffd166", 10, true);

  txt(g, "SLERP vs Lerp", 16, 24, "#e6edf3", 14, true);
  txt(g, `t = ${t.toFixed(2)}`, 16, 46, "#9aa4b2", 12);
  txt(g, "緑: slerp (大円上、等速)", 16, H-22, "#51cf66", 11);
  txt(g, "黄: lerp (直線、不等速)", 16, H-6, "#ffd166", 11);
}

/* ── 軸-角度 ──────────────────────────────────── */

function drawAxisAngle(g, W, H, state) {
  const cx = W * 0.38, cy = H * 0.52, s = 90;
  const theta = state.angle;
  const axis = [0, 1, 0.3], len = Math.sqrt(axis[0]**2+axis[1]**2+axis[2]**2);
  const na = axis.map(v => v/len);

  axes3d(g, cx, cy, s, 1.5);
  const p = v => proj3d(cx, cy, s, v[0], v[1], v[2]);

  // 回転軸
  const pa = p(na.map(v => v*1.3));
  arrow(g, cx, cy, pa[0], pa[1], "#ffd166", 2.5);
  txt(g, "回転軸 k", pa[0]+8, pa[1]-6, "#ffd166", 11, true);

  // 角度弧
  g.strokeStyle = "#74c0fc"; g.lineWidth = 2;
  g.beginPath(); g.arc(cx, cy, 40, -0.3, -0.3-theta, theta>0); g.stroke();
  txt(g, `θ = ${(theta*180/Math.PI).toFixed(0)}°`, cx+46, cy-16, "#74c0fc", 11);

  // Rodrigues 回転
  const pt = [1,0,0];
  const c = Math.cos(theta), sn = Math.sin(theta);
  const dk = na[0]*pt[0]+na[1]*pt[1]+na[2]*pt[2];
  const rot = [
    pt[0]*c + (na[1]*pt[2]-na[2]*pt[1])*sn + na[0]*dk*(1-c),
    pt[1]*c + (na[2]*pt[0]-na[0]*pt[2])*sn + na[1]*dk*(1-c),
    pt[2]*c + (na[0]*pt[1]-na[1]*pt[0])*sn + na[2]*dk*(1-c),
  ];
  const pp = p(pt), pr = p(rot);
  g.fillStyle = "#ff6b6b"; g.beginPath(); g.arc(pp[0], pp[1], 5, 0, Math.PI*2); g.fill();
  g.fillStyle = "#51cf66"; g.beginPath(); g.arc(pr[0], pr[1], 5, 0, Math.PI*2); g.fill();
  txt(g, "p", pp[0]+8, pp[1]+4, "#ff6b6b", 10, true);
  txt(g, "p'", pr[0]+8, pr[1]+4, "#51cf66", 10, true);

  const px = W * 0.62, py = 28;
  txt(g, "軸-角度 / Rodrigues 公式", px, py, "#e6edf3", 14, true);
  mono(g, "p' = p·cos θ", px, py+22, "#9aa4b2", 12);
  mono(g, "   + (k × p)·sin θ", px, py+40, "#9aa4b2", 12);
  mono(g, "   + k(k·p)(1-cos θ)", px, py+58, "#9aa4b2", 12);
  txt(g, "クォータニオン形式:", px, py+84, "#9aa4b2", 11);
  txt(g, "q = (cos(θ/2),  k·sin(θ/2))", px, py+102, "#ffd166", 11);
}

/* ── mode config ──────────────────────────────── */

const MODE_CONFIG = {
  point_vector: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "P.x", min: 0, max: 3, step: 0.1, value: state.px,
        format: v => v.toFixed(1), onInput: v => { state.px=v; draw(); } });
      ui.addSlider({ label: "P.y", min: 0, max: 3, step: 0.1, value: state.py,
        format: v => v.toFixed(1), onInput: v => { state.py=v; draw(); } });
    },
    draw: drawPointVector,
  },
  dot_product: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "角度 θ", min: 0, max: Math.PI*2, step: 0.01, value: state.angle,
        format: v => `${(v*180/Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle=v; draw(); } });
    },
    draw: drawDotProduct,
  },
  cross_product: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "b の角度", min: 0, max: Math.PI*2, step: 0.01, value: state.angle,
        format: v => `${(v*180/Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle=v; draw(); } });
    },
    draw: drawCrossProduct,
  },
  face_normal:      { controls: () => {}, draw: drawFaceNormal },
  homogeneous:      { controls: () => {}, draw: drawHomogeneous },
  transform_order:  { controls: () => {}, draw: drawTransformOrder },
  gimbal_lock: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "Pitch 角", min: 0, max: Math.PI, step: 0.01, value: state.angle,
        format: v => `${(v*180/Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle=v; draw(); } });
    },
    draw: drawGimbalLock,
  },
  slerp: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "補間 t", min: 0, max: 1, step: 0.01, value: state.t,
        format: v => v.toFixed(2), onInput: v => { state.t=v; draw(); } });
      ui.addSlider({ label: "目標角度", min: 0.2, max: Math.PI*1.8, step: 0.01, value: state.angle,
        format: v => `${(v*180/Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle=v; draw(); } });
    },
    draw: drawSlerp,
  },
  axis_angle: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "回転角 θ", min: 0, max: Math.PI*2, step: 0.01, value: state.angle,
        format: v => `${(v*180/Math.PI).toFixed(0)}°`,
        onInput: v => { state.angle=v; draw(); } });
    },
    draw: drawAxisAngle,
  },
};

const MODE_KEYS = Object.keys(MODE_CONFIG);
const MODE_LABELS = [
  "点とベクトル", "内積", "外積", "面法線",
  "同次座標", "変換順序", "ジンバルロック", "SLERP", "軸-角度",
];

/* ── mount ────────────────────────────────────── */

export default async function mount(ctx) {
  const { canvas, ui, setStatus, vizMode } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const state = { angle: 1.2, t: 0.5, px: 2.0, py: 2.5 };

  // フォント読み込み待ち (Noto Sans JP)
  if (document.fonts && document.fonts.ready) {
    await document.fonts.ready;
  }

  if (vizMode && MODE_CONFIG[vizMode]) {
    const cfg = MODE_CONFIG[vizMode];
    const draw = () => { clearBg(g, W, H); cfg.draw(g, W, H, state); };
    cfg.controls(ui, state, draw);
    draw();
  } else {
    let mode = 0;
    const draw = () => {
      clearBg(g, W, H);
      MODE_CONFIG[MODE_KEYS[mode]].draw(g, W, H, state);
    };
    for (let i = 0; i < MODE_LABELS.length; i++) {
      ui.addButton({ label: MODE_LABELS[i], onClick: () => { mode=i; draw(); } });
    }
    ui.addSlider({ label: "角度", min: 0, max: Math.PI*2, step: 0.01, value: state.angle,
      format: v => `${(v*180/Math.PI).toFixed(0)}°`,
      onInput: v => { state.angle=v; draw(); } });
    ui.addSlider({ label: "補間 t", min: 0, max: 1, step: 0.01, value: state.t,
      format: v => v.toFixed(2), onInput: v => { state.t=v; draw(); } });
    draw();
  }
}
