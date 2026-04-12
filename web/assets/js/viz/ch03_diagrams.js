/*
 * ch03_diagrams — 第03章 シーン表現 追加図解 (7件)
 * #1 4表現比較  #2 メッシュ構造  #3 面vs頂点法線
 * #4 点群密度  #5 SDFレイマーチ  #6 ボクセル解像度  #7 SDFプリミティブ
 */
export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const modes = [
    "4表現比較","メッシュ構造","面vs頂点法線","点群密度",
    "SDFレイマーチ","ボクセル解像度","SDFプリミティブ"
  ];
  let mode = 0;
  const state = { pointN: 200, voxelRes: 8, marchStep: 0 };

  for (const m of modes) {
    ui.addButton({ label: m, onClick: () => { mode = modes.indexOf(m); draw(); }});
  }
  ui.addSlider({ label: "パラメータ1", min: 0, max: 1, step: 0.01, value: 0.2,
    format: v => {
      if (mode === 3) return `N=${Math.round(v * 950 + 50)}`;
      if (mode === 5) return `Res=${[4,8,16,32][Math.min(3,Math.floor(v*4))]}`;
      return v.toFixed(2);
    },
    onInput: v => {
      if (mode === 3) { state.pointN = Math.round(v * 950 + 50); }
      else if (mode === 5) { state.voxelRes = [4, 8, 16, 32][Math.min(3, Math.floor(v * 4))]; }
      draw();
    }
  });
  ui.addSlider({ label: "パラメータ2", min: 0, max: 1, step: 0.01, value: 0.5,
    format: v => v.toFixed(2),
    onInput: v => { state.marchStep = v; draw(); }
  });

  // seeded random for reproducible point clouds
  function seededRandom(seed) {
    let s = seed;
    return () => { s = (s * 16807 + 0) % 2147483647; return s / 2147483647; };
  }

  function draw() {
    g.fillStyle = "#0b0f14"; g.fillRect(0, 0, W, H);
    switch (mode) {
      case 0: draw4Representations(); break;
      case 1: drawMeshStructure(); break;
      case 2: drawNormals(); break;
      case 3: drawPointDensity(); break;
      case 4: drawSDFMarch(); break;
      case 5: drawVoxelRes(); break;
      case 6: drawSDFPrimitives(); break;
    }
  }

  function arrow(x1, y1, x2, y2, color, lw) {
    g.strokeStyle = color; g.lineWidth = lw || 2;
    g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
    const a = Math.atan2(y2 - y1, x2 - x1), hl = 8;
    g.fillStyle = color; g.beginPath();
    g.moveTo(x2, y2);
    g.lineTo(x2 - hl * Math.cos(a - 0.4), y2 - hl * Math.sin(a - 0.4));
    g.lineTo(x2 - hl * Math.cos(a + 0.4), y2 - hl * Math.sin(a + 0.4));
    g.fill();
  }

  /* ── #1 4表現比較 ─────────────────────── */
  function draw4Representations() {
    const panels = [
      { label: "Mesh (Wireframe)", color: "#74c0fc" },
      { label: "Point Cloud", color: "#06d6a0" },
      { label: "SDF (Contour)", color: "#ffd166" },
      { label: "Voxels", color: "#ef476f" }
    ];
    const pw = W / 4, cy = H * 0.5, r = 55;

    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("4つのシーン表現", 20, 25);

    for (let i = 0; i < 4; i++) {
      const cx = pw * i + pw / 2;
      const p = panels[i];

      // panel separator
      if (i > 0) {
        g.strokeStyle = "#9aa4b222"; g.lineWidth = 1;
        g.beginPath(); g.moveTo(pw * i, 40); g.lineTo(pw * i, H - 10); g.stroke();
      }

      // label
      g.fillStyle = p.color; g.font = "bold 11px sans-serif"; g.textAlign = "center";
      g.fillText(p.label, cx, H - 15); g.textAlign = "start";

      if (i === 0) {
        // Mesh: wireframe circle approximation
        const n = 12;
        g.strokeStyle = p.color; g.lineWidth = 1.5;
        g.beginPath();
        for (let j = 0; j <= n; j++) {
          const a = (j / n) * Math.PI * 2;
          const x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r;
          j === 0 ? g.moveTo(x, y) : g.lineTo(x, y);
        }
        g.stroke();
        // vertices
        for (let j = 0; j < n; j++) {
          const a = (j / n) * Math.PI * 2;
          g.fillStyle = p.color; g.beginPath();
          g.arc(cx + Math.cos(a) * r, cy + Math.sin(a) * r, 3, 0, Math.PI * 2); g.fill();
        }
        // diagonal edges
        g.strokeStyle = p.color + "66"; g.lineWidth = 0.8;
        for (let j = 0; j < n; j += 3) {
          const a1 = (j / n) * Math.PI * 2, a2 = ((j + 6) % n / n) * Math.PI * 2;
          g.beginPath();
          g.moveTo(cx + Math.cos(a1) * r, cy + Math.sin(a1) * r);
          g.lineTo(cx + Math.cos(a2) * r, cy + Math.sin(a2) * r);
          g.stroke();
        }
      } else if (i === 1) {
        // Point cloud
        const rng = seededRandom(42);
        for (let j = 0; j < 120; j++) {
          const a = rng() * Math.PI * 2;
          const d = r * Math.sqrt(rng()) * 0.15 + r * 0.85;
          const jitter = (rng() - 0.5) * 8;
          const x = cx + Math.cos(a) * (d + jitter);
          const y = cy + Math.sin(a) * (d + jitter);
          const dist = Math.sqrt((x - cx) ** 2 + (y - cy) ** 2);
          if (Math.abs(dist - r) < 15) {
            g.fillStyle = p.color;
            g.beginPath(); g.arc(x, y, 1.8, 0, Math.PI * 2); g.fill();
          }
        }
        // also some interior points
        for (let j = 0; j < 80; j++) {
          const a = rng() * Math.PI * 2, d = rng() * r * 0.8;
          g.fillStyle = p.color + "44";
          g.beginPath(); g.arc(cx + Math.cos(a) * d, cy + Math.sin(a) * d, 1.2, 0, Math.PI * 2); g.fill();
        }
      } else if (i === 2) {
        // SDF: distance field contour lines
        const step = 8;
        for (let x = cx - r - 30; x < cx + r + 30; x += step) {
          for (let y = cy - r - 30; y < cy + r + 30; y += step) {
            const dist = Math.sqrt((x - cx) ** 2 + (y - cy) ** 2) - r;
            const absDist = Math.abs(dist);
            if (absDist < 3) {
              g.fillStyle = p.color;
              g.fillRect(x - 1.5, y - 1.5, 3, 3);
            } else if (Math.abs(dist - 15) < 2 || Math.abs(dist + 15) < 2) {
              g.fillStyle = p.color + "33";
              g.fillRect(x - 1, y - 1, 2, 2);
            }
          }
        }
        // "d=0" label
        g.fillStyle = p.color; g.font = "9px sans-serif"; g.textAlign = "center";
        g.fillText("d=0", cx + r + 12, cy); g.textAlign = "start";
      } else {
        // Voxels
        const res = 8;
        const cellSize = (r * 2) / res;
        for (let gx = 0; gx < res; gx++) {
          for (let gy = 0; gy < res; gy++) {
            const cellCx = cx - r + (gx + 0.5) * cellSize;
            const cellCy = cy - r + (gy + 0.5) * cellSize;
            const dist = Math.sqrt((cellCx - cx) ** 2 + (cellCy - cy) ** 2);
            if (dist <= r) {
              g.fillStyle = p.color + "44";
              g.fillRect(cx - r + gx * cellSize + 1, cy - r + gy * cellSize + 1, cellSize - 2, cellSize - 2);
            }
            g.strokeStyle = p.color + "22"; g.lineWidth = 0.5;
            g.strokeRect(cx - r + gx * cellSize, cy - r + gy * cellSize, cellSize, cellSize);
          }
        }
      }
    }
    setStatus("4表現比較: Mesh / Point Cloud / SDF / Voxels — 同じ形状を異なる方法で表現");
  }

  /* ── #2 メッシュ構造 ─────────────────────── */
  function drawMeshStructure() {
    // define a simple quad (2 triangles)
    const verts = [
      [120, 100], [280, 80], [320, 220], [140, 250], [220, 160]
    ];
    const faces = [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]];
    const colors = ["#ef476f", "#06d6a0", "#ffd166", "#74c0fc"];

    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("メッシュ構造: 頂点リスト + 面インデックス", 20, 25);

    // draw faces
    for (let fi = 0; fi < faces.length; fi++) {
      const f = faces[fi];
      g.fillStyle = colors[fi] + "18";
      g.strokeStyle = colors[fi]; g.lineWidth = 1.5;
      g.beginPath();
      g.moveTo(verts[f[0]][0], verts[f[0]][1]);
      g.lineTo(verts[f[1]][0], verts[f[1]][1]);
      g.lineTo(verts[f[2]][0], verts[f[2]][1]);
      g.closePath(); g.fill(); g.stroke();
    }

    // draw vertices
    for (let i = 0; i < verts.length; i++) {
      g.fillStyle = "#ffd166"; g.beginPath();
      g.arc(verts[i][0], verts[i][1], 5, 0, Math.PI * 2); g.fill();
      g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
      g.fillText(`V${i}`, verts[i][0] + 8, verts[i][1] - 8);
    }

    // vertex list on right
    const lx = 400, ly = 55;
    g.fillStyle = "#e6edf3"; g.font = "bold 13px sans-serif";
    g.fillText("頂点リスト:", lx, ly);
    g.font = "11px monospace";
    for (let i = 0; i < verts.length; i++) {
      g.fillStyle = "#ffd166";
      g.fillText(`V${i}: (${verts[i][0]}, ${verts[i][1]})`, lx, ly + 18 + i * 16);
    }

    // face list
    const fy = ly + 110;
    g.fillStyle = "#e6edf3"; g.font = "bold 13px sans-serif";
    g.fillText("面インデックス:", lx, fy);
    g.font = "11px monospace";
    for (let i = 0; i < faces.length; i++) {
      g.fillStyle = colors[i];
      g.fillText(`F${i}: [${faces[i].join(", ")}]`, lx, fy + 18 + i * 16);
    }

    // draw connection lines from face indices to vertices
    for (let fi = 0; fi < faces.length; fi++) {
      const textY = fy + 18 + fi * 16 - 4;
      for (const vi of faces[fi]) {
        g.strokeStyle = colors[fi] + "44"; g.lineWidth = 0.8;
        g.beginPath();
        g.moveTo(lx - 5, textY);
        g.lineTo(verts[vi][0], verts[vi][1]);
        g.stroke();
      }
    }

    g.fillStyle = "#9aa4b2"; g.font = "12px sans-serif";
    g.fillText("面は頂点インデックスの組で定義される", 20, H - 15);
    setStatus("メッシュ構造: 頂点座標のリスト + 面を構成する頂点インデックスの組");
  }

  /* ── #3 面vs頂点法線 ─────────────────────── */
  function drawNormals() {
    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("面法線 vs 頂点法線", 20, 25);

    // draw a faceted shape (hexagon-ish) on left (flat) and right (smooth)
    const n = 6, r = 70;

    function drawShape(cx, cy, isSmooth, label, color) {
      const pts = [];
      for (let i = 0; i < n; i++) {
        const a = (i / n) * Math.PI * 2 - Math.PI / 2;
        pts.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r]);
      }

      // draw faces and normals
      for (let i = 0; i < n; i++) {
        const p1 = pts[i], p2 = pts[(i + 1) % n];
        const mx = (p1[0] + p2[0]) / 2, my = (p1[1] + p2[1]) / 2;

        // edge
        g.strokeStyle = color; g.lineWidth = 2;
        g.beginPath(); g.moveTo(p1[0], p1[1]); g.lineTo(p2[0], p2[1]); g.stroke();

        if (!isSmooth) {
          // face normal: perpendicular to edge
          const dx = p2[0] - p1[0], dy = p2[1] - p1[1];
          const len = Math.sqrt(dx * dx + dy * dy);
          const nx = -dy / len * 25, ny = dx / len * 25;
          arrow(mx, my, mx + nx, my + ny, "#ffd166", 1.5);
        }
      }

      if (isSmooth) {
        // vertex normals: average of adjacent face normals = radial direction
        for (let i = 0; i < n; i++) {
          const p = pts[i];
          const nx = (p[0] - cx) / r * 30, ny = (p[1] - cy) / r * 30;
          arrow(p[0], p[1], p[0] + nx, p[1] + ny, "#06d6a0", 1.5);
        }
      }

      // vertices
      for (const p of pts) {
        g.fillStyle = "#e6edf3"; g.beginPath(); g.arc(p[0], p[1], 3, 0, Math.PI * 2); g.fill();
      }

      g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif"; g.textAlign = "center";
      g.fillText(label, cx, cy + r + 30);
      g.textAlign = "start";
    }

    drawShape(W * 0.25, H * 0.5, false, "Flat Shading (面法線)", "#74c0fc");
    drawShape(W * 0.6, H * 0.5, true, "Smooth Shading (頂点法線)", "#74c0fc");

    // shading gradient comparison
    const barY = H - 55, barH = 15;
    // flat
    const bx1 = W * 0.25 - 60;
    for (let i = 0; i < 6; i++) {
      const v = Math.round((0.3 + 0.7 * (i % 2 === 0 ? 0.8 : 0.4)) * 255);
      g.fillStyle = `rgb(${v},${v},${v})`;
      g.fillRect(bx1 + i * 20, barY, 20, barH);
    }
    g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif"; g.fillText("Flat", bx1, barY - 3);

    // smooth
    const bx2 = W * 0.6 - 60;
    for (let i = 0; i < 120; i++) {
      const t = i / 120;
      const v = Math.round((0.3 + 0.7 * (0.5 + 0.5 * Math.sin(t * Math.PI * 2))) * 255);
      g.fillStyle = `rgb(${v},${v},${v})`;
      g.fillRect(bx2 + i, barY, 1, barH);
    }
    g.fillStyle = "#9aa4b2"; g.fillText("Smooth", bx2, barY - 3);

    // legend
    g.fillStyle = "#ffd166"; g.font = "11px sans-serif"; g.fillText("黄 = 面法線 (1つ/面)", W * 0.78, H * 0.4);
    g.fillStyle = "#06d6a0"; g.fillText("緑 = 頂点法線 (平均)", W * 0.78, H * 0.4 + 18);

    setStatus("面法線: 各面に1つの法線 (Flat) / 頂点法線: 隣接面の平均 (Smooth) で滑らかなシェーディング");
  }

  /* ── #4 点群密度 ─────────────────────── */
  function drawPointDensity() {
    const N = state.pointN;
    const r = 55, cy = H * 0.5;

    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText(`点群密度: N = ${N}`, 20, 25);

    // show 3 panels: N/4, N, N*4 (clamped)
    const counts = [Math.max(20, Math.round(N / 4)), N, Math.min(2000, N * 4)];
    const labels = [`N=${counts[0]}`, `N=${counts[1]}`, `N=${counts[2]}`];
    const pw = W / 3;

    for (let p = 0; p < 3; p++) {
      const cx = pw * p + pw / 2;
      const count = counts[p];
      const rng = seededRandom(123 + p);

      // reference circle outline
      g.strokeStyle = "#9aa4b233"; g.lineWidth = 1;
      g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.stroke();

      // points on circle surface + slight noise
      for (let i = 0; i < count; i++) {
        const a = rng() * Math.PI * 2;
        const jitter = (rng() - 0.5) * 6;
        const x = cx + Math.cos(a) * (r + jitter);
        const y = cy + Math.sin(a) * (r + jitter);
        const sz = count > 500 ? 1 : count > 150 ? 1.5 : 2;
        g.fillStyle = "#06d6a0"; g.beginPath();
        g.arc(x, y, sz, 0, Math.PI * 2); g.fill();
      }

      // label
      g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif"; g.textAlign = "center";
      g.fillText(labels[p], cx, cy + r + 25);
      g.textAlign = "start";

      // separator
      if (p > 0) {
        g.strokeStyle = "#9aa4b222"; g.lineWidth = 1;
        g.beginPath(); g.moveTo(pw * p, 40); g.lineTo(pw * p, H - 10); g.stroke();
      }
    }

    g.fillStyle = "#9aa4b2"; g.font = "12px sans-serif";
    g.fillText("点が多いほど形状が正確に再現される / スライダーでN調整", 20, H - 15);
    setStatus(`点群密度: N=${N} / 点数が増えると形状の再現精度が向上`);
  }

  /* ── #5 SDFレイマーチ ─────────────────────── */
  function drawSDFMarch() {
    const cx = W * 0.5, cy = H * 0.5;
    // sphere at center-right
    const sphereX = 450, sphereY = cy, sphereR = 60;

    // ray origin
    const rayOx = 60, rayOy = cy + 20;
    const rayDx = 1, rayDy = -0.05;
    const rayLen = Math.sqrt(rayDx * rayDx + rayDy * rayDy);
    const rdx = rayDx / rayLen, rdy = rayDy / rayLen;

    // draw sphere
    g.strokeStyle = "#74c0fc"; g.lineWidth = 2;
    g.beginPath(); g.arc(sphereX, sphereY, sphereR, 0, Math.PI * 2); g.stroke();
    g.fillStyle = "#74c0fc22";
    g.beginPath(); g.arc(sphereX, sphereY, sphereR, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#74c0fc"; g.font = "11px sans-serif"; g.fillText("Surface", sphereX + sphereR + 5, sphereY);

    // perform ray marching steps
    const maxSteps = 8;
    let px = rayOx, py = rayOy;
    const steps = [];
    for (let i = 0; i < maxSteps; i++) {
      const dist = Math.sqrt((px - sphereX) ** 2 + (py - sphereY) ** 2) - sphereR;
      if (dist < 1) break;
      steps.push({ x: px, y: py, d: dist });
      px += rdx * dist;
      py += rdy * dist;
    }
    steps.push({ x: px, y: py, d: 0 }); // hit point

    // show only steps up to current animation point
    const visibleSteps = Math.min(steps.length, Math.floor(state.marchStep * steps.length) + 1);

    // draw ray baseline
    g.strokeStyle = "#9aa4b244"; g.lineWidth = 1;
    g.beginPath(); g.moveTo(rayOx, rayOy); g.lineTo(rayOx + 500, rayOy + 500 * rdy); g.stroke();

    // draw march steps
    for (let i = 0; i < visibleSteps && i < steps.length; i++) {
      const s = steps[i];
      const isLast = i === steps.length - 1;

      // distance circle
      if (!isLast && s.d > 1) {
        g.strokeStyle = "#ffd16644"; g.lineWidth = 1;
        g.beginPath(); g.arc(s.x, s.y, s.d, 0, Math.PI * 2); g.stroke();
      }

      // step point
      g.fillStyle = isLast ? "#ef476f" : "#06d6a0";
      g.beginPath(); g.arc(s.x, s.y, isLast ? 5 : 3, 0, Math.PI * 2); g.fill();

      // step label
      if (!isLast) {
        g.fillStyle = "#ffd166"; g.font = "9px monospace";
        g.fillText(`d=${s.d.toFixed(0)}`, s.x - 5, s.y - s.d - 5);
      }

      // line to next step
      if (i < visibleSteps - 1 && i + 1 < steps.length) {
        g.strokeStyle = "#06d6a0"; g.lineWidth = 1.5;
        g.beginPath(); g.moveTo(s.x, s.y); g.lineTo(steps[i + 1].x, steps[i + 1].y); g.stroke();
      }
    }

    // ray origin label
    g.fillStyle = "#e6edf3"; g.font = "11px sans-serif"; g.fillText("Ray origin", rayOx - 5, rayOy + 20);

    // hit point label
    if (visibleSteps >= steps.length) {
      g.fillStyle = "#ef476f"; g.font = "11px sans-serif";
      g.fillText("Hit!", px + 8, py - 8);
    }

    // info
    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif"; g.fillText("SDF レイマーチング", 20, 25);
    g.font = "12px sans-serif"; g.fillStyle = "#9aa4b2";
    g.fillText("各ステップで d(p) だけ前進", 20, 45);
    g.fillText("表面に近づくほどステップが小さくなる", 20, 65);
    g.fillText(`Steps: ${visibleSteps}/${steps.length}`, 20, H - 15);

    setStatus(`SDFレイマーチ: ${visibleSteps}/${steps.length}ステップ / d(p)の距離だけ安全に前進`);
  }

  /* ── #6 ボクセル解像度 ─────────────────────── */
  function drawVoxelRes() {
    const res = state.voxelRes;
    const resolutions = [4, 8, 16, 32];
    const pw = W / 4, cy = H * 0.48;

    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("ボクセル解像度の比較", 20, 25);

    for (let p = 0; p < 4; p++) {
      const cx = pw * p + pw / 2;
      const r = resolutions[p];
      const isActive = r === res;
      const gridSize = Math.min(120, pw - 20);
      const cellSize = gridSize / r;
      const ox = cx - gridSize / 2, oy = cy - gridSize / 2;
      const circleR = gridSize * 0.4;

      // separator
      if (p > 0) {
        g.strokeStyle = "#9aa4b222"; g.lineWidth = 1;
        g.beginPath(); g.moveTo(pw * p, 40); g.lineTo(pw * p, H - 10); g.stroke();
      }

      // voxelize circle
      for (let gx = 0; gx < r; gx++) {
        for (let gy = 0; gy < r; gy++) {
          const cellCx = ox + (gx + 0.5) * cellSize;
          const cellCy = oy + (gy + 0.5) * cellSize;
          const dist = Math.sqrt((cellCx - cx) ** 2 + (cellCy - cy) ** 2);

          if (dist <= circleR) {
            g.fillStyle = isActive ? "#ef476f55" : "#ef476f33";
            g.fillRect(ox + gx * cellSize + 0.5, oy + gy * cellSize + 0.5, cellSize - 1, cellSize - 1);
          }

          // grid lines (only if cell is big enough)
          if (cellSize > 3) {
            g.strokeStyle = "#9aa4b215"; g.lineWidth = 0.5;
            g.strokeRect(ox + gx * cellSize, oy + gy * cellSize, cellSize, cellSize);
          }
        }
      }

      // reference circle
      g.strokeStyle = isActive ? "#ffd166" : "#ffd16644"; g.lineWidth = 1;
      g.beginPath(); g.arc(cx, cy, circleR, 0, Math.PI * 2); g.stroke();

      // label
      g.fillStyle = isActive ? "#e6edf3" : "#9aa4b2";
      g.font = isActive ? "bold 12px sans-serif" : "12px sans-serif";
      g.textAlign = "center";
      g.fillText(`${r}x${r}`, cx, oy + gridSize + 20);
      g.fillText(`(${r * r} voxels)`, cx, oy + gridSize + 36);
      g.textAlign = "start";
    }

    g.fillStyle = "#9aa4b2"; g.font = "12px sans-serif";
    g.fillText("解像度が高いほど滑らかだが、メモリ O(n³) で増加", 20, H - 15);
    setStatus(`ボクセル解像度: ${res}x${res} / 高解像度ほど正確だがメモリO(n^3)`);
  }

  /* ── #7 SDFプリミティブ ─────────────────────── */
  function drawSDFPrimitives() {
    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("SDF プリミティブ (2D断面)", 20, 25);

    const prims = [
      { name: "Sphere", formula: "d = |p| - r", color: "#74c0fc",
        sdf: (x, y) => Math.sqrt(x * x + y * y) - 0.4 },
      { name: "Box", formula: "d = |max(|p|-b, 0)|", color: "#06d6a0",
        sdf: (x, y) => {
          const dx = Math.abs(x) - 0.35, dy = Math.abs(y) - 0.35;
          return Math.sqrt(Math.max(dx, 0) ** 2 + Math.max(dy, 0) ** 2) + Math.min(Math.max(dx, dy), 0);
        }},
      { name: "Torus (断面)", formula: "d = |(|p.xz|-R, p.y)| - r", color: "#ffd166",
        sdf: (x, y) => {
          const R = 0.3, rr = 0.12;
          return Math.sqrt((Math.abs(x) - R) ** 2 + y * y) - rr;
        }}
    ];

    const pw = W / 3;
    for (let p = 0; p < 3; p++) {
      const prim = prims[p];
      const cx = pw * p + pw / 2, cy = H * 0.48;
      const size = 110;

      // separator
      if (p > 0) {
        g.strokeStyle = "#9aa4b222"; g.lineWidth = 1;
        g.beginPath(); g.moveTo(pw * p, 40); g.lineTo(pw * p, H - 10); g.stroke();
      }

      // render SDF as a heat map
      const imgSize = size * 2;
      for (let ix = 0; ix < imgSize; ix += 3) {
        for (let iy = 0; iy < imgSize; iy += 3) {
          const u = (ix / imgSize - 0.5) * 2;
          const v = (iy / imgSize - 0.5) * 2;
          const d = prim.sdf(u, v);

          // color based on distance
          if (Math.abs(d) < 0.03) {
            g.fillStyle = prim.color;
          } else if (d < 0) {
            const t = Math.min(1, -d * 3);
            const r = Math.round(t * 30), gb = Math.round(t * 50);
            g.fillStyle = `rgba(${r},${gb},${gb + 20},0.6)`;
          } else {
            // contour lines
            const ring = Math.abs(d % 0.15);
            if (ring < 0.015) {
              g.fillStyle = prim.color + "33";
            } else {
              continue;
            }
          }
          g.fillRect(cx - size + ix, cy - size + iy, 3, 3);
        }
      }

      // name and formula
      g.fillStyle = prim.color; g.font = "bold 12px sans-serif"; g.textAlign = "center";
      g.fillText(prim.name, cx, cy + size + 18);
      g.fillStyle = "#9aa4b2"; g.font = "10px monospace";
      g.fillText(prim.formula, cx, cy + size + 34);
      g.textAlign = "start";
    }

    setStatus("SDFプリミティブ: 各形状の距離関数を2D断面で可視化 / 等高線が距離を示す");
  }

  draw();
}
