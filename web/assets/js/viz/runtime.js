/*
 * CG Tutorial — インタラクティブ可視化ランタイム基盤
 *
 * 設計: web/web_page.md §3.4 のコンポーネント仕様に従い、共通プロパティ
 *   (scene, interactive, step, onChange) を持つ viz を 1 つの API で束ねる.
 *
 * - ページ内の [data-viz] 要素を走査して、対応する viz モジュールを動的 import
 * - WebGPU 非対応環境では data-fallback-png 画像 + 代替バナーを表示
 * - スライダー / トグル / ボタンの最小 UI ヘルパを提供
 *
 * viz モジュール (transform.js / rasterize.js / raycast.js) は次の形で export:
 *   export default async function mount(ctx) { ... }
 *   ctx: { host: HTMLElement, width: number, height: number,
 *          gpu: GPUDevice | null, fallbackPng: string | null,
 *          interactive: boolean, ui: UIHelpers, onChange: (state) => void }
 */

const VIZ_LOADERS = {
  transform: () => import("./transform.js"),
  rasterize: () => import("./rasterize.js"),
  raycast: () => import("./raycast.js"),
  optim_progress: () => import("./optim_progress.js"),
  projection: () => import("./projection.js"),
  sdf_2d: () => import("./sdf_2d.js"),
  intersection: () => import("./intersection.js"),
  sampling: () => import("./sampling.js"),
  brdf_lobe: () => import("./brdf_lobe.js"),
  light: () => import("./light.js"),
  bvh: () => import("./bvh.js"),
  volume: () => import("./volume.js"),
  diff_render: () => import("./diff_render.js"),
  nerf_march: () => import("./nerf_march.js"),
  gs_splat: () => import("./gs_splat.js"),
  ch01_diagrams: () => import("./ch01_diagrams.js"),
  ch02_diagrams: () => import("./ch02_diagrams.js"),
  ch03_diagrams: () => import("./ch03_diagrams.js"),
  ch04_diagrams: () => import("./ch04_diagrams.js"),
  ch05_diagrams: () => import("./ch05_diagrams.js"),
  ch06_diagrams: () => import("./ch06_diagrams.js"),
  ch07_diagrams: () => import("./ch07_diagrams.js"),
  ch08_diagrams: () => import("./ch08_diagrams.js"),
  ch09_diagrams: () => import("./ch09_diagrams.js"),
  ch10_diagrams: () => import("./ch10_diagrams.js"),
  ch11_diagrams: () => import("./ch11_diagrams.js"),
  ch12_diagrams: () => import("./ch12_diagrams.js"),
  ch13_diagrams: () => import("./ch13_diagrams.js"),
  ch14_diagrams: () => import("./ch14_diagrams.js"),
};

const DEFAULT_WIDTH = 640;
const DEFAULT_HEIGHT = 360;

export async function autoMount(selector = "[data-viz]") {
  const nodes = Array.from(document.querySelectorAll(selector));
  if (nodes.length === 0) return;
  const gpuDevice = await tryInitWebGPU();
  for (const host of nodes) {
    try {
      await mountOne(host, gpuDevice);
    } catch (err) {
      console.error("[cg-viz] mount failed", host, err);
      renderFallback(host, `初期化に失敗しました: ${err.message}`);
    }
  }
}

