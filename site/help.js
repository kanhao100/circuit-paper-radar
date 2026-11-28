/* The help view: the list of feeds, fetched when the help is first shown, and the speed log (perf.js). Folded
   sections are opened by views.js when a link points at them. */
"use strict";
(() => {
  const el = document.getElementById("feedList");
  let data = null;
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  function render() {
    if (!data) return;
    const base = new URL("feeds/", location.href).href;
    const cell = file => `<td class="l"><a href="feeds/${esc(file)}" class="mono">${esc(file)}</a> <button class="link" data-copy="${esc(base + file)}">${t("复制地址")}</button></td>`;
    const row = f => `<tr><td class="l"><b>${esc(LANG === "en" ? f.name_en : f.name)}</b></td>${cell(f.slug + ".xml")}${cell(f.slug + ".en.xml")}<td class="mono">${f.n}</td></tr>`;
    el.innerHTML = `<thead><tr><th class="l">${t("订阅")}</th><th class="l">${t("中文版")}</th><th class="l">${t("英文版")}</th><th>${t("现有条数")}</th></tr></thead><tbody>${data.feeds.map(row).join("")}</tbody>`;
    document.getElementById("feedNote").textContent = t("订阅文件生成于 {d}。网站公开后，地址以 {u} 开头。", { d: data.generated, u: data.site_url + "feeds/" });
  }
  // feeds come from feeds/index.json, written by the build next to the feed files
  function load() {
    fetch("feeds/index.json", { cache: "no-cache" }).then(r => r.json()).then(d => { data = d; render(); Views.drawn("help"); })
      .catch(() => {
        document.getElementById("feedNote").textContent = t("订阅文件还没有生成（运行一次 python -m radar.run build）。");
        Views.again("help", load);
      });
  }
  Views.whenFirstShown("help", load);
  onLang(render);
  el.addEventListener("click", e => {
    const b = e.target.closest("[data-copy]"); if (!b) return;
    navigator.clipboard.writeText(b.dataset.copy).then(() => { b.textContent = t("已复制"); setTimeout(() => { b.textContent = t("复制地址"); }, 1500); },
      () => { prompt(t("复制这个地址："), b.dataset.copy); });
  });
  // the speed log is redrawn each time: the list may have added to it since
  Views.onShow("help", () => { if (typeof Perf !== "undefined") Perf.showTable(); });
})();
