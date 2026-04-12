/*
 * ch05_diagrams — 第05章 ラスタライズ 追加図解 (6件)
 * #1 Zバッファ  #2 透視補正  #3 テクスチャフィルタ
 * #4 バックフェースカリング  #5 SSAA  #6 パイプライン全体
 *
 * MODE_CONFIG pattern: each mode is independently mountable via data-viz-mode.
 */

/* ── shared helpers ─────────────────────── */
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

function label(g, txt, x, y, color, font) {
  g.fillStyle = color || "#e6edf3"; g.font = font || "12px sans-serif";
  g.fillText(txt, x, y);
}

function edgeFunc(ax, ay, bx, by, px, py) {
  return (bx - ax) * (py - ay) - (by - ay) * (px - ax);
}

function pointInTriangle(px, py, t) {
  const e0 = edgeFunc(t[0], t[1], t[2], t[3], px, py);
  const e1 = edgeFunc(t[2], t[3], t[4], t[5], px, py);
  const e2 = edgeFunc(t[4], t[5], t[0], t[1], px, py);
  return (e0 >= 0 && e1 >= 0 && e2 >= 0) || (e0 <= 0 && e1 <= 0 && e2 <= 0);
}

/* ── #1 Zバッファ ─────────────────────── */
function drawZBuffer(g, W, H, state, setStatus) {
  const ps = 10;
  const ox = 80, oy = 40;
  const gw = Math.floor((W - 160) / ps), gh = Math.floor((H - 100) / ps);
  const triA = [4, 3, 18, 5, 10, 22];
  const triB = [12, 2, 26, 18, 6, 20];
  const zA = state.depthA, zB = state.depthB;
  const zTestOn = state.zTestOn;
  const zbuf = new Float32Array(gw * gh).fill(Infinity);
  function rasterTri(tri, z, color) {
    const pixels = [];
    for (let y = 0; y < gh; y++) for (let x = 0; x < gw; x++) {
      if (pointInTriangle(x + 0.5, y + 0.5, tri)) {
        const idx = y * gw + x;
        if (!zTestOn || z < zbuf[idx]) {
          zbuf[idx] = z;
          pixels.push({ x, y, color, z });
        }
      }
    }
    return pixels;
  }
  const pixA = rasterTri(triA, zA, "#fb8500");
  const pixB = rasterTri(triB, zB, "#118ab2");
  const fb = new Array(gw * gh).fill(null);
  for (const p of pixA) fb[p.y * gw + p.x] = p;
  if (!zTestOn) {
    for (let y = 0; y < gh; y++) for (let x = 0; x < gw; x++) {
      if (pointInTriangle(x + 0.5, y + 0.5, triB)) fb[y * gw + x] = { x, y, color: "#118ab2", z: zB };
    }
  } else {
    for (const p of pixB) fb[p.y * gw + p.x] = p;
  }
  g.strokeStyle = "rgba(154,164,178,0.15)"; g.lineWidth = 0.5;
  for (let x = 0; x <= gw; x++) { g.beginPath(); g.moveTo(ox + x * ps, oy); g.lineTo(ox + x * ps, oy + gh * ps); g.stroke(); }
  for (let y = 0; y <= gh; y++) { g.beginPath(); g.moveTo(ox, oy + y * ps); g.lineTo(ox + gw * ps, oy + y * ps); g.stroke(); }
  for (let y = 0; y < gh; y++) for (let x = 0; x < gw; x++) {
    const p = fb[y * gw + x];
    if (p) { g.fillStyle = p.color; g.fillRect(ox + x * ps + 1, oy + y * ps + 1, ps - 2, ps - 2); }
  }
  g.strokeStyle = "#fb8500"; g.lineWidth = 1.5; g.beginPath();
  g.moveTo(ox + triA[0] * ps, oy + triA[1] * ps); g.lineTo(ox + triA[2] * ps, oy + triA[3] * ps);
  g.lineTo(ox + triA[4] * ps, oy + triA[5] * ps); g.closePath(); g.stroke();
  g.strokeStyle = "#118ab2"; g.lineWidth = 1.5; g.beginPath();
  g.moveTo(ox + triB[0] * ps, oy + triB[1] * ps); g.lineTo(ox + triB[2] * ps, oy + triB[3] * ps);
  g.lineTo(ox + triB[4] * ps, oy + triB[5] * ps); g.closePath(); g.stroke();
  const lx = W - 200;
  label(g, "Zバッファ", lx, 30, "#e6edf3", "bold 14px sans-serif");
  g.fillStyle = "#fb8500"; g.fillRect(lx, 42, 12, 12);
  label(g, `三角形A (z=${zA.toFixed(2)})`, lx + 18, 53, "#e6edf3", "11px sans-serif");
  g.fillStyle = "#118ab2"; g.fillRect(lx, 62, 12, 12);
  label(g, `三角形B (z=${zB.toFixed(2)})`, lx + 18, 73, "#e6edf3", "11px sans-serif");
  label(g, zTestOn ? "Zテスト: ON" : "Zテスト: OFF (Painter)", lx, 95, zTestOn ? "#51cf66" : "#ff6b6b", "12px sans-serif");
  if (zTestOn) {
    label(g, "小さい z (手前) が勝つ", lx, 115, "#9aa4b2", "11px sans-serif");
  } else {
    label(g, "後から描いた B が上書き", lx, 115, "#9aa4b2", "11px sans-serif");
  }
  setStatus(`Zバッファ: A(z=${zA.toFixed(2)}) B(z=${zB.toFixed(2)}) / ${zTestOn ? "深度テストで手前を優先" : "Painter方式 (描画順依存)"}`);
}

