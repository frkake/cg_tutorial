/*
 * viz:brdf_lobe — 第08章 シェーディングと反射モデル
 *
 * 入射面での BRDF 断面を極座標プロットで表示.
 * Lambert / Phong / GGX (Cook-Torrance) の3モデルを重畳して比較.
 * 右側に小さな球レンダリングで視覚的な結果を確認.
 *
 * 参照: chapters/08_shading/pytorch/brdf.py
 */

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;

  const state = {
    roughness: 0.3,
    shininess: 32,
    incidenceAngle: 30,  // degrees
    metallic: 0.0,
    showLambert: true,
    showPhong: true,
    showGGX: true,
    showFresnel: false,
  };

  // --- BRDF 関数 (JS 移植) ---
  function lambert() {
    return 1.0 / Math.PI;
  }

  function phongBRDF(cosAlpha) {
    // Phong specular: (n+2)/(2π) * cos^n(alpha)
    const n = state.shininess;
    if (cosAlpha <= 0) return 0;
    return ((n + 2) / (2 * Math.PI)) * Math.pow(cosAlpha, n);
  }

  function ndfGGX(cosTheta, alpha) {
    const a2 = alpha * alpha;
    const ct2 = cosTheta * cosTheta;
    const denom = ct2 * (a2 - 1) + 1;
    return a2 / (Math.PI * denom * denom);
  }

  function fresnelSchlick(cosTheta, f0) {
    return f0 + (1 - f0) * Math.pow(1 - cosTheta, 5);
  }

  function gSmithGGX(cosTheta, alpha) {
    const a2 = alpha * alpha;
    const ct2 = cosTheta * cosTheta;
    return (2 * cosTheta) / (cosTheta + Math.sqrt(a2 + (1 - a2) * ct2));
  }

  function cookTorrance(cosI, cosO, cosH, alpha, f0) {
    const D = ndfGGX(cosH, alpha);
    const F = fresnelSchlick(cosH, f0);
    const G = gSmithGGX(cosI, alpha) * gSmithGGX(cosO, alpha);
    const denom = 4 * cosI * cosO;
    if (denom < 1e-6) return 0;
    return (D * F * G) / denom;
  }

  // --- 極座標プロット ---
  function drawPolarPlot() {
    const cx = W * 0.35;
    const cy = H * 0.55;
    const maxR = H * 0.38;
    const incRad = state.incidenceAngle * Math.PI / 180;

    // 背景円
    g.strokeStyle = "rgba(154,164,178,0.2)";
    g.lineWidth = 0.5;
    for (const r of [0.25, 0.5, 0.75, 1.0]) {
      g.beginPath();
      g.arc(cx, cy, maxR * r, -Math.PI, 0);
      g.stroke();
    }

    // 面法線
    g.strokeStyle = "rgba(154,164,178,0.5)";
    g.lineWidth = 1;
    g.beginPath();
    g.moveTo(cx, cy);
    g.lineTo(cx, cy - maxR * 1.05);
    g.stroke();
    g.fillStyle = "#9aa4b2";
    g.font = "11px sans-serif";
    g.textAlign = "center";
    g.fillText("n", cx + 8, cy - maxR - 2);

    // 面
    g.strokeStyle = "#9aa4b2";
    g.lineWidth = 2;
    g.beginPath();
    g.moveTo(cx - maxR * 1.1, cy);
    g.lineTo(cx + maxR * 1.1, cy);
    g.stroke();

    // 入射光方向
    const liX = cx - Math.sin(incRad) * maxR * 0.9;
    const liY = cy - Math.cos(incRad) * maxR * 0.9;
    g.strokeStyle = "#ffd166";
    g.lineWidth = 2;
    g.beginPath();
    g.moveTo(liX, liY);
    g.lineTo(cx, cy);
    g.stroke();
    // 矢印
    g.fillStyle = "#ffd166";
    g.beginPath();
    g.arc(cx, cy, 4, 0, Math.PI * 2);
    g.fill();
    g.font = "11px sans-serif";
    g.textAlign = "start";
    g.fillText("ωi", liX - 20, liY - 4);

    // BRDF ローブ描画
    const f0 = state.metallic > 0.5 ? 0.8 : 0.04;
    const alpha = state.roughness * state.roughness;
    const cosI = Math.cos(incRad);

    if (state.showLambert) {
      drawLobe(cx, cy, maxR, (thetaOut) => {
        return lambert() * Math.cos(thetaOut);
      }, "#ef476f", "Lambert");
    }

    if (state.showPhong) {
      drawLobe(cx, cy, maxR, (thetaOut) => {
        // 反射方向とのcosAlpha
        const reflAngle = incRad; // 正反射角
        const cosAlpha = Math.cos(thetaOut - reflAngle);
        return (lambert() * 0.3 + phongBRDF(cosAlpha)) * Math.cos(thetaOut);
      }, "#06d6a0", "Phong");
    }

    if (state.showGGX) {
      drawLobe(cx, cy, maxR, (thetaOut) => {
        const cosO = Math.cos(thetaOut);
        if (cosO <= 0) return 0;
        // half vector
        const hAngle = (incRad + thetaOut) / 2;
        const cosH = Math.cos(hAngle);
        return cookTorrance(cosI, cosO, cosH, alpha, f0) * cosO;
      }, "#ffd166", "Cook-Torrance");
    }
  }

  function drawLobe(cx, cy, maxR, brdfFn, color, label) {
    const steps = 180;
    const scale = maxR * 0.8;

    // 正規化: 最大値を見つける
    let maxVal = 0;
    for (let i = 0; i <= steps; i++) {
      const theta = (i / steps) * Math.PI - Math.PI / 2; // -90 to 90
      if (theta < 0 || theta > Math.PI / 2) continue;
      const val = brdfFn(theta);
      maxVal = Math.max(maxVal, val);
    }
    if (maxVal < 1e-6) return;
    const normScale = Math.min(1, 1.0 / maxVal);

    g.strokeStyle = color;
    g.lineWidth = 2;
    g.beginPath();
    let first = true;
    for (let i = 0; i <= steps; i++) {
      const theta = (i / steps) * Math.PI; // 0 to π (上半球)
      const outAngle = theta - Math.PI / 2; // -π/2 to π/2
      if (outAngle < -Math.PI / 2 || outAngle > Math.PI / 2) continue;

      const val = outAngle >= 0 ? brdfFn(outAngle) : 0;
      const r = val * normScale * scale;
      const px = cx + Math.sin(outAngle) * r;
      const py = cy - Math.cos(outAngle) * r;

      if (first) { g.moveTo(px, py); first = false; }
      else g.lineTo(px, py);
    }
    g.stroke();

    // ラベル位置（ローブのピーク付近）
    let peakAngle = 0;
    let peakVal = 0;
    for (let i = 0; i <= 90; i++) {
      const theta = (i / 90) * (Math.PI / 2);
      const val = brdfFn(theta);
      if (val > peakVal) { peakVal = val; peakAngle = theta; }
    }
    const pr = peakVal * normScale * scale;
    const lx = cx + Math.sin(peakAngle) * (pr + 15);
    const ly = cy - Math.cos(peakAngle) * (pr + 15);
    g.fillStyle = color;
    g.font = "10px sans-serif";
    g.textAlign = "center";
    g.fillText(label, lx, ly);
    g.textAlign = "start";
  }

  // --- 球レンダリング (低解像度レイキャスト) ---
  function drawSpherePreview() {
    const sphereR = 60;
    const cx = W * 0.78;
    const cy = H * 0.4;
    const incRad = state.incidenceAngle * Math.PI / 180;
    const lightDir = [Math.sin(incRad), Math.cos(incRad), 0];
    const alpha = state.roughness * state.roughness;
    const f0 = state.metallic > 0.5 ? 0.8 : 0.04;
    const baseColor = state.metallic > 0.5 ? [0.95, 0.7, 0.2] : [0.8, 0.2, 0.2];

    for (let py = cy - sphereR; py <= cy + sphereR; py += 2) {
      for (let px = cx - sphereR; px <= cx + sphereR; px += 2) {
        const dx = (px - cx) / sphereR;
        const dy = (py - cy) / sphereR;
        const r2 = dx * dx + dy * dy;
        if (r2 > 1) continue;
        const dz = Math.sqrt(1 - r2);
        const normal = [dx, -dy, dz];

        // View direction (along z)
        const viewDir = [0, 0, 1];

        const NdotL = Math.max(0, normal[0]*lightDir[0] + normal[1]*lightDir[1] + normal[2]*lightDir[2]);
        if (NdotL <= 0) {
          g.fillStyle = `rgb(15,20,25)`;
          g.fillRect(px, py, 2, 2);
          continue;
        }

        // Half vector
        const hx = lightDir[0] + viewDir[0];
        const hy = lightDir[1] + viewDir[1];
        const hz = lightDir[2] + viewDir[2];
        const hLen = Math.sqrt(hx*hx + hy*hy + hz*hz) || 1;
        const NdotH = Math.max(0, normal[0]*hx/hLen + normal[1]*hy/hLen + normal[2]*hz/hLen);
        const NdotV = Math.max(0.001, normal[2]);

        const D = ndfGGX(NdotH, alpha);
        const F = fresnelSchlick(NdotH, f0);
        const G = gSmithGGX(NdotL, alpha) * gSmithGGX(NdotV, alpha);
        const spec = (D * F * G) / (4 * NdotL * NdotV + 0.001);

        const diffuse = (1 - F) * (1 - state.metallic) / Math.PI;
        const r = Math.min(1, (baseColor[0] * diffuse + spec) * NdotL + 0.03);
        const gc = Math.min(1, (baseColor[1] * diffuse + spec) * NdotL + 0.03);
        const b = Math.min(1, (baseColor[2] * diffuse + spec) * NdotL + 0.03);

        g.fillStyle = `rgb(${r*255|0},${gc*255|0},${b*255|0})`;
        g.fillRect(px, py, 2, 2);
      }
    }

    // ラベル
    g.fillStyle = "#9aa4b2";
    g.font = "11px sans-serif";
    g.textAlign = "center";
    g.fillText("プレビュー", cx, cy + sphereR + 16);
    g.textAlign = "start";
  }

  // --- Fresnel カーブ ---
  function drawFresnelCurve() {
    const fx = W * 0.65;
    const fy = H * 0.72;
    const fw = 130;
    const fh = 70;

    g.fillStyle = "rgba(22,27,34,0.85)";
    g.fillRect(fx, fy, fw, fh);
    g.strokeStyle = "#9aa4b2";
    g.lineWidth = 0.5;
    g.strokeRect(fx, fy, fw, fh);

    const f0_diel = 0.04;
    const f0_metal = 0.8;

    // Dielectric
    g.strokeStyle = "#74c0fc";
    g.lineWidth = 1.5;
    g.beginPath();
    for (let i = 0; i <= fw; i++) {
      const cosT = i / fw;
      const F = fresnelSchlick(cosT, f0_diel);
      const px = fx + fw - i;
      const py = fy + fh - F * fh;
      if (i === 0) g.moveTo(px, py); else g.lineTo(px, py);
    }
    g.stroke();

    // Metal
    g.strokeStyle = "#ffd166";
    g.lineWidth = 1.5;
    g.beginPath();
    for (let i = 0; i <= fw; i++) {
      const cosT = i / fw;
      const F = fresnelSchlick(cosT, f0_metal);
      const px = fx + fw - i;
      const py = fy + fh - F * fh;
      if (i === 0) g.moveTo(px, py); else g.lineTo(px, py);
    }
    g.stroke();

    g.fillStyle = "#9aa4b2";
    g.font = "9px sans-serif";
    g.textAlign = "center";
    g.fillText("Fresnel: cosθ → F", fx + fw / 2, fy - 3);
    g.fillText("0°", fx + fw + 6, fy + fh + 4);
    g.fillText("90°", fx - 8, fy + fh + 4);
    g.textAlign = "start";
    g.fillStyle = "#74c0fc";
    g.fillText("誘電体", fx + 4, fy + 12);
    g.fillStyle = "#ffd166";
    g.fillText("金属", fx + 4, fy + 24);
  }

  function draw() {
    g.fillStyle = "#0b0f14";
    g.fillRect(0, 0, W, H);

    drawPolarPlot();
    drawSpherePreview();
    if (state.showFresnel) drawFresnelCurve();

    setStatus(
      `BRDF ローブ / roughness=${state.roughness.toFixed(2)} / metallic=${state.metallic.toFixed(2)} / ` +
      `入射角=${state.incidenceAngle}° / shininess=${state.shininess}`
    );
  }

  // --- UI ---
  ui.addSlider({
    label: "roughness", min: 0.05, max: 1.0, step: 0.01, value: state.roughness,
    format: (v) => v.toFixed(2),
    onInput: (v) => { state.roughness = v; draw(); },
  });
  ui.addSlider({
    label: "shininess (Phong)", min: 2, max: 256, step: 1, value: state.shininess,
    format: (v) => `${v}`,
    onInput: (v) => { state.shininess = v; draw(); },
  });
  ui.addSlider({
    label: "入射角", min: 0, max: 85, step: 1, value: state.incidenceAngle,
    format: (v) => `${v}°`,
    onInput: (v) => { state.incidenceAngle = v; draw(); },
  });
  ui.addSlider({
    label: "metallic", min: 0, max: 1, step: 0.01, value: state.metallic,
    format: (v) => v.toFixed(2),
    onInput: (v) => { state.metallic = v; draw(); },
  });
  ui.addToggle({ label: "Lambert", checked: state.showLambert, onChange: (v) => { state.showLambert = v; draw(); } });
  ui.addToggle({ label: "Phong", checked: state.showPhong, onChange: (v) => { state.showPhong = v; draw(); } });
  ui.addToggle({ label: "GGX (Cook-Torrance)", checked: state.showGGX, onChange: (v) => { state.showGGX = v; draw(); } });
  ui.addToggle({ label: "Fresnel カーブ", checked: state.showFresnel, onChange: (v) => { state.showFresnel = v; draw(); } });

  draw();
}
