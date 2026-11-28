/* Passive speed log: the paper list notes how long loading and updating took, the overview how long its first
   opening took; the help shows both.
   Kept in this browser only (localStorage); nothing is sent anywhere. */
"use strict";
const Perf = (() => {
  const KEY = "cpr.perf", KEEP = 10;   // per group, so typing in the search box cannot push the load records out
  const read = () => {
    let d = null;
    try { d = JSON.parse(localStorage.getItem(KEY)); } catch (e) { /* unreadable: start over */ }
    if (!d || !Array.isArray(d.loads) || !Array.isArray(d.acts)) d = { loads: [], acts: [] };
    if (!Array.isArray(d.overview)) d.overview = [];       // logs saved before the overview was timed
    return d;
  };
  // what these requests moved over the network, and whether the browser cache answered
  const traffic = es => {
    const bytes = es.reduce((s, e) => s + (e.transferSize || 0), 0), full = es.reduce((s, e) => s + (e.encodedBodySize || 0), 0);
    return { files: es.length, bytes, cache: !es.length ? "none" : !full ? "unknown" : bytes < full * 0.1 ? "yes" : bytes < full * 0.9 ? "part" : "no" };
  };
  let hiddenAt = null;                 // when the page last went to the background
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") hiddenAt = performance.now(); });
  // The first opening of the overview, from the click on. It may also never finish: one request that does not arrive
  // keeps the loading text on screen, and that is the slowest case of all. So a record is also written after 10 s,
  // and when the reader leaves the page, naming the files still missing. A later record replaces the earlier.
  const NEEDED = ["data/meta.json", "data/stats.json"];
  let opening = null;                  // { start, done }
  const wentAway = () => document.visibilityState === "hidden" || (hiddenAt !== null && hiddenAt >= opening.start);
  const saveOpening = rec => {
    const d = read(), id = performance.timeOrigin + opening.start;
    d.overview = [Object.assign({ at: new Date().toISOString(), id }, rec), ...d.overview.filter(r => r.id !== id)].slice(0, KEEP);
    try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) { /* private mode or full: no log */ }
  };
  const unfinished = leaving => {
    if (!opening || opening.done || performance.now() - opening.start < 2000) return;   // under 2 s: just passing
    const got = performance.getEntriesByType("resource").map(e => e.name.split("?")[0]);
    saveOpening({ total: performance.now() - opening.start, unfinished: true,
      // leaving the page hides it too: that does not count as having been in the background
      hidden: !!(hiddenAt !== null && hiddenAt >= opening.start && !(leaving && performance.now() - hiddenAt < 500)),
      waiting: NEEDED.filter(f => !got.some(n => n.endsWith("/" + f))) });
  };
  addEventListener("pagehide", () => unfinished(true));
  let cpu = 0;                         // ms spent turning downloaded text into rows, since the page opened
  if (window.performance && performance.setResourceTimingBufferSize) performance.setResourceTimingBufferSize(2000);
  return {
    now: () => performance.now(),
    addCpu: ms => { cpu += ms; },
    cpu: () => cpu,
    // data files requested since t0: bytes that went over the network, and whether the browser cache answered
    net: t0 => traffic(performance.getEntriesByType("resource").filter(e => e.startTime >= t0 && /\/data\//.test(e.name))),
    // the overview calls these when it starts to fetch its data (its first opening), and once it has built itself
    overviewStart() {
      const mine = opening = { start: performance.now(), done: false };
      setTimeout(() => { if (opening === mine) unfinished(false); }, 10000);
    },
    overviewFailed(message) {
      if (!opening || opening.done) return;
      saveOpening({ total: performance.now() - opening.start, failed: String(message || "") });
      opening.done = true;
    },
    overviewDone(arrived) {
      this.painted(() => {
        if (!opening || opening.done) return;
        const done = performance.now(), away = wentAway();
        const net = traffic(performance.getEntriesByType("resource").filter(e => e.startTime >= opening.start && /\/data\//.test(e.name)));
        // a page that went to the background is drawn only when looked at again: the drawing time is left out then
        saveOpening({ data: arrived - opening.start, show: away ? null : done - arrived,
          total: (away ? arrived : done) - opening.start, hidden: away, bytes: net.bytes, cache: net.cache });
        opening.done = true;
      });
    },
    // runs f once the screen has been redrawn, so the time includes showing the list; not at all in a hidden tab
    painted: f => requestAnimationFrame(() => setTimeout(f, 0)),
    add(group, rec) {
      const d = read();
      d[group] = [Object.assign({ at: new Date().toISOString() }, rec), ...d[group]].slice(0, KEEP);
      try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) { /* private mode or full: no log */ }
    },
    read,
    clear: () => { try { localStorage.removeItem(KEY); } catch (e) { /* nothing to clear */ } },
  };
})();

// ---- the table in the help ----
(() => {
  const box = document.getElementById("perfBox");
  if (!box) return;
  const L = (zh, en) => (typeof LANG !== "undefined" && LANG === "en" ? en : zh);
  const WHAT = { open: ["打开列表", "Open the list"], view: ["换年份范围", "Change years"], abs: ["载入摘要", "Load abstracts"],
    filter: ["改筛选", "Change a filter"], search: ["改搜索词", "Change the search"] };
  const CACHE = { none: ["没有下载", "no download"], yes: ["是", "yes"], part: ["部分", "partly"], no: ["否", "no"], unknown: ["不确定", "unknown"] };
  const pick = (m, k) => (m[k] ? L(m[k][0], m[k][1]) : k || "-");
  const sec = ms => (ms === undefined || ms === null ? "-" : (ms / 1000).toFixed(2) + " s");
  const when = iso => new Date(iso).toLocaleString(L("zh-CN", "en-GB"), { month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" });
  const note = r => [r.failed !== undefined ? L("载入失败：", "Failed: ") + r.failed : "", !r.unfinished ? "" : r.waiting && r.waiting.length ? L("没载完，还缺 ", "Not finished, missing ") + r.waiting.join(", ") : L("没载完（文件都到了）", "Not finished (all files had arrived)"),
    r.hidden ? L("中途切到过后台", "Went to the background meanwhile") : ""].filter(Boolean).join(L("；", "; "));
  const tables = () => {
    const d = Perf.read();
    return [
      { title: L("第一次打开概览", "First opening of the overview"), rows: d.overview,
        head: [L("时间", "Time"), L("下载数据", "Data"), L("画出页面", "Drawing"), L("合计", "Total"), L("传输", "Transferred"), L("用了缓存", "From cache"), L("说明", "Note")],
        row: r => [when(r.at), sec(r.data), sec(r.show), sec(r.total), r.bytes === undefined ? "-" : (r.bytes / 1e6).toFixed(2) + " MB", pick(CACHE, r.cache), note(r)] },
      { title: L("载入论文列表", "Loading the paper list"), rows: d.loads,
        head: [L("时间", "Time"), L("操作", "What"), L("范围", "Years"), L("论文数", "Papers"), L("下载等待", "Download"), L("处理数据", "Processing"), L("显示", "Display"), L("传输", "Transferred"), L("用了缓存", "From cache")],
        row: r => [when(r.at), pick(WHAT, r.what), r.years === "recent" ? L("最近 12 个月", "last 12 months") : r.years === "col" ? L("收藏夹", "favorites") : r.years, r.n,
          sec(r.net), sec(r.cpu), sec(r.show), (r.bytes / 1e6).toFixed(2) + " MB", pick(CACHE, r.cache)] },
      { title: L("筛选和搜索", "Filtering and search"), rows: d.acts,
        head: [L("时间", "Time"), L("操作", "What"), L("范围内论文数", "Papers in range"), L("结果数", "Results"), L("到列表更新完", "Until the list updated"), L("搜了摘要", "With abstracts")],
        row: r => [when(r.at), pick(WHAT, r.what), r.n, r.hits, sec(r.ms), r.abs ? L("是", "yes") : L("否", "no")] },
    ].filter(x => x.rows.length);
  };
  const device = () => L("浏览器", "Browser") + ": " + navigator.userAgent + " | " + L("窗口宽度", "Window width") + ": " + window.innerWidth + " px";
  const report = () => [device(), ...tables().map(x => [x.title, x.head.join("\t"), ...x.rows.map(r => x.row(r).join("\t"))].join("\n"))].join("\n\n");
  const el = (tag, text, parent) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; parent.appendChild(e); return e; };
  function render() {
    box.textContent = "";
    const ts = tables();
    if (!ts.length) { el("p", L("还没有记录。到论文列表用一下，再回到这里看。", "Nothing recorded yet. Use the paper list, then come back."), box); return; }
    const bar = el("p", undefined, box);
    const copy = el("button", L("复制结果", "Copy the results"), bar); copy.type = "button"; copy.className = "chip";
    el("span", " ", bar);
    const clear = el("button", L("清空记录", "Clear the log"), bar); clear.type = "button"; clear.className = "chip";
    const msg = el("span", "", bar); msg.className = "hint";
    copy.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(report()); msg.textContent = " " + L("已复制", "Copied"); }
      catch (e) { msg.textContent = " " + L("复制不了，请手动选中下面的内容复制。", "Could not copy; select the text below and copy it."); }
    });
    clear.addEventListener("click", () => { Perf.clear(); render(); });
    ts.forEach(x => {
      el("h3", x.title, box);
      const wrap = el("div", undefined, box); wrap.className = "perf-wrap";
      const tb = el("table", undefined, wrap); tb.className = "perf";
      const h = el("tr", undefined, tb); x.head.forEach(c => el("th", c, h));
      x.rows.forEach(r => { const tr = el("tr", undefined, tb); x.row(r).forEach(c => el("td", String(c), tr)); });
    });
    const dev = el("p", L("复制时会带上：", "The copy also includes: ") + device(), box); dev.className = "hint";
  }
  // help.js calls this each time the help is shown: by then the language code (i18n.js) is there
  let followsLanguage = false;
  Perf.showTable = () => {
    if (!followsLanguage && typeof onLang === "function") { onLang(render); followsLanguage = true; }
    render();
  };
  window.addEventListener("storage", e => { if (e.key === "cpr.perf") render(); });
})();
