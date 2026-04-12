// web/assets/js/webgpu_components.js
//
// WebGPU 可視化コンポーネントの設計用スタブ.
// 本ファイルは実装ではなく「コンポーネントのロード検出」と
// 「フォールバック UI の差し込み」だけを行うデザインモジュール.
//
// 章ページ側は以下のどちらか (または両方) を配置することで
// WebGPU コンポーネントの slot を宣言する:
//
//   1. <div class="cg-viz" data-requires-webgpu="<figure-id>" ...>
//      既存の Canvas 2D PoC 可視化 (web/assets/js/viz/*) と共存する形.
//
//   2. <div class="webgpu-slot" data-requires-webgpu="<figure-id>"
//           data-fallback-png="..." data-caption="...">
//      純粋な WebGPU placeholder.  本スクリプトがフレームを描く.
//
// 全 slot は data-requires-webgpu 属性で図 ID を宣言する.
// 図 ID は docs/visualizations.md / web/web_page.md 3.4 節の
// 索引と 1:1 で対応する (transform / rasterize / raycast / sampling /
// brdf_lobe / light / bvh / volume / diff_render / nerf_march / 3dgs_splat).

(function () {
  "use strict";

  const COMPONENT_REGISTRY = {
    transform: {
      label: "変換行列の可視化",
      chapters: ["01", "02"],
      status: "poc-canvas2d",
    },
    rasterize: {
      label: "ラスタライズのエッジ関数",
      chapters: ["05"],
      status: "poc-canvas2d",
    },
    raycast: {
      label: "レイの軌跡とシェーディング",
      chapters: ["04", "06"],
      status: "poc-canvas2d",
    },
    scene_repr: {
      label: "メッシュ / 点群 / SDF の表現切替",
      chapters: ["03"],
      status: "design-only",
    },
    sampling: {
      label: "半球サンプリングと収束",
      chapters: ["07"],
      status: "design-only",
    },
    brdf_lobe: {
      label: "BRDF ローブの 3D 可視化",
      chapters: ["08"],
      status: "design-only",
    },
    light: {
      label: "光源タイプ別の放射分布",
      chapters: ["09"],
      status: "design-only",
    },
    bvh: {
      label: "BVH の階層とトラバーサル",
      chapters: ["10"],
      status: "design-only",
    },
    volume: {
      label: "密度場と透過率のグラフ",
      chapters: ["11"],
      status: "design-only",
    },
    diff_render: {
      label: "勾配可視化 (最適化前後)",
      chapters: ["12"],
      status: "design-only",
    },
    nerf_march: {
      label: "階層サンプリングの点分布",
      chapters: ["13"],
      status: "design-only",
    },
    "3dgs_splat": {
      label: "ガウシアン投影とブレンディング",
      chapters: ["14"],
      status: "design-only",
    },
  };

  function hasWebGPU() {
    return typeof navigator !== "undefined" && "gpu" in navigator;
  }

  function createSpan(cls, text) {
    const el = document.createElement("span");
    el.className = cls;
    if (text) el.textContent = text;
    return el;
  }

  function renderSlotFrame(slot) {
    const figureId = slot.getAttribute("data-requires-webgpu") || "";
    const caption =
      slot.getAttribute("data-caption") ||
      (COMPONENT_REGISTRY[figureId] && COMPONENT_REGISTRY[figureId].label) ||
      "WebGPU 可視化スロット";
    const fallbackPng = slot.getAttribute("data-fallback-png") || "";

    slot.classList.add("webgpu-slot");

    // 既に中身がある場合 (PoC Canvas2D と共存) は外枠情報だけ上書きする.
    if (slot.querySelector(".webgpu-slot-frame")) return;

    const frame = document.createElement("div");
    frame.className = "webgpu-slot-frame";

    frame.appendChild(createSpan("webgpu-slot-id", `figure: ${figureId}`));
    const p = document.createElement("p");
    p.className = "webgpu-slot-caption";
    p.textContent = caption;
    frame.appendChild(p);

    if (hasWebGPU()) {
      frame.appendChild(createSpan("webgpu-slot-spinner", "WebGPU コンポーネントをロード中 ..."));
      slot.setAttribute("data-webgpu-state", "loading");
    } else if (fallbackPng) {
      const img = document.createElement("img");
      img.className = "webgpu-slot-fallback-img";
      img.src = fallbackPng;
      img.alt = `${figureId} fallback`;
      frame.appendChild(img);
      slot.setAttribute("data-webgpu-state", "fallback");
    } else {
      frame.appendChild(
        createSpan(
          "webgpu-slot-spinner",
          "WebGPU 非対応環境: 静止画フォールバックも未提供 (設計中の図).",
        ),
      );
      slot.setAttribute("data-webgpu-state", "fallback");
    }

    slot.appendChild(frame);
  }

  function collectSlots() {
    return Array.from(document.querySelectorAll("[data-requires-webgpu]"));
  }

  function init() {
    const slots = collectSlots();
    slots.forEach(renderSlotFrame);

    // デバッグ用に window へ露出 (本実装では削除する想定).
    window.__cgWebGPU = {
      registry: COMPONENT_REGISTRY,
      supported: hasWebGPU(),
      slots: slots.length,
    };
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }
})();
