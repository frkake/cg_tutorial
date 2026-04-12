/*
 * viz:bvh — 第10章 空間加速構造
 *
 * 3D ワイヤーフレームで BVH / KD-tree / 一様グリッドを可視化.
 * レイを投下し、探索されるノードをステップアニメーションで表示.
 * スラブテスト (Ray-AABB) の図も表示可能.
 *
 * 参照: chapters/10_acceleration/pytorch/bvh.py, aabb.py, kdtree.py, grid.py
 */

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;

  const state = {
    mode: "bvh",         // "bvh" | "kdtree" | "grid" | "slab"
    primCount: 12,
    rayAngle: 0.3,
    rotY: 0.5,
    rotX: -0.3,
    showAll: true,
    depthLevel: 10,      // 表示する最大深度
    animStep: -1,        // -1 = 全表示, >=0 = ステップ
    playing: false,
  };

  let dragging = false;
  let lastPtr = null;

  // --- 3D 数学ユーティリティ ---
  function add(a, b) { return [a[0]+b[0], a[1]+b[1], a[2]+b[2]]; }
  function sub(a, b) { return [a[0]-b[0], a[1]-b[1], a[2]-b[2]]; }
  function scale(a, s) { return [a[0]*s, a[1]*s, a[2]*s]; }
  function dot(a, b) { return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]; }
  function normalize(a) {
    const L = Math.sqrt(dot(a,a)) || 1;
    return [a[0]/L, a[1]/L, a[2]/L];
  }

  function rotateY(p, a) {
    const c = Math.cos(a), s = Math.sin(a);
    return [p[0]*c + p[2]*s, p[1], -p[0]*s + p[2]*c];
  }
  function rotateX(p, a) {
    const c = Math.cos(a), s = Math.sin(a);
    return [p[0], p[1]*c - p[2]*s, p[1]*s + p[2]*c];
  }

  function project(p) {
    const q = rotateX(rotateY(p, state.rotY), state.rotX);
    const camZ = 6.0;
    const f = 300;
    const d = camZ - q[2];
    if (d <= 0.01) return null;
    return [f * q[0] / d + W * 0.45, -f * q[1] / d + H * 0.5, d];
  }

  // --- プリミティブ生成 ---
  let primitives = [];   // [{center: [x,y,z], radius: number, color: string}]
  let bvhNodes = [];     // [{aabb, left, right, primStart, primEnd, depth}]
  let bvhIndices = [];
  let kdNodes = [];
  let gridCells = {};
  let gridLo = [0,0,0], gridHi = [1,1,1], gridRes = 4;
  let rayTraversal = []; // [{nodeIdx, hit: bool}] 探索順序

  const COLORS = ["#ef476f","#06d6a0","#ffd166","#118ab2","#8338ec","#fb8500",
                  "#74c0fc","#ff6b6b","#51cf66","#e599f7","#fcc419","#20c997",
                  "#339af0","#f06595","#ffe066","#69db7c","#748ffc","#ff922b",
                  "#da77f2","#38d9a9","#4dabf7","#e64980","#ffa94d","#63e6be",
                  "#5c7cfa","#f76707","#be4bdb","#12b886","#4c6ef5","#e8590c",
                  "#9775fa","#099268"];

  function generatePrimitives(n) {
    primitives = [];
    for (let i = 0; i < n; i++) {
      primitives.push({
        center: [(Math.random()-0.5)*2.5, (Math.random()-0.5)*2.5, (Math.random()-0.5)*2.5],
        radius: 0.08 + Math.random() * 0.08,
        color: COLORS[i % COLORS.length],
      });
    }
  }

  // --- BVH 構築 ---
  function buildBVH() {
    bvhNodes = [];
    bvhIndices = Array.from({length: primitives.length}, (_, i) => i);

    function aabbFromRange(start, end) {
      let lo = [Infinity, Infinity, Infinity];
      let hi = [-Infinity, -Infinity, -Infinity];
      for (let i = start; i < end; i++) {
        const c = primitives[bvhIndices[i]].center;
        const r = primitives[bvhIndices[i]].radius;
        for (let k = 0; k < 3; k++) {
          lo[k] = Math.min(lo[k], c[k] - r);
          hi[k] = Math.max(hi[k], c[k] + r);
        }
      }
      // inflate degenerate
      for (let k = 0; k < 3; k++) {
        if (hi[k] - lo[k] < 1e-3) { lo[k] -= 0.01; hi[k] += 0.01; }
      }
      return { lo, hi };
    }

    function recurse(start, end, depth) {
      const aabb = aabbFromRange(start, end);
      const idx = bvhNodes.length;
      bvhNodes.push({ aabb, left: -1, right: -1, primStart: -1, primEnd: -1, depth });

      if (end - start <= 2) {
        bvhNodes[idx].primStart = start;
        bvhNodes[idx].primEnd = end;
        return idx;
      }

      const ext = sub(aabb.hi, aabb.lo);
      const axis = ext[0] >= ext[1] && ext[0] >= ext[2] ? 0 : ext[1] >= ext[2] ? 1 : 2;
      const slice = bvhIndices.slice(start, end);
      slice.sort((a, b) => primitives[a].center[axis] - primitives[b].center[axis]);
      for (let i = 0; i < slice.length; i++) bvhIndices[start + i] = slice[i];
      const mid = Math.floor((start + end) / 2);

      bvhNodes[idx].left = recurse(start, mid, depth + 1);
      bvhNodes[idx].right = recurse(mid, end, depth + 1);
      return idx;
    }

    if (primitives.length > 0) recurse(0, primitives.length, 0);
  }

  // --- KD-tree 構築 ---
  function buildKDTree() {
    kdNodes = [];
    const ids = Array.from({length: primitives.length}, (_, i) => i);

    function recurse(ids, depth) {
      const idx = kdNodes.length;
      kdNodes.push({ axis: -1, value: 0, left: -1, right: -1, ids: [], depth });

      if (ids.length <= 2) {
        kdNodes[idx].ids = ids;
        return idx;
      }

      const axis = depth % 3;
      const sorted = ids.slice().sort((a, b) => primitives[a].center[axis] - primitives[b].center[axis]);
      const mid = Math.floor(sorted.length / 2);
      kdNodes[idx].axis = axis;
      kdNodes[idx].value = primitives[sorted[mid]].center[axis];
      kdNodes[idx].left = recurse(sorted.slice(0, mid), depth + 1);
      kdNodes[idx].right = recurse(sorted.slice(mid + 1), depth + 1);
      return idx;
    }

    recurse(ids, 0);
  }

  // --- 一様グリッド構築 ---
  function buildGrid() {
    gridCells = {};
    if (primitives.length === 0) return;
    gridLo = [Infinity, Infinity, Infinity];
    gridHi = [-Infinity, -Infinity, -Infinity];
    for (const p of primitives) {
      for (let k = 0; k < 3; k++) {
        gridLo[k] = Math.min(gridLo[k], p.center[k] - p.radius);
        gridHi[k] = Math.max(gridHi[k], p.center[k] + p.radius);
      }
    }
    for (let k = 0; k < 3; k++) { gridLo[k] -= 0.05; gridHi[k] += 0.05; }
    gridRes = Math.max(2, Math.ceil(Math.cbrt(primitives.length) * 1.5));

    const size = sub(gridHi, gridLo).map((d, i) => d / gridRes);
    for (let i = 0; i < primitives.length; i++) {
      const rel = sub(primitives[i].center, gridLo);
      const ix = Math.min(Math.floor(rel[0] / size[0]), gridRes - 1);
      const iy = Math.min(Math.floor(rel[1] / size[1]), gridRes - 1);
      const iz = Math.min(Math.floor(rel[2] / size[2]), gridRes - 1);
      const key = `${ix},${iy},${iz}`;
      if (!gridCells[key]) gridCells[key] = [];
      gridCells[key].push(i);
    }
  }

  // --- Ray-AABB テスト ---
  function rayAABB(origin, dir, aabb) {
    const inv = [1/dir[0], 1/dir[1], 1/dir[2]];
    const t1 = [(aabb.lo[0]-origin[0])*inv[0], (aabb.lo[1]-origin[1])*inv[1], (aabb.lo[2]-origin[2])*inv[2]];
    const t2 = [(aabb.hi[0]-origin[0])*inv[0], (aabb.hi[1]-origin[1])*inv[1], (aabb.hi[2]-origin[2])*inv[2]];
    const tmin = [Math.min(t1[0],t2[0]), Math.min(t1[1],t2[1]), Math.min(t1[2],t2[2])];
    const tmax = [Math.max(t1[0],t2[0]), Math.max(t1[1],t2[1]), Math.max(t1[2],t2[2])];
    const tEnter = Math.max(tmin[0], tmin[1], tmin[2]);
    const tExit = Math.min(tmax[0], tmax[1], tmax[2]);
    return { hit: tEnter <= tExit && tExit >= 0, tEnter: Math.max(tEnter, 0), tExit };
  }

  // --- BVH 探索（訪問順記録） ---
  function traverseBVH(origin, dir) {
    rayTraversal = [];
    function visit(idx) {
      const node = bvhNodes[idx];
      const { hit } = rayAABB(origin, dir, node.aabb);
      rayTraversal.push({ nodeIdx: idx, hit });
      if (!hit) return;
      if (node.primStart >= 0) return; // leaf
      visit(node.left);
      visit(node.right);
    }
    if (bvhNodes.length > 0) visit(0);
  }

  // --- レイ生成 ---
  function getRay() {
    const angle = state.rayAngle;
    const origin = [-2.5, 0.5, 0];
    const dir = normalize([Math.cos(angle), Math.sin(angle) * 0.3, -0.2]);
    return { origin, dir };
  }

  // --- 描画ユーティリティ ---
  function drawLine3D(a, b, color, width) {
    const pa = project(a);
    const pb = project(b);
    if (!pa || !pb) return;
    g.strokeStyle = color;
    g.lineWidth = width || 1;
    g.beginPath();
    g.moveTo(pa[0], pa[1]);
    g.lineTo(pb[0], pb[1]);
    g.stroke();
  }

  function drawAABB(aabb, color, width) {
    const lo = aabb.lo, hi = aabb.hi;
    const corners = [
      [lo[0],lo[1],lo[2]], [hi[0],lo[1],lo[2]], [hi[0],hi[1],lo[2]], [lo[0],hi[1],lo[2]],
      [lo[0],lo[1],hi[2]], [hi[0],lo[1],hi[2]], [hi[0],hi[1],hi[2]], [lo[0],hi[1],hi[2]],
    ];
    const edges = [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
    for (const [i,j] of edges) {
      drawLine3D(corners[i], corners[j], color, width);
    }
  }

  function drawSphere3D(center, r, color) {
    const pc = project(center);
    if (!pc) return;
    const pe = project(add(center, [r, 0, 0]));
    if (!pe) return;
    const screenR = Math.abs(pe[0] - pc[0]);
    g.fillStyle = color;
    g.globalAlpha = 0.7;
    g.beginPath();
    g.arc(pc[0], pc[1], Math.max(screenR, 2), 0, Math.PI * 2);
    g.fill();
    g.globalAlpha = 1.0;
  }

  function drawRay3D(origin, dir, len, color) {
    const end = add(origin, scale(dir, len));
    drawLine3D(origin, end, color, 2);
    // 矢印
    const pe = project(end);
    if (pe) {
      g.fillStyle = color;
      g.beginPath();
      g.arc(pe[0], pe[1], 4, 0, Math.PI * 2);
      g.fill();
    }
  }

  // --- スラブテストモード ---
  function drawSlabTest() {
    const aabb = { lo: [-1, -0.8, -0.8], hi: [1, 0.8, 0.8] };
    const ray = getRay();

    // AABB 描画
    drawAABB(aabb, "#9aa4b2", 1.5);

    // 各軸のスラブをカラーで表示
    const slabColors = ["rgba(239,71,111,0.15)", "rgba(6,214,160,0.15)", "rgba(116,192,252,0.15)"];
    const slabStroke = ["#ef476f", "#06d6a0", "#74c0fc"];
    const axisNames = ["X", "Y", "Z"];
    const inv = ray.dir.map(d => 1/d);

    // スラブ面を半透明面で表示（簡易: AABB の対面ペアを描画）
    for (let axis = 0; axis < 3; axis++) {
      const t1 = (aabb.lo[axis] - ray.origin[axis]) * inv[axis];
      const t2 = (aabb.hi[axis] - ray.origin[axis]) * inv[axis];
      const tIn = Math.min(t1, t2);
      const tOut = Math.max(t1, t2);

      // 入出点をレイ上に表示
      const pIn = add(ray.origin, scale(ray.dir, tIn));
      const pOut = add(ray.origin, scale(ray.dir, tOut));
      const ppIn = project(pIn);
      const ppOut = project(pOut);

      if (ppIn && tIn > -10) {
        g.fillStyle = slabStroke[axis];
        g.beginPath();
        g.arc(ppIn[0], ppIn[1], 5, 0, Math.PI * 2);
        g.fill();
        g.fillStyle = "#e6edf3";
        g.font = "10px sans-serif";
        g.fillText(`${axisNames[axis]}in t=${tIn.toFixed(2)}`, ppIn[0] + 8, ppIn[1] - 4);
      }
      if (ppOut && tOut < 20) {
        g.strokeStyle = slabStroke[axis];
        g.lineWidth = 2;
        g.beginPath();
        g.arc(ppOut[0], ppOut[1], 5, 0, Math.PI * 2);
        g.stroke();
        g.fillStyle = "#e6edf3";
        g.font = "10px sans-serif";
        g.fillText(`${axisNames[axis]}out t=${tOut.toFixed(2)}`, ppOut[0] + 8, ppOut[1] + 12);
      }
    }

    // レイ描画
    drawRay3D(ray.origin, ray.dir, 8, "#ffd166");

    // 判定結果
    const result = rayAABB(ray.origin, ray.dir, aabb);
    const label = result.hit
      ? `交差あり: t_enter=${result.tEnter.toFixed(2)}, t_exit=${result.tExit.toFixed(2)}`
      : `交差なし: t_enter=${result.tEnter.toFixed(2)} > t_exit=${result.tExit.toFixed(2)}`;

    setStatus(`スラブテスト / ${label} / t_enter = max(各軸 t_in), t_exit = min(各軸 t_out)`);
  }

  // --- KD-tree 可視化 ---
  function drawKDTreeSplits(nodeIdx, lo, hi, maxDepth) {
    if (nodeIdx < 0 || nodeIdx >= kdNodes.length) return;
    const node = kdNodes[nodeIdx];
    if (node.depth > maxDepth) return;

    if (node.axis >= 0) {
      const axis = node.axis;
      const val = node.value;
      const alpha = Math.max(0.15, 0.6 - node.depth * 0.1);
      const colors = ["#ef476f", "#06d6a0", "#74c0fc"];

      // 分割面を描画（軸に直交する矩形）
      const corners = [];
      if (axis === 0) {
        corners.push([val, lo[1], lo[2]], [val, hi[1], lo[2]], [val, hi[1], hi[2]], [val, lo[1], hi[2]]);
      } else if (axis === 1) {
        corners.push([lo[0], val, lo[2]], [hi[0], val, lo[2]], [hi[0], val, hi[2]], [lo[0], val, hi[2]]);
      } else {
        corners.push([lo[0], lo[1], val], [hi[0], lo[1], val], [hi[0], hi[1], val], [lo[0], hi[1], val]);
      }
      const pc = corners.map(c => project(c)).filter(Boolean);
      if (pc.length >= 3) {
        g.fillStyle = colors[axis].replace(")", `,${alpha * 0.3})`).replace("rgb", "rgba");
        g.beginPath();
        g.moveTo(pc[0][0], pc[0][1]);
        for (let i = 1; i < pc.length; i++) g.lineTo(pc[i][0], pc[i][1]);
        g.closePath();
        g.fill();
        g.strokeStyle = colors[axis];
        g.globalAlpha = alpha;
        g.lineWidth = 1;
        g.stroke();
        g.globalAlpha = 1.0;
      }

      const loLeft = [...lo], hiLeft = [...hi];
      hiLeft[axis] = val;
      const loRight = [...lo], hiRight = [...hi];
      loRight[axis] = val;
      drawKDTreeSplits(node.left, loLeft, hiLeft, maxDepth);
      drawKDTreeSplits(node.right, loRight, hiRight, maxDepth);
    }
  }

  // --- グリッド可視化 ---
  function drawGridCells() {
    const size = sub(gridHi, gridLo).map(d => d / gridRes);
    // 非空セルの枠のみ描画
    for (const key in gridCells) {
      if (gridCells[key].length === 0) continue;
      const [ix, iy, iz] = key.split(",").map(Number);
      const lo = [gridLo[0] + ix * size[0], gridLo[1] + iy * size[1], gridLo[2] + iz * size[2]];
      const hi = [lo[0] + size[0], lo[1] + size[1], lo[2] + size[2]];
      const count = gridCells[key].length;
      const alpha = Math.min(0.6, 0.15 + count * 0.1);
      drawAABB({ lo, hi }, `rgba(116,192,252,${alpha})`, 0.8);
    }
    // 全体枠
    drawAABB({ lo: gridLo, hi: gridHi }, "#9aa4b2", 1);
  }

  // --- メイン描画 ---
  function draw() {
    g.fillStyle = "#0b0f14";
    g.fillRect(0, 0, W, H);

    if (state.mode === "slab") {
      drawSlabTest();
      return;
    }

    const ray = getRay();

    // 構造に応じた描画
    if (state.mode === "bvh") {
      // BVH 探索
      traverseBVH(ray.origin, ray.dir);
      const maxStep = state.animStep >= 0 ? state.animStep : rayTraversal.length;

      // AABB 階層描画
      for (let i = 0; i < bvhNodes.length; i++) {
        const node = bvhNodes[i];
        if (node.depth > state.depthLevel) continue;

        // 探索ステップモード
        let isVisited = false;
        let isCurrentStep = false;
        let wasHit = false;
        for (let s = 0; s < Math.min(maxStep, rayTraversal.length); s++) {
          if (rayTraversal[s].nodeIdx === i) {
            isVisited = true;
            wasHit = rayTraversal[s].hit;
            if (s === maxStep - 1) isCurrentStep = true;
          }
        }

        if (state.animStep >= 0) {
          // ステップモード: 訪問ノードのみ表示
          if (!isVisited) continue;
          const color = isCurrentStep
            ? (wasHit ? "#ffd166" : "#ff6b6b")
            : (wasHit ? "rgba(125,226,201,0.4)" : "rgba(255,107,107,0.2)");
          const width = isCurrentStep ? 2.5 : 1;
          drawAABB(node.aabb, color, width);
        } else if (state.showAll) {
          const alpha = Math.max(0.15, 0.5 - node.depth * 0.08);
          drawAABB(node.aabb, `rgba(125,226,201,${alpha})`, 0.8);
        }
      }

      const visited = rayTraversal.filter(t => t.hit).length;
      const total = bvhNodes.length;
      setStatus(
        `BVH / プリミティブ ${primitives.length} / ノード ${total} / ` +
        `訪問 ${state.animStep >= 0 ? Math.min(state.animStep, rayTraversal.length) : visited}/${total}` +
        (state.animStep >= 0 ? ` / ステップ ${state.animStep}` : "")
      );

    } else if (state.mode === "kdtree") {
      // 全体バウンディングボックス
      let lo = [Infinity,Infinity,Infinity], hi = [-Infinity,-Infinity,-Infinity];
      for (const p of primitives) {
        for (let k = 0; k < 3; k++) {
          lo[k] = Math.min(lo[k], p.center[k] - p.radius);
          hi[k] = Math.max(hi[k], p.center[k] + p.radius);
        }
      }
      for (let k = 0; k < 3; k++) { lo[k] -= 0.05; hi[k] += 0.05; }

      drawAABB({ lo, hi }, "#9aa4b2", 1);
      drawKDTreeSplits(0, lo, hi, state.depthLevel);

      setStatus(`KD-tree / プリミティブ ${primitives.length} / ノード ${kdNodes.length} / 深度レベル ${state.depthLevel}`);

    } else if (state.mode === "grid") {
      drawGridCells();
      setStatus(`一様グリッド / プリミティブ ${primitives.length} / 解像度 ${gridRes}³ / セル ${Object.keys(gridCells).length}`);
    }

    // プリミティブ描画（全モード共通）
    for (const p of primitives) {
      drawSphere3D(p.center, p.radius, p.color);
    }

    // レイ描画
    drawRay3D(ray.origin, ray.dir, 8, "#ffd166");

    // 軸
    drawLine3D([0,0,0], [0.5,0,0], "#ff6b6b", 1.5);
    drawLine3D([0,0,0], [0,0.5,0], "#51cf66", 1.5);
    drawLine3D([0,0,0], [0,0,0.5], "#74c0fc", 1.5);
  }

  // --- カメラドラッグ ---
  canvas.addEventListener("pointerdown", (ev) => {
    dragging = true;
    lastPtr = [ev.clientX, ev.clientY];
    canvas.setPointerCapture(ev.pointerId);
  });
  canvas.addEventListener("pointermove", (ev) => {
    if (!dragging) return;
    const dx = ev.clientX - lastPtr[0];
    const dy = ev.clientY - lastPtr[1];
    lastPtr = [ev.clientX, ev.clientY];
    state.rotY += dx * 0.005;
    state.rotX = Math.max(-1.2, Math.min(1.2, state.rotX + dy * 0.005));
    draw();
  });
  canvas.addEventListener("pointerup", () => { dragging = false; });
  canvas.addEventListener("pointercancel", () => { dragging = false; });

  // --- UI ---
  ui.addButton({ label: "BVH", onClick: () => { state.mode = "bvh"; state.animStep = -1; draw(); } });
  ui.addButton({ label: "KD-tree", onClick: () => { state.mode = "kdtree"; draw(); } });
  ui.addButton({ label: "一様グリッド", onClick: () => { state.mode = "grid"; draw(); } });
  ui.addButton({ label: "スラブテスト", onClick: () => { state.mode = "slab"; draw(); } });

  ui.addSlider({
    label: "プリミティブ数", min: 4, max: 32, step: 1, value: state.primCount,
    format: (v) => `${v}`,
    onInput: (v) => { state.primCount = v; rebuild(); draw(); },
  });

  ui.addSlider({
    label: "レイ角度", min: -1.2, max: 1.2, step: 0.01, value: state.rayAngle,
    format: (v) => `${(v * 180 / Math.PI).toFixed(0)}°`,
    onInput: (v) => { state.rayAngle = v; draw(); },
  });

  ui.addSlider({
    label: "表示深度", min: 0, max: 10, step: 1, value: state.depthLevel,
    format: (v) => `${v}`,
    onInput: (v) => { state.depthLevel = v; draw(); },
  });

  ui.addToggle({
    label: "全ノード表示", checked: state.showAll,
    onChange: (v) => { state.showAll = v; draw(); },
  });

  ui.addButton({
    label: "▶ ステップ再生",
    onClick: () => {
      if (state.mode !== "bvh") return;
      state.animStep = 0;
      traverseBVH(getRay().origin, getRay().dir);
      const interval = setInterval(() => {
        state.animStep++;
        draw();
        if (state.animStep >= rayTraversal.length) {
          clearInterval(interval);
        }
      }, 400);
    },
  });

  ui.addButton({
    label: "リセット表示",
    onClick: () => { state.animStep = -1; draw(); },
  });

  ui.addButton({
    label: "再生成",
    onClick: () => { rebuild(); draw(); },
  });

  function rebuild() {
    generatePrimitives(state.primCount);
    buildBVH();
    buildKDTree();
    buildGrid();
    state.animStep = -1;
  }

  // 初回
  rebuild();
  draw();
}