async function mountOne(host, gpuDevice) {
  const vizId = host.dataset.viz;
  const loader = VIZ_LOADERS[vizId];
  if (!loader) {
    renderFallback(host, `未知の viz id: ${vizId}`);
    return;
  }
  const fallbackPng = host.dataset.fallbackPng || null;
  const interactive = host.dataset.interactive !== "false";
  const vizMode = host.dataset.vizMode || null;

  // WebGPU が使えない場合は即フォールバック
  if (!gpuDevice && requiresWebGPU(vizId)) {
    renderFallback(
      host,
      "WebGPU 未対応のブラウザのため、事前生成した静止画を表示しています.",
      fallbackPng,
    );
    return;
  }

  // viz ホストのレイアウト初期化
  host.classList.add("cg-viz-ready");
  host.innerHTML = "";
  const stage = document.createElement("div");
  stage.className = "cg-viz-stage";
  const canvas = document.createElement("canvas");
  canvas.width = DEFAULT_WIDTH;
  canvas.height = DEFAULT_HEIGHT;
  canvas.className = "cg-viz-canvas";
  stage.appendChild(canvas);
  host.appendChild(stage);

  const controls = document.createElement("div");
  controls.className = "cg-viz-controls";
  host.appendChild(controls);

  const status = document.createElement("div");
  status.className = "cg-viz-status";
  status.setAttribute("aria-live", "polite");
  host.appendChild(status);

  const ui = createUIHelpers(controls, status);

  const module = await loader();
  const mountFn = module.default;
  const ctx = {
    host,
    canvas,
    width: DEFAULT_WIDTH,
    height: DEFAULT_HEIGHT,
    gpu: gpuDevice,
    fallbackPng,
    interactive,
    vizMode,
    ui,
    setStatus: (text) => {
      status.textContent = text || "";
    },
  };
  await mountFn(ctx);
}

function requiresWebGPU(vizId) {
  // 現時点の PoC ではどの viz も 2D Canvas で動くように実装しているため、
  // WebGPU が無くてもインタラクティブに表示できる.
  // 将来 GPU 必須の viz を追加したらここに列挙する.
  return false;
}

async function tryInitWebGPU() {
  if (!("gpu" in navigator)) return null;
  try {
    const adapter = await navigator.gpu.requestAdapter();
    if (!adapter) return null;
    return await adapter.requestDevice();
  } catch (err) {
    console.warn("[cg-viz] WebGPU init failed", err);
    return null;
  }
}

function renderFallback(host, message, imgPath) {
  host.classList.add("cg-viz-fallback");
  host.innerHTML = "";
  const banner = document.createElement("p");
  banner.className = "cg-viz-fallback-banner";
  banner.textContent = message;
  host.appendChild(banner);
  const src = imgPath || host.dataset.fallbackPng;
  if (src) {
    const img = document.createElement("img");
    img.src = src;
    img.alt = "fallback preview";
    img.loading = "lazy";
    host.appendChild(img);
  }
}

// ---------------------------------------------------------------------------
// UI ヘルパ — 各 viz 実装が共通で使うスライダー / トグル / ボタン生成
// ---------------------------------------------------------------------------
function createUIHelpers(controlsEl, statusEl) {
  return {
    addSlider({ label, min, max, step, value, onInput, format }) {
      const wrap = document.createElement("label");
      wrap.className = "cg-viz-slider";
      const title = document.createElement("span");
      title.className = "cg-viz-slider-label";
      const valueEl = document.createElement("span");
      valueEl.className = "cg-viz-slider-value";
      const fmt = format || ((v) => v.toFixed(2));
      const input = document.createElement("input");
      input.type = "range";
      input.min = String(min);
      input.max = String(max);
      input.step = String(step);
      input.value = String(value);
      const render = () => {
        const v = parseFloat(input.value);
        title.textContent = label;
        valueEl.textContent = fmt(v);
        onInput(v);
      };
      input.addEventListener("input", render);
      wrap.appendChild(title);
      wrap.appendChild(input);
      wrap.appendChild(valueEl);
      controlsEl.appendChild(wrap);
      render();
      return input;
    },
    addToggle({ label, checked, onChange }) {
      const wrap = document.createElement("label");
      wrap.className = "cg-viz-toggle";
      const input = document.createElement("input");
      input.type = "checkbox";
      input.checked = !!checked;
      input.addEventListener("change", () => onChange(input.checked));
      wrap.appendChild(input);
      const text = document.createElement("span");
      text.textContent = label;
      wrap.appendChild(text);
      controlsEl.appendChild(wrap);
      return input;
    },
    addButton({ label, onClick }) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cg-viz-button";
      btn.textContent = label;
      btn.addEventListener("click", onClick);
      controlsEl.appendChild(btn);
      return btn;
    },
    setStatus(text) {
      statusEl.textContent = text || "";
    },
    clearControls() {
      controlsEl.innerHTML = "";
    },
  };
}
