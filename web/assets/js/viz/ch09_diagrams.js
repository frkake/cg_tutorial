/*
 * ch09_diagrams — 第09章 追加図解 (7件)
 * #1 逆二乗則  #2 面光源MC  #3 ペナンブラ
 * #4 シャドウマップ  #5 IBL  #6 SSAO  #7 間接照明
 */
export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const modes = [
    "逆二乗則","面光源MC","ペナンブラ",
    "シャドウマップ","IBL","SSAO","間接照明"
  ];
  let mode = 0;
  const state = { intensity: 100, samples: 8, lightSize: 60, radius: 40, distance: 150 };

  for (const m of modes) {
    ui.addButton({ label: m, onClick: () => { mode = modes.indexOf(m); draw(); }});
  }
  ui.addSlider({ label: "強度/サンプル数", min: 1, max: 200, step: 1, value: state.intensity,
    format: v => v.toFixed(0),
    onInput: v => { state.intensity = v; state.samples = Math.max(1,Math.min(64,Math.round(v/3))); draw(); }
  });
  ui.addSlider({ label: "サイズ/半径", min: 10, max: 150, step: 1, value: state.lightSize,
    format: v => v.toFixed(0),
    onInput: v => { state.lightSize = v; state.radius = v*0.7; draw(); }
  });

  function draw() {
    g.fillStyle = "#0b0f14"; g.fillRect(0,0,W,H);
    switch(mode) {
      case 0: drawInverseSquare(); break;
      case 1: drawAreaLightMC(); break;
      case 2: drawPenumbra(); break;
      case 3: drawShadowMap(); break;
      case 4: drawIBL(); break;
      case 5: drawSSAO(); break;
      case 6: drawIndirectLighting(); break;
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

  function drawInverseSquare() {
    const I = state.intensity;

    // Plot area
    const px = 80, py = 40, pw = W*0.5-40, ph = H-100;
    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("逆二乗の法則: E = I / r^2", px, 28);

    // Axes
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
    g.beginPath(); g.moveTo(px,py+ph); g.lineTo(px+pw,py+ph); g.stroke();
    g.beginPath(); g.moveTo(px,py); g.lineTo(px,py+ph); g.stroke();
    g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
    g.fillText("距離 r", px+pw/2-15, py+ph+15);
    g.fillText("E", px-15, py-5);

    // Plot E = I/r^2
    const maxR = 10;
    g.strokeStyle = "#ffd166"; g.lineWidth = 2.5; g.beginPath();
    for (let i = 1; i <= pw; i++) {
      const r = (i/pw)*maxR + 0.3;
      const e = I/(r*r);
      const normE = Math.min(1, e/I);
      const x = px+i, y = py+ph - normE*ph*0.9;
      i===1 ? g.moveTo(x,y) : g.lineTo(x,y);
    }
    g.stroke();

    // Linear for comparison
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 1; g.setLineDash([4,4]);
    g.beginPath();
    for (let i = 1; i <= pw; i++) {
      const r = (i/pw)*maxR + 0.3;
      const e = I/(r*maxR);
      const normE = Math.min(1, e/I);
      const x = px+i, y = py+ph - normE*ph*0.9;
      i===1 ? g.moveTo(x,y) : g.lineTo(x,y);
    }
    g.stroke(); g.setLineDash([]);
    g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
    g.fillText("(線形参考)", px+pw-50, py+ph*0.3);
    g.fillStyle = "#ffd166"; g.fillText("E = I/r^2", px+10, py+20);

    // Right side: sphere spreading visualization
    const rx = W*0.6, ry = H*0.5;
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("光の広がり", rx, 50);

    // Light source
    g.fillStyle = "#ffd166"; g.beginPath(); g.arc(rx+20, ry, 8, 0, Math.PI*2); g.fill();

    // Concentric circles (sphere cross-sections)
    const radii = [30, 60, 100];
    const labels = ["r", "2r", "3r"];
    for (let i = 0; i < radii.length; i++) {
      const r = radii[i];
      const alpha = 0.8 / ((i+1)*(i+1));
      g.strokeStyle = `rgba(255,209,102,${alpha})`; g.lineWidth = 2;
      g.beginPath(); g.arc(rx+20, ry, r, -0.8, 0.8); g.stroke();
      g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
      g.fillText(labels[i], rx+20+r+3, ry+4);

      // Area patch
      const patchH = 12;
      g.fillStyle = `rgba(255,209,102,${alpha*0.5})`;
      g.fillRect(rx+20+r-2, ry-patchH*(i+1)/2, 4, patchH*(i+1));
    }

    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText(`I = ${I.toFixed(0)}`, rx, H-40);
    g.fillText("面積 = 4 pi r^2 に比例して拡散", rx, H-20);

    setStatus(`逆二乗則: I=${I.toFixed(0)} / 距離2倍で明るさ1/4 / スライダーで強度変更`);
  }

  function drawAreaLightMC() {
    const N = Math.max(1, Math.min(64, Math.round(state.samples)));
    const lightW = state.lightSize * 1.5;
    const lightH = 10;
    const lightX = W*0.3, lightY = 60;

    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("面光源モンテカルロサンプリング", 20, 28);

    // Area light
    g.fillStyle = "#ffd166";
    g.fillRect(lightX - lightW/2, lightY, lightW, lightH);
    g.fillStyle = "#e6edf3"; g.font = "11px sans-serif";
    g.fillText("面光源", lightX - 15, lightY - 5);

    // Surface point
    const sx = W*0.4, sy = H - 80;
    g.fillStyle = "#74c0fc"; g.beginPath(); g.arc(sx, sy, 6, 0, Math.PI*2); g.fill();
    g.fillStyle = "#e6edf3"; g.font = "11px sans-serif"; g.fillText("P", sx+10, sy+5);

    // Surface
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(sx-120, sy+10); g.lineTo(sx+120, sy+10); g.stroke();

    // Sample points and rays
    const seed = 42;
    function pseudoRand(i) { return ((Math.sin(i*seed+i*7.3)*43758.5453)%1+1)%1; }

    let totalContrib = 0;
    for (let i = 0; i < N; i++) {
      const t = pseudoRand(i);
      const sampleX = lightX - lightW/2 + t*lightW;
      const sampleY = lightY + lightH/2;

      // Ray from sample to surface point
      const dx = sx - sampleX, dy = sy - sampleY;
      const dist = Math.sqrt(dx*dx + dy*dy);
      const cosTheta = Math.abs(dy)/dist;
      const contrib = cosTheta / (dist*dist) * 5000;
      totalContrib += contrib;

      const alpha = Math.min(0.8, contrib*2);
      g.strokeStyle = `rgba(255,209,102,${alpha})`; g.lineWidth = 1;
      g.beginPath(); g.moveTo(sampleX, sampleY); g.lineTo(sx, sy); g.stroke();

      // Sample dot
      g.fillStyle = "#fb8500"; g.beginPath(); g.arc(sampleX, sampleY, 3, 0, Math.PI*2); g.fill();
    }

    const avgContrib = totalContrib / N;

    // Info
    const ix = W*0.65, iy = 60;
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("MC 積分", ix, iy);
    g.font = "11px monospace"; g.fillStyle = "#9aa4b2";
    g.fillText(`サンプル数 N = ${N}`, ix, iy+20);
    g.fillText(`平均寄与 = ${avgContrib.toFixed(4)}`, ix, iy+40);
    g.fillText("", ix, iy+60);
    g.fillText("E(P) = 1/N * sum(Li * cos / r^2)", ix, iy+80);
    g.fillText("", ix, iy+100);
    g.fillText("N大 → 分散低下 → 収束", ix, iy+120);

    // Convergence bar
    const barX = ix, barY = iy+150, barW = 150, barH = 15;
    g.strokeStyle = "#333"; g.lineWidth = 1; g.strokeRect(barX, barY, barW, barH);
    const fillW = Math.min(1, N/64)*barW;
    g.fillStyle = "#06d6a0"; g.fillRect(barX, barY, fillW, barH);
    g.fillStyle = "#e6edf3"; g.font = "10px sans-serif";
    g.fillText("収束度", barX, barY-5);

    setStatus(`面光源MC: N=${N}サンプル / 平均寄与=${avgContrib.toFixed(4)} / スライダーでサンプル数変更`);
  }

  function drawPenumbra() {
    const lightSize = state.lightSize;

    // Area light
    const lx = W*0.4, ly = 40;
    g.fillStyle = "#ffd166";
    g.fillRect(lx - lightSize/2, ly, lightSize, 8);
    g.fillStyle = "#e6edf3"; g.font = "11px sans-serif";
    g.fillText("面光源", lx - 15, ly - 5);

    // Blocker
    const bx = W*0.35, by = 140, bw = 80, bh = 12;
    g.fillStyle = "#9aa4b2";
    g.fillRect(bx, by, bw, bh);
    g.fillStyle = "#e6edf3"; g.font = "11px sans-serif";
    g.fillText("遮蔽物", bx+bw/2-15, by-5);

    // Receiver surface
    const ry = H-60;
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(40, ry); g.lineTo(W-40, ry); g.stroke();

    // Compute shadow regions
    const leftLightEdge = lx - lightSize/2;
    const rightLightEdge = lx + lightSize/2;
    const blockerLeft = bx, blockerRight = bx + bw;

    // Umbra: fully blocked by all light points
    function projectFromLight(lightX, blockX) {
      const t = (ry - ly) / (by - ly);
      return lightX + (blockX - lightX) * t;
    }

    const umbraLeft = projectFromLight(rightLightEdge, blockerLeft);
    const umbraRight = projectFromLight(leftLightEdge, blockerRight);

    const penumbraLeft = projectFromLight(leftLightEdge, blockerLeft);
    const penumbraRight = projectFromLight(rightLightEdge, blockerRight);

    // Fully lit region
    g.fillStyle = "rgba(255,209,102,0.15)";
    g.fillRect(40, ry-8, Math.max(0,penumbraLeft-40), 8);
    g.fillRect(penumbraRight, ry-8, W-40-penumbraRight, 8);

    // Penumbra (partially lit)
    const penGrad1 = g.createLinearGradient(penumbraLeft, 0, umbraLeft, 0);
    penGrad1.addColorStop(0, "rgba(255,209,102,0.15)");
    penGrad1.addColorStop(1, "rgba(0,0,0,0.0)");
    g.fillStyle = penGrad1;
    g.fillRect(penumbraLeft, ry-8, umbraLeft-penumbraLeft, 8);

    const penGrad2 = g.createLinearGradient(umbraRight, 0, penumbraRight, 0);
    penGrad2.addColorStop(0, "rgba(0,0,0,0.0)");
    penGrad2.addColorStop(1, "rgba(255,209,102,0.15)");
    g.fillStyle = penGrad2;
    g.fillRect(umbraRight, ry-8, penumbraRight-umbraRight, 8);

    // Shadow rays from light edges to blocker edges
    g.strokeStyle = "rgba(239,71,111,0.4)"; g.lineWidth = 1; g.setLineDash([3,3]);
    g.beginPath(); g.moveTo(leftLightEdge, ly+8); g.lineTo(penumbraLeft, ry); g.stroke();
    g.beginPath(); g.moveTo(leftLightEdge, ly+8); g.lineTo(umbraRight, ry); g.stroke();
    g.beginPath(); g.moveTo(rightLightEdge, ly+8); g.lineTo(penumbraRight, ry); g.stroke();
    g.beginPath(); g.moveTo(rightLightEdge, ly+8); g.lineTo(umbraLeft, ry); g.stroke();
    g.setLineDash([]);

    // Labels on receiver
    g.fillStyle = "#e6edf3"; g.font = "10px sans-serif";
    if (umbraLeft < umbraRight) {
      g.fillStyle = "#ff6b6b"; g.fillText("本影 (Umbra)", (umbraLeft+umbraRight)/2-30, ry+18);
    }
    g.fillStyle = "#fb8500";
    g.fillText("半影", (penumbraLeft+umbraLeft)/2-10, ry+18);
    g.fillText("半影", (umbraRight+penumbraRight)/2-10, ry+18);
    g.fillStyle = "#ffd166";
    g.fillText("全照", penumbraLeft-50, ry+18);
    g.fillText("全照", penumbraRight+10, ry+18);

    // Info
    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText(`光源サイズ: ${lightSize.toFixed(0)} / 大きい光源 → 広いペナンブラ`, 20, H-15);

    setStatus(`ペナンブラ: 光源サイズ=${lightSize.toFixed(0)} / 面光源→本影+半影 / スライダーで光源サイズ変更`);
  }

  function drawShadowMap() {
    const halfW = W/2 - 15;

    // Pass 1: Light POV
    g.fillStyle = "#e6edf3"; g.font = "bold 13px sans-serif";
    g.fillText("Pass 1: ライト視点 → 深度バッファ", 20, 25);

    // Light
    g.fillStyle = "#ffd166"; g.beginPath(); g.arc(60, 60, 10, 0, Math.PI*2); g.fill();
    g.fillStyle = "#e6edf3"; g.font = "10px sans-serif"; g.fillText("Light", 75, 65);

    // Scene from light POV
    const sceneY = 80;
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
    g.strokeRect(20, sceneY, halfW-10, 120);

    // Objects in scene
    g.fillStyle = "#74c0fc"; g.fillRect(60, sceneY+30, 40, 50);
    g.fillStyle = "#06d6a0"; g.fillRect(140, sceneY+60, 50, 30);
    g.fillStyle = "#8338ec"; g.fillRect(200, sceneY+20, 30, 70);

    // Depth rays from light
    g.strokeStyle = "rgba(255,209,102,0.3)"; g.lineWidth = 1;
    for (let i = 0; i < 8; i++) {
      const x = 40 + i*(halfW-50)/8;
      g.beginPath(); g.moveTo(60, 60); g.lineTo(x, sceneY+100); g.stroke();
    }

    // Depth buffer visualization
    const dbY = sceneY + 140;
    g.fillStyle = "#e6edf3"; g.font = "11px sans-serif";
    g.fillText("深度バッファ", 20, dbY);
    const dbW = halfW-10, dbH = 25;
    for (let i = 0; i < 16; i++) {
      const w = dbW/16;
      const depths = [0.9,0.8,0.3,0.3,0.3,0.3,0.7,0.6,0.5,0.5,0.5,0.2,0.2,0.2,0.7,0.9];
      const d = depths[i];
      const v = Math.round(d*255);
      g.fillStyle = `rgb(${v},${v},${v})`;
      g.fillRect(20+i*w, dbY+8, w-1, dbH);
    }

    // Pass 2: Camera POV
    const p2x = W/2+10;
    g.fillStyle = "#e6edf3"; g.font = "bold 13px sans-serif";
    g.fillText("Pass 2: カメラ視点 → 深度比較", p2x, 25);

    // Camera
    g.fillStyle = "#74c0fc"; g.beginPath(); g.arc(p2x+20, 60, 10, 0, Math.PI*2); g.fill();
    g.fillStyle = "#e6edf3"; g.font = "10px sans-serif"; g.fillText("Camera", p2x+35, 65);

    // Scene from camera
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
    g.strokeRect(p2x, sceneY, halfW-10, 120);

    // Same objects, different view
    g.fillStyle = "#74c0fc"; g.fillRect(p2x+30, sceneY+40, 45, 50);
    g.fillStyle = "#06d6a0"; g.fillRect(p2x+120, sceneY+50, 55, 35);
    g.fillStyle = "#8338ec"; g.fillRect(p2x+210, sceneY+25, 35, 65);

    // Shadow/lit areas on ground
    const groundY = sceneY + 95;
    g.fillStyle = "rgba(0,0,0,0.5)"; g.fillRect(p2x+75, groundY, 45, 10); // shadow
    g.fillStyle = "rgba(255,209,102,0.15)"; g.fillRect(p2x+30, groundY, 45, 10); // lit
    g.fillStyle = "rgba(255,209,102,0.15)"; g.fillRect(p2x+170, groundY, 70, 10);

    // Depth comparison
    const compY = dbY;
    g.fillStyle = "#e6edf3"; g.font = "11px sans-serif";
    g.fillText("深度比較", p2x, compY);

    g.font = "10px monospace"; g.fillStyle = "#9aa4b2";
    g.fillText("fragment_depth > shadow_depth ?", p2x, compY+22);
    g.fillStyle = "#ff6b6b"; g.fillText("  YES → 影の中", p2x, compY+38);
    g.fillStyle = "#51cf66"; g.fillText("  NO  → 照らされている", p2x, compY+54);

    // Bottom info
    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText("バイアス: z-fighting防止のため少量のオフセットを加える", 20, H-15);

    setStatus("シャドウマップ: Pass1=ライト深度記録 / Pass2=カメラ描画時に深度比較 → 影判定");
  }

  function drawIBL() {
    // Environment map strip
    const stripX = 30, stripY = 30, stripW = W-60, stripH = 50;
    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("IBL (Image-Based Lighting)", stripX, 22);

    // Fake environment strip with gradient
    for (let i = 0; i < stripW; i++) {
      const t = i/stripW;
      const r = Math.sin(t*Math.PI*3)*0.3+0.2;
      const gg = Math.sin(t*Math.PI*2+1)*0.2+0.3;
      const b = Math.cos(t*Math.PI*4)*0.2+0.5;
      g.fillStyle = `rgb(${(r*255)|0},${(gg*255)|0},${(b*255)|0})`;
      g.fillRect(stripX+i, stripY, 1, stripH);
    }
    g.strokeStyle = "#333"; g.lineWidth = 1; g.strokeRect(stripX, stripY, stripW, stripH);
    g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
    g.fillText("環境マップ (equirectangular)", stripX, stripY+stripH+12);

    // Surface point
    const spx = W*0.3, spy = H*0.6;

    // Diffuse IBL (left)
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("Diffuse IBL", 40, spy-80);
    g.fillStyle = "#74c0fc"; g.beginPath(); g.arc(spx-80, spy, 6, 0, Math.PI*2); g.fill();
    // Many rays (hemisphere sampling)
    for (let i = 0; i < 12; i++) {
      const a = (i/12)*Math.PI - Math.PI/2;
      if (a < -Math.PI/2 || a > Math.PI/2) continue;
      const rx = spx-80 + Math.cos(a)*80, ry = spy - Math.sin(a)*80;
      g.strokeStyle = "rgba(116,192,252,0.3)"; g.lineWidth = 1;
      g.beginPath(); g.moveTo(spx-80, spy); g.lineTo(rx, ry); g.stroke();
    }
    g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
    g.fillText("多方向サンプル", spx-130, spy+30);
    g.fillText("→ ぼけた反射", spx-130, spy+45);

    // Specular IBL (right)
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("Specular IBL", W*0.55, spy-80);
    g.fillStyle = "#ef476f"; g.beginPath(); g.arc(spx+120, spy, 6, 0, Math.PI*2); g.fill();
    // Few concentrated rays
    for (let i = 0; i < 5; i++) {
      const a = (i/5)*0.4 - 0.2 + Math.PI*0.3;
      const rx = spx+120 + Math.cos(a)*90, ry = spy - Math.sin(a)*90;
      g.strokeStyle = "rgba(239,71,111,0.6)"; g.lineWidth = 1.5;
      g.beginPath(); g.moveTo(spx+120, spy); g.lineTo(rx, ry); g.stroke();
    }
    g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
    g.fillText("集中サンプル", spx+80, spy+30);
    g.fillText("→ 鋭い反射", spx+80, spy+45);

    // Roughness → mipmap level
    const mipY = H-80;
    g.fillStyle = "#e6edf3"; g.font = "bold 11px sans-serif";
    g.fillText("ラフネスとミップマップレベル", 30, mipY);
    const mipLevels = ["Mip 0 (鏡面)", "Mip 1", "Mip 2", "Mip 3", "Mip 4 (拡散)"];
    const mipColors = ["#ef476f","#fb8500","#ffd166","#06d6a0","#74c0fc"];
    for (let i = 0; i < 5; i++) {
      const bw = (5-i)*20 + 20;
      g.fillStyle = mipColors[i];
      g.fillRect(30+i*110, mipY+15, bw, 15);
      g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
      g.fillText(mipLevels[i], 30+i*110, mipY+42);
    }

    // Surface line
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(spx-180, spy+8); g.lineTo(spx+220, spy+8); g.stroke();

    setStatus("IBL: 環境マップからライティング / Diffuse=広域サンプル, Specular=集中サンプル");
  }

  function drawSSAO() {
    const radius = state.radius;
    const cx = W*0.35, cy = H*0.5;

    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("SSAO (Screen-Space Ambient Occlusion)", 20, 25);

    // Surface with geometry
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 2;
    g.beginPath();
    g.moveTo(40, cy+30);
    g.lineTo(cx-40, cy+30);
    g.lineTo(cx-40, cy-50);
    g.lineTo(cx-20, cy-50);
    g.lineTo(cx-20, cy+30);
    g.lineTo(cx+100, cy+30);
    g.stroke();

    // Fill the geometry
    g.fillStyle = "rgba(154,164,178,0.1)";
    g.beginPath();
    g.moveTo(40, cy+30); g.lineTo(cx-40, cy+30); g.lineTo(cx-40, cy-50);
    g.lineTo(cx-20, cy-50); g.lineTo(cx-20, cy+30); g.lineTo(cx+100, cy+30);
    g.lineTo(cx+100, cy+60); g.lineTo(40, cy+60); g.closePath(); g.fill();

    // Sample point (at corner)
    const spx = cx-20, spy = cy+30;
    g.fillStyle = "#ffd166"; g.beginPath(); g.arc(spx, spy, 5, 0, Math.PI*2); g.fill();
    g.fillStyle = "#e6edf3"; g.font = "10px sans-serif"; g.fillText("P", spx+8, spy-5);

    // Hemisphere
    g.strokeStyle = "rgba(116,192,252,0.3)"; g.lineWidth = 1;
    g.beginPath(); g.arc(spx, spy, radius, -Math.PI, 0); g.stroke();

    // Sample rays
    const numRays = 16;
    let occluded = 0;
    const seed = 17;
    function pseudoRand(i) { return ((Math.sin(i*seed+i*5.3)*43758.5453)%1+1)%1; }

    for (let i = 0; i < numRays; i++) {
      const a = -(pseudoRand(i)*Math.PI);
      const r = pseudoRand(i+100)*radius;
      const rx = spx + Math.cos(a)*r;
      const ry = spy + Math.sin(a)*r;

      // Check if ray hits geometry (simplified: left wall)
      const hitsWall = rx < cx-20 && ry < cy+30 && ry > cy-50;

      if (hitsWall) {
        g.strokeStyle = "#ff6b6b"; g.lineWidth = 1.5;
        occluded++;
      } else {
        g.strokeStyle = "#51cf66"; g.lineWidth = 1;
      }
      g.beginPath(); g.moveTo(spx, spy); g.lineTo(rx, ry); g.stroke();

      // End dot
      g.fillStyle = hitsWall ? "#ff6b6b" : "#51cf66";
      g.beginPath(); g.arc(rx, ry, 3, 0, Math.PI*2); g.fill();
    }

    const aoFactor = 1 - occluded/numRays;

    // Info panel
    const ix = W*0.55, iy = 50;
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("AO 計算", ix, iy);
    g.font = "11px monospace"; g.fillStyle = "#9aa4b2";
    g.fillText(`半径: ${radius.toFixed(0)} px`, ix, iy+22);
    g.fillText(`サンプル数: ${numRays}`, ix, iy+42);
    g.fillText(`遮蔽: ${occluded} / ${numRays}`, ix, iy+62);

    g.fillStyle = aoFactor > 0.7 ? "#51cf66" : aoFactor > 0.3 ? "#ffd166" : "#ff6b6b";
    g.font = "bold 16px monospace";
    g.fillText(`AO = ${aoFactor.toFixed(2)}`, ix, iy+92);

    // Visual AO result
    const rY = iy+120;
    g.fillStyle = "#e6edf3"; g.font = "11px sans-serif";
    g.fillText("結果: 角や隙間が暗くなる", ix, rY);

    // Show a gradient bar from dark to light
    const barX = ix, barY = rY+15, barW = 180, barH = 30;
    for (let i = 0; i < barW; i++) {
      const t = i/barW;
      const v = Math.round(t*200);
      g.fillStyle = `rgb(${v},${v},${v})`;
      g.fillRect(barX+i, barY, 1, barH);
    }
    // Marker for current AO
    const markerX = barX + aoFactor*barW;
    g.fillStyle = "#ffd166";
    g.beginPath(); g.moveTo(markerX, barY-5); g.lineTo(markerX-5, barY-12); g.lineTo(markerX+5, barY-12); g.fill();
    g.fillStyle = "#9aa4b2"; g.font = "9px sans-serif";
    g.fillText("暗い", barX, barY+barH+12);
    g.fillText("明るい", barX+barW-25, barY+barH+12);

    // Legend
    g.fillStyle = "#51cf66"; g.fillText("緑: 遮蔽なし", ix, rY+75);
    g.fillStyle = "#ff6b6b"; g.fillText("赤: ジオメトリに衝突", ix, rY+90);

    setStatus(`SSAO: 半径=${radius.toFixed(0)} / AO=${aoFactor.toFixed(2)} / 近傍ジオメトリで暗くなる`);
  }

  function drawIndirectLighting() {
    g.fillStyle = "#e6edf3"; g.font = "bold 14px sans-serif";
    g.fillText("間接照明 (Global Illumination)", 20, 25);

    // Light source
    const lx = 100, ly = 50;
    g.fillStyle = "#ffd166"; g.beginPath(); g.arc(lx, ly, 12, 0, Math.PI*2); g.fill();
    g.fillStyle = "#e6edf3"; g.font = "11px sans-serif"; g.fillText("光源", lx+15, ly+5);

    // Surface A
    const ax = 180, ay = 160;
    g.fillStyle = "#74c0fc"; g.fillRect(ax-25, ay, 50, 10);
    g.fillStyle = "#e6edf3"; g.font = "11px sans-serif"; g.fillText("面 A", ax-10, ay+25);

    // Surface B
    const bx = 350, by = 220;
    g.fillStyle = "#06d6a0"; g.fillRect(bx-25, by, 50, 10);
    g.fillStyle = "#e6edf3"; g.fillText("面 B", bx-10, by+25);

    // Eye
    const ex = 500, ey = 120;
    g.fillStyle = "#e6edf3"; g.beginPath(); g.arc(ex, ey, 8, 0, Math.PI*2); g.fill();
    g.font = "11px sans-serif"; g.fillText("Eye", ex+12, ey+5);

    // Light paths
    // Direct: light → A
    arrow(lx+12, ly+5, ax-5, ay, "#ffd166", 2);
    g.fillStyle = "#ffd166"; g.font = "9px sans-serif"; g.fillText("直接光", (lx+ax)/2-20, (ly+ay)/2-10);

    // 1-bounce: A → B
    arrow(ax+10, ay+10, bx-10, by, "#74c0fc", 2);
    g.fillStyle = "#74c0fc"; g.fillText("1回反射", (ax+bx)/2-10, (ay+by)/2-10);

    // 2-bounce: B → eye
    arrow(bx+10, by+5, ex-10, ey+5, "#06d6a0", 1.5);
    g.fillStyle = "#06d6a0"; g.fillText("2回反射", (bx+ex)/2, (by+ey)/2+10);

    // Direct to eye from A
    g.setLineDash([4,3]);
    arrow(ax+20, ay, ex-10, ey, "rgba(255,209,102,0.4)", 1);
    g.setLineDash([]);

    // Contribution bars
    const barX = 60, barY = H-120, barW = W-120, barH = 25;
    g.fillStyle = "#e6edf3"; g.font = "bold 12px sans-serif";
    g.fillText("各バウンスの寄与", barX, barY-10);

    const contributions = [
      { label: "直接光", value: 0.7, color: "#ffd166" },
      { label: "1-bounce", value: 0.2, color: "#74c0fc" },
      { label: "2-bounce", value: 0.08, color: "#06d6a0" },
      { label: "3-bounce+", value: 0.02, color: "#8338ec" },
    ];

    let totalW = 0;
    for (const c of contributions) {
      const w = c.value * barW;
      g.fillStyle = c.color;
      g.fillRect(barX + totalW, barY, w, barH);
      if (w > 40) {
        g.fillStyle = "#0b0f14"; g.font = "9px sans-serif";
        g.fillText(c.label, barX + totalW + 3, barY + 16);
      }
      totalW += w;
    }
    g.strokeStyle = "#333"; g.lineWidth = 1; g.strokeRect(barX, barY, barW, barH);

    // Percentage labels
    g.fillStyle = "#9aa4b2"; g.font = "10px sans-serif";
    let cx2 = barX;
    for (const c of contributions) {
      const w = c.value * barW;
      g.fillText(`${(c.value*100).toFixed(0)}%`, cx2 + w/2 - 8, barY + barH + 14);
      cx2 += w;
    }

    g.fillStyle = "#9aa4b2"; g.font = "11px sans-serif";
    g.fillText("バウンス回数が増えるほど寄与は急減 / 多くの場合2-3バウンスで十分", barX, H-10);

    setStatus("間接照明: 直接光=70% / 1-bounce=20% / 2-bounce=8% / バウンスごとに急速に減衰");
  }

  draw();
}
