/*
 * CG Tutorial — 最適化プロセス可視化モジュール
 *
 * 章 12/13/14 の学習ループで生成した中間フレームを再生し、
 * ロス曲線と同期させてレンダリングの改善過程を表示する。
 *
 * data-chapter 属性から ../assets/outputs/{chapter}/progress/progress.json を fetch し、
 * フレーム画像をプリロードして再生する。
 */

export default async function mount(ctx) {
  const { host, ui, setStatus } = ctx;
  const chapter = host.dataset.chapter;
  if (!chapter) {
    setStatus("data-chapter 属性が未設定です");
    return;
  }

  // --- データ読み込み ---
  setStatus("フレーム読み込み中...");
  const basePath = `../assets/outputs/${chapter}/progress`;
  let manifest;
  try {
    const res = await fetch(`${basePath}/progress.json`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    manifest = await res.json();
  } catch (err) {
    setStatus(`データ読み込みに失敗: ${err.message}`);
    return;
  }

  const { frames, target: targetFile, title, total_iters: totalIters, image_size: imageSize } = manifest;
  const numFrames = frames.length;

  // --- 画像プリロード ---
  function loadImage(src) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = () => reject(new Error(`failed to load ${src}`));
      img.src = src;
    });
  }

  let targetImg, frameImgs;
  try {
    const promises = [
      loadImage(`${basePath}/${targetFile}`),
      ...frames.map(f => loadImage(`${basePath}/${f.file}`)),
    ];
    const results = await Promise.all(promises);
    targetImg = results[0];
    frameImgs = results.slice(1);
  } catch (err) {
    setStatus(`画像読み込みに失敗: ${err.message}`);
    return;
  }

  // --- UI 構築 ---
  // canvas を非表示にする (このモジュールは独自 DOM を使う)
  const existingCanvas = host.querySelector(".cg-viz-canvas");
  if (existingCanvas) existingCanvas.style.display = "none";
  const stage = host.querySelector(".cg-viz-stage");
  if (stage) stage.style.display = "none";

  // 画像表示エリア
  const imagesDiv = document.createElement("div");
  imagesDiv.className = "optim-progress-images";

  const targetFig = document.createElement("figure");
  const targetImgEl = document.createElement("img");
  targetImgEl.src = targetImg.src;
  targetImgEl.alt = "ターゲット";
  const targetCap = document.createElement("figcaption");
  targetCap.textContent = "ターゲット";
  targetFig.appendChild(targetImgEl);
  targetFig.appendChild(targetCap);

  const currentFig = document.createElement("figure");
  const currentImgEl = document.createElement("img");
  currentImgEl.src = frameImgs[0].src;
  currentImgEl.alt = "現在のレンダリング";
  const currentCap = document.createElement("figcaption");
  currentCap.textContent = "最適化結果";
  currentFig.appendChild(currentImgEl);
  currentFig.appendChild(currentCap);

  imagesDiv.appendChild(targetFig);
  imagesDiv.appendChild(currentFig);

  // コントロール要素の前に画像とキャンバスを挿入
  const controlsEl = host.querySelector(".cg-viz-controls");
  host.insertBefore(imagesDiv, controlsEl);

  // ロス曲線キャンバス
  const lossCanvas = document.createElement("canvas");
  lossCanvas.className = "optim-loss-canvas";
  lossCanvas.width = 480;
  lossCanvas.height = 150;
  host.insertBefore(lossCanvas, controlsEl);

  // --- ロス曲線描画 ---
  const lossCtx = lossCanvas.getContext("2d");
  const losses = frames.map(f => f.loss);
  const iters = frames.map(f => f.iter);
  const logLosses = losses.map(l => Math.log10(Math.max(l, 1e-10)));
  const minLog = Math.min(...logLosses);
  const maxLog = Math.max(...logLosses);
  const logRange = maxLog - minLog || 1;

  function drawLossCurve(currentIdx) {
    const w = lossCanvas.width;
    const h = lossCanvas.height;
    const pad = { top: 20, right: 20, bottom: 30, left: 50 };
    const plotW = w - pad.left - pad.right;
    const plotH = h - pad.top - pad.bottom;

    lossCtx.clearRect(0, 0, w, h);

    // 背景
    const style = getComputedStyle(document.documentElement);
    const bg = style.getPropertyValue("--surface").trim() || "#161b22";
    const textColor = style.getPropertyValue("--text-dim").trim() || "#9aa4b2";
    const accent = style.getPropertyValue("--accent").trim() || "#6aa9ff";
    const accent2 = style.getPropertyValue("--accent-2").trim() || "#7de2c9";

    lossCtx.fillStyle = bg;
    lossCtx.fillRect(0, 0, w, h);

    // 軸ラベル
    lossCtx.fillStyle = textColor;
    lossCtx.font = "11px -apple-system, sans-serif";
    lossCtx.textAlign = "center";
    lossCtx.fillText("iteration", pad.left + plotW / 2, h - 4);
    lossCtx.save();
    lossCtx.translate(12, pad.top + plotH / 2);
    lossCtx.rotate(-Math.PI / 2);
    lossCtx.fillText("log₁₀(loss)", 0, 0);
    lossCtx.restore();

    // グリッド線
    lossCtx.strokeStyle = textColor + "30";
    lossCtx.lineWidth = 0.5;
    for (let i = 0; i <= 4; i++) {
      const y = pad.top + (plotH * i) / 4;
      lossCtx.beginPath();
      lossCtx.moveTo(pad.left, y);
      lossCtx.lineTo(pad.left + plotW, y);
      lossCtx.stroke();
    }

    // Y 軸目盛り
    lossCtx.fillStyle = textColor;
    lossCtx.font = "10px monospace";
    lossCtx.textAlign = "right";
    for (let i = 0; i <= 4; i++) {
      const y = pad.top + (plotH * i) / 4;
      const val = maxLog - (logRange * i) / 4;
      lossCtx.fillText(val.toFixed(2), pad.left - 4, y + 3);
    }

    // X 軸目盛り
    lossCtx.textAlign = "center";
    for (let i = 0; i <= 4; i++) {
      const x = pad.left + (plotW * i) / 4;
      const val = Math.round((totalIters * i) / 4);
      lossCtx.fillText(String(val), x, h - 16);
    }

    // ロス曲線
    lossCtx.strokeStyle = accent;
    lossCtx.lineWidth = 2;
    lossCtx.beginPath();
    for (let i = 0; i < numFrames; i++) {
      const x = pad.left + (iters[i] / totalIters) * plotW;
      const y = pad.top + (1 - (logLosses[i] - minLog) / logRange) * plotH;
      if (i === 0) lossCtx.moveTo(x, y);
      else lossCtx.lineTo(x, y);
    }
    lossCtx.stroke();

    // 現在位置マーカー
    const cx = pad.left + (iters[currentIdx] / totalIters) * plotW;
    const cy = pad.top + (1 - (logLosses[currentIdx] - minLog) / logRange) * plotH;

    // 縦線
    lossCtx.strokeStyle = accent2;
    lossCtx.lineWidth = 1;
    lossCtx.setLineDash([4, 4]);
    lossCtx.beginPath();
    lossCtx.moveTo(cx, pad.top);
    lossCtx.lineTo(cx, pad.top + plotH);
    lossCtx.stroke();
    lossCtx.setLineDash([]);

    // ドット
    lossCtx.fillStyle = accent2;
    lossCtx.beginPath();
    lossCtx.arc(cx, cy, 5, 0, Math.PI * 2);
    lossCtx.fill();

    // 現在のロス値
    lossCtx.fillStyle = accent2;
    lossCtx.font = "bold 11px monospace";
    lossCtx.textAlign = "left";
    const labelX = cx + 8 > pad.left + plotW - 60 ? cx - 70 : cx + 8;
    lossCtx.fillText(`loss: ${losses[currentIdx].toFixed(4)}`, labelX, cy - 8);
  }

  // --- 状態管理 ---
  let currentFrame = 0;
  let playing = false;
  let speed = 3;
  let animId = null;
  let lastTime = 0;

  function updateDisplay(frameIdx) {
    currentFrame = frameIdx;
    currentImgEl.src = frameImgs[frameIdx].src;
    drawLossCurve(frameIdx);
    setStatus(`iter ${frames[frameIdx].iter} / ${totalIters} — loss: ${losses[frameIdx].toFixed(4)}`);
  }

  // --- コントロール ---
  const iterSlider = ui.addSlider({
    label: "イテレーション",
    min: 0,
    max: numFrames - 1,
    step: 1,
    value: 0,
    format: (v) => `${frames[Math.round(v)].iter} / ${totalIters}`,
    onInput: (v) => {
      const idx = Math.round(v);
      if (playing) togglePlay();
      updateDisplay(idx);
    },
  });

  let playBtn;
  function togglePlay() {
    playing = !playing;
    playBtn.textContent = playing ? "停止 ■" : "再生 ▶";
    if (playing) {
      if (currentFrame >= numFrames - 1) {
        currentFrame = 0;
        iterSlider.value = "0";
      }
      lastTime = performance.now();
      tick();
    } else {
      if (animId) cancelAnimationFrame(animId);
      animId = null;
    }
  }
  playBtn = ui.addButton({ label: "再生 ▶", onClick: togglePlay });

  ui.addSlider({
    label: "速度",
    min: 1,
    max: 10,
    step: 1,
    value: speed,
    format: (v) => `×${v}`,
    onInput: (v) => { speed = v; },
  });

  // --- 再生ループ ---
  function tick(now) {
    if (!playing) return;
    animId = requestAnimationFrame(tick);

    const msPerFrame = 200 / speed;
    if (now - lastTime < msPerFrame) return;
    lastTime = now;

    currentFrame++;
    if (currentFrame >= numFrames) {
      currentFrame = numFrames - 1;
      togglePlay();
      return;
    }
    iterSlider.value = String(currentFrame);
    updateDisplay(currentFrame);
  }

  // --- 初期表示 ---
  updateDisplay(0);
  setStatus(`${title} — ${numFrames} フレーム読み込み完了`);
}
