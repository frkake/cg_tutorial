// メインナビのアクティブ状態と TOC のスクロールスパイ.
(function () {
  const page = document.body.dataset.page || "";
  // navbar のリンクをアクティブ化
  document.querySelectorAll(".navbar nav > a").forEach((a) => {
    const href = a.getAttribute("href") || "";
    if (
      (page === "curriculum" && href.endsWith("curriculum.html")) ||
      (page === "setup" && href.endsWith("setup.html")) ||
      (page === "glossary" && href.endsWith("glossary.html"))
    ) {
      a.classList.add("active");
    }
  });

  // 章ページなら「章一覧」ドロップダウントリガーをアクティブに + 現在章をハイライト
  if (/^\d{2}_/.test(page)) {
    const trigger = document.querySelector(".dd-trigger");
    if (trigger) trigger.classList.add("active");
    // ドロップダウン内の現在章リンクをハイライト
    document.querySelectorAll(".dropdown-menu a").forEach((a) => {
      const href = a.getAttribute("href") || "";
      if (href.includes(page + ".html")) {
        a.classList.add("dd-current");
      }
    });
  }

  // TOC スクロールスパイ
  const tocLinks = Array.from(document.querySelectorAll(".toc a[href^='#']"));
  if (tocLinks.length === 0) return;
  const idMap = new Map(
    tocLinks.map((a) => [a.getAttribute("href").slice(1), a])
  );
  const targets = tocLinks
    .map((a) => document.getElementById(a.getAttribute("href").slice(1)))
    .filter(Boolean);
  if (targets.length === 0) return;

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        const link = idMap.get(entry.target.id);
        if (!link) return;
        if (entry.isIntersecting) {
          tocLinks.forEach((l) => l.classList.remove("current"));
          link.classList.add("current");
        }
      });
    },
    { rootMargin: "-20% 0px -70% 0px", threshold: 0 }
  );
  targets.forEach((t) => observer.observe(t));

  // WebGPU 対応判定とフォールバックバナー挿入.
  // 1 ページにつき 1 枚だけ挿入する.
  // data-requires-webgpu が付いた slot が 1 つでもあり、かつ
  // navigator.gpu が未定義なら .fallback-banner を表示する.
  (function injectFallbackBanner() {
    const needsWebGPU = document.querySelector("[data-requires-webgpu]");
    if (!needsWebGPU) return;
    if (typeof navigator !== "undefined" && "gpu" in navigator) return;

    const banner = document.createElement("div");
    banner.className = "fallback-banner";
    banner.setAttribute("role", "status");
    banner.innerHTML =
      "<strong>WebGPU 非対応:</strong> このブラウザでは 3D 可視化を起動できないため、" +
      "静止画の <code>outputs/*.png</code> にフォールバックして表示します. " +
      "Chrome 113+ / Edge 113+ / Safari 18+ で開くとインタラクティブ版が動きます.";

    // viz-section / content 先頭 / body 先頭 の優先順位で差し込み.
    const viz = document.querySelector(".viz-section");
    if (viz && viz.parentNode) {
      viz.parentNode.insertBefore(banner, viz);
      return;
    }
    const content = document.querySelector(".content");
    if (content) {
      content.insertBefore(banner, content.firstChild);
      return;
    }
    document.body.insertBefore(banner, document.body.firstChild);
  })();

  // 3 系統コード比較のタブ切替
  const tabs = Array.from(document.querySelectorAll(".compare-tab"));
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      const targetId = tab.dataset.compareTarget;
      if (!targetId) return;
      // 同じ compare-tabs グループ内の他タブを非アクティブに
      const tabBar = tab.parentElement;
      tabBar.querySelectorAll(".compare-tab").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      // 同じ chapter-compare セクション内のパネルを切替
      const section = tab.closest(".chapter-compare");
      if (!section) return;
      section.querySelectorAll(".compare-panel").forEach((panel) => {
        if (panel.id === targetId) {
          panel.removeAttribute("hidden");
        } else {
          panel.setAttribute("hidden", "");
        }
      });
    });
  });
})();
