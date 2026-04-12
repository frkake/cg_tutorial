/*
 * ch06_diagrams — 第06章 レイトレーシング 追加図解 (5件)
 * #1 反射レイ  #2 屈折レイ  #3 レイツリー
 * #4 再帰深度  #5 フレネル効果
 */
export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const modes = [
    "反射レイ","屈折レイ","レイツリー",
    "再帰深度","フレネル効果"
  ];
  let mode = 0;
  const state = { incidentAngle: 0.8, ior: 1.5, maxDepth: 3 };
  let dragActive = false, dragX = 0, dragY = 0;

  for (const m of modes) {
    ui.addButton({ label: m, onClick: () => { mode = modes.indexOf(m); draw(); }});
  }
  ui.addSlider({ label: "入射角", min: 0.1, max: Math.PI/2-0.05, step: 0.01, value: state.incidentAngle,
    format: v => `${(v*180/Math.PI).toFixed(0)}°`,
    onInput: v => { state.incidentAngle = v; draw(); }
  });
  ui.addSlider({ label: "屈折率 (IOR)", min: 1.0, max: 3.0, step: 0.01, value: state.ior,
    format: v => v.toFixed(2),
    onInput: v => { state.ior = v; draw(); }
  });
  ui.addSlider({ label: "最大深度", min: 1, max: 5, step: 1, value: state.maxDepth,
    format: v => `${v}`,
    onInput: v => { state.maxDepth = v; draw(); }
  });

  /* ---- helpers ---- */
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

  function label(txt,x,y,color,font) {
    g.fillStyle = color||"#e6edf3"; g.font = font||"12px sans-serif";
    g.fillText(txt,x,y);
  }

  function dot(x,y,r,color) {
    g.fillStyle = color; g.beginPath(); g.arc(x,y,r,0,Math.PI*2); g.fill();
  }

  function vec2norm(x,y) {
    const l = Math.sqrt(x*x+y*y);
    return l>0?[x/l,y/l]:[0,0];
  }

  /* ---- #1 反射レイ ---- */
  function drawReflection() {
    const cx = W*0.4, surfY = H*0.55;
    const len = 150;
    const theta = state.incidentAngle;

    // surface line
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(cx-200,surfY); g.lineTo(cx+200,surfY); g.stroke();

    // normal n (pointing up)
    const nx = 0, ny = -1;
    arrow(cx, surfY, cx, surfY-120, "#51cf66", 2.5);
    label("n", cx+8, surfY-115, "#51cf66", "bold 14px sans-serif");

    // incident ray d (coming from upper-left)
    const dx = Math.sin(theta), dy = Math.cos(theta); // d points downward-right
    const ix = cx - dx*len, iy = surfY - dy*len;
    arrow(ix, iy, cx, surfY, "#ff6b6b", 2.5);
    label("d (入射)", ix-10, iy-10, "#ff6b6b", "bold 12px sans-serif");

    // reflect: r = d - 2(d.n)n
    // d = (sin(theta), cos(theta)) going down; n = (0,-1)
    const dVec = [dx, dy]; // incoming direction (toward surface)
    const nVec = [0, -1];  // surface normal
    const dDotN = dVec[0]*nVec[0] + dVec[1]*nVec[1]; // = -cos(theta)
    const rx = dVec[0] - 2*dDotN*nVec[0];
    const ry = dVec[1] - 2*dDotN*nVec[1];
    arrow(cx, surfY, cx+rx*len, surfY+ry*len, "#74c0fc", 2.5);
    label("r (反射)", cx+rx*len+5, surfY+ry*len-10, "#74c0fc", "bold 12px sans-serif");

    // decomposition: tangential and normal components
    // d_n = (d.n)n
    const dnx = dDotN*nVec[0], dny = dDotN*nVec[1];
    // d_t = d - d_n
    const dtx = dVec[0]-dnx, dty = dVec[1]-dny;

    // show decomposition from hit point
    g.setLineDash([4,4]);
    g.strokeStyle = "#ffd166"; g.lineWidth = 1.5;
    g.beginPath(); g.moveTo(cx,surfY); g.lineTo(cx+dnx*80,surfY+dny*80); g.stroke();
    g.strokeStyle = "#8338ec";
    g.beginPath(); g.moveTo(cx,surfY); g.lineTo(cx+dtx*80,surfY+dty*80); g.stroke();
    g.setLineDash([]);

    // angle arcs
    g.strokeStyle = "#ffd166"; g.lineWidth = 1;
    g.beginPath(); g.arc(cx,surfY,35, -Math.PI/2, -Math.PI/2+theta); g.stroke();
    g.strokeStyle = "#74c0fc";
    g.beginPath(); g.arc(cx,surfY,40, -Math.PI/2-theta, -Math.PI/2); g.stroke();

    // formulas on right
    const fx = W*0.65;
    label("反射の法則", fx, 40, "#e6edf3", "bold 14px sans-serif");
    label("r = d - 2(d·n)n", fx, 70, "#e6edf3", "13px monospace");
    label(`θi = ${(theta*180/Math.PI).toFixed(1)}°`, fx, 100, "#ffd166", "12px sans-serif");
    label(`θr = ${(theta*180/Math.PI).toFixed(1)}°  (= θi)`, fx, 120, "#74c0fc", "12px sans-serif");
    label(`d·n = ${dDotN.toFixed(3)}`, fx, 150, "#9aa4b2", "12px monospace");

    label("法線成分 d_n", fx, 185, "#ffd166", "11px sans-serif");
    label("接線成分 d_t", fx, 205, "#8338ec", "11px sans-serif");
    label("反射 = d_t - d_n (法線成分を反転)", fx, 230, "#9aa4b2", "11px sans-serif");

    // surface label
    label("表面", cx+150, surfY+20, "#9aa4b2", "12px sans-serif");

    setStatus(`反射レイ: θ=${(theta*180/Math.PI).toFixed(1)}° / r = d - 2(d·n)n / 入射角=反射角`);
  }

  /* ---- #2 屈折レイ ---- */
  function drawRefraction() {
    const cx = W*0.4, surfY = H*0.45;
    const len = 140;
    const theta1 = state.incidentAngle;
    const n1 = 1.0, n2 = state.ior;
    const eta = n1/n2;

    // surface
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(cx-200,surfY); g.lineTo(cx+200,surfY); g.stroke();

    // media labels
    g.fillStyle = "rgba(116,192,252,0.05)";
    g.fillRect(cx-200,surfY,400,H-surfY);
    label(`n₁ = ${n1.toFixed(2)} (空気)`, cx-190, surfY-15, "#9aa4b2", "11px sans-serif");
    label(`n₂ = ${n2.toFixed(2)}`, cx-190, surfY+20, "#118ab2", "11px sans-serif");

    // normal
    arrow(cx, surfY, cx, surfY-100, "#51cf66", 2);
    label("n", cx+8, surfY-95, "#51cf66", "bold 12px sans-serif");

    // incident
    const dx = Math.sin(theta1), dy = Math.cos(theta1);
    arrow(cx-dx*len, surfY-dy*len, cx, surfY, "#ff6b6b", 2.5);
    label("d", cx-dx*len-15, surfY-dy*len, "#ff6b6b", "bold 12px sans-serif");

    // Snell: sin(theta2) = (n1/n2)*sin(theta1)
    const sinT2 = eta * Math.sin(theta1);
    const totalInternalReflection = sinT2 > 1.0;

    // reflected ray (always shown)
    const rAngle = theta1;
    const rrx = Math.sin(rAngle), rry = -Math.cos(rAngle);
    arrow(cx, surfY, cx+rrx*len*0.6, surfY+rry*len*0.6, "#74c0fc", 1.5);
    label("反射", cx+rrx*len*0.6+5, surfY+rry*len*0.6, "#74c0fc", "10px sans-serif");

    if (!totalInternalReflection) {
      const theta2 = Math.asin(sinT2);
      const tx = Math.sin(theta2), ty = Math.cos(theta2);
      arrow(cx, surfY, cx+tx*len, surfY+ty*len, "#06d6a0", 2.5);
      label("t (屈折)", cx+tx*len+5, surfY+ty*len-10, "#06d6a0", "bold 12px sans-serif");

      // angle arcs
      g.strokeStyle = "#ffd166"; g.lineWidth = 1;
      g.beginPath(); g.arc(cx,surfY,30, -Math.PI/2, -Math.PI/2+theta1); g.stroke();
      label(`θ₁=${(theta1*180/Math.PI).toFixed(1)}°`, cx+35, surfY-25, "#ffd166", "10px sans-serif");

      g.strokeStyle = "#06d6a0";
      g.beginPath(); g.arc(cx,surfY,30, Math.PI/2-theta2, Math.PI/2); g.stroke();
      label(`θ₂=${(theta2*180/Math.PI).toFixed(1)}°`, cx+35, surfY+25, "#06d6a0", "10px sans-serif");
    }

    // formula panel
    const fx = W*0.65;
    label("スネルの法則", fx, 40, "#e6edf3", "bold 14px sans-serif");
    label("n₁ sin θ₁ = n₂ sin θ₂", fx, 65, "#e6edf3", "13px monospace");
    label(`η = n₁/n₂ = ${eta.toFixed(3)}`, fx, 95, "#9aa4b2", "12px monospace");
    label(`sin θ₂ = η sin θ₁ = ${sinT2.toFixed(3)}`, fx, 115, "#9aa4b2", "12px monospace");

    if (totalInternalReflection) {
      label("全反射!", fx, 150, "#ff6b6b", "bold 16px sans-serif");
      label(`sin θ₂ = ${sinT2.toFixed(2)} > 1.0`, fx, 175, "#ff6b6b", "12px sans-serif");
      const critAngle = Math.asin(1/n2)*180/Math.PI;
      label(`臨界角 = ${critAngle.toFixed(1)}°`, fx, 195, "#ffd166", "12px sans-serif");
      label(`θ₁ = ${(theta1*180/Math.PI).toFixed(1)}° > 臨界角`, fx, 215, "#ffd166", "12px sans-serif");
    } else {
      const theta2 = Math.asin(sinT2);
      label(`θ₂ = ${(theta2*180/Math.PI).toFixed(1)}°`, fx, 145, "#06d6a0", "12px monospace");
      const critAngle = Math.asin(Math.min(1,1/n2))*180/Math.PI;
      label(`臨界角 = ${critAngle.toFixed(1)}°`, fx, 175, "#9aa4b2", "11px sans-serif");
    }

    setStatus(`屈折レイ: θ₁=${(theta1*180/Math.PI).toFixed(1)}° IOR=${n2.toFixed(2)} / ${totalInternalReflection?"全反射!":"屈折角="+Math.asin(sinT2).toFixed(1)+"rad"}`);
  }

  /* ---- #3 レイツリー ---- */
  function drawRayTree() {
    const treeData = [
      // level, x, y, type, label
      { level:0, type:"primary", label:"Primary Ray" },
    ];

    const maxD = state.maxDepth;

    // draw tree top-down
    const startX = W*0.35, startY = 40;
    const levelH = 70, branchW = 120;

    function drawNode(x, y, depth, type) {
      if (depth > maxD) return;

      const colors = {
        primary: "#ffd166",
        reflection: "#74c0fc",
        shadow: "#fb8500",
        refraction: "#06d6a0"
      };
      const col = colors[type] || "#e6edf3";

      // node circle
      dot(x, y, 8, col);
      g.fillStyle = "#0b0f14"; g.font = "bold 9px sans-serif"; g.textAlign = "center";
      g.fillText(depth.toString(), x, y+3); g.textAlign = "start";

      const labelMap = { primary:"Hit", reflection:"Reflect Hit", shadow:"Shadow", refraction:"Refract Hit" };
      label(labelMap[type]||type, x+12, y+4, col, "10px sans-serif");

      if (depth >= maxD) {
        label("(max)", x+12, y+18, "rgba(154,164,178,0.5)", "9px sans-serif");
        return;
      }

      // children
      const childY = y + levelH;
      const spread = branchW / (depth+1);

      // reflection branch
      const rx = x - spread;
      arrow(x, y+10, rx, childY-10, "#74c0fc", 1.5);
      label("反射", (x+rx)/2-25, (y+childY)/2, "#74c0fc", "9px sans-serif");
      drawNode(rx, childY, depth+1, "reflection");

      // shadow ray (leaf)
      const sx = x + spread * 0.5;
      arrow(x, y+10, sx, childY-10, "#fb8500", 1.5);
      label("影", (x+sx)/2+5, (y+childY)/2, "#fb8500", "9px sans-serif");
      dot(sx, childY, 6, "#fb8500");
      label(depth<maxD-1?"Light?":"Light?", sx+10, childY+4, "#fb8500", "9px sans-serif");

      // refraction branch (only at first level)
      if (depth === 0) {
        const tx = x + spread * 1.2;
        arrow(x, y+10, tx, childY-10, "#06d6a0", 1.5);
        label("屈折", (x+tx)/2+5, (y+childY)/2-10, "#06d6a0", "9px sans-serif");
        drawNode(tx, childY, depth+1, "refraction");
      }
    }

    // camera icon
    label("Camera", startX-30, startY-5, "#9aa4b2", "10px sans-serif");
    arrow(startX, startY, startX, startY+levelH-15, "#ffd166", 2);
    label("Primary", startX+8, startY+levelH/2, "#ffd166", "10px sans-serif");

    drawNode(startX, startY+levelH, 0, "primary");

    // legend
    const lx = W-180;
    label("レイツリー", lx, 40, "#e6edf3", "bold 14px sans-serif");
    label(`最大深度: ${maxD}`, lx, 65, "#9aa4b2", "12px sans-serif");
    const items = [["Primary","#ffd166"],["Reflection","#74c0fc"],["Shadow","#fb8500"],["Refraction","#06d6a0"]];
    for(let i=0;i<items.length;i++){
      dot(lx+6, 85+i*20, 5, items[i][1]);
      label(items[i][0], lx+16, 89+i*20, items[i][1], "11px sans-serif");
    }
    label("各ヒット点で反射・影・屈折", lx, 180, "#9aa4b2", "10px sans-serif");
    label("レイを再帰的に追跡", lx, 195, "#9aa4b2", "10px sans-serif");

    setStatus(`レイツリー: 深度${maxD} / Primary→反射+影+屈折を再帰的に追跡`);
  }

  /* ---- #4 再帰深度 ---- */
  function drawRecursionDepth() {
    const depths = [1,2,3,5];
    const pw = Math.floor((W-80)/4);
    const ph = H - 100;
    const oy = 55;

    for(let i=0;i<4;i++) {
      const ox = 20 + i*(pw+15);
      const d = depths[i];

      // draw a simple scene: floor + sphere-like circle + reflections
      g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
      g.strokeRect(ox,oy,pw,ph);

      // background gradient
      for(let y=0;y<ph;y++) {
        const t = y/ph;
        const r = Math.floor(11+t*10), gv = Math.floor(15+t*8), b = Math.floor(20+t*5);
        g.fillStyle = `rgb(${r},${gv},${b})`;
        g.fillRect(ox+1,oy+y,pw-2,1);
      }

      // floor
      const floorY = oy + ph*0.7;
      g.fillStyle = "rgba(154,164,178,0.15)";
      g.fillRect(ox+1,floorY,pw-2,oy+ph-floorY-1);

      // main sphere
      const scx = ox+pw/2, scy = oy+ph*0.45, sr = pw*0.22;
      const grad = g.createRadialGradient(scx-sr*0.3,scy-sr*0.3,sr*0.1,scx,scy,sr);
      grad.addColorStop(0,"#74c0fc"); grad.addColorStop(1,"#118ab2");
      g.fillStyle = grad; g.beginPath(); g.arc(scx,scy,sr,0,Math.PI*2); g.fill();

      // reflections based on depth
      if(d >= 2) {
        // floor reflection
        const rcy = floorY + (floorY-scy)*0.3;
        g.globalAlpha = 0.3;
        const grad2 = g.createRadialGradient(scx-sr*0.3,rcy-sr*0.2,sr*0.05,scx,rcy,sr*0.7);
        grad2.addColorStop(0,"#74c0fc"); grad2.addColorStop(1,"#118ab2");
        g.fillStyle = grad2; g.beginPath(); g.arc(scx,rcy,sr*0.7,0,Math.PI*2); g.fill();
        g.globalAlpha = 1;
      }
      if(d >= 3) {
        // secondary reflection highlight on sphere
        g.globalAlpha = 0.25;
        g.fillStyle = "#51cf66";
        g.beginPath(); g.arc(scx+sr*0.3,scy+sr*0.2,sr*0.3,0,Math.PI*2); g.fill();
        g.globalAlpha = 1;
      }
      if(d >= 5) {
        // subtle extra reflections
        g.globalAlpha = 0.15;
        g.fillStyle = "#ffd166";
        g.beginPath(); g.arc(scx-sr*0.2,scy-sr*0.1,sr*0.15,0,Math.PI*2); g.fill();
        g.fillStyle = "#8338ec";
        g.beginPath(); g.arc(scx+sr*0.1,scy+sr*0.4,sr*0.12,0,Math.PI*2); g.fill();
        g.globalAlpha = 1;
      }

      // highlight on sphere
      g.fillStyle = "rgba(255,255,255,0.25)";
      g.beginPath(); g.arc(scx-sr*0.3,scy-sr*0.3,sr*0.2,0,Math.PI*2); g.fill();

      label(`depth = ${d}`, ox+pw/2-25, oy+ph+18, "#e6edf3", "bold 12px sans-serif");
    }

    label("再帰深度による品質変化", 20, 28, "#e6edf3", "bold 14px sans-serif");
    label("depth=1: 直接光のみ   depth↑: 反射の反射が追加され写実性向上", 20, H-10, "#9aa4b2", "11px sans-serif");

    setStatus("再帰深度: depth=1は直接光のみ / 深度を増やすと間接光が加わりリアルに");
  }

  /* ---- #5 フレネル効果 ---- */
  function drawFresnel() {
    const gx = 60, gy = 50, gw = W-140, gh = H-120;

    // axes
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
    g.beginPath(); g.moveTo(gx,gy); g.lineTo(gx,gy+gh); g.lineTo(gx+gw,gy+gh); g.stroke();

    // axis labels
    label("反射率 R", gx-50, gy+gh/2, "#e6edf3", "12px sans-serif");
    label("入射角 θ", gx+gw/2-20, gy+gh+35, "#e6edf3", "12px sans-serif");
    label("0°", gx-5, gy+gh+15, "#9aa4b2", "10px sans-serif");
    label("90°", gx+gw-10, gy+gh+15, "#9aa4b2", "10px sans-serif");
    label("1.0", gx-25, gy+8, "#9aa4b2", "10px sans-serif");
    label("0.0", gx-25, gy+gh+5, "#9aa4b2", "10px sans-serif");

    // grid lines
    g.strokeStyle = "rgba(154,164,178,0.15)"; g.lineWidth = 0.5;
    for(let i=1;i<=4;i++){
      const y = gy+gh*(1-i/4);
      g.beginPath(); g.moveTo(gx,y); g.lineTo(gx+gw,y); g.stroke();
      label((i/4).toFixed(1), gx-25, y+4, "rgba(154,164,178,0.4)", "9px sans-serif");
    }

    // Schlick approximation: R(θ) = R0 + (1-R0)(1-cosθ)^5
    // R0 = ((n1-n2)/(n1+n2))^2
    const materials = [
      { name: "水 (1.33)", ior: 1.33, color: "#118ab2" },
      { name: "ガラス (1.5)", ior: 1.5, color: "#06d6a0" },
      { name: "ダイヤ (2.4)", ior: 2.4, color: "#ef476f" },
    ];

    for(const mat of materials) {
      const R0 = ((1-mat.ior)/(1+mat.ior))**2;
      g.strokeStyle = mat.color; g.lineWidth = 2.5; g.beginPath();
      for(let i=0;i<=gw;i++) {
        const theta = (i/gw)*(Math.PI/2);
        const cosT = Math.cos(theta);
        const R = R0 + (1-R0)*Math.pow(1-cosT, 5);
        const px = gx+i, py = gy+gh*(1-R);
        i===0 ? g.moveTo(px,py) : g.lineTo(px,py);
      }
      g.stroke();

      // R0 label
      const R0y = gy+gh*(1-R0);
      g.setLineDash([3,3]); g.strokeStyle = mat.color; g.lineWidth = 0.5;
      g.beginPath(); g.moveTo(gx,R0y); g.lineTo(gx+20,R0y); g.stroke();
      g.setLineDash([]);
      label(`R₀=${R0.toFixed(3)}`, gx+gw+8, R0y+4, mat.color, "9px sans-serif");
    }

    // legend
    const lx = gx + 30, ly = gy + 15;
    label("フレネル反射率 (Schlick 近似)", lx, ly, "#e6edf3", "bold 13px sans-serif");
    label("R(θ) = R₀ + (1-R₀)(1-cosθ)⁵", lx, ly+20, "#9aa4b2", "11px monospace");
    for(let i=0;i<materials.length;i++) {
      g.strokeStyle = materials[i].color; g.lineWidth = 2.5;
      g.beginPath(); g.moveTo(lx,ly+40+i*18); g.lineTo(lx+20,ly+40+i*18); g.stroke();
      label(materials[i].name, lx+25, ly+44+i*18, materials[i].color, "11px sans-serif");
    }

    // annotations
    const annY = gy + gh - 10;
    label("真上 → 透過", gx+10, annY-20, "#51cf66", "bold 11px sans-serif");
    arrow(gx+10, annY-15, gx+10, annY+5, "#51cf66", 1);

    label("水平 → 反射", gx+gw-80, gy+20, "#ff6b6b", "bold 11px sans-serif");
    arrow(gx+gw-30, gy+25, gx+gw-5, gy+10, "#ff6b6b", 1);

    setStatus("フレネル効果: 浅い角度ほど反射が強い / Schlick近似 R₀+（1-R₀)(1-cosθ)⁵");
  }

  /* ---- main draw ---- */
  function draw() {
    g.fillStyle = "#0b0f14"; g.fillRect(0,0,W,H);
    switch(mode) {
      case 0: drawReflection(); break;
      case 1: drawRefraction(); break;
      case 2: drawRayTree(); break;
      case 3: drawRecursionDepth(); break;
      case 4: drawFresnel(); break;
    }
  }

  draw();
}
