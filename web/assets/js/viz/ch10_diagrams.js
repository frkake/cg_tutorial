/*
 * ch10_diagrams — 第10章 追加図解 (6件)
 * #1 計算量グラフ  #2 BVH構築ステップ  #3 SAH比較
 * #4 近傍優先探索  #5 KD軸サイクル  #6 グリッド密度
 */
export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const modes = [
    "計算量グラフ","BVH構築ステップ","SAH比較",
    "近傍優先探索","KD軸サイクル","グリッド密度"
  ];
  let mode = 0;
  const state = { step: 0, gridRes: 6 };

  for (const m of modes) {
    ui.addButton({ label: m, onClick: () => { mode = modes.indexOf(m); draw(); }});
  }
  ui.addSlider({ label: "ステップ", min: 0, max: 6, step: 1, value: state.step,
    format: v => `${v.toFixed(0)}`,
    onInput: v => { state.step = Math.round(v); draw(); }
  });
  ui.addSlider({ label: "グリッド解像度", min: 2, max: 16, step: 1, value: state.gridRes,
    format: v => `${v.toFixed(0)}x${v.toFixed(0)}`,
    onInput: v => { state.gridRes = Math.round(v); draw(); }
  });

  function draw() {
    g.fillStyle = "#0b0f14"; g.fillRect(0,0,W,H);
    switch(mode) {
      case 0: drawComplexity(); break;
      case 1: drawBVHConstruction(); break;
      case 2: drawSAHComparison(); break;
      case 3: drawNearFirstTraversal(); break;
      case 4: drawKDAxisCycle(); break;
      case 5: drawGridDensity(); break;
    }
  }

  function arrow(x1,y1,x2,y2,color,lw) {
    g.strokeStyle = color; g.lineWidth = lw||2;
    g.beginPath(); g.moveTo(x1,y1); g.lineTo(x2,y2); g.stroke();
    const a = Math.atan2(y2-y1,x2-x1), hl = 10;
    g.fillStyle = color; g.beginPath();
    g.moveTo(x2,y2);
    g.lineTo(x2-hl*Math.cos(a-0.4), y2-hl*Math.sin(a-0.4));
    g.lineTo(x2-hl*Math.cos(a+0.4), y2-hl*Math.sin(a+0.4));
    g.fill();
  }

  function drawComplexity() {
    const px = 80, py = 40, pw = W-160, ph = H-100;

    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("計算量比較: O(N) vs O(log N)", px, 28);

    // Axes
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
    g.beginPath(); g.moveTo(px,py+ph); g.lineTo(px+pw,py+ph); g.stroke();
    g.beginPath(); g.moveTo(px,py); g.lineTo(px,py+ph); g.stroke();
    g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
    g.fillText("N (プリミティブ数)", px+pw/2-40, py+ph+15);
    g.fillText("計算量", px-10, py-5);

    const maxN = 10000;
    const maxVal = maxN; // O(N) max

    // O(N) linear
    g.strokeStyle = "#ff6b6b"; g.lineWidth = 2.5; g.beginPath();
    for (let i = 0; i <= pw; i++) {
      const n = (i/pw)*maxN;
      const v = n / maxVal;
      const x = px+i, y = py+ph - v*ph*0.9;
      i===0 ? g.moveTo(x,y) : g.lineTo(x,y);
    }
    g.stroke();

    // O(log N)
    const maxLog = Math.log2(maxN);
    g.strokeStyle = "#51cf66"; g.lineWidth = 2.5; g.beginPath();
    for (let i = 1; i <= pw; i++) {
      const n = Math.max(1, (i/pw)*maxN);
      const v = Math.log2(n) / maxVal * 50; // scaled for visibility
      const x = px+i, y = py+ph - v*ph*0.9;
      i===1 ? g.moveTo(x,y) : g.lineTo(x,y);
    }
    g.stroke();

    // Legend
    g.fillStyle = "#ff6b6b"; g.font = "bold 12px sans-serif";
    g.fillText("O(N) 線形探索", px+pw-140, py+30);
    g.fillStyle = "#51cf66";
    g.fillText("O(log N) BVH/KD", px+pw-140, py+50);

    // Mark typical scene sizes
    const marks = [
      { n: 1000, label: "1K" },
      { n: 10000, label: "10K" },
    ];
    for (const m of marks) {
      const x = px + (m.n/maxN)*pw;
      g.strokeStyle = "#ffd166"; g.lineWidth = 1; g.setLineDash([3,3]);
      g.beginPath(); g.moveTo(x, py); g.lineTo(x, py+ph); g.stroke();
      g.setLineDash([]);
      g.fillStyle = "#ffd166"; g.font = "10px sans-serif";
      g.fillText(m.label, x-8, py+ph+28);

      // Show ratio
      const linear = m.n;
      const logN = Math.log2(m.n);
      const ratio = (linear/logN).toFixed(0);
      g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
      g.fillText(`${ratio}x差`, x-12, py+15);
    }

    // 100K annotation outside plot
    g.fillStyle = "#fb8500"; g.font = "10px sans-serif";
    g.fillText("100K: 7500x差 →", px+pw+5, py+ph-10);

    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText("N=10000: 線形は10000回, BVH/KD-treeは約13回の比較で済む", px, py+ph+40);

    setStatus("計算量: O(N) vs O(log N) / N=10Kで約750倍の差 / 加速構造は必須");
  }

  function drawBVHConstruction() {
    const step = state.step;

    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText(`BVH構築 ステップ ${step}/6`, 20, 25);

    // Primitives
    const prims = [
      { x: 80, y: 200, w: 30, h: 20, color: "#ef476f" },
      { x: 130, y: 180, w: 25, h: 30, color: "#ffd166" },
      { x: 200, y: 210, w: 35, h: 15, color: "#06d6a0" },
      { x: 250, y: 170, w: 20, h: 40, color: "#74c0fc" },
      { x: 340, y: 190, w: 25, h: 25, color: "#8338ec" },
      { x: 400, y: 175, w: 30, h: 35, color: "#fb8500" },
      { x: 460, y: 195, w: 20, h: 20, color: "#ff6b6b" },
      { x: 510, y: 185, w: 25, h: 25, color: "#51cf66" },
    ];

    // Draw primitives
    for (const p of prims) {
      g.fillStyle = p.color + "88";
      g.fillRect(p.x, p.y, p.w, p.h);
      g.strokeStyle = p.color; g.lineWidth = 1;
      g.strokeRect(p.x, p.y, p.w, p.h);
    }

    // Step 0: just primitives
    if (step >= 1) {
      // Root AABB
      g.strokeStyle = "#e6edf3"; g.lineWidth = 2;
      g.strokeRect(70, 160, 475, 60);
      g.fillStyle = "#e6edf3"; g.font = "10px sans-serif";
      g.fillText("Root AABB", 72, 155);
    }

    if (step >= 2) {
      // Find longest axis
      g.strokeStyle = "#ffd166"; g.lineWidth = 1.5; g.setLineDash([5,3]);
      const midX = 70 + 475/2;
      g.beginPath(); g.moveTo(midX, 150); g.lineTo(midX, 230); g.stroke();
      g.setLineDash([]);
      g.fillStyle = "#ffd166"; g.font = "10px sans-serif";
      g.fillText("最長軸 (X) 中央分割", midX-40, 145);
    }

    if (step >= 3) {
      // Left child
      g.strokeStyle = "#74c0fc"; g.lineWidth = 1.5;
      g.strokeRect(70, 162, 210, 55);
      g.fillStyle = "#74c0fc"; g.font = "9px sans-serif";
      g.fillText("Left", 72, 162);

      // Right child
      g.strokeStyle = "#06d6a0"; g.lineWidth = 1.5;
      g.strokeRect(330, 162, 212, 55);
      g.fillStyle = "#06d6a0";
      g.fillText("Right", 332, 162);
    }

    if (step >= 4) {
      // Subdivide left
      g.strokeStyle = "#ef476f"; g.lineWidth = 1; g.setLineDash([3,3]);
      g.beginPath(); g.moveTo(175, 165); g.lineTo(175, 215); g.stroke();
      g.setLineDash([]);
    }

    if (step >= 5) {
      // Subdivide right
      g.strokeStyle = "#8338ec"; g.lineWidth = 1; g.setLineDash([3,3]);
      g.beginPath(); g.moveTo(435, 165); g.lineTo(435, 215); g.stroke();
      g.setLineDash([]);
    }

    // Tree diagram below
    if (step >= 3) {
      const treeY = 270;
      g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
      g.fillText("BVH ツリー構造", 20, treeY);

      // Root
      const rootX = W/2, rootY = treeY+25;
      g.fillStyle = "#e6edf3"; g.beginPath(); g.arc(rootX, rootY, 10, 0, Math.PI*2); g.fill();
      g.fillStyle = "#0b0f14"; g.font = "8px sans-serif"; g.textAlign = "center"; g.fillText("R", rootX, rootY+3); g.textAlign = "start";

      if (step >= 3) {
        const lx = rootX-120, ly = rootY+40;
        const rx = rootX+120, ry = rootY+40;
        g.strokeStyle = "#74c0fc"; g.lineWidth = 1.5;
        g.beginPath(); g.moveTo(rootX, rootY+10); g.lineTo(lx, ly-10); g.stroke();
        g.fillStyle = "#74c0fc"; g.beginPath(); g.arc(lx, ly, 10, 0, Math.PI*2); g.fill();
        g.fillStyle = "#0b0f14"; g.font = "8px sans-serif"; g.textAlign = "center"; g.fillText("L", lx, ly+3); g.textAlign = "start";

        g.strokeStyle = "#06d6a0"; g.lineWidth = 1.5;
        g.beginPath(); g.moveTo(rootX, rootY+10); g.lineTo(rx, ry-10); g.stroke();
        g.fillStyle = "#06d6a0"; g.beginPath(); g.arc(rx, ry, 10, 0, Math.PI*2); g.fill();
        g.fillStyle = "#0b0f14"; g.font = "8px sans-serif"; g.textAlign = "center"; g.fillText("R", rx, ry+3); g.textAlign = "start";

        if (step >= 4) {
          // Left children leaves
          for (let i = 0; i < 2; i++) {
            const cx = lx - 40 + i*80, cy = ly+40;
            g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
            g.beginPath(); g.moveTo(lx, ly+10); g.lineTo(cx, cy-8); g.stroke();
            g.fillStyle = prims[i*2].color; g.beginPath(); g.arc(cx, cy, 8, 0, Math.PI*2); g.fill();
          }
        }
        if (step >= 5) {
          for (let i = 0; i < 2; i++) {
            const cx = rx - 40 + i*80, cy = ry+40;
            g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
            g.beginPath(); g.moveTo(rx, ry+10); g.lineTo(cx, cy-8); g.stroke();
            g.fillStyle = prims[4+i*2].color; g.beginPath(); g.arc(cx, cy, 8, 0, Math.PI*2); g.fill();
          }
        }
      }
    }

    // Step descriptions
    const descs = [
      "初期状態: プリミティブのみ",
      "全プリミティブを囲む Root AABB を作成",
      "最長軸 (X) を検出、中央で分割",
      "左右の子ノードに分配",
      "左の子をさらに再帰的に分割",
      "右の子をさらに再帰的に分割",
      "完成: 葉ノードにプリミティブ格納",
    ];
    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText(descs[Math.min(step, descs.length-1)], 20, H-15);

    setStatus(`BVH構築: ステップ${step}/6 / ${descs[Math.min(step, descs.length-1)]} / スライダーで進行`);
  }

  function drawSAHComparison() {
    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("SAH (Surface Area Heuristic) vs 中央分割", 20, 25);

    // Primitives (clustered unevenly)
    const prims = [
      { x: 50, y: 80, w: 20, h: 15 },
      { x: 75, y: 75, w: 15, h: 20 },
      { x: 90, y: 85, w: 25, h: 10 },
      { x: 120, y: 70, w: 18, h: 25 },
      { x: 145, y: 78, w: 20, h: 18 },
      { x: 350, y: 82, w: 22, h: 15 },
      { x: 420, y: 75, w: 20, h: 20 },
      { x: 480, y: 80, w: 15, h: 18 },
    ];

    const halfH = H/2 - 20;

    // Top: Midpoint split
    g.fillStyle = "#ff6b6b"; g.font = "bold 12px sans-serif";
    g.fillText("中央分割 (Midpoint)", 20, 50);

    const midX = (50+480+15)/2;
    for (const p of prims) {
      g.fillStyle = p.x < midX ? "#74c0fc44" : "#06d6a044";
      g.fillRect(p.x, p.y, p.w, p.h);
      g.strokeStyle = p.x < midX ? "#74c0fc" : "#06d6a0"; g.lineWidth = 1;
      g.strokeRect(p.x, p.y, p.w, p.h);
    }
    // Split line
    g.strokeStyle = "#ff6b6b"; g.lineWidth = 2; g.setLineDash([5,3]);
    g.beginPath(); g.moveTo(midX, 55); g.lineTo(midX, 110); g.stroke();
    g.setLineDash([]);
    g.fillStyle = "#ff6b6b"; g.font = "10px sans-serif";
    g.fillText("中央", midX-10, 53);

    // Bounding boxes for midpoint
    g.strokeStyle = "#74c0fc"; g.lineWidth = 1.5;
    g.strokeRect(45, 65, midX-45, 40);
    g.strokeStyle = "#06d6a0";
    g.strokeRect(midX, 65, 500-midX, 40);

    // Cost
    const leftCountMid = prims.filter(p => p.x < midX).length;
    const rightCountMid = prims.filter(p => p.x >= midX).length;
    g.fillStyle = "#9aa4b2"; g.font = "10px monospace";
    g.fillText(`Left: ${leftCountMid}個  Right: ${rightCountMid}個 (不均等!)`, 20, 120);

    // Bottom: SAH split
    const sahY = halfH + 30;
    g.fillStyle = "#51cf66"; g.font = "bold 12px sans-serif";
    g.fillText("SAH 最適分割", 20, sahY);

    const sahSplit = 200; // Better split point
    for (const p of prims) {
      const py = p.y + halfH;
      g.fillStyle = p.x < sahSplit ? "#74c0fc44" : "#06d6a044";
      g.fillRect(p.x, py, p.w, p.h);
      g.strokeStyle = p.x < sahSplit ? "#74c0fc" : "#06d6a0"; g.lineWidth = 1;
      g.strokeRect(p.x, py, p.w, p.h);
    }
    g.strokeStyle = "#51cf66"; g.lineWidth = 2; g.setLineDash([5,3]);
    g.beginPath(); g.moveTo(sahSplit, sahY+5); g.lineTo(sahSplit, sahY+65); g.stroke();
    g.setLineDash([]);
    g.fillStyle = "#51cf66"; g.font = "10px sans-serif";
    g.fillText("SAH最適", sahSplit-18, sahY+3);

    g.strokeStyle = "#74c0fc"; g.lineWidth = 1.5;
    g.strokeRect(45, sahY+10, sahSplit-45, 55);
    g.strokeStyle = "#06d6a0";
    g.strokeRect(sahSplit, sahY+10, 500-sahSplit, 55);

    const leftCountSAH = prims.filter(p => p.x < sahSplit).length;
    const rightCountSAH = prims.filter(p => p.x >= sahSplit).length;
    g.fillStyle = "#9aa4b2"; g.font = "10px monospace";
    g.fillText(`Left: ${leftCountSAH}個  Right: ${rightCountSAH}個 (密集を同じ側に)`, 20, sahY+80);

    // SAH formula
    const fx = W*0.6, fy = sahY+20;
    g.fillStyle = "#e6edf3"; g.font = "bold 11px sans-serif";
    g.fillText("SAH コスト関数", fx, fy);
    g.font = "11px monospace"; g.fillStyle = "#ffd166";
    g.fillText("C = C_L * A_L/A_P", fx, fy+20);
    g.fillText("  + C_R * A_R/A_P", fx, fy+38);
    g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
    g.fillText("A = 表面積", fx, fy+58);
    g.fillText("C = 子ノードのプリミティブ数", fx, fy+75);
    g.fillText("→ 面積比で重み付けしてコスト最小化", fx, fy+95);

    setStatus("SAH: 表面積ヒューリスティクスで最適分割 / 中央分割より効率的な木を構築");
  }

  function drawNearFirstTraversal() {
    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("近傍優先探索 (Near-first Traversal)", 20, 25);

    // BVH nodes
    const nodes = [
      { x: W*0.45, y: 60, w: W*0.5, h: 230, label: "Root", color: "#e6edf3" },
      { x: W*0.2, y: 90, w: W*0.22, h: 180, label: "Near", color: "#51cf66" },
      { x: W*0.55, y: 90, w: W*0.25, h: 180, label: "Far", color: "#ff6b6b" },
    ];

    // Draw nodes as boxes
    for (let i = 0; i < nodes.length; i++) {
      const n = nodes[i];
      g.strokeStyle = n.color; g.lineWidth = i===0 ? 2 : 1.5;
      g.strokeRect(n.x - n.w/2, n.y, n.w, n.h);
      g.fillStyle = n.color; g.font = "bold 11px sans-serif";
      g.fillText(n.label, n.x - n.w/2 + 5, n.y + 14);
    }

    // Primitives in near box
    g.fillStyle = "#51cf6644";
    g.fillRect(W*0.12, 180, 40, 30); g.fillRect(W*0.2, 200, 35, 25);
    g.fillRect(W*0.28, 175, 30, 35);

    // Primitives in far box
    g.fillStyle = "#ff6b6b44";
    g.fillRect(W*0.48, 190, 35, 25); g.fillRect(W*0.57, 180, 40, 30);
    g.fillRect(W*0.66, 195, 30, 25);

    // Ray
    const rayStartX = 30, rayStartY = 260;
    const rayEndX = W-30, rayEndY = 140;
    g.strokeStyle = "#ffd166"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(rayStartX, rayStartY); g.lineTo(rayEndX, rayEndY); g.stroke();
    g.fillStyle = "#ffd166"; g.font = "10px sans-serif";
    g.fillText("Ray", rayStartX, rayStartY+15);

    // Hit point on near geometry
    const hitX = W*0.22, hitY = 215;
    g.fillStyle = "#51cf66"; g.beginPath(); g.arc(hitX, hitY, 6, 0, Math.PI*2); g.fill();
    g.fillStyle = "#51cf66"; g.font = "10px sans-serif"; g.fillText("Hit!", hitX+10, hitY-8);

    // Pruned far box
    g.strokeStyle = "#ff6b6b"; g.lineWidth = 3;
    const fx = nodes[2].x-nodes[2].w/2, fy = nodes[2].y;
    g.beginPath(); g.moveTo(fx, fy); g.lineTo(fx+nodes[2].w, fy+nodes[2].h); g.stroke();
    g.beginPath(); g.moveTo(fx+nodes[2].w, fy); g.lineTo(fx, fy+nodes[2].h); g.stroke();

    g.fillStyle = "#ff6b6b"; g.font = "bold 11px sans-serif";
    g.fillText("PRUNED", fx+nodes[2].w/2-25, fy+nodes[2].h/2);

    // Explanation
    const ey = 300;
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("探索手順", 30, ey);
    g.font = "11px sans-serif"; g.fillStyle = "#9aa4b2";
    g.fillText("1. Root AABB とレイの交差判定", 30, ey+20);
    g.fillText("2. Near child (手前) を先に探索", 30, ey+38);
    g.fillStyle = "#51cf66"; g.fillText("3. Near で交差点 t_hit を発見", 30, ey+56);
    g.fillStyle = "#ff6b6b"; g.fillText("4. Far child の t_enter > t_hit → 枝刈り!", 30, ey+74);
    g.fillStyle = "#9aa4b2";
    g.fillText("→ Far subtree 全体をスキップ = 大幅な高速化", 30, ey+96);

    setStatus("近傍優先探索: 手前のヒットが見つかれば奥の部分木を枝刈り / 探索効率が大幅に向上");
  }

  function drawKDAxisCycle() {
    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("KD-tree 軸サイクル (2D断面)", 20, 25);

    const ox = 60, oy = 50, ow = W-120, oh = H-120;
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
    g.strokeRect(ox, oy, ow, oh);

    const axisColors = ["#ff6b6b", "#51cf66", "#74c0fc"]; // X, Y, Z
    const axisLabels = ["X (赤)", "Y (緑)", "Z (青)"];

    // Recursive KD splits (2D: alternating X and Y)
    function splitKD(x, y, w, h, depth, maxDepth) {
      if (depth >= maxDepth) return;
      const axis = depth % 3;
      const color = axisColors[axis];
      g.strokeStyle = color; g.lineWidth = 2.5 - depth*0.3;

      if (axis === 0 || axis === 2) { // vertical split (X or Z)
        const splitPos = x + w * (0.4 + depth*0.05);
        g.beginPath(); g.moveTo(splitPos, y); g.lineTo(splitPos, y+h); g.stroke();
        splitKD(x, y, splitPos-x, h, depth+1, maxDepth);
        splitKD(splitPos, y, x+w-splitPos, h, depth+1, maxDepth);
      } else { // horizontal split (Y)
        const splitPos = y + h * (0.45 + depth*0.03);
        g.beginPath(); g.moveTo(x, splitPos); g.lineTo(x+w, splitPos); g.stroke();
        splitKD(x, y, w, splitPos-y, depth+1, maxDepth);
        splitKD(x, splitPos, w, y+h-splitPos, depth+1, maxDepth);
      }
    }

    const maxDepth = Math.min(6, Math.max(1, state.step+1));
    splitKD(ox, oy, ow, oh, 0, maxDepth);

    // Legend
    const lx = 60, ly = H-55;
    g.font = "11px sans-serif";
    for (let i = 0; i < 3; i++) {
      g.fillStyle = axisColors[i];
      g.fillRect(lx + i*130, ly, 15, 15);
      g.fillStyle = "#e6edf3"; g.font = "11px sans-serif";
      g.fillText(axisLabels[i], lx + i*130 + 20, ly+12);
    }

    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText(`深さ: ${maxDepth} / depth % 3 → 軸を順番に切り替え`, lx+400, ly+12);
    g.fillText("ステップスライダーで深さ変更", lx, ly+30);

    setStatus(`KD-tree: 深さ${maxDepth} / depth%3で軸サイクル X→Y→Z / スライダーで深さ変更`);
  }

  function drawGridDensity() {
    const res = state.gridRes;

    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText(`一様グリッド密度ヒートマップ (${res}x${res})`, 20, 25);

    const ox = 60, oy = 50, gridSize = Math.min(W-200, H-120);
    const cellW = gridSize / res, cellH = gridSize / res;

    // Generate pseudo-random primitive distribution (clustered)
    const seed = 31;
    function pseudoRand(i) { return ((Math.sin(i*seed+i*3.7)*43758.5453)%1+1)%1; }

    // Create clusters
    const clusters = [
      { cx: 0.2, cy: 0.3, r: 0.15, count: 15 },
      { cx: 0.7, cy: 0.7, r: 0.1, count: 20 },
      { cx: 0.5, cy: 0.2, r: 0.2, count: 8 },
    ];

    // Count primitives per cell
    const grid = Array.from({length: res}, () => Array(res).fill(0));
    let totalPrims = 0;

    for (const cl of clusters) {
      for (let p = 0; p < cl.count; p++) {
        const px = cl.cx + (pseudoRand(totalPrims*7+p)-0.5)*cl.r*2;
        const py = cl.cy + (pseudoRand(totalPrims*13+p+100)-0.5)*cl.r*2;
        const ci = Math.floor(px * res);
        const cj = Math.floor(py * res);
        if (ci >= 0 && ci < res && cj >= 0 && cj < res) {
          grid[cj][ci]++;
        }
        totalPrims++;
      }
    }

    // Find max
    let maxCount = 1;
    for (let j = 0; j < res; j++) for (let i = 0; i < res; i++) maxCount = Math.max(maxCount, grid[j][i]);

    // Draw heatmap
    for (let j = 0; j < res; j++) {
      for (let i = 0; i < res; i++) {
        const count = grid[j][i];
        const t = count / maxCount;

        let r, gg, b;
        if (t < 0.25) { r = 11; gg = 22+t*4*80; b = 20+t*4*60; }
        else if (t < 0.5) { const s = (t-0.25)*4; r = 11+s*240; gg = 102+s*100; b = 80-s*40; }
        else if (t < 0.75) { const s = (t-0.5)*4; r = 251; gg = 202-s*130; b = 40-s*40; }
        else { const s = (t-0.75)*4; r = 251-s*12; gg = 72-s*50; b = 0; }

        g.fillStyle = count === 0 ? "#161b22" : `rgb(${r|0},${gg|0},${b|0})`;
        g.fillRect(ox + i*cellW, oy + j*cellH, cellW-1, cellH-1);

        // Cell count label
        if (cellW > 20 && count > 0) {
          g.fillStyle = t > 0.5 ? "#0b0f14" : "#e6edf3";
          g.font = "bold 10px sans-serif"; g.textAlign = "center";
          g.fillText(count, ox+i*cellW+cellW/2, oy+j*cellH+cellH/2+4);
          g.textAlign = "start";
        }
      }
    }

    // Grid border
    g.strokeStyle = "#333"; g.lineWidth = 1; g.strokeRect(ox, oy, gridSize, gridSize);

    // Color legend
    const legX = ox+gridSize+25, legY = oy;
    g.fillStyle = "#e6edf3"; g.font = "bold 11px sans-serif";
    g.fillText("密度", legX, legY);
    const legH = gridSize;
    for (let i = 0; i < legH; i++) {
      const t = 1 - i/legH;
      let r, gg, b;
      if (t < 0.25) { r = 11; gg = 22+t*4*80; b = 20+t*4*60; }
      else if (t < 0.5) { const s = (t-0.25)*4; r = 11+s*240; gg = 102+s*100; b = 80-s*40; }
      else if (t < 0.75) { const s = (t-0.5)*4; r = 251; gg = 202-s*130; b = 40-s*40; }
      else { const s = (t-0.75)*4; r = 251-s*12; gg = 72-s*50; b = 0; }
      g.fillStyle = `rgb(${r|0},${gg|0},${b|0})`;
      g.fillRect(legX, legY+12+i, 15, 1);
    }
    g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
    g.fillText(`${maxCount}`, legX+20, legY+16);
    g.fillText("0", legX+20, legY+12+legH);

    // Info
    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText(`解像度: ${res}x${res} / 総プリミティブ: ${totalPrims}`, 20, H-30);
    g.fillText("高解像度 → 空セル多い, メモリ増 / 低解像度 → 密集セルで遅い", 20, H-12);

    setStatus(`グリッド密度: ${res}x${res} / プリミティブ${totalPrims}個 / 解像度スライダーで変更`);
  }

  draw();
}