/* ── #2 透視補正 ─────────────────────── */
function drawPerspCorrect(g, W, H, state, setStatus) {
  function drawTrapezoid(ox, oy, title, correct) {
    const topW = 80, botW = 200, h = 200;
    const topY = oy, botY = oy + h;
    const cx = ox;
    const tl = [cx - topW / 2, topY], tr = [cx + topW / 2, topY];
    const bl = [cx - botW / 2, botY], br = [cx + botW / 2, botY];
    const checks = 8;
    for (let row = 0; row < h; row++) {
      const t = row / h;
      const leftX = tl[0] + (bl[0] - tl[0]) * t;
      const rightX = tr[0] + (br[0] - tr[0]) * t;
      const rowW = rightX - leftX;
      const wTop = 3, wBot = 1;
      for (let col = 0; col < rowW; col++) {
        const s = col / rowW;
        let u, v;
        if (correct) {
          const invW0 = 1 / wTop, invW1 = 1 / wBot;
          const invW = (1 - t) * invW0 + t * invW1;
          const uOverW = (1 - t) * (s / wTop) + t * (s / wBot);
          u = uOverW / invW;
          v = t;
        } else {
          u = s;
          v = t;
        }
        const cu = Math.floor(u * checks) % 2;
        const cv = Math.floor(v * checks) % 2;
        g.fillStyle = (cu ^ cv) ? "#e6edf3" : "#118ab2";
        g.fillRect(leftX + col, topY + row, 1, 1);
      }
    }
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
    g.beginPath(); g.moveTo(tl[0], tl[1]); g.lineTo(tr[0], tr[1]);
    g.lineTo(br[0], br[1]); g.lineTo(bl[0], bl[1]); g.closePath(); g.stroke();
    label(g, title, cx - 60, botY + 25, "#e6edf3", "bold 12px sans-serif");
  }
  label(g, "透視補正テクスチャマッピング", 20, 30, "#e6edf3", "bold 14px sans-serif");
  label(g, "左: 線形補間 (歪む)   右: 透視補正 (正しい)", 20, 50, "#9aa4b2", "12px sans-serif");
  drawTrapezoid(W * 0.25, 70, "線形補間 (incorrect)", false);
  drawTrapezoid(W * 0.7, 70, "透視補正 1/w (correct)", true);
  label(g, "1/w で補間してから w を掛け戻す", W * 0.3, H - 20, "#ffd166", "12px sans-serif");
  setStatus("透視補正: 線形補間はパースで歪む / 1/w トリックで正しいUV補間");
}

