/*
 * ch07_diagrams — 第07章 モンテカルロ法 追加図解 (7件)
 * #1 レンダリング方程式  #2 パストレース1バウンス  #3 重要度サンプリング比較
 * #4 NEE vs ナイーブ  #5 MIS重み  #6 SPP収束  #7 接空間
 */
export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const modes = [
    "レンダリング方程式","パストレース1バウンス","重要度サンプリング比較",
    "NEE vs ナイーブ","MIS重み","SPP収束","接空間"
  ];
  let mode = 0;
  const state = { sampleCount: 16, misRatio: 0.5, angle: 0.6 };

  for (const m of modes) {
    ui.addButton({ label: m, onClick: () => { mode = modes.indexOf(m); draw(); }});
  }
  ui.addSlider({ label: "サンプル数", min: 1, max: 64, step: 1, value: state.sampleCount,
    format: v => `${v}`,
    onInput: v => { state.sampleCount = v; draw(); }
  });
  ui.addSlider({ label: "PDF比率", min: 0, max: 1, step: 0.01, value: state.misRatio,
    format: v => v.toFixed(2),
    onInput: v => { state.misRatio = v; draw(); }
  });
  ui.addSlider({ label: "角度", min: 0, max: Math.PI/2, step: 0.01, value: state.angle,
    format: v => `${(v*180/Math.PI).toFixed(0)}°`,
    onInput: v => { state.angle = v; draw(); }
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

  function roundBox(x,y,w,h,r,fill,stroke,lw) {
    g.fillStyle = fill; g.strokeStyle = stroke; g.lineWidth = lw||1.5;
    g.beginPath(); g.roundRect(x,y,w,h,r); g.fill(); g.stroke();
  }

  // seeded pseudo-random for consistent visuals
  function seededRand(seed) {
    let s = seed;
    return function() { s=(s*16807+0)%2147483647; return s/2147483647; };
  }

  /* ---- #1 レンダリング方程式 ---- */
  function drawRenderingEq() {
    const cx = W*0.35, surfY = H*0.65;

    // surface
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(cx-180,surfY); g.lineTo(cx+180,surfY); g.stroke();

    // surface point p
    dot(cx, surfY, 5, "#ffd166");
    label("p", cx-15, surfY+18, "#ffd166", "bold 13px sans-serif");

    // outgoing direction wo
    arrow(cx, surfY, cx+30, surfY-120, "#ef476f", 2.5);
    label("ωo (出射)", cx+35, surfY-115, "#ef476f", "bold 11px sans-serif");

    // hemisphere
    g.strokeStyle = "rgba(116,192,252,0.4)"; g.lineWidth = 1.5;
    g.beginPath(); g.arc(cx, surfY, 130, Math.PI, 0); g.stroke();
    label("半球 Ω", cx+90, surfY-135, "#74c0fc", "10px sans-serif");

    // incoming rays (multiple ωi)
    const nRays = 7;
    for(let i=0;i<nRays;i++) {
      const angle = Math.PI*(0.1+0.8*i/(nRays-1));
      const rx = cx + Math.cos(angle)*130, ry = surfY - Math.sin(angle)*130;
      const alpha = 0.3 + 0.4 * Math.sin(angle); // cos-weighted brightness
      g.strokeStyle = `rgba(116,192,252,${alpha})`;
      g.lineWidth = 1.5;
      g.beginPath(); g.moveTo(rx,ry); g.lineTo(cx,surfY); g.stroke();
      // small arrowhead
      const a2 = Math.atan2(surfY-ry, cx-rx);
      g.fillStyle = `rgba(116,192,252,${alpha})`;
      g.beginPath(); g.moveTo(cx,surfY);
      g.lineTo(cx-8*Math.cos(a2-0.4),surfY-8*Math.sin(a2-0.4));
      g.lineTo(cx-8*Math.cos(a2+0.4),surfY-8*Math.sin(a2+0.4)); g.fill();
    }
    label("Li(ωi)", cx-170, surfY-100, "#74c0fc", "11px sans-serif");

    // BRDF lobe
    g.fillStyle = "rgba(131,56,236,0.2)"; g.strokeStyle = "#8338ec"; g.lineWidth = 1.5;
    g.beginPath();
    for(let i=0;i<=40;i++) {
      const t = i/40;
      const a = Math.PI*0.15 + t*(Math.PI*0.4);
      const lobeR = 60 * Math.pow(Math.cos(a - Math.PI*0.35), 8) + 15;
      const px = cx + Math.cos(a)*lobeR, py = surfY - Math.sin(a)*lobeR;
      i===0?g.moveTo(px,py):g.lineTo(px,py);
    }
    g.lineTo(cx,surfY); g.closePath(); g.fill(); g.stroke();
    label("fr(ωi,ωo)", cx-80, surfY-40, "#8338ec", "bold 11px sans-serif");

    // normal
    arrow(cx, surfY, cx, surfY-140, "#51cf66", 1.5);
    label("n", cx+8, surfY-138, "#51cf66", "11px sans-serif");

    // cos theta bracket
    g.strokeStyle = "#ffd166"; g.lineWidth = 1;
    g.beginPath(); g.arc(cx,surfY,25, -Math.PI/2, -Math.PI/2+0.5); g.stroke();
    label("cosθ", cx+28, surfY-20, "#ffd166", "10px sans-serif");

    // equation on right
    const fx = W*0.62;
    label("レンダリング方程式", fx, 40, "#e6edf3", "bold 14px sans-serif");
    label("Lo(p,ωo) = Le(p,ωo) +", fx, 70, "#e6edf3", "12px monospace");
    label("  ∫_Ω fr(p,ωi,ωo) Li(p,ωi) (n·ωi) dωi", fx, 90, "#e6edf3", "11px monospace");
    label("", fx, 115);
    const parts = [
      ["Lo","出射輝度 (求めたい値)","#ef476f"],
      ["Le","自発光","#fb8500"],
      ["fr","BRDF (材質の反射特性)","#8338ec"],
      ["Li","入射輝度","#74c0fc"],
      ["n·ωi","cosθ (幾何減衰)","#ffd166"],
      ["∫_Ω dωi","半球上の積分","#9aa4b2"],
    ];
    for(let i=0;i<parts.length;i++) {
      label(`${parts[i][0]}: ${parts[i][1]}`, fx, 125+i*20, parts[i][2], "11px sans-serif");
    }

    setStatus("レンダリング方程式: Lo = Le + ∫ fr Li cosθ dω / 半球上の入射光を積分");
  }

  /* ---- #2 パストレース1バウンス ---- */
  function drawPathTrace1() {
    const stages = [
      { name: "Hit Point", sub: "レイと面の交差", color: "#ffd166" },
      { name: "Sample ωi", sub: "半球上でランダム方向", color: "#74c0fc" },
      { name: "Evaluate BRDF", sub: "fr(ωi,ωo) を計算", color: "#8338ec" },
      { name: "Recursive Trace", sub: "ωi 方向に再帰", color: "#06d6a0" },
      { name: "Return Color", sub: "weight × Li(ωi)", color: "#ef476f" },
    ];

    const n = stages.length;
    const boxW = 180, boxH = 42;
    const gap = 18;
    const totalH = n * boxH + (n-1) * gap;
    const startY = (H - totalH) / 2 - 10;
    const cx = W * 0.3;

    for (let i = 0; i < n; i++) {
      const st = stages[i];
      const x = cx - boxW/2, y = startY + i*(boxH+gap);

      roundBox(x,y,boxW,boxH,6,"rgba(22,27,34,0.9)",st.color,1.5);

      g.fillStyle = st.color; g.font = "bold 12px sans-serif"; g.textAlign = "center";
      g.fillText(st.name, cx, y+17); g.textAlign = "start";
      g.fillStyle = "rgba(154,164,178,0.7)"; g.font = "10px sans-serif";
      g.fillText(st.sub, x+10, y+34);

      if (i < n-1) {
        arrow(cx, y+boxH+2, cx, y+boxH+gap-2, "rgba(154,164,178,0.5)", 1.5);
      }
    }

    // weight formula on right
    const fx = W*0.55;
    label("パストレーシング (1 bounce)", fx, 40, "#e6edf3", "bold 14px sans-serif");

    label("モンテカルロ推定量:", fx, 80, "#e6edf3", "12px sans-serif");
    label("Lo ≈ (1/N) Σ fr(ωi,ωo)·Li(ωi)·cosθ / pdf(ωi)", fx, 105, "#e6edf3", "11px monospace");

    label("重み (1サンプル):", fx, 145, "#ffd166", "bold 12px sans-serif");
    label("weight = fr · cosθ / pdf", fx, 170, "#ffd166", "13px monospace");

    label("Uniform sampling:", fx, 210, "#9aa4b2", "11px sans-serif");
    label("pdf = 1/(2π)", fx, 230, "#9aa4b2", "11px monospace");

    label("Cosine-weighted:", fx, 260, "#51cf66", "11px sans-serif");
    label("pdf = cosθ / π", fx, 280, "#51cf66", "11px monospace");
    label("→ cosθ が相殺 → 分散↓", fx, 300, "#51cf66", "11px sans-serif");

    setStatus("パストレース: Hit→Sample ωi→BRDF→再帰 / weight = fr·cosθ/pdf");
  }

  /* ---- #3 重要度サンプリング比較 ---- */
  function drawImportanceSampling() {
    const halfW = Math.floor((W-60)/2);
    const viewH = H - 100;
    const panels = [
      { title: "Uniform Sampling", color: "#ff6b6b", cosWeighted: false },
      { title: "Cosine-Weighted", color: "#51cf66", cosWeighted: true },
    ];

    const rand = seededRand(42);
    const N = state.sampleCount;

    for(let p=0;p<2;p++) {
      const panel = panels[p];
      const ox = 20 + p*(halfW+20), oy = 55;

      g.strokeStyle = panel.color; g.lineWidth = 1.5; g.strokeRect(ox,oy,halfW,viewH);

      // surface at bottom
      const surfY = oy+viewH-30;
      g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
      g.beginPath(); g.moveTo(ox+10,surfY); g.lineTo(ox+halfW-10,surfY); g.stroke();

      const scx = ox+halfW/2;
      dot(scx, surfY, 4, "#ffd166");

      // hemisphere
      const hr = viewH*0.35;
      g.strokeStyle = "rgba(154,164,178,0.2)"; g.lineWidth = 1;
      g.beginPath(); g.arc(scx,surfY,hr,Math.PI,0); g.stroke();

      // sample rays
      const rand2 = seededRand(42 + p*1000);
      let variance = 0;
      const values = [];

      for(let i=0;i<N;i++) {
        let angle;
        if(panel.cosWeighted) {
          // cosine-weighted: pdf ~ cosθ → angle = asin(sqrt(rand))
          const u = rand2();
          angle = Math.acos(Math.sqrt(u));
        } else {
          angle = rand2() * Math.PI/2;
        }

        // spread rays left-right
        const side = rand2() > 0.5 ? 1 : -1;
        const rx = scx + side*Math.sin(angle)*hr;
        const ry = surfY - Math.cos(angle)*hr;

        const alpha = Math.min(1, 3/Math.sqrt(N));
        g.strokeStyle = `rgba(${panel.cosWeighted?"81,207,102":"255,107,107"},${alpha})`;
        g.lineWidth = 1;
        g.beginPath(); g.moveTo(scx,surfY); g.lineTo(rx,ry); g.stroke();

        // simulated "value" (cosine of angle = geometry term)
        const val = Math.cos(angle);
        values.push(val);
      }

      // compute variance
      if(values.length > 0) {
        const mean = values.reduce((a,b)=>a+b,0)/values.length;
        variance = values.reduce((a,b)=>a+(b-mean)**2,0)/values.length;
      }

      // variance bar
      const barX = ox+10, barY = oy+8, barW = halfW-20, barH = 14;
      g.fillStyle = "rgba(154,164,178,0.1)"; g.fillRect(barX,barY,barW,barH);
      const varW = Math.min(barW, variance*barW*4);
      g.fillStyle = panel.color+"88"; g.fillRect(barX,barY,varW,barH);
      label(`分散: ${variance.toFixed(4)}`, barX+5, barY+11, "#e6edf3", "10px sans-serif");

      label(panel.title, ox+5, oy+viewH+18, panel.color, "bold 11px sans-serif");
      label(`N=${N}`, ox+halfW-35, oy+viewH+18, "#9aa4b2", "10px sans-serif");
    }

    label("重要度サンプリング比較", 20, 28, "#e6edf3", "bold 14px sans-serif");
    label("同じサンプル数で cosine-weighted の方が低分散", 20, H-10, "#9aa4b2", "11px sans-serif");

    setStatus(`重要度サンプリング: N=${N} / Uniform vs Cosine-weighted / cosine重み付けで分散削減`);
  }

  /* ---- #4 NEE vs ナイーブ ---- */
  function drawNEE() {
    const halfW = Math.floor((W-60)/2);
    const viewH = H - 100;
    const panels = [
      { title: "ナイーブ (ランダム方向)", color: "#ff6b6b" },
      { title: "NEE (光源直接サンプル)", color: "#51cf66" },
    ];

    for(let p=0;p<2;p++) {
      const ox = 20+p*(halfW+20), oy = 55;
      g.strokeStyle = panels[p].color; g.lineWidth = 1.5; g.strokeRect(ox,oy,halfW,viewH);

      // scene: floor, light source at top
      const surfY = oy+viewH-40;
      g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
      g.beginPath(); g.moveTo(ox+10,surfY); g.lineTo(ox+halfW-10,surfY); g.stroke();

      // light source
      const lightX = ox+halfW*0.6, lightY = oy+20, lightW = 40, lightH = 8;
      g.fillStyle = "#ffd166"; g.fillRect(lightX-lightW/2,lightY,lightW,lightH);
      label("Light", lightX-12, lightY-5, "#ffd166", "9px sans-serif");

      const hitX = ox+halfW*0.4, hitY = surfY;
      dot(hitX, hitY, 4, "#74c0fc");

      const rand = seededRand(100+p*500);

      if(p===0) {
        // naive: random bounces, most miss the light
        for(let i=0;i<8;i++) {
          const angle = rand()*Math.PI;
          const len = 80+rand()*60;
          const rx = hitX+Math.cos(angle)*len;
          const ry = hitY-Math.sin(angle)*len;
          const hitsLight = Math.abs(rx-lightX)<lightW/2 && Math.abs(ry-lightY)<lightH;
          g.strokeStyle = hitsLight?"#ffd166":"rgba(255,107,107,0.4)";
          g.lineWidth = hitsLight?2:1;
          g.beginPath(); g.moveTo(hitX,hitY); g.lineTo(rx,Math.max(oy+5,ry)); g.stroke();
          if(!hitsLight) {
            // X mark at end
            const ex=rx, ey=Math.max(oy+5,ry);
            g.strokeStyle="rgba(255,107,107,0.5)"; g.lineWidth=1;
            g.beginPath(); g.moveTo(ex-4,ey-4); g.lineTo(ex+4,ey+4); g.stroke();
            g.beginPath(); g.moveTo(ex+4,ey-4); g.lineTo(ex-4,ey+4); g.stroke();
          }
        }
        label("多くのレイが光源を", ox+10, surfY+18, "#ff6b6b", "10px sans-serif");
        label("見つけられない", ox+10, surfY+32, "#ff6b6b", "10px sans-serif");
      } else {
        // NEE: direct sample to light + random bounce
        // direct light sample
        arrow(hitX,hitY,lightX,lightY+lightH, "#ffd166", 2);
        label("直接サンプル", hitX+5, (hitY+lightY)/2, "#ffd166", "10px sans-serif");

        // plus random bounce for indirect
        for(let i=0;i<3;i++) {
          const angle = rand()*Math.PI*0.8+0.1;
          const len = 60+rand()*40;
          const rx = hitX+Math.cos(angle)*len;
          const ry = hitY-Math.sin(angle)*len;
          g.strokeStyle = "rgba(81,207,102,0.5)"; g.lineWidth = 1;
          g.beginPath(); g.moveTo(hitX,hitY); g.lineTo(rx,Math.max(oy+5,ry)); g.stroke();
        }
        label("+ ランダム方向", ox+10, surfY+18, "#51cf66", "10px sans-serif");
        label("(間接光用)", ox+10, surfY+32, "#51cf66", "10px sans-serif");
      }

      label(panels[p].title, ox+5, oy+viewH+18, panels[p].color, "bold 11px sans-serif");
    }

    // convergence comparison bars
    label("NEE vs ナイーブ パストレーシング", 20, 28, "#e6edf3", "bold 14px sans-serif");
    label("NEE: 光源を直接サンプル → 少ないサンプルで収束", 20, H-10, "#9aa4b2", "11px sans-serif");

    setStatus("NEE: 光源を直接サンプルして直接光を確実に計算 + ランダム方向で間接光");
  }

  /* ---- #5 MIS重み ---- */
  function drawMIS() {
    const gx = 60, gy = 60, gw = W-140, gh = H-140;

    // axes
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 1;
    g.beginPath(); g.moveTo(gx,gy); g.lineTo(gx,gy+gh); g.lineTo(gx+gw,gy+gh); g.stroke();

    label("MIS 重み w(x)", gx-10, gy-15, "#e6edf3", "bold 14px sans-serif");
    label("1.0", gx-25, gy+8, "#9aa4b2", "10px sans-serif");
    label("0.0", gx-25, gy+gh+5, "#9aa4b2", "10px sans-serif");
    label("pf(x) / pg(x)  (BRDF pdf / Light pdf)", gx+gw/2-100, gy+gh+35, "#e6edf3", "11px sans-serif");
    label("0.01", gx, gy+gh+15, "#9aa4b2", "9px sans-serif");
    label("1.0", gx+gw/2-8, gy+gh+15, "#9aa4b2", "9px sans-serif");
    label("100", gx+gw-15, gy+gh+15, "#9aa4b2", "9px sans-serif");

    // grid
    g.strokeStyle = "rgba(154,164,178,0.1)"; g.lineWidth = 0.5;
    for(let i=1;i<=4;i++){const y=gy+gh*(1-i/4);g.beginPath();g.moveTo(gx,y);g.lineTo(gx+gw,y);g.stroke();}

    // Balance heuristic: w_f = pf/(pf+pg) => as function of ratio r=pf/pg: w_f = r/(r+1)
    // Power heuristic (beta=2): w_f = pf^2/(pf^2+pg^2) => r^2/(r^2+1)
    const curves = [
      { name: "Balance Heuristic", color: "#74c0fc", fn: r => r/(r+1) },
      { name: "Power Heuristic (β=2)", color: "#ef476f", fn: r => (r*r)/(r*r+1) },
    ];

    // also show complement: light sampling weight
    const curvesComplement = [
      { name: "Balance (light)", color: "rgba(116,192,252,0.3)", fn: r => 1/(r+1) },
      { name: "Power (light)", color: "rgba(239,71,111,0.3)", fn: r => 1/(r*r+1) },
    ];

    for(const group of [curvesComplement, curves]) {
      for(const curve of group) {
        g.strokeStyle = curve.color; g.lineWidth = 2; g.beginPath();
        for(let i=0;i<=gw;i++) {
          // log scale: x maps from 0.01 to 100
          const t = i/gw;
          const logR = -2 + t*4; // log10 from -2 to 2
          const r = Math.pow(10, logR);
          const w = curve.fn(r);
          const px = gx+i, py = gy+gh*(1-w);
          i===0?g.moveTo(px,py):g.lineTo(px,py);
        }
        g.stroke();
      }
    }

    // midpoint line
    g.setLineDash([4,4]); g.strokeStyle = "rgba(154,164,178,0.3)"; g.lineWidth = 1;
    g.beginPath(); g.moveTo(gx+gw/2,gy); g.lineTo(gx+gw/2,gy+gh); g.stroke();
    g.setLineDash([]);
    label("pf = pg", gx+gw/2-15, gy-3, "#9aa4b2", "9px sans-serif");

    // interactive marker
    const markerT = state.misRatio;
    const logR = -2+markerT*4;
    const ratio = Math.pow(10,logR);
    const mx = gx+markerT*gw;
    g.strokeStyle = "#ffd166"; g.lineWidth = 1; g.setLineDash([2,2]);
    g.beginPath(); g.moveTo(mx,gy); g.lineTo(mx,gy+gh); g.stroke(); g.setLineDash([]);
    for(const curve of curves) {
      const w = curve.fn(ratio);
      const my = gy+gh*(1-w);
      dot(mx,my,5,curve.color);
      label(w.toFixed(3), mx+8, my+4, curve.color, "10px sans-serif");
    }

    // legend
    const lx = gx+gw-220, ly = gy+10;
    for(let i=0;i<curves.length;i++) {
      g.strokeStyle = curves[i].color; g.lineWidth = 2.5;
      g.beginPath(); g.moveTo(lx,ly+i*20); g.lineTo(lx+20,ly+i*20); g.stroke();
      label(curves[i].name, lx+25, ly+4+i*20, curves[i].color, "11px sans-serif");
    }
    label("薄線 = Light sampling 側の重み", lx, ly+50, "#9aa4b2", "10px sans-serif");
    label(`比率 pf/pg = ${ratio.toFixed(2)}`, lx, ly+70, "#ffd166", "11px sans-serif");

    setStatus(`MIS: Balance vs Power heuristic / pf/pg=${ratio.toFixed(2)} で重み配分が変化`);
  }

  /* ---- #6 SPP収束 ---- */
  function drawSPPConvergence() {
    const spps = [1,4,16,64];
    const pw = Math.floor((W-80)/4);
    const ph = Math.floor((H-110)*0.7);
    const oy = 55;

    for(let i=0;i<4;i++) {
      const ox = 20+i*(pw+15);
      const spp = spps[i];

      g.strokeStyle = "#9aa4b2"; g.lineWidth = 1; g.strokeRect(ox,oy,pw,ph);

      // simulate noisy render: base color + noise inversely proportional to sqrt(spp)
      const rand = seededRand(777+i);
      const noiseLevel = 1/Math.sqrt(spp);

      for(let y=0;y<ph;y++) for(let x=0;x<pw;x++) {
        // base: simple gradient scene
        const u = x/pw, v = y/ph;
        let baseR, baseG, baseB;

        // sky gradient top, ground bottom, sphere in middle
        const scx=0.5, scy=0.45, sr=0.25;
        const dx=u-scx, dy=v-scy;
        const inSphere = dx*dx+dy*dy < sr*sr;

        if(inSphere) {
          const shade = 1-Math.sqrt(dx*dx+dy*dy)/sr;
          baseR=30+shade*100; baseG=80+shade*120; baseB=160+shade*90;
        } else if(v > 0.65) {
          baseR=60; baseG=70; baseB=50;
        } else {
          const t = v/0.65;
          baseR=20+t*30; baseG=25+t*25; baseB=50+t*20;
        }

        // add noise
        const noise = (rand()-0.5)*2*noiseLevel*120;
        const r = Math.max(0,Math.min(255,baseR+noise));
        const gv = Math.max(0,Math.min(255,baseG+noise));
        const b = Math.max(0,Math.min(255,baseB+noise));

        g.fillStyle = `rgb(${Math.floor(r)},${Math.floor(gv)},${Math.floor(b)})`;
        g.fillRect(ox+x,oy+y,1,1);
      }

      label(`SPP = ${spp}`, ox+pw/2-20, oy+ph+18, "#e6edf3", "bold 12px sans-serif");
    }

    // convergence formula
    const fy = oy+ph+35;
    label("SPP (Samples Per Pixel) 収束", 20, 28, "#e6edf3", "bold 14px sans-serif");
    label("誤差 ∝ 1/√N", 20, fy+15, "#ffd166", "bold 13px monospace");
    label("4倍のサンプル → 半分のノイズ", 20, fy+35, "#9aa4b2", "12px sans-serif");

    // convergence graph
    const graphX = W*0.55, graphY = fy, graphW = 200, graphH = 45;
    g.strokeStyle = "rgba(154,164,178,0.3)"; g.lineWidth = 0.5; g.strokeRect(graphX,graphY,graphW,graphH);
    g.strokeStyle = "#74c0fc"; g.lineWidth = 2; g.beginPath();
    for(let i=0;i<=graphW;i++) {
      const n = 1+i/graphW*63;
      const err = 1/Math.sqrt(n);
      const px = graphX+i, py = graphY+graphH*(1-err);
      i===0?g.moveTo(px,py):g.lineTo(px,py);
    }
    g.stroke();
    label("1", graphX-10, graphY+graphH+12, "#9aa4b2", "9px sans-serif");
    label("64", graphX+graphW-12, graphY+graphH+12, "#9aa4b2", "9px sans-serif");
    label("Error", graphX-8, graphY-3, "#74c0fc", "9px sans-serif");

    setStatus("SPP収束: サンプル数↑ → ノイズ↓ / 誤差は 1/√N に比例");
  }

  /* ---- #7 接空間 ---- */
  function drawTangentSpace() {
    const cx = W*0.35, cy = H*0.55;
    const len = 120;

    // surface
    g.strokeStyle = "#9aa4b2"; g.lineWidth = 2;
    // curved surface hint
    g.beginPath();
    g.moveTo(cx-180,cy+20); g.quadraticCurveTo(cx,cy-10,cx+180,cy+20); g.stroke();

    // surface point
    dot(cx, cy, 5, "#ffd166");
    label("p", cx-15, cy+20, "#ffd166", "bold 13px sans-serif");

    // TBN basis
    const nAngle = state.angle;
    // normal (perpendicular to surface at p)
    const nx = -Math.sin(nAngle*0.3), ny = -1;
    const nl = Math.sqrt(nx*nx+ny*ny);
    const nnx = nx/nl, nny = ny/nl;
    arrow(cx, cy, cx+nnx*len, cy+nny*len, "#51cf66", 2.5);
    label("n (法線)", cx+nnx*len+8, cy+nny*len-5, "#51cf66", "bold 12px sans-serif");

    // tangent (perpendicular to normal in surface plane)
    const tx = -nny, ty = nnx;
    arrow(cx, cy, cx+tx*len*0.8, cy+ty*len*0.8, "#ff6b6b", 2.5);
    label("t (接線)", cx+tx*len*0.8+8, cy+ty*len*0.8+5, "#ff6b6b", "bold 12px sans-serif");

    // bitangent (n x t)
    // in 2D, just show perpendicular into screen as a circle
    const bx = nny*0.3-0.7, by = -nnx*0.3-0.3;
    const bl = Math.sqrt(bx*bx+by*by);
    arrow(cx, cy, cx+bx/bl*len*0.5, cy+by/bl*len*0.5, "#74c0fc", 2.5);
    label("b (従接線)", cx+bx/bl*len*0.5+8, cy+by/bl*len*0.5+5, "#74c0fc", "bold 12px sans-serif");

    // small coordinate frame box
    g.strokeStyle = "rgba(154,164,178,0.3)"; g.lineWidth = 1;
    g.setLineDash([3,3]);
    // parallelogram hint
    const s = 50;
    g.beginPath();
    g.moveTo(cx, cy);
    g.lineTo(cx+tx*s, cy+ty*s);
    g.lineTo(cx+tx*s+bx/bl*s*0.5, cy+ty*s+by/bl*s*0.5);
    g.lineTo(cx+bx/bl*s*0.5, cy+by/bl*s*0.5);
    g.closePath(); g.stroke();
    g.setLineDash([]);

    // sampled direction in tangent space -> world
    const localTheta = 0.6, localPhi = 0.3;
    const localX = Math.sin(localTheta)*Math.cos(localPhi);
    const localY = Math.cos(localTheta);
    const localZ = Math.sin(localTheta)*Math.sin(localPhi);

    // world direction = localX*t + localY*n + localZ*b
    const worldDx = localX*tx + localY*nnx + localZ*(bx/bl);
    const worldDy = localX*ty + localY*nny + localZ*(by/bl);
    const wl = Math.sqrt(worldDx*worldDx+worldDy*worldDy);

    g.setLineDash([4,3]);
    arrow(cx, cy, cx+worldDx/wl*90, cy+worldDy/wl*90, "#8338ec", 2);
    g.setLineDash([]);
    label("ωi (サンプル方向)", cx+worldDx/wl*90+8, cy+worldDy/wl*90, "#8338ec", "11px sans-serif");

    // formulas on right
    const fx = W*0.6;
    label("接空間 (Tangent Space)", fx, 40, "#e6edf3", "bold 14px sans-serif");
    label("TBN行列:", fx, 70, "#e6edf3", "12px sans-serif");
    label("[t.x  b.x  n.x]", fx, 95, "#9aa4b2", "12px monospace");
    label("[t.y  b.y  n.y]", fx, 115, "#9aa4b2", "12px monospace");
    label("[t.z  b.z  n.z]", fx, 135, "#9aa4b2", "12px monospace");

    label("ローカル → ワールド変換:", fx, 170, "#e6edf3", "12px sans-serif");
    label("ω_world = TBN × ω_local", fx, 195, "#ffd166", "12px monospace");

    label("b = n × t", fx, 230, "#74c0fc", "11px sans-serif");
    label("t: 表面接線 (UV の u 方向)", fx, 250, "#ff6b6b", "11px sans-serif");
    label("n: 面法線", fx, 270, "#51cf66", "11px sans-serif");

    label("半球サンプリングは接空間で行い", fx, 305, "#9aa4b2", "11px sans-serif");
    label("TBN行列でワールドに変換", fx, 325, "#9aa4b2", "11px sans-serif");

    setStatus("接空間: TBN行列でローカル半球サンプルをワールド方向に変換");
  }

  /* ---- main draw ---- */
  function draw() {
    g.fillStyle = "#0b0f14"; g.fillRect(0,0,W,H);
    switch(mode) {
      case 0: drawRenderingEq(); break;
      case 1: drawPathTrace1(); break;
      case 2: drawImportanceSampling(); break;
      case 3: drawNEE(); break;
      case 4: drawMIS(); break;
      case 5: drawSPPConvergence(); break;
      case 6: drawTangentSpace(); break;
    }
  }

  draw();
}
