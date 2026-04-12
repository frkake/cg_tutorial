/*
 * viz:diff_render — 第12章 微分可能レンダリング
 *
 * ソフトラスタライゼーションと最適化収束を可視化.
 * - 左: ターゲット画像（円）
 * - 中: 現在の推定（ソフト境界あり）
 * - 右: 損失曲線
 * - 下: 勾配ヒートマップ
 *
 * 参照: chapters/12_differentiable/pytorch/diff_sphere.py
 */

export default async function mount(ctx) {
  const { canvas, ui, setStatus } = ctx;
  const g = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;

  const state = {
    iteration: 0,
    sharpness: 50,
    showGradient: true,
    softMode: true,
  };

  // ターゲット
  const target = { x: 0.55, y: 0.45, r: 0.18, color: [0.2, 0.6, 0.9] };

  // 最適化軌跡を事前計算
  let trajectory = [];  // [{x, y, r, cr, cg, cb, loss}]
  let hardTrajectory = [];

  function sigmoid(x, tau) {
    return 1.0 / (1.0 + Math.exp(-x * tau));
  }

  function softCircleLoss(cx, cy, cr, cr_, cg_, cb_, tau) {
    // MSE loss on a 40x40 grid
    let loss = 0;
    const res = 40;
    for (let i = 0; i < res; i++) {
      for (let j = 0; j < res; j++) {
        const px = (i + 0.5) / res;
        const py = (j + 0.5) / res;

        // Target
        const tdist = Math.sqrt((px - target.x) ** 2 + (py - target.y) ** 2) - target.r;
        const tcover = tdist < 0 ? 1.0 : 0.0;
        const tr = tcover * target.color[0];
        const tg = tcover * target.color[1];
        const tb = tcover * target.color[2];

        // Prediction (soft)
        const pdist = Math.sqrt((px - cx) ** 2 + (py - cy) ** 2) - cr;
        const pcover = sigmoid(-pdist, tau);
        const pr = pcover * cr_;
        const pg = pcover * cg_;
        const pb = pcover * cb_;

        loss += (tr - pr) ** 2 + (tg - pg) ** 2 + (tb - pb) ** 2;
      }
    }
    return loss / (res * res);
  }

  function computeTrajectory(soft) {
    const traj = [];
    let x = 0.25, y = 0.7, r = 0.12;
    let cr = 0.8, cg = 0.3, cb = 0.3;
    const lr = 0.003;
    const tau = soft ? state.sharpness : 1000;
    const eps = 0.001;

    for (let iter = 0; iter <= 200; iter++) {
      const loss = softCircleLoss(x, y, r, cr, cg, cb, tau);
      traj.push({ x, y, r, cr, cg, cb, loss });

      if (iter >= 200) break;

      // Numerical gradient
      const dLdx = (softCircleLoss(x + eps, y, r, cr, cg, cb, tau) - loss) / eps;
      const dLdy = (softCircleLoss(x, y + eps, r, cr, cg, cb, tau) - loss) / eps;
      const dLdr = (softCircleLoss(x, y, r + eps, cr, cg, cb, tau) - loss) / eps;
      const dLdcr = (softCircleLoss(x, y, r, cr + eps, cg, cb, tau) - loss) / eps;
      const dLdcg = (softCircleLoss(x, y, r, cr, cg + eps, cb, tau) - loss) / eps;
      const dLdcb = (softCircleLoss(x, y, r, cr, cg, cb + eps, tau) - loss) / eps;

      x -= lr * dLdx;
      y -= lr * dLdy;
      r -= lr * 0.5 * dLdr;
      cr -= lr * dLdcr;
      cg -= lr * dLdcg;
      cb -= lr * dLdcb;

      r = Math.max(0.02, r);
      cr = Math.max(0, Math.min(1, cr));
      cg = Math.max(0, Math.min(1, cg));
      cb = Math.max(0, Math.min(1, cb));
    }
    return traj;
  }

  function recompute() {
    trajectory = computeTrajectory(true);
    hardTrajectory = computeTrajectory(false);
  }

  // --- 描画 ---
  const VIEW_SIZE = 140;
  const TARGET_X = 30;
  const PRED_X = 200;
  const VIEW_Y = 30;

  function drawCircleImage(ox, oy, cx, cy, cr, color, tau, label) {
    // 背景
    g.fillStyle = "#161b22";
    g.fillRect(ox, oy, VIEW_SIZE, VIEW_SIZE);

    // ソフト円をピクセルごとに描画
    const res = VIEW_SIZE;
    for (let i = 0; i < res; i += 2) {
      for (let j = 0; j < res; j += 2) {
        const px = (i + 0.5) / res;
        const py = (j + 0.5) / res;
        const dist = Math.sqrt((px - cx) ** 2 + (py - cy) ** 2) - cr;
        const cover = sigmoid(-dist, tau);
        if (cover < 0.01) continue;
        const r = Math.round(color[0] * cover * 255);
        const gc = Math.round(color[1] * cover * 255);
        const b = Math.round(color[2] * cover * 255);
        g.fillStyle = `rgb(${r},${gc},${b})`;
        g.fillRect(ox + i, oy + j, 2, 2);
      }
    }

    // 枠
    g.strokeStyle = "#9aa4b2";
    g.lineWidth = 1;
    g.strokeRect(ox, oy, VIEW_SIZE, VIEW_SIZE);

    // ラベル
    g.fillStyle = "#e6edf3";
    g.font = "11px sans-serif";
    g.textAlign = "center";
    g.fillText(label, ox + VIEW_SIZE / 2, oy - 6);
    g.textAlign = "start";
  }

  function drawLossCurve() {
    const gx = 380;
    const gy = VIEW_Y;
    const gw = W - gx - 20;
    const gh = VIEW_SIZE;

    g.fillStyle = "#161b22";
    g.fillRect(gx, gy, gw, gh);
    g.strokeStyle = "#9aa4b2";
    g.lineWidth = 0.5;
    g.strokeRect(gx, gy, gw, gh);

    const traj = state.softMode ? trajectory : hardTrajectory;
    if (traj.length === 0) return;

    const maxLoss = traj[0].loss * 1.1;

    // ソフトモードの曲線
    g.strokeStyle = "#51cf66";
    g.lineWidth = 1.5;
    g.beginPath();
    for (let i = 0; i < traj.length; i++) {
      const px = gx + (i / 200) * gw;
      const py = gy + gh - (traj[i].loss / maxLoss) * gh;
      if (i === 0) g.moveTo(px, py); else g.lineTo(px, py);
    }
    g.stroke();

    // 現在のイテレーション位置
    if (state.iteration < traj.length) {
      const px = gx + (state.iteration / 200) * gw;
      const py = gy + gh - (traj[state.iteration].loss / maxLoss) * gh;
      g.fillStyle = "#ffd166";
      g.beginPath();
      g.arc(px, py, 4, 0, Math.PI * 2);
      g.fill();
    }

    // ラベル
    g.fillStyle = "#e6edf3";
    g.font = "11px sans-serif";
    g.textAlign = "center";
    g.fillText("Loss 曲線", gx + gw / 2, gy - 6);
    g.textAlign = "start";
    g.fillStyle = "#9aa4b2";
    g.font = "9px sans-serif";
    g.fillText("iter →", gx + gw - 25, gy + gh + 12);
  }

  function drawGradientHeatmap() {
    const gy = VIEW_Y + VIEW_SIZE + 30;
    const ghSize = 120;

    g.fillStyle = "#e6edf3";
    g.font = "11px sans-serif";
    g.fillText("勾配ヒートマップ (∂L/∂pixel)", 30, gy - 6);

    const traj = state.softMode ? trajectory : hardTrajectory;
    const t = traj[Math.min(state.iteration, traj.length - 1)];
    const tau = state.softMode ? state.sharpness : 1000;

    for (let i = 0; i < ghSize; i += 2) {
      for (let j = 0; j < ghSize; j += 2) {
        const px = (i + 0.5) / ghSize;
        const py = (j + 0.5) / ghSize;
        const dist = Math.sqrt((px - t.x) ** 2 + (py - t.y) ** 2) - t.r;
        const s = sigmoid(-dist, tau);
        // ソフト境界の勾配 = sigmoid' = s * (1-s) * tau
        const gradMag = s * (1 - s) * tau;
        const intensity = Math.min(1, gradMag * 0.5);
        if (intensity < 0.01) continue;
        g.fillStyle = `rgba(255,${Math.round(100 + 155 * (1 - intensity))},50,${intensity})`;
        g.fillRect(30 + i, gy + j, 2, 2);
      }
    }

    g.strokeStyle = "#9aa4b2";
    g.lineWidth = 0.5;
    g.strokeRect(30, gy, ghSize, ghSize);

    // Hard vs Soft 説明
    const tx = 180;
    g.fillStyle = "#e6edf3";
    g.font = "11px sans-serif";
    g.fillText(state.softMode ? "ソフトラスタライゼーション" : "ハードラスタライゼーション", tx, gy + 14);
    g.fillStyle = "#9aa4b2";
    g.font = "10px sans-serif";
    if (state.softMode) {
      g.fillText("• sigmoid で滑らかな境界", tx, gy + 32);
      g.fillText("• 境界付近に勾配が存在", tx, gy + 46);
      g.fillText("• → 最適化が収束可能", tx, gy + 60);
      g.fillText(`• sharpness τ = ${state.sharpness}`, tx, gy + 74);
    } else {
      g.fillText("• ステップ関数で境界", tx, gy + 32);
      g.fillText("• 勾配がほぼゼロ", tx, gy + 46);
      g.fillText("• → 最適化が進まない", tx, gy + 60);
    }

    // 軌跡の可視化
    g.fillStyle = "#e6edf3";
    g.font = "11px sans-serif";
    g.fillText("パラメータ軌跡", tx + 200, gy - 6);

    const trajView = 120;
    const trajOx = tx + 200;
    const trajOy = gy;
    g.fillStyle = "#161b22";
    g.fillRect(trajOx, trajOy, trajView, trajView);

    // ターゲット位置
    g.fillStyle = "rgba(32,180,240,0.3)";
    g.beginPath();
    g.arc(trajOx + target.x * trajView, trajOy + target.y * trajView, target.r * trajView, 0, Math.PI * 2);
    g.fill();

    // 軌跡パス
    g.strokeStyle = "rgba(125,226,201,0.5)";
    g.lineWidth = 1;
    g.beginPath();
    for (let i = 0; i <= Math.min(state.iteration, traj.length - 1); i++) {
      const px = trajOx + traj[i].x * trajView;
      const py = trajOy + traj[i].y * trajView;
      if (i === 0) g.moveTo(px, py); else g.lineTo(px, py);
    }
    g.stroke();

    // 現在位置
    const cur = traj[Math.min(state.iteration, traj.length - 1)];
    g.fillStyle = "#ffd166";
    g.beginPath();
    g.arc(trajOx + cur.x * trajView, trajOy + cur.y * trajView, 4, 0, Math.PI * 2);
    g.fill();

    g.strokeStyle = "#9aa4b2";
    g.lineWidth = 0.5;
    g.strokeRect(trajOx, trajOy, trajView, trajView);
  }

  function draw() {
    g.fillStyle = "#0b0f14";
    g.fillRect(0, 0, W, H);

    const traj = state.softMode ? trajectory : hardTrajectory;
    if (traj.length === 0) return;

    const t = traj[Math.min(state.iteration, traj.length - 1)];
    const tau = state.softMode ? state.sharpness : 1000;

    // ターゲット画像
    drawCircleImage(TARGET_X, VIEW_Y, target.x, target.y, target.r, target.color, 500, "ターゲット");

    // 現在の推定
    drawCircleImage(PRED_X, VIEW_Y, t.x, t.y, t.r, [t.cr, t.cg, t.cb], tau,
      `推定 (iter=${state.iteration})`);

    // 損失曲線
    drawLossCurve();

    // 勾配ヒートマップ
    if (state.showGradient) {
      drawGradientHeatmap();
    }

    setStatus(
      `微分可能レンダリング / iter=${state.iteration} / ` +
      `loss=${t.loss.toFixed(6)} / mode=${state.softMode ? "soft" : "hard"} / ` +
      `τ=${state.softMode ? state.sharpness : "∞"}`
    );
  }

  // --- UI ---
  ui.addSlider({
    label: "イテレーション", min: 0, max: 200, step: 1, value: 0,
    format: (v) => `${v}`,
    onInput: (v) => { state.iteration = v; draw(); },
  });
  ui.addSlider({
    label: "sharpness τ", min: 5, max: 200, step: 1, value: state.sharpness,
    format: (v) => `${v}`,
    onInput: (v) => { state.sharpness = v; recompute(); draw(); },
  });
  ui.addToggle({
    label: "勾配ヒートマップ", checked: state.showGradient,
    onChange: (v) => { state.showGradient = v; draw(); },
  });
  ui.addToggle({
    label: "ソフトモード", checked: state.softMode,
    onChange: (v) => { state.softMode = v; draw(); },
  });
  ui.addButton({
    label: "▶ 再生",
    onClick: () => {
      state.iteration = 0;
      const interval = setInterval(() => {
        state.iteration++;
        draw();
        if (state.iteration >= 200) clearInterval(interval);
      }, 30);
    },
  });

  recompute();
  draw();
}