/* ── #3 テクスチャフィルタ ─────────────────────── */
function drawTexFilter(g, W, H, state, setStatus) {
  const pw = Math.floor((W - 80) / 3);
  const ph = H - 100;
  const titles = ["Nearest (最近傍)", "Bilinear (双線形)", "MipMap"];
  const colors = ["#ff6b6b", "#51cf66", "#74c0fc"];
  const texSize = 8;
  function texel(u, v) {
    const cu = Math.floor(u * texSize) % 2, cv = Math.floor(v * texSize) % 2;
    return (cu ^ cv) ? 1.0 : 0.0;
  }
  function texelColor(val) {
    const c = Math.floor(val * 200 + 55);
    return `rgb(${c},${Math.floor(c * 0.85)},${Math.floor(c * 0.6)})`;
  }
  function bilinear(u, v) {
    const x = u * texSize - 0.5, y = v * texSize - 0.5;
    const x0 = Math.floor(x), y0 = Math.floor(y);
    const fx = x - x0, fy = y - y0;
    const s = (i, j) => { const ci = ((i % texSize) + texSize) % texSize, cj = ((j % texSize) + texSize) % texSize; return (ci % 2) ^ (cj % 2) ? 1 : 0; };
    return s(x0, y0) * (1 - fx) * (1 - fy) + s(x0 + 1, y0) * fx * (1 - fy) + s(x0, y0 + 1) * (1 - fx) * fy + s(x0 + 1, y0 + 1) * fx * fy;
  }
  function mipmap(u, v, level) {
    const sz = texSize >> level;
    if (sz < 1) return 0.5;
    if (level === 0) { const cx = Math.floor(u * sz) % sz, cy = Math.floor(v * sz) % sz; return (cx % 2) ^ (cy % 2) ? 1 : 0; }
    const base = bilinear(u, v);
    const blend = Math.min(level / 3, 1);
    return base * (1 - blend) + 0.5 * blend;
  }
  for (let panel = 0; panel < 3; panel++) {
    const ox = 20 + panel * (pw + 20), oy = 55;
    g.strokeStyle = colors[panel]; g.lineWidth = 1.5;
    g.strokeRect(ox, oy, pw, ph);
    for (let y = 0; y < ph; y++) for (let x = 0; x < pw; x++) {
      const ty = y / ph;
      const scale = 0.5 + ty * 4;
      const u = (x / pw) * scale, v = ty * scale;
      let val;
      if (panel === 0) { val = texel(u % 1, v % 1); }
      else if (panel === 1) { val = bilinear(u % 1, v % 1); }
      else { const lvl = Math.log2(Math.max(1, scale)); val = mipmap(u % 1, v % 1, lvl); }
      g.fillStyle = texelColor(val);
      g.fillRect(ox + x, oy + y, 1, 1);
    }
    label(g, titles[panel], ox + 5, oy + ph + 18, colors[panel], "bold 11px sans-serif");
  }
  label(g, "テクスチャフィルタリング比較", 20, 28, "#e6edf3", "bold 14px sans-serif");
  label(g, "上: 拡大 (zoom in)  下: 縮小 (zoom out)", 20, H - 10, "#9aa4b2", "11px sans-serif");
  setStatus("テクスチャフィルタ: Nearest=ブロッキー / Bilinear=滑らか / MipMap=縮小時のエイリアシング軽減");
}

