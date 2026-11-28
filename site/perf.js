/* Passive speed log: the list page notes how long loading and updating took, the overview how long it took to
   open; the help page shows both.
   Kept in this browser only (localStorage); nothing is sent anywhere. */
"use strict";
const Perf = (() => {
  const KEY = "cpr.perf", KEEP = 10;   // per group, so typing in the search box cannot push the load records out
  const TAP = "cpr.tap";               // sessionStorage: when the link to the overview was tapped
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
  // a page opened in the background is drawn only when looked at: its times would say nothing
  let hiddenAt = document.visibilityState === "hidden" ? 0 : null;   // when it first went to the background
  document.addEventListener("visibilitychange", () => { if (hiddenAt === null && document.visibilityState === "hidden") hiddenAt = performance.now(); });
  // The tap is noted on the page being left: if that page is busy, the overview only starts later, and its own
  // clock cannot see that wait.
  const onOverview = /overview\.html$/.test(location.pathname);
  if (!onOverview) document.addEventListener("click", e => {
    const a = e.target.closest && e.target.closest("a[href]");
    if (!a || e.button || e.metaKey || e.ctrlKey || e.shiftKey || a.target === "_blank" || !/overview\.html$/.test(a.pathname)) return;
    try { sessionStorage.setItem(TAP, String(performance.timeOrigin + e.timeStamp)); } catch (err) { /* private mode */ }
  }, true);
  // ms between that tap and the start of this page; null when it was not opened by one (address bar, reload, back)
  let tapWait = null;
  if (onOverview) try {
    const at = +sessionStorage.getItem(TAP), nav = performance.getEntriesByType("navigation")[0];
    sessionStorage.removeItem(TAP);
    const d = performance.timeOrigin - at;
    if (at && nav && nav.type === "navigate" && d > -100 && d < 60000) tapWait = Math.max(0, d);
  } catch (e) { /* private mode */ }
  // The overview may also never finish: one request that does not arrive keeps the loading text on screen, and that
  // is the slowest case of all. So a record is also written after 10 s, and when the reader gives up and leaves,
  // naming the files still missing. One record per page load: a later one replaces the earlier.
  const NEEDED = ["style.css", "i18n.js", "overview.js", "data/meta.json", "data/stats.json"];
  let opened = false;
  const saveOpening = rec => {
    const d = read(), id = performance.timeOrigin;
    d.overview = [Object.assign({ at: new Date().toISOString(), id }, rec), ...d.overview.filter(r => r.id !== id)].slice(0, KEEP);
    try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) { /* private mode or full: no log */ }
  };
  const unfinished = () => {
    if (opened || performance.now() < 2000) return;       // gone within 2 s: the reader was just passing through
    const got = performance.getEntriesByType("resource").map(e => e.name.split("?")[0]);
    saveOpening({ tap: tapWait, total: (tapWait || 0) + performance.now(), unfinished: true,
      hidden: hiddenAt !== null && performance.now() - hiddenAt > 500,   // leaving the page hides it too: that does not count
      waiting: NEEDED.filter(f => !got.some(n => n.endsWith("/" + f))) });
  };
  if (onOverview) { setTimeout(unfinished, 10000); addEventListener("pagehide", unfinished); }
  let cpu = 0;                         // ms spent turning downloaded text into rows, since the page opened
  if (window.performance && performance.setResourceTimingBufferSize) performance.setResourceTimingBufferSize(2000);
  return {
    now: () => performance.now(),
    addCpu: ms => { cpu += ms; },
    cpu: () => cpu,
    // data files requested since t0: bytes that went over the network, and whether the browser cache answered
    net: t0 => traffic(performance.getEntriesByType("resource").filter(e => e.startTime >= t0 && /\/data\//.test(e.name))),
    // the overview calls this once it is built. asked: when its script asked for the data; arrived: when it was there.
    // The times run from the start of this page: the HTML, then scripts and style, the data, drawing.
    overviewOpened(asked, arrived) {
      this.painted(() => {
        const done = performance.now(), nav = performance.getEntriesByType("navigation")[0];
        if (!nav) return;
        opened = true;
        const wasHidden = hiddenAt !== null;
        const net = traffic([nav, ...performance.getEntriesByType("resource")].filter(e => e.name.startsWith(location.origin + "/")));
        // a page that went to the background is drawn only when looked at again: the drawing time is left out then
        saveOpening({ tap: tapWait, page: nav.responseEnd, scripts: Math.max(0, asked - nav.responseEnd), data: arrived - asked,
          show: wasHidden ? null : done - arrived, total: (tapWait || 0) + (wasHidden ? arrived : done), hidden: wasHidden,
          bytes: net.bytes, cache: net.cache });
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

// ---- help page ----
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
  const note = r => [!r.unfinished ? "" : r.waiting && r.waiting.length ? L("没载完，还缺 ", "Not finished, missing ") + r.waiting.join(", ") : L("没载完（文件都到了）", "Not finished (all files had arrived)"),
    r.hidden ? L("中途切到过后台", "Went to the background meanwhile") : ""].filter(Boolean).join(L("；", "; "));
  const tables = () => {
    const d = Perf.read();
    return [
      { title: L("打开概览页", "Opening the overview"), rows: d.overview,
        head: [L("时间", "Time"), L("点击到跳转", "Tap to navigation"), L("等页面返回", "Waiting for the page"), L("载入脚本样式", "Scripts and style"), L("下载数据", "Data"), L("画出页面", "Drawing"), L("合计", "Total"), L("传输", "Transferred"), L("用了缓存", "From cache"), L("说明", "Note")],
        row: r => [when(r.at), sec(r.tap), sec(r.page), sec(r.scripts), sec(r.data), sec(r.show), sec(r.total), r.bytes === undefined ? "-" : (r.bytes / 1e6).toFixed(2) + " MB", pick(CACHE, r.cache), note(r)] },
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
  render();
  if (typeof onLang === "function") onLang(render);
  window.addEventListener("storage", e => { if (e.key === "cpr.perf") render(); });
})();
