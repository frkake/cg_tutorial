/*
 * CG Tutorial — インタラクティブ可視化ローダ
 *
 * 章ページに配置された <div class="cg-viz" data-viz="..."> を検出し、
 * runtime.js の autoMount を呼ぶだけのエントリーポイント.
 */
import { autoMount } from "./runtime.js";

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", () => autoMount());
} else {
  autoMount();
}