/* ── #4 バックフェースカリング ─────────────────────── */
function drawBackfaceCulling(g, W, H, state, setStatus) {
  const culling = state.cullingOn;
  const triangles = [
    { pts: [120, 100, 220, 80, 170, 200], front: true },
    { pts: [260, 60, 360, 120, 280, 180], front: true },
    { pts: [400, 100, 450, 200, 520, 90], front: false },
    { pts: [100, 220, 200, 310, 60, 310], front: false },
    { pts: [240, 230, 380, 210, 310, 320], front: true },
    { pts: [420, 220, 560, 250, 490, 330], front: false },
  ];
  for (const tri of triangles) {
    const p = tri.pts;
    const isFront = tri.front;
    const show = !culling || isFront;
    if (show) {
      g.fillStyle = isFront ? "rgba(17,138,178,0.3)" : "rgba(239,71,111,0.2)";
      g.strokeStyle = isFront ? "#118ab2" : "#ef476f";
      g.lineWidth = 2;
      g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(p[2], p[3]); g.lineTo(p[4], p[5]); g.closePath();
      g.fill(); g.stroke();
      const cx = (p[0] + p[2] + p[4]) / 3, cy = (p[1] + p[3] + p[5]) / 3;
      if (isFront) {
        g.fillStyle = "#51cf66"; g.beginPath(); g.arc(cx, cy, 4, 0, Math.PI * 2); g.fill();
        g.fillStyle = "#51cf66"; g.font = "10px sans-serif"; g.fillText("n·v < 0", cx + 8, cy + 4);
      } else {
        g.strokeStyle = "#ff6b6b"; g.lineWidth = 2;
        g.beginPath(); g.moveTo(cx - 5, cy - 5); g.lineTo(cx + 5, cy + 5); g.stroke();
        g.beginPath(); g.moveTo(cx + 5, cy - 5); g.lineTo(cx - 5, cy + 5); g.stroke();
        g.fillStyle = "#ff6b6b"; g.font = "10px sans-serif"; g.fillText("n·v > 0", cx + 8, cy + 4);
      }
    } else {
      g.strokeStyle = "rgba(239,71,111,0.15)"; g.lineWidth = 1; g.setLineDash([3, 3]);
      g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(p[2], p[3]); g.lineTo(p[4], p[5]); g.closePath(); g.stroke();
      g.setLineDash([]);
      const cx = (p[0] + p[2] + p[4]) / 3, cy = (p[1] + p[3] + p[5]) / 3;
      label(g, "culled", cx - 12, cy + 4, "rgba(239,71,111,0.3)", "9px sans-serif");
    }
  }
  label(g, "バックフェースカリング", 20, 28, "#e6edf3", "bold 14px sans-serif");
  const lx = W - 200;
  g.fillStyle = "#118ab2"; g.fillRect(lx, 40, 12, 12); label(g, "表面 (front-face)", lx + 18, 51, "#e6edf3", "11px sans-serif");
  g.fillStyle = "#ef476f"; g.fillRect(lx, 58, 12, 12); label(g, "裏面 (back-face)", lx + 18, 69, "#e6edf3", "11px sans-serif");
  label(g, culling ? "カリング: ON (裏面除去)" : "カリング: OFF (全描画)", lx, 90, culling ? "#51cf66" : "#ffd166", "12px sans-serif");
  setStatus(`バックフェースカリング: ${culling ? "ON - 裏面を除去して描画負荷軽減" : "OFF - 全三角形を描画"}`);
}

/* ── #5 SSAA ─────────────────────── */
function drawSSAA(g, W, H, state, setStatus) {
  const halfW = Math.floor((W - 60) / 2);
  const viewH = H - 80;
  const ps = 8;
  const gw = Math.floor(halfW / ps), gh = Math.floor(viewH / ps);
  function drawPanel(ox, oy, ssLevel, title, color) {
    const fb = new Float32Array(gw * gh).fill(0);
    for (let py = 0; py < gh; py++) for (let px = 0; px < gw; px++) {
      let hits = 0;
      for (let sy = 0; sy < ssLevel; sy++) for (let sx = 0; sx < ssLevel; sx++) {
        const x = px + (sx + 0.5) / ssLevel;
        const y = py + (sy + 0.5) / ssLevel;
        const dist = Math.abs(y - x * 0.7 - 3) / Math.sqrt(1 + 0.49);
        if (dist < 0.8) hits++;
        if (x > gw * 0.4 && y > gh * 0.3 && (x - gw * 0.4) * 0.8 + (y - gh * 0.3) * 1.0 < gh * 0.5) hits++;
      }
      fb[py * gw + px] = hits / (ssLevel * ssLevel);
    }
    for (let py = 0; py < gh; py++) for (let px = 0; px < gw; px++) {
      const v = fb[py * gw + px];
      if (v > 0) {
        const c = Math.floor(v * 255);
        g.fillStyle = `rgb(${Math.floor(c * 0.45 + 100)},${Math.floor(c * 0.75 + 60)},${Math.floor(c * 0.95 + 20)})`;
        g.fillRect(ox + px * ps, oy + py * ps, ps, ps);
      }
    }
    g.strokeStyle = "rgba(154,164,178,0.1)"; g.lineWidth = 0.5;
    for (let x = 0; x <= gw; x++) { g.beginPath(); g.moveTo(ox + x * ps, oy); g.lineTo(ox + x * ps, oy + gh * ps); g.stroke(); }
    for (let y = 0; y <= gh; y++) { g.beginPath(); g.moveTo(ox, oy + y * ps); g.lineTo(ox + gw * ps, oy + y * ps); g.stroke(); }
    g.strokeStyle = color; g.lineWidth = 1.5; g.strokeRect(ox, oy, gw * ps, gh * ps);
    label(g, title, ox + 5, oy + gh * ps + 18, color, "bold 12px sans-serif");
  }
  label(g, "SSAA (スーパーサンプリング・アンチエイリアス)", 20, 28, "#e6edf3", "bold 14px sans-serif");
  drawPanel(20, 50, 1, "1x サンプル (エイリアス)", "#ff6b6b");
  drawPanel(40 + halfW, 50, 4, "4x SSAA (スムーズ)", "#51cf66");
  label(g, "1x: ピクセル中心のみ判定 → ギザギザ", 20, H - 15, "#ff6b6b", "11px sans-serif");
  label(g, "4x: 4サブピクセルの平均 → 滑らか", W / 2 + 20, H - 15, "#51cf66", "11px sans-serif");
  setStatus("SSAA: 1xサンプルはエイリアス(ジャギー) / 4xスーパーサンプリングでエッジが滑らかに");
}

/* ── #6 パイプライン全体 ─────────────────────── */
function drawPipeline(g, W, H, state, setStatus) {
  const stages = [
    { name: "頂点変換", sub: "Vertex Transform", color: "#118ab2" },
    { name: "三角形ループ", sub: "Triangle Loop", color: "#8338ec" },
    { name: "ピクセルループ", sub: "Pixel Loop", color: "#06d6a0" },
    { name: "エッジ関数", sub: "Edge Function", color: "#ffd166" },
    { name: "Zテスト", sub: "Depth Test", color: "#fb8500" },
    { name: "書き込み", sub: "Write Pixel", color: "#ef476f" },
  ];
  const n = stages.length;
  const boxW = 140, boxH = 42;
  const gap = 15;
  const totalH = n * boxH + (n - 1) * gap;
  const startY = (H - totalH) / 2;
  const cx = W * 0.35;
  const highlight = Math.floor(state.animT) % n;
  for (let i = 0; i < n; i++) {
    const st = stages[i];
    const x = cx - boxW / 2, y = startY + i * (boxH + gap);
    const isActive = i === highlight;
    g.fillStyle = isActive ? st.color : "rgba(22,27,34,0.9)";
    g.strokeStyle = st.color;
    g.lineWidth = isActive ? 3 : 1.5;
    g.beginPath();
    g.roundRect(x, y, boxW, boxH, 6);
    g.fill(); g.stroke();
    g.fillStyle = isActive ? "#0b0f14" : st.color;
    g.font = "bold 13px sans-serif"; g.textAlign = "center";
    g.fillText(st.name, cx, y + 17);
    g.fillStyle = isActive ? "rgba(11,15,20,0.7)" : "rgba(154,164,178,0.6)";
    g.font = "10px sans-serif";
    g.fillText(st.sub, cx, y + 33);
    g.textAlign = "start";
    if (i < n - 1) {
      const ay1 = y + boxH, ay2 = y + boxH + gap;
      drawArrow(g, cx, ay1 + 2, cx, ay2 - 2, "rgba(154,164,178,0.5)", 1.5);
    }
  }
  const descX = W * 0.6;
  const descriptions = [
    ["MVP行列でワールド→クリップ空間", "位置 = Proj × View × Model × v", "w除算 → NDC座標"],
    ["各三角形に対してループ", "バウンディングボックスを計算", "内側のピクセル候補を列挙"],
    ["BB内の各ピクセルに対してループ", "サンプル点が三角形内か判定", "内側なら次のステージへ"],
    ["e(p) = (v1-v0)×(p-v0)", "3辺全てで符号が同じ → 内側", "重心座標 (λ0,λ1,λ2) も同時計算"],
    ["z_frag < z_buffer[x][y] ?", "手前なら合格 → バッファ更新", "奥なら棄却 (オクルージョン)"],
    ["フレームバッファに色を書き込み", "z_buffer[x][y] = z_frag", "補間された色/UV/法線を使用"],
  ];
  const desc = descriptions[highlight];
  label(g, stages[highlight].name, descX, startY + 20, stages[highlight].color, "bold 16px sans-serif");
  for (let i = 0; i < desc.length; i++) {
    label(g, desc[i], descX, startY + 50 + i * 22, "#9aa4b2", "12px sans-serif");
  }
  label(g, "ラスタライズ パイプライン", 20, 28, "#e6edf3", "bold 14px sans-serif");
  setStatus(`パイプライン: ${stages[highlight].name} (${stages[highlight].sub})`);
}

/* ── MODE_CONFIG ─────────────────────── */
const MODE_CONFIG = {
  z_buffer: {
    controls: (ui, state, draw) => {
      ui.addSlider({ label: "深度A", min: 0.05, max: 1, step: 0.01, value: state.depthA,
        format: v => v.toFixed(2),
        onInput: v => { state.depthA = v; draw(); }
      });
      ui.addSlider({ label: "深度B", min: 0.05, max: 1, step: 0.01, value: state.depthB,
        format: v => v.toFixed(2),
        onInput: v => { state.depthB = v; draw(); }
      });
      ui.addToggle({ label: "Zテスト ON", checked: state.zTestOn,
        onChange: v => { state.zTestOn = v; draw(); }
      });
    },
    draw: drawZBuffer
  },
  perspective_correction: {
    controls: () => {},
    draw: drawPerspCorrect
  },
  texture_filter: {
    controls: () => {},
    draw: drawTexFilter
  },
  backface_culling: {
    controls: (ui, state, draw) => {
      ui.addToggle({ label: "カリング ON", checked: state.cullingOn,
        onChange: v => { state.cullingOn = v; draw(); }
      });
    },
    draw: drawBackfaceCulling
  },
  ssaa: {
    controls: () => {},
    draw: drawSSAA
  },
  /* full_pipeline SKIPPED from MODE_CONFIG (overlaps with rasterize.js standalone) */
};

/* ── mount ─────────────────────── */
export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const state = {
    depthA: 0.3, depthB: 0.7, zTestOn: true,
    filterZoom: 2.0, cullingOn: true, animT: 0
  };
  let animId = null;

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
      "Zバッファ", "透視補正", "テクスチャフィルタ",
      "バックフェースカリング", "SSAA", "パイプライン全体"
    ];
    const drawFns = [drawZBuffer, drawPerspCorrect, drawTexFilter, drawBackfaceCulling, drawSSAA, drawPipeline];
    let mode = 0;
    for (const m of modes) {
      ui.addButton({ label: m, onClick: () => { mode = modes.indexOf(m); draw(); } });
    }
    ui.addSlider({
      label: "深度A", min: 0.05, max: 1, step: 0.01, value: state.depthA,
      format: v => v.toFixed(2),
      onInput: v => { state.depthA = v; draw(); }
    });
    ui.addSlider({
      label: "深度B", min: 0.05, max: 1, step: 0.01, value: state.depthB,
      format: v => v.toFixed(2),
      onInput: v => { state.depthB = v; draw(); }
    });
    ui.addToggle({
      label: "Zテスト ON", checked: state.zTestOn,
      onChange: v => { state.zTestOn = v; draw(); }
    });
    ui.addToggle({
      label: "カリング ON", checked: state.cullingOn,
      onChange: v => { state.cullingOn = v; draw(); }
    });

    function draw() {
      g.fillStyle = "#0b0f14"; g.fillRect(0, 0, W, H);
      drawFns[mode](g, W, H, state, setStatus);
    }

    // animation loop for pipeline stage
    function animate() {
      state.animT += 0.02;
      if (mode === 5) draw();
      animId = requestAnimationFrame(animate);
    }
    animate();
    draw();
  }
}
