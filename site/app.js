/* The paper list (one of the three views of index.html): filters, selection, favorites (browser-local), export to
   Zotero as RIS. */
"use strict";
// A browser can still hold the page from before it had views (cached for ten minutes, longer in a restored tab) and
// run this newer script with it. That page lacks views.js and would stay on the loading text: load it again, once,
// to get the page that matches.
if (typeof Views === "undefined") {
  let tried = true;       // without storage there is no telling whether this was tried: do not risk a reload loop
  try { tried = !!sessionStorage.getItem("cpr.reload"); sessionStorage.setItem("cpr.reload", "1"); } catch (e) { /* private mode */ }
  if (!tried) location.reload();
  else document.getElementById("sub").textContent = "页面有新版本，请刷新页面。 A new version of this page is out: please reload.";
}
const DIMS = [["signal", "信号"], ["task", "任务"], ["hw", "硬件"], ["method", "方法"], ["learn", "学习"], ["kind", "类型"], ["eval", "验证"]];   // labels go through t()
// [dimension, RIS tag prefix, label, checked by default]
const EXP_DIMS = [["signal", "signal", "信号", true], ["task", "task", "任务", true], ["hw", "hw", "硬件", true],
  ["method", "method", "方法", true], ["learn", "learn", "学习方式", true], ["eval", "eval", "验证", false],
  ["kind", "kind", "类型", false], ["area", "area", "领域", false]];
const PAGE = 100;
// recent: last 12 months (default); otherwise the years in `years`
const st = { run: "all", abs: "all", hideExp: false, tier: "all", venues: new Set(), areas: new Set(), q: "", onlyCol: false, shown: PAGE,
  recent: true, years: new Set(), absSearch: false,
  sort: "new",       // new | old | grade | rel | venue
  grade: "",         // "" or a grade: only venues rated this grade or higher (the reader's own adjustments count)
  days: 0 };         // 7 or 30: only papers online in the last days before the data update
let QF = null;          // compiled search query (query.js), null when the box is empty or the query has an error
const ABM = new Set();  // months whose abstract file has been read into the rows (for "also search abstracts")
let ABGEN = 0;
let QGEN = 0;           // bumped whenever query results can change (new query, abstracts loaded, toggle); per-row cache key
let ABS_DECLINED = false;   // the user said no to the abstract download: do not switch it on again by itself
const ABOK = new Set();     // months whose abstract download the reader has agreed to
let DATA = [], META = null, VENUE = {}, CUTOFF = "";
const LOADED = {};   // year -> decoded rows (site/data/index/YYYY.json), kept once fetched
const YEARP = {};    // year -> pending fetch
const BYID = {};     // doi -> row, over every loaded year
const SEL = new Set();
const DETAIL = {};
const OPENED = new Set();   // months whose detail file the reader or an export used: kept in memory

const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const tcode = t => (t && /^[SABCDE] /.test(t)) ? t[0] : "O";
const tierShort = x => tcode(x) === "O" ? nm("其他") : nm(x).replace("(非SNN)", "").replace(" (non-SNN)", "");
const today = () => new Date().toISOString().slice(0, 10);

// ---------- browser-local storage (favorites, exported marks, export options) ----------
const LS = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode: keep in memory only */ } },
};
let SHOW_GRADES = LS.get("cpr.showgrades", false);   // venue grade after the venue name in the list (off by default)
let COLS = LS.get("cpr.collections", null);
if (!COLS || !COLS.lists || !Object.keys(COLS.lists).length) COLS = { active: t("默认收藏夹"), lists: { [t("默认收藏夹")]: [] } };
if (!COLS.lists[COLS.active]) COLS.active = Object.keys(COLS.lists)[0];
if (!COLS.y) COLS.y = {};   // doi -> year file it lives in, so a favorite from any year can be loaded on demand
if (!COLS.gone) COLS.gone = {};   // favorites found in no year (removed from the archive): not worth every year again
let EXPORTED = new Set(LS.get("cpr.exported", []));
const saveCols = () => LS.set("cpr.collections", COLS);
// the default list keeps the name it was created with; show it in the current language
const colLabel = n => n === "默认收藏夹" || n === "Default" ? t("默认收藏夹") : n;
const colSet = () => new Set(COLS.lists[COLS.active] || []);
function setInCol(id, on) {
  const s = colSet();
  on ? s.add(id) : s.delete(id);
  if (on && BYID[id]) COLS.y[id] = BYID[id].y;
  COLS.lists[COLS.active] = [...s];
  saveCols();
}

// ---------- remembered journal / conference selection ----------
// Saved only with the button, so trying other journals or opening a link does not replace it. The venue= parameter
// of an opened link is dropped at that point, or a reload would bring the link's selection back.
function saveVenues() {
  LS.set("cpr.venues", [...st.venues]);
  const u = new URL(location.href);
  if (u.searchParams.has("venue")) { u.searchParams.delete("venue"); history.replaceState(history.state, "", u); Views.addressChanged(); }
}
// Not applied when following a link that says what to show (an overview link, say): its counts must stay complete.
// A reload or going back is the reader's own page, so the selection comes back. inPage: a link clicked in this page.
function restoreVenues(p, inPage) {
  const nav = performance.getEntriesByType("navigation")[0];
  if ((inPage || !nav || nav.type === "navigate") && ["area", "tier", "years", "q"].some(k => p.has(k))) return;
  const saved = LS.get("cpr.venues", []);
  if (Array.isArray(saved)) saved.filter(v => VENUE[v]).forEach(v => st.venues.add(v));
}

// the button says what a click does; with nothing ticked it forgets the saved selection
function renderVenueSave() {
  const saved = LS.get("cpr.venues", []), n = st.venues.size, b = $("venueSave");
  const same = n > 0 && saved.length === n && saved.every(v => st.venues.has(v));
  b.textContent = same ? t("已记住 ✓") : !n && saved.length ? t("取消记住") : t("记住我的期刊选择");
  b.disabled = same || (!n && !saved.length);
  b.title = t("记在这个浏览器里，下次打开自动勾上");
}

// ---------- URL parameters (links from the overview page) ----------
function readParams(inPage) {
  const p = new URLSearchParams(location.search);
  if (p.get("venue")) p.get("venue").split(",").forEach(v => st.venues.add(v));
  else restoreVenues(p, inPage);
  if (p.get("area")) p.get("area").split(",").forEach(a => st.areas.add(a));
  if (p.get("tier") && SHOW_TIERS) st.tier = p.get("tier");   // tiers are hidden unless ?tiers=1 turned them on
  if (p.get("abs") === "1") st.absSearch = true;
  if (["old", "grade", "rel", "venue"].includes(p.get("sort"))) st.sort = p.get("sort");
  if (GRANK[p.get("grade")] !== undefined) st.grade = p.get("grade");
  if (["7", "30"].includes(p.get("days"))) { st.days = +p.get("days"); st.recent = true; }
  if (p.get("q")) { st.q = p.get("q"); $("q").value = st.q; compileQuery(); }
  if (p.get("years")) {
    const ys = p.get("years") === "all" ? META.years.map(x => x.y) : p.get("years").split(",").filter(y => META.years.some(x => x.y === y));
    if (ys.length) { st.recent = false; st.years = new Set(ys); }
  }
  if (st.venues.size) $("venuePanel").open = true;
  if (st.areas.size) $("areaPanel").open = true;
}

// ---------- the list as one view of the page (views.js) ----------
const SETS = ["venues", "areas", "years"];
const CHOICES = ["run", "abs", "hideExp", "tier", "venues", "areas", "q", "onlyCol", "recent", "years", "absSearch", "sort", "grade", "days"];
function resetChoices() {
  Object.assign(st, { run: "all", abs: "all", hideExp: false, tier: "all", q: "", onlyCol: false, shown: PAGE,
    recent: true, absSearch: false, sort: "new", grade: "", days: 0 });
  SETS.forEach(k => st[k].clear());
  ABS_DECLINED = false;
}
// the boxes that are not redrawn from st by renderControls() and render()
function syncControls() {
  $("q").value = st.q;
  compileQuery();
  $("absSearch").checked = st.absSearch;
  $("venuePanel").open = st.venues.size > 0;
  $("areaPanel").open = st.areas.size > 0;
}
// what the list shows now, so that "back" after a link into the list can put it back. Ticked papers are not part
// of it: they stay whatever the list shows.
Views.list.snapshot = () => ({
  choices: Object.fromEntries(CHOICES.map(k => [k, SETS.includes(k) ? [...st[k]] : st[k]])),
  shown: st.shown, y: scrollY,
  open: [...$("list").querySelectorAll("details[open][data-id]")].map(d => d.dataset.id),
});
Views.list.restore = async snap => {
  CHOICES.forEach(k => { if (SETS.includes(k)) st[k] = new Set(snap.choices[k]); else st[k] = snap.choices[k]; });
  syncControls();
  await setView();
  st.shown = snap.shown;
  render();
  // The abstracts that were open are filled before scrolling: text arriving afterwards would move the position.
  const reopen = [...$("list").querySelectorAll("details[data-id]")].filter(d => snap.open.includes(d.dataset.id));
  await Promise.all(reopen.map(d => { d.open = true; return fillAbstract(d); }));
  if (Views.current() === "list") scrollTo(0, snap.y);
};
// a link into the list clicked in this page: what a fresh page at that address would show. Favorites and ticked
// papers stay. Before the data is there, the start-up code reads the same address.
Views.list.apply = () => {
  if (!META) return;
  resetChoices();
  readParams(true);
  syncControls();
  if (LISTED) setView();
};
let LISTED = false;   // the list has been shown once; its papers are fetched then, not when the page opens elsewhere

// ---------- per-year data files ----------
function decode(e, y) {
  e.y = y;
  e.tier = META.tiers[e.tr] ?? "其他";
  e.tags = {};
  (e.g || []).forEach(i => { const [d, n] = META.tagnames[i]; (e.tags[d] = e.tags[d] || []).push(n); });
  e.au = e.au || []; e.na = e.na || e.au.length; e.node = e.node || []; e.vi = e.vi || ""; e.tries = e.tries || 0;
  e.ab = e.ab || null; e.d = e.d || null; e.fs = e.fs || null;
  const names = [...Object.values(e.tags).flat(), e.tier, ...(e.kw || [])];
  // plain search: title, tags as named in Chinese, authors, venue (English tag names only via TAG= AREA= TIER=,
  // since some are broad, e.g. "Memristor / CIM" would make "memristor" match every compute-in-memory paper)
  e._h = Query.norm(e.t + " " + names.join(" ") + " " + e.au.join(" ") + " " + e.v + " " + ((VENUE[e.v] || {}).name || ""));
  return e;
}
// A row already loaded (from recent.json) is kept, with its abstract and query caches. A new row may belong to a
// month whose abstracts were read before it existed, so that month has to be read again.
function addRows(rows, y) {
  const t0 = Perf.now();
  const out = rows.map(e => {
    const old = BYID[e.id];
    if (old && old.y === y) return old;
    decode(e, y);
    BYID[e.id] = e;
    if (ABM.delete(e.m)) QGEN++;
    return e;
  });
  Perf.addCpu(Perf.now() - t0);
  return out;
}
// parsing is timed on its own, so the speed log (perf.js) can tell it from downloading
function parseJson(text) { const t0 = Perf.now(), v = JSON.parse(text); Perf.addCpu(Perf.now() - t0); return v; }
const fetchText = (url, cache) => fetch(url, {cache}).then(r => { if (!r.ok) throw new Error(r.status); return r.text(); });
// A download that does not parse can stay in the browser cache: the server may answer "not modified" from then on,
// and reloading the page does not help. So read it once more, past the cache (that also replaces the cached copy).
const fetchRows = url => fetchText(url, "no-cache").then(parseJson)
  .catch(e => { if (!(e instanceof SyntaxError)) throw e; return fetchText(url, "reload").then(parseJson); });
function loadYear(y) {
  if (LOADED[y]) return Promise.resolve(LOADED[y]);
  if (!YEARP[y]) YEARP[y] = fetchRows(`data/index/${y}.json`)
    .then(rows => { LOADED[y] = addRows(rows, y); delete YEARP[y]; return LOADED[y]; })
    .catch(e => { delete YEARP[y]; throw e; });
  return YEARP[y];
}
// the default view needs only the end of the cutoff year: data/recent.json instead of that whole year file
let TAIL = null, TAILP = null;
// Used only while it is small: early in a year it is most of that year, and loading it and later the year file too
// would cost more than it saves.
const tailCovers = y => !!META.recent && META.recent.year === y && META.recent.from <= CUTOFF
  && META.recent.n * 2 < ((META.years.find(x => x.y === y) || {}).n || 0);
function loadRecentYear(y) {
  if (LOADED[y] || !tailCovers(y)) return loadYear(y);
  if (TAIL) return Promise.resolve(TAIL);
  if (!TAILP) TAILP = fetchRows("data/recent.json")
    .then(rows => { TAIL = addRows(rows, y); TAILP = null; return TAIL; })
    .catch(() => { TAILP = null; return loadYear(y); });
  return TAILP;
}
const allYears = () => META.years.map(x => x.y);
function viewYears() {
  if (st.recent) return allYears().filter(y => y >= CUTOFF.slice(0, 4));
  return allYears().filter(y => st.years.has(y));
}
function colYears() {
  const ids = COLS.lists[COLS.active] || [];
  if (ids.some(id => !COLS.y[id] && !COLS.gone[id])) return allYears();   // favorites saved before years were recorded
  const known = new Set(allYears());
  return [...new Set(ids.map(id => COLS.y[id]).filter(y => known.has(y)))];
}
// load every paper of the current favorites list; a paper can move to another year file (a conference paper
// gets its date later), so if one is still missing after its recorded year, load all years once
async function ensureCol() {
  await Promise.all(colYears().map(loadYear));
  const ids = COLS.lists[COLS.active] || [];
  let changed = false;
  if (ids.some(id => !BYID[id] && !COLS.gone[id])) {
    await Promise.all(allYears().map(loadYear));
    ids.forEach(id => { if (!BYID[id]) { COLS.gone[id] = 1; changed = true; } });   // searched everywhere: remember
  }
  ids.forEach(id => {
    if (!BYID[id]) return;
    if (COLS.gone[id]) { delete COLS.gone[id]; changed = true; }            // it is back
    if (COLS.y[id] !== BYID[id].y) { COLS.y[id] = BYID[id].y; changed = true; }
  });
  if (changed) saveCols();
}
let VIEWGEN = 0;   // the files differ in size, so an older view can finish after a newer one: it must not win
async function setView() {
  const gen = ++VIEWGEN, onlyCol = st.onlyCol, recent = st.recent;
  const ys = (onlyCol ? colYears() : viewYears()).sort().reverse();
  const missing = ys.filter(y => !LOADED[y] && !(recent && TAIL && tailCovers(y)));
  let loaded = [];
  const t0 = Perf.now(), cpu0 = Perf.cpu(), first = !DATA.length;
  if (missing.length) {
    $("count").textContent = t("载入中…");
    $("list").innerHTML = `<p class="empty">${esc(t("正在载入 {ys} 年的论文…", { ys: missing.sort().join(t("、")) }))}</p>`;
  }
  try {
    if (onlyCol) await ensureCol();
    else loaded = await Promise.all(ys.map(recent ? loadRecentYear : y => loadYear(y)));
  }
  catch (e) { if (gen === VIEWGEN) $("list").innerHTML = `<p class="empty">${esc(t("论文数据没有载入（{e}），请刷新页面再试。", { e: e.message }))}</p>`; return; }
  if (gen !== VIEWGEN) return;
  if (onlyCol) {
    DATA = [...colSet()].map(id => BYID[id]).filter(Boolean).sort((a, b) => (b.d || b.y).localeCompare(a.d || a.y));
  } else {
    DATA = loaded.flat();
    // conference papers get their exact date from OpenAlex later; until then count them as mid-year
    if (recent) DATA = DATA.filter(r => (r.d || `${r.y}-07-01`) >= CUTOFF);
  }
  const t1 = Perf.now(), cpu = Perf.cpu() - cpu0, net = Perf.net(t0);
  const rec = { what: first ? "open" : "view", years: onlyCol ? "col" : recent ? "recent" : ys.length > 1 ? `${ys[ys.length - 1]}-${ys[0]} (${ys.length})` : ys[0],
    n: DATA.length, net: Math.max(0, t1 - t0 - cpu), cpu, bytes: net.bytes, cache: net.cache };
  if (st.absSearch && !(await ensureAbstracts())) return;
  const t2 = Perf.now();
  updateList();
  rec.show = Perf.now() - t2;   // the list is built; saved at once, so no later click can drop the record
  Perf.add("loads", rec);
}

// ---------- search query (query.js) and "also search abstracts" ----------
// field text for the query language; cached per paper, abstracts and full author lists only after their month is read
function qfield(r, f) {
  const c = r._q || (r._q = {});
  switch (f) {
    case "all": return st.absSearch && r._ab ? (c.all ?? (c.all = r._h + " " + r._ab)) : r._h;
    case "ti": return c.ti ?? (c.ti = Query.norm(r.t));
    case "ab": return r._ab || "";
    case "tiab": return qfield(r, "ti") + " " + (r._ab || "");
    case "tag": return c.tag ?? (c.tag = Query.norm([...Object.values(r.tags).flat(), ...(r.kw || [])].map(x => x + " " + nmEn(x)).join(" ")));
    case "ts": return qfield(r, "tiab");      // as in Web of Science: title and abstract (this site's tags: TAG=)
    case "area": return c.area ?? (c.area = Query.norm((r.tags.area || []).map(x => x + " " + nmEn(x)).join(" ")));
    case "tier": return c.tier ?? (c.tier = Query.norm(r.tier + " " + nmEn(r.tier)));
    case "tier_code": return tcode(r.tier).toLowerCase();
    case "au": return c.au ?? (c.au = Query.norm((r._auFull || r.au).join(" ; ")));
    case "so": return c.so ?? (c.so = Query.norm(r.v + " " + ((VENUE[r.v] || {}).name || "")));
    case "so_short": return c.ss ?? (c.ss = Query.norm(r.v));
    case "do": return c.do ?? (c.do = Query.norm(r.id));
    case "py": return +String(r.d || r.y || "0").slice(0, 4);
  }
  return "";
}
function compileQuery() {
  QF = null; QGEN++;
  $("qErr").hidden = true; $("qNote").hidden = true;
  if (!st.q) return;
  try { QF = Query.compile(st.q, qfield, new Set(META.venues.map(v => Query.norm(v.short)))); }
  catch (e) { $("qErr").textContent = t("检索式有误：{e}。先不按搜索框筛选。", { e: e.message }); $("qErr").hidden = false; return; }
  if (QF.needsAb && !st.absSearch && ABS_DECLINED) {
    $("qNote").textContent = t("没有载入摘要：TS= 只搜了标题，AB= 搜不到结果。要搜摘要请勾选\"同时搜摘要\"。");
    $("qNote").hidden = false;
  } else if (QF.needsAb && !st.absSearch) {
    st.absSearch = true;
    $("qNote").textContent = t("检索式用到了摘要（TS=、AB= 等），已自动勾选\"同时搜摘要\"。");
    $("qNote").hidden = false;
  }
}
// read the abstract files of every month in view into the rows; asks before downloading them
async function ensureAbstracts() {
  $("absSearch").checked = st.absSearch;
  if (!st.absSearch) return true;
  const months = [...new Set(DATA.map(r => r.m))].filter(m => m && !ABM.has(m));
  if (!months.length) return true;
  // asked once per month: a new search while the download is still running does not ask again
  if (months.some(m => !ABOK.has(m))) {
    const n = DATA.filter(r => !ABM.has(r.m) && r.ab === "ok").length;
    if (!confirm(t("同时搜摘要要下载 {k} 个月的摘要文件（约 {mb} MB），可能要等一阵。继续吗？", { k: months.length, mb: Math.max(1, Math.round(n * 0.00047)) }))) {
      st.absSearch = false; $("absSearch").checked = false; ABS_DECLINED = true; QGEN++; refresh(); return false;
    }
  }
  months.forEach(m => ABOK.add(m));
  const t0 = Perf.now(), cpu0 = Perf.cpu();
  const gen = ++ABGEN, queue = months.slice();
  let done = 0, failed = 0;
  const show = () => { if (gen === ABGEN) $("count").textContent = t("正在载入摘要 {i}/{n}…", { i: done, n: months.length }); };
  show();
  async function worker() {
    while (queue.length) {
      const m = queue.shift();
      try {
        const shard = await loadDetail(m);
        const c0 = Perf.now();
        Object.entries(shard).forEach(([id, d]) => {
          const r = BYID[id]; if (!r) return;
          r._ab = d.ab ? Query.norm(d.ab) : "";
          if (d.au && d.au.length) r._auFull = d.au;
          r._q = null;
        });
        Perf.addCpu(Perf.now() - c0);
        ABM.add(m);
        // keep only the search copy; showing an abstract or exporting fetches the file again (browser cache)
        if (!OPENED.has(m)) delete DETAIL[m];
      } catch (e) { failed++; }
      done++; show();
    }
  }
  await Promise.all(Array.from({ length: Math.min(6, months.length) }, worker));
  QGEN++;
  if (gen !== ABGEN) return false;        // a newer view or query took over; it will refresh
  const spent = Perf.now() - t0, cpu = Perf.cpu() - cpu0, net = Perf.net(t0);
  if (!failed) Perf.add("loads", { what: "abs", years: st.recent ? "recent" : [...new Set(DATA.map(r => r.y))].sort().join(" "), n: DATA.length,
    net: Math.max(0, spent - cpu), cpu, bytes: net.bytes, cache: net.cache });
  if (failed) { $("qNote").textContent = t("有 {n} 个月的摘要没有载入，结果可能不全；稍后再勾一次试试。", { n: failed }); $("qNote").hidden = false; }
  return true;
}
// the query and the abstract switch go into the address, so a copied link reproduces the search
function syncUrl() {
  const u = new URL(location.href);
  st.q ? u.searchParams.set("q", st.q) : u.searchParams.delete("q");
  st.absSearch ? u.searchParams.set("abs", "1") : u.searchParams.delete("abs");
  st.sort !== "new" ? u.searchParams.set("sort", st.sort) : u.searchParams.delete("sort");
  st.grade ? u.searchParams.set("grade", st.grade) : u.searchParams.delete("grade");
  st.days ? u.searchParams.set("days", st.days) : u.searchParams.delete("days");
  history.replaceState(history.state, "", u);
  Views.addressChanged();
}
async function searchChanged() {
  compileQuery();
  syncUrl();
  if (st.absSearch && !(await ensureAbstracts())) return;
  refresh("search");
}
function renderYears() {
  const chip = (attr, label, n, on, title) => `<button class="chip" ${attr} aria-pressed="${on}" title="${esc(title)}">${esc(label)}${n === "" ? "" : `<span class="n">${n}</span>`}</button>`;
  $("yearChips").innerHTML = [7, 30].map(n => chip(`data-year="__d${n}"`, t("近 {n} 天", { n }), "", st.days === n && !st.onlyCol, t("数据更新前 {n} 天内上线的论文（{c} 起）", { n, c: dayCut(n) }))).join("")
    + chip(`data-year="__recent"`, t("最近 12 个月"), "", st.recent && !st.days && !st.onlyCol, t("{c} 以后上线的论文", { c: CUTOFF }))
    + META.years.map(x => chip(`data-year="${esc(x.y)}"`, x.y, x.n, !st.recent && !st.onlyCol && st.years.has(x.y), t("{y} 年上线的论文；可多选", { y: x.y }))).join("")
    + chip(`data-year="__all"`, t("全部年份"), "", !st.recent && !st.onlyCol && st.years.size === META.years.length, t("载入全部年份，数据较大"));
  const ys = viewYears();
  $("yearHint").textContent = st.onlyCol ? t("只看收藏夹时显示收藏夹里的全部论文，不分年份。")
    : st.q && ys.length < META.years.length ? t("搜索只在选中的年份里进行；要查全部请点\"全部年份\"。") : "";
}

// ---------- filtering ----------
function match(r, ignore) {
  if (st.run !== "all" && r.fs !== st.run) return false;
  if (st.abs !== "all" && r.ab !== st.abs) return false;
  if (st.hideExp && EXPORTED.has(r.id)) return false;
  if (ignore !== "tier" && st.tier !== "all" && r.tier !== st.tier) return false;
  if (ignore !== "venue" && st.venues.size && !st.venues.has(r.v)) return false;
  if (ignore !== "area" && st.areas.size) {
    const a = r.tags.area || [];
    if (!a.some(x => st.areas.has(x)) && !(st.areas.has("__none") && !a.length)) return false;
  }
  if (st.onlyCol && !colSet().has(r.id)) return false;
  if (st.days && !st.onlyCol && !(r.d && r.d >= dayCut(st.days))) return false;
  if (ignore !== "grade" && st.grade && grank(r.v) > GRANK[st.grade]) return false;
  if (QF) { if (r._qg !== QGEN) { r._qg = QGEN; r._qr = QF.test(r); } if (!r._qr) return false; }
  return true;
}
const filtered = () => DATA.filter(r => match(r));

// ---------- controls ----------
function renderLatest() {
  const run = META.runs[0];
  if (!run) return;
  const ups = (SHOW_TIERS ? run.tier_changes : []).slice(0, 30).map(c => {
    const r = BYID[c.doi];
    return `<li><a href="https://doi.org/${esc(c.doi)}" target="_blank" rel="noopener">${esc(r ? r.t : c.doi)}</a>${t("：")}${esc(tierShort(c.from))} → ${esc(tierShort(c.to))}</li>`;
  }).join("");
  $("latest").innerHTML = `<h2>${esc(t("最近一次更新 {d}", { d: run.date }))}${run.backfill ? t("（回填）") : ""}</h2>
    <div class="stats"><span>${t("新增 <b>{n}</b> 篇", { n: run.new })}</span><span>${t("补到摘要 <b>{n}</b> 篇", { n: run.filled })}</span>
    <span>${t("仍待补摘要 <b>{n}</b> 篇", { n: run.pending ?? "-" })}</span><span class="tier-only">${t("补到摘要后换档 <b>{n}</b> 篇", { n: run.tier_changes.length })}</span></div>
    ${ups ? `<ul class="ups">${ups}</ul>` : ""}
    ${run.errors.length ? `<p class="err">${t("本次有 {n} 处抓取出错，下次运行会自动重试：", { n: run.errors.length })}${esc(run.errors[0])}</p>` : ""}`;
  $("latest").hidden = false;
}

function renderControls() {
  renderYears();
  $("onlyAbs").checked = st.abs === "ok";

  const forTier = DATA.filter(r => match(r, "tier"));
  const items = [["all", t("全部"), forTier.length], ...META.tiers.map(t => [t, tierShort(t), forTier.filter(r => r.tier === t).length])].filter(x => x[0] === "all" || x[2]);
  $("tierChips").innerHTML = items.map(([v, l, n]) => `<button class="chip" data-tier="${esc(v)}" aria-pressed="${st.tier === v}">${esc(l)}<span class="n">${n}</span></button>`).join("");

  const forVenue = DATA.filter(r => match(r, "venue"));
  const vc = {}; forVenue.forEach(r => vc[r.v] = (vc[r.v] || 0) + 1);
  const groups = [];
  META.venues.forEach(v => { let g = groups.find(x => x.name === v.group); if (!g) groups.push(g = { name: v.group, vs: [] }); g.vs.push(v); });
  // one line per topic group: name + "select all", then small pills (journals, then conferences); full name on hover
  const isConf = v => v.kind === "conference";
  const vpart = (label, vs) => vs.length ? `<span class="vkind">${label}</span>${vchips(vs)}` : "";
  $("venueGroups").innerHTML = groups.map(g => `<div class="vgroup"><div class="vhead">${esc(nm(g.name))} <button class="link" data-group="${esc(g.name)}">${t("全选")}</button></div><div class="vchips">${
    vpart(t("期刊"), g.vs.filter(v => !isConf(v)))}${vpart(t("会议"), g.vs.filter(isConf))}</div></div>`).join("");
  const allJ = META.venues.filter(v => !isConf(v)).map(v => v.short), allC = META.venues.filter(isConf).map(v => v.short);
  const same = a => a.length === st.venues.size && a.every(x => st.venues.has(x));
  function vchips(vs) {
    return vs.map(v => `<button class="chip" data-venue="${esc(v.short)}" aria-pressed="${st.venues.has(v.short)}" title="${esc(t("{n}（{p}）", { n: v.name, p: v.publisher }) + "\n" + vdesc(v))}">${esc(v.short)}<span class="n">${vc[v.short] || 0}</span></button>`).join("");
  }
  $("venueSummary").textContent = !st.venues.size ? t("全部 {n} 个", { n: META.venues.length }) : same(allJ) ? t("只看期刊（{n} 本）", { n: allJ.length })
    : same(allC) ? t("只看会议（{n} 个）", { n: allC.length }) : [...st.venues].join(t("、"));
  // the quick picks light up like any other choice: "everything" means nothing is ticked below, which showed no state
  const pick = !st.venues.size ? "all" : same(allJ) ? "journal" : same(allC) ? "conference" : "";
  $("venueAll").setAttribute("aria-pressed", pick === "all");
  document.querySelectorAll("[data-vkind]").forEach(b => b.setAttribute("aria-pressed", pick === b.dataset.vkind));
  $("areaAll").setAttribute("aria-pressed", !st.areas.size);
  renderVenueSave();
  if (st.grade) $("venueSummary").textContent += " · " + (st.grade === "SS" ? t("刊会评级 SS") : t("刊会评级 {g} 及以上", { g: st.grade }));
  $("gradeRow").hidden = !SHOW_GRADES;        // the grade filter only shows with "在论文里显示刊会评级" on
  $("gradeChips").innerHTML = [["", t("不限")], ["SS", "SS"], ["S", t("{g} 及以上", { g: "S" })], ["A+", t("{g} 及以上", { g: "A+" })], ["A", t("{g} 及以上", { g: "A" })], ["B", t("{g} 及以上", { g: "B" })]]
    .map(([g, l]) => `<button class="chip" data-grade="${esc(g)}" aria-pressed="${st.grade === g}">${esc(l)}</button>`).join("");

  const forArea = DATA.filter(r => match(r, "area"));
  const ac = {}; let none = 0;
  forArea.forEach(r => { const a = r.tags.area || []; if (!a.length) none++; a.forEach(x => ac[x] = (ac[x] || 0) + 1); });
  $("areaChips").innerHTML = META.areas.filter(a => ac[a.name]).sort((a, b) => ac[b.name] - ac[a.name]).map(a =>
    `<button class="chip" data-area="${esc(a.name)}" aria-pressed="${st.areas.has(a.name)}" title="${esc(adesc(a))}">${esc(nm(a.name))}<span class="n">${ac[a.name]}</span></button>`).join("")
    + `<button class="chip" data-area="__none" aria-pressed="${st.areas.has("__none")}" title="${t("规则没有归到任何领域的论文")}">${t("未归入领域")}<span class="n">${none}</span></button>`;
  $("areaSummary").textContent = st.areas.size ? [...st.areas].map(a => a === "__none" ? t("未归入领域") : nm(a)).join(t("、")) : t("全部");

  $("colSel").innerHTML = Object.keys(COLS.lists).map(n => `<option value="${esc(n)}">${esc(t("{n}（{p}）", { n: colLabel(n), p: COLS.lists[n].length }))}</option>`).join("");
  $("colSel").value = COLS.active;
  $("onlyCol").checked = st.onlyCol;
  $("hideExported").checked = st.hideExp;
}

// ---------- list ----------
// papers from a conference program site have no DOI yet ("prog:..." ids): link to the program page instead
const link = r => r.url || `https://doi.org/${r.id}`;
// venue name in the meta line; with grades switched on, name and grade form one tag tinted in the grade's colour
function venueTag(r, v) {
  const name = `<span class="venue" title="${esc(v.name || "")}${r.cy ? " " + r.cy : ""}">${esc(r.v)}${r.cy ? `<span class="ed">'${String(r.cy).slice(2)}</span>` : ""}</span>`;
  const g = SHOW_GRADES && gradeOf(v);
  if (!g) return name;
  const tip = MY_GRADES[r.v] ? t("你的评级 {g}（默认：{s}）", { g, s: v.rating }) : t("刊会评级 {g}", { g });
  return `<span class="vtag ${gradeCls(g)}" title="${esc(tip)}">${name}<span class="vg">${esc(g)}</span></span>`;
}
function item(r) {
  const code = tcode(r.tier);
  const areas = (r.tags.area || []).map(a => `<span class="area">${esc(nm(a))}</span>`).join("") + (r.node || []).map(n => `<span class="node">${esc(n)}</span>`).join("")
    + (r.url ? `<span class="badge prog" title="${t("从会议官网的日程/录用名单抓取，还没有 DOI；dblp 或出版社收录后自动换成正式条目")}">${t("日程预告")}</span>` : "")
    + (r.ver || []).map(([doi, v, y]) => `<a class="badge ver" href="https://doi.org/${esc(doi)}" target="_blank" rel="noopener" title="${t("同一工作的另一个版本（会议版和期刊扩展版，按标题和作者匹配）")}">${t("另有 {v} {y} 版本", { v: esc(v), y: esc(y) })}</a>`).join("")
    + (EXPORTED.has(r.id) ? `<button class="badge" data-unexp="${esc(r.id)}" title="${t("点一下取消这篇的\"已导出\"标记")}">${t("已导出")} ×</button>` : "");
  const dims = DIMS.filter(([d]) => (r.tags[d] || []).length).map(([d, l]) => `<span class="dimtag">${t(l)} <b>${esc(r.tags[d].map(nm).join(t("、")))}</b></span>`).join("");
  const au = r.na > 3 ? t("{l} 等 {n} 人", { l: r.au.join(", "), n: r.na }) : r.au.join(", ");
  const inCol = colSet().has(r.id);
  let abs = "";
  if (r.ab === "ok") abs = `<details data-id="${esc(r.id)}" data-m="${esc(r.m)}"><summary>${t("摘要")}</summary><p>${t("载入中…")}</p></details>`;
  else if (r.ab === "pending") abs = `<span class="pending">${t("摘要待补（已试 {n} 次，之后每次更新会自动再试）", { n: r.tries })}</span>`;
  else if (r.ab === "program") abs = `<span class="hint">${t("会议日程里没有摘要；dblp/出版社收录后自动换成正式条目并补摘要")}</span>`;
  else if (r.ab === "gave_up") abs = `<span class="hint">${t("一年内未取到摘要，标签只按标题判断")}</span>`;
  else if (r.ab === "closed") abs = `<span class="hint">${t("出版社没有开放这篇的摘要，标签只按标题判断。")}<a href="https://doi.org/${esc(r.id)}" target="_blank" rel="noopener">${t("到出版社页面看摘要")}</a></span>`;
  const v = VENUE[r.v] || {};
  return `<div class="item">
    <input type="checkbox" class="sel" data-id="${esc(r.id)}" ${SEL.has(r.id) ? "checked" : ""} aria-label="${t("选择这篇")}">
    <button class="star" data-id="${esc(r.id)}" aria-pressed="${inCol}" title="${esc(t(inCol ? "从收藏夹「{c}」移除" : "加入收藏夹「{c}」", { c: colLabel(COLS.active) }))}">${inCol ? "★" : "☆"}</button>
    <span class="tier ${code}" title="${esc(r.tier)}">${esc(tierShort(r.tier))}</span>
    <div class="body">
      <div class="t"><a href="${esc(link(r))}" target="_blank" rel="noopener">${hlText(r.t)}</a></div>
      ${areas ? `<div class="tags">${areas}</div>` : ""}${dims ? `<div class="tags">${dims}</div>` : ""}
      <div class="meta">${venueTag(r, v)}${r.d ? `<span class="mono">${esc(t("上线 {d}", { d: r.d }))}</span>` : ""}<span>${esc(au)}</span>${r.vi ? `<span class="mono">${esc(r.vi)}</span>` : ""}${r.kw ? `<span class="kwtag" title="${t("综合期刊里按关键词筛进来的论文，后面是命中的关键词组")}">${esc(t("筛入：{k}", { k: r.kw.map(nm).join(t("、")) }))}</span>` : ""}</div>
      ${abs}
    </div></div>`;
}

// ---------- sorting ----------
const GRANK = { SS: 0, S: 1, "A+": 2, A: 3, B: 4, C: 5, D: 6 };
const grank = short => GRANK[gradeOf(VENUE[short])] ?? 9;
let VIDX = {};          // venue short name -> position in the venue list (topic groups, then rating order)
const dayCut = n => { const g = new Date((META ? META.generated : today()).slice(0, 10) + "T00:00:00Z"); g.setUTCDate(g.getUTCDate() - n); return g.toISOString().slice(0, 10); };
// relevance: each search term found in the title counts 3, found only in the abstract (when loaded) 1
function relScore(r) {
  if (r._sg === QGEN) return r._sc;
  let s = 0;
  for (const re of QF.terms) { if (re.test(r.t)) s += 3; else if (r._ab && re.test(r._ab)) s += 1; }
  r._sg = QGEN; r._sc = s;
  return s;
}
// rows arrive newest first; the sorts are stable, so ties stay newest first
function sortRows(rows) {
  const s = st.sort === "rel" && !(QF && QF.terms.length) ? "new" : st.sort;
  if (s === "old") return rows.slice().reverse();
  if (s === "grade") return rows.slice().sort((a, b) => grank(a.v) - grank(b.v));
  if (s === "venue") return rows.slice().sort((a, b) => (VIDX[a.v] ?? 999) - (VIDX[b.v] ?? 999));
  if (s === "rel") return rows.slice().sort((a, b) => relScore(b) - relScore(a));
  return rows;
}
// text with the matched search words marked
function hlText(s) {
  const re = QF && QF.mark;
  s = String(s ?? "");
  if (!re) return esc(s);
  re.lastIndex = 0;
  let out = "", i = 0, m;
  while ((m = re.exec(s))) {
    if (!m[0]) { re.lastIndex++; continue; }
    out += esc(s.slice(i, m.index)) + "<mark>" + esc(m[0]) + "</mark>";
    i = m.index + m[0].length;
  }
  return out + esc(s.slice(i));
}

function render() {
  const rows = sortRows(filtered());
  const rel = $("sortSel").querySelector('option[value="rel"]');
  rel.disabled = !(QF && QF.terms.length);
  $("sortSel").value = st.sort === "rel" && rel.disabled ? "new" : st.sort;
  $("count").textContent = t("{n} 篇", { n: rows.length });
  $("list").innerHTML = rows.length ? rows.slice(0, st.shown).map(item).join("") : `<p class="empty">${(SHOW_TIERS ? t("没有符合条件的论文。换个期次、期刊、方向档、领域或搜索词试试。") : t("没有符合条件的论文。换个期刊、领域或搜索词试试。"))}</p>`;
  $("more").hidden = rows.length <= st.shown;
  $("more").textContent = t("再显示 {a} 篇（共 {n}）", { a: Math.min(PAGE, rows.length - st.shown), n: rows.length });
  updateSel();
}
function updateSel() {
  $("selInfo").textContent = t("已选 {n} 篇", { n: SEL.size });
  $("selClear").disabled = $("selToCol").disabled = !SEL.size;
  $("clearExported").hidden = !EXPORTED.size;
  $("clearExported").textContent = t("清除已导出标记（{n}）", { n: EXPORTED.size });
}
const saveExported = () => LS.set("cpr.exported", [...EXPORTED]);
function updateList() { st.shown = PAGE; renderControls(); render(); }
// a change the reader made to the list that is already loaded: logged with the time until it is on screen
function refresh(what = "filter") {
  const t0 = Perf.now();
  updateList();
  Perf.painted(() => { const ms = Perf.now() - t0; Perf.add("acts", { what, n: DATA.length, hits: filtered().length, ms, abs: st.absSearch }); });
}

// ---------- detail shards (full authors, abstract, volume/issue/pages) ----------
// the text of an opened abstract
async function fillAbstract(d) {
  if (d.dataset.loaded) return;
  d.dataset.loaded = "1";
  const p = d.querySelector("p");
  try { OPENED.add(d.dataset.m); const shard = await loadDetail(d.dataset.m); const ab = (shard[d.dataset.id] || {}).ab; p.innerHTML = ab ? hlText(ab) : esc(t("这篇的摘要没有找到。")); }
  catch (err) { delete d.dataset.loaded; p.textContent = t("摘要没有载入（{e}），请再点一次。", { e: err.message }); }
}
function loadDetail(m) {
  if (!DETAIL[m]) DETAIL[m] = fetchRows(`data/detail/${m}.json`)
    .catch(e => { delete DETAIL[m]; throw e; });
  return DETAIL[m];
}

// ---------- RIS export ----------
function risAuthor(name) {
  const p = name.trim().split(/\s+/);
  if (p.length < 2) return name.trim();
  const fam = p.pop();
  return `${fam}, ${p.join(" ")}`;
}
function risRecord(r, d, o) {
  const L = [];
  const add = (k, v) => { if (v !== undefined && v !== null && String(v).trim() !== "") L.push(`${k}  - ${String(v).replace(/\s+/g, " ").trim()}`); };
  const v = VENUE[r.v] || {};
  const conf = v.kind === "conference";
  add("TY", conf ? "CPAPER" : "JOUR");
  add("TI", r.t);
  ((d && d.au) || r.au).forEach(a => add("AU", risAuthor(a)));
  add("T2", v.name || r.v);
  if (!conf) add("J2", r.v);
  if (r.d) { add("PY", r.d.slice(0, 4)); add("DA", r.d.replace(/-/g, "/")); }
  else if (r.y) add("PY", r.y);
  if (d) {
    add("VL", d.vol); add("IS", d.iss);
    if (d.pg) { const [sp, ep] = String(d.pg).split(/[-–]/); add("SP", sp); add("EP", ep); }
  }
  if (!r.url) add("DO", r.id);
  add("UR", link(r));
  if (o.abs && d && d.ab) add("AB", d.ab);
  o.dims.forEach(([dim, prefix]) => (r.tags[dim] || []).forEach(x => add("KW", `${prefix}: ${nm(x)}`)));
  if (o.src) add("KW", o.src);
  const areasTxt = (r.tags.area || []).map(nm).join(t("、")) || t("无");
  if (o.note) add("N1", SHOW_TIERS ? t("电路论文雷达（规则自动判断）方向档：{t}；领域：{a}", { t: nm(r.tier), a: areasTxt }) : t("电路论文雷达（规则自动判断）领域：{a}", { a: areasTxt }));
  L.push("ER  - ");
  return L.join("\r\n");
}
async function exportScope() {
  const scope = document.querySelector('input[name="scope"]:checked').value;
  if (scope === "selected") return [...SEL].map(id => BYID[id]).filter(Boolean);
  if (scope === "filtered") return filtered();
  await ensureCol();      // favorites may come from years not loaded yet
  return [...colSet()].map(id => BYID[id]).filter(Boolean);
}
function openExport() {
  $("nSel").textContent = SEL.size;
  $("nFil").textContent = filtered().length;
  $("nCol").textContent = (COLS.lists[COLS.active] || []).length;
  $("colName").textContent = colLabel(COLS.active);
  const saved = LS.get("cpr.expopts", {});
  $("expDims").innerHTML = EXP_DIMS.map(([dim, prefix, label, def]) =>
    `<label><input type="checkbox" data-dim="${dim}" data-prefix="${prefix}" ${(saved.dims ? saved.dims.includes(dim) : def) ? "checked" : ""}> ${esc(t("{l}（{p}:）", { l: t(label), p: prefix }))}</label>`).join("");
  $("expAbs").checked = saved.abs ?? true;
  $("expNote").checked = saved.note ?? false;
  $("expMark").checked = saved.mark ?? true;
  $("expSrc").value = t("src: 电路论文雷达 {d}", { d: today() });
  if (!SEL.size) document.querySelector('input[name="scope"][value="filtered"]').checked = true;
  $("expErr").hidden = true;
  $("exportDlg").showModal();
}
async function doExport() {
  let rows;
  try { rows = await exportScope(); }
  catch (e) { $("expErr").textContent = t("论文数据没有载入（{e}），请检查网络后再试。", { e: e.message }); $("expErr").hidden = false; return; }
  const err = $("expErr");
  if (!rows.length) { err.textContent = t("这个范围里没有论文。"); err.hidden = false; return; }
  const o = {
    abs: $("expAbs").checked, note: $("expNote").checked, mark: $("expMark").checked, src: $("expSrc").value.trim(),
    dims: [...document.querySelectorAll("#expDims input:checked")].map(x => [x.dataset.dim, x.dataset.prefix]),
  };
  LS.set("cpr.expopts", { abs: o.abs, note: o.note, mark: o.mark, dims: o.dims.map(x => x[0]) });
  $("doExport").disabled = true; $("doExport").textContent = t("正在准备…");
  try {
    const months = [...new Set(rows.map(r => r.m))];
    const shards = Object.fromEntries(await Promise.all(months.map(async m => [m, await loadDetail(m)])));
    const text = rows.map(r => risRecord(r, shards[r.m][r.id], o)).join("\r\n\r\n") + "\r\n";
    const blob = new Blob([text], { type: "application/x-research-info-systems;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = t("circuit-paper-radar_{d}_{n}篇.ris", { d: today(), n: rows.length });
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    if (o.mark) { rows.forEach(r => EXPORTED.add(r.id)); saveExported(); }
    $("exportDlg").close();
    render();
  } catch (e) {
    err.textContent = t("导出失败：详情文件没有载入（{e}）。请检查网络后再试。", { e: e.message }); err.hidden = false;
  } finally {
    $("doExport").disabled = false; $("doExport").textContent = t("下载 RIS 文件");
  }
}

// ---------- favorites management ----------
function download(name, text, type) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type }));
  a.download = name; document.body.appendChild(a); a.click(); a.remove();
}
function wireCollections() {
  $("colSel").addEventListener("change", e => { COLS.active = e.target.value; saveCols(); st.onlyCol ? setView() : refresh(); });
  $("onlyCol").addEventListener("change", e => { st.onlyCol = e.target.checked; setView(); });
  $("colNew").addEventListener("click", () => {
    const n = (prompt(t("新收藏夹的名字："), "") || "").trim();
    if (!n) return;
    if (COLS.lists[n]) { alert(t("已经有同名的收藏夹了。")); return; }
    COLS.lists[n] = []; COLS.active = n; saveCols(); refresh();
  });
  $("colRename").addEventListener("click", () => {
    const n = (prompt(t("把「{c}」改名为：", { c: COLS.active }), COLS.active) || "").trim();
    if (!n || n === COLS.active) return;
    if (COLS.lists[n]) { alert(t("已经有同名的收藏夹了。")); return; }
    COLS.lists[n] = COLS.lists[COLS.active]; delete COLS.lists[COLS.active]; COLS.active = n; saveCols(); refresh();
  });
  $("colDelete").addEventListener("click", () => {
    const n = COLS.active, k = COLS.lists[n].length;
    if (!confirm(t("删除收藏夹「{n}」（{k} 篇）？论文本身不受影响。", { n, k }))) return;
    delete COLS.lists[n];
    if (!Object.keys(COLS.lists).length) COLS.lists[t("默认收藏夹")] = [];
    COLS.active = Object.keys(COLS.lists)[0]; saveCols(); refresh();
  });
  $("colBackup").addEventListener("click", () => download(t("circuit-paper-radar_收藏夹备份_{d}.json", { d: today() }),
    JSON.stringify({ collections: COLS, exported: [...EXPORTED] }, null, 1), "application/json"));
  $("colRestore").addEventListener("change", async e => {
    const f = e.target.files[0]; if (!f) return;
    try {
      const d = JSON.parse(await f.text());
      Object.entries(d.collections.lists).forEach(([n, ids]) => { COLS.lists[n] = [...new Set([...(COLS.lists[n] || []), ...ids])]; });
      Object.assign(COLS.y, d.collections.y || {});
      (d.exported || []).forEach(x => EXPORTED.add(x));
      saveCols(); LS.set("cpr.exported", [...EXPORTED]); refresh();
      alert(t("已恢复（与现有收藏合并）。"));
    } catch (err) { alert(t("这个文件不是收藏夹备份，没有恢复。")); }
    e.target.value = "";
  });
}

// ---------- events ----------
function wire() {
  $("onlyAbs").addEventListener("change", e => { st.abs = e.target.checked ? "ok" : "all"; refresh(); });
  $("absSearch").addEventListener("change", e => {
    st.absSearch = e.target.checked;
    if (st.absSearch) ABS_DECLINED = false;
    if (!st.absSearch) { ABGEN++; $("qNote").hidden = true; DATA.forEach(r => { if (r._q) r._q.all = undefined; }); }
    st.q = $("q").value.trim();   // what is in the box goes along, entered or not
    searchChanged();
  });
  $("clearExported").addEventListener("click", () => {
    if (!confirm(t("清除这个浏览器里 {n} 篇论文的\"已导出\"标记？论文和收藏夹不受影响。", { n: EXPORTED.size }))) return;
    EXPORTED.clear(); saveExported(); refresh();
  });
  $("hideExported").addEventListener("change", e => { st.hideExp = e.target.checked; refresh(); });
  $("tierChips").addEventListener("click", e => { const b = e.target.closest("[data-tier]"); if (b) { st.tier = b.dataset.tier; refresh(); } });
  $("venueGroups").addEventListener("click", e => {
    const g = e.target.closest("[data-group]");
    if (g) { const vs = META.venues.filter(v => v.group === g.dataset.group).map(v => v.short); const all = vs.every(v => st.venues.has(v)); vs.forEach(v => all ? st.venues.delete(v) : st.venues.add(v)); refresh(); return; }
    const b = e.target.closest("[data-venue]");
    if (b) { const v = b.dataset.venue; st.venues.has(v) ? st.venues.delete(v) : st.venues.add(v); refresh(); }
  });
  $("venueAll").addEventListener("click", () => { st.venues.clear(); refresh(); });
  $("venueSave").addEventListener("click", () => { saveVenues(); renderVenueSave(); });
  $("sortSel").addEventListener("change", e => { st.sort = e.target.value; st.shown = PAGE; syncUrl(); render(); });
  $("gradeChips").addEventListener("click", e => { const b = e.target.closest("[data-grade]"); if (b) { st.grade = b.dataset.grade; syncUrl(); refresh(); } });
  if (st.grade && !SHOW_GRADES) SHOW_GRADES = true;   // a shared link with grade= shows its filter (not saved)
  $("showGrades").checked = SHOW_GRADES;
  $("showGrades").addEventListener("change", e => {
    SHOW_GRADES = e.target.checked; LS.set("cpr.showgrades", SHOW_GRADES);
    if (!SHOW_GRADES && st.grade) { st.grade = ""; syncUrl(); }   // a hidden filter would silently keep acting
    refresh();
  });
  document.querySelectorAll("[data-vkind]").forEach(b => b.addEventListener("click", () => {
    st.venues = new Set(META.venues.filter(v => (v.kind === "conference") === (b.dataset.vkind === "conference")).map(v => v.short));
    refresh();
  }));
  $("areaChips").addEventListener("click", e => { const b = e.target.closest("[data-area]"); if (b) { const a = b.dataset.area; st.areas.has(a) ? st.areas.delete(a) : st.areas.add(a); refresh(); } });
  $("areaAll").addEventListener("click", () => { st.areas.clear(); refresh(); });
  // The search runs on Enter or the button, not while typing: one search per keystroke makes typing stutter on slow
  // devices once many years are loaded, and half-typed pinyin got searched. Emptying the box takes the search off.
  const runSearch = () => { st.q = $("q").value.trim(); searchChanged(); };
  $("qForm").addEventListener("submit", e => {
    e.preventDefault();
    if (matchMedia("(pointer: coarse)").matches) $("q").blur();   // touch screens: put the keyboard away to show the results
    runSearch();
  });
  $("q").addEventListener("input", () => { if (st.q && !$("q").value.trim()) runSearch(); });
  $("more").addEventListener("click", () => { st.shown += PAGE; render(); });
  $("list").addEventListener("change", e => {
    if (e.target.classList.contains("sel")) { e.target.checked ? SEL.add(e.target.dataset.id) : SEL.delete(e.target.dataset.id); updateSel(); }
  });
  $("list").addEventListener("click", e => {
    const u = e.target.closest("[data-unexp]");
    if (u) { EXPORTED.delete(u.dataset.unexp); saveExported(); st.hideExp ? refresh() : u.remove(); updateSel(); return; }
    const s = e.target.closest(".star");
    if (s) { const on = s.getAttribute("aria-pressed") !== "true"; setInCol(s.dataset.id, on); s.setAttribute("aria-pressed", on); s.textContent = on ? "★" : "☆"; renderControls(); }
  });
  $("list").addEventListener("toggle", e => {
    if (e.target.tagName === "DETAILS" && e.target.open) fillAbstract(e.target);
  }, true);
  $("selAll").addEventListener("click", () => { filtered().forEach(r => SEL.add(r.id)); render(); });
  $("selClear").addEventListener("click", () => { SEL.clear(); render(); });
  $("selToCol").addEventListener("click", () => {
    const s = colSet();
    SEL.forEach(id => { s.add(id); if (BYID[id]) COLS.y[id] = BYID[id].y; });
    COLS.lists[COLS.active] = [...s]; saveCols(); renderControls(); render();
  });
  $("yearChips").addEventListener("click", e => {
    const b = e.target.closest("[data-year]"); if (!b) return;
    const y = b.dataset.year;
    st.onlyCol = false;
    st.days = 0;
    if (y === "__d7" || y === "__d30") { st.days = y === "__d7" ? 7 : 30; st.recent = true; st.years.clear(); }
    else if (y === "__recent") { st.recent = true; st.years.clear(); }
    else if (y === "__all") { st.recent = false; st.years = new Set(allYears()); }
    else if (st.recent) { st.recent = false; st.years = new Set([y]); }
    else { st.years.has(y) ? st.years.delete(y) : st.years.add(y); if (!st.years.size) st.recent = true; }
    // The reader's own choice replaces the years an opened link asked for. Left in the address, those came back on
    // reload or "back" (years=all: every year loaded again).
    const u = new URL(location.href);
    if (u.searchParams.has("years")) { u.searchParams.delete("years"); history.replaceState(history.state, "", u); Views.addressChanged(); }
    syncUrl();
    setView();
  });
  $("openExport").addEventListener("click", openExport);
  $("doExport").addEventListener("click", doExport);
  wireCollections();
}

function renderSub() {
  const nj = META.venues.filter(v => v.kind !== "conference").length, nc = META.venues.length - nj;
  $("sub").textContent = t("{nj} 本期刊", { nj }) + (nc ? t("、{nc} 个会议", { nc }) : "") + t(" · 共 {n} 篇 · 数据更新于 {g}", { n: META.total, g: META.generated });
}

fetchRows("data/meta.json")
  .then(async m => {
    META = m;
    VIDX = Object.fromEntries(m.venues.map((v, i) => [v.short, i]));
    setNames(META);
    META.venues.forEach(v => VENUE[v.short] = v);
    const g = new Date(META.generated.slice(0, 10) + "T00:00:00Z");
    g.setUTCFullYear(g.getUTCFullYear() - 1);
    CUTOFF = g.toISOString().slice(0, 10);
    renderSub();
    readParams(); wire();
    onLang(() => { renderSub(); if (!LISTED) return; compileQuery(); renderControls(); render(); renderLatest(); });
    // the reader moved venues between grades on the overview: the grade shown, filtered or sorted by follows
    addEventListener("cpr:grades", () => { if (LISTED && DATA.length && (SHOW_GRADES || st.grade || st.sort === "grade")) { renderControls(); render(); } });
    Views.whenFirstShown("list", async () => { LISTED = true; await setView(); renderLatest(); });
  })
  .catch(e => { $("sub").textContent = t("数据没有载入（{e}）。第一次运行完成前这里是空的。", { e: e.message }); });

// ---- natural-language search through an AI agent ----
// The dialog writes a prompt that sends the agent to this site's llms.txt (data files, fields, query syntax) on the
// public address (meta.site_url), with the reader's request; it can be copied or opened in Claude or ChatGPT.
(() => {
  const siteUrl = () => ((META && META.site_url) || location.href.replace(/[^/]*([?#].*)?$/, "")).replace(/\/?$/, "/");
  const prompt = need => {
    const s = siteUrl(), n = need.trim() || t("（在这里写你的需求）");
    return LANG === "en"
      ? `Please search "Circuit Paper Radar" for papers. My request: ${n}\n\nUsage guide: ${s}llms.txt (data files, fields, tags and query syntax).`
      : `请帮我在"电路论文雷达"里检索论文。我的需求是${n}\n\n这是使用说明 ${s}llms.txt（数据文件、字段、标签和检索式语法都在里面）。`;
  };
  const links = () => {
    const q = encodeURIComponent($("aiPrompt").value);
    $("aiClaude").href = "https://claude.ai/new?q=" + q;
    $("aiGPT").href = "https://chatgpt.com/?q=" + q;
  };
  const update = () => { $("aiPrompt").value = prompt($("aiNeed").value); links(); $("aiMsg").textContent = ""; };
  $("aiBtn").addEventListener("click", () => {
    $("aiNeed").value = $("q").value.trim();          // whatever is already in the search box becomes the request
    update();
    $("aiDlg").showModal();
    $("aiNeed").focus();
  });
  $("aiNeed").addEventListener("input", update);
  $("aiPrompt").addEventListener("input", links);       // the prompt can also be edited by hand
  $("aiCopy").addEventListener("click", async () => {
    try { await navigator.clipboard.writeText($("aiPrompt").value); }
    catch (e) { $("aiPrompt").select(); document.execCommand("copy"); }
    $("aiMsg").textContent = t("已复制");
  });
  onLang(() => { if ($("aiDlg").open) update(); });
})();
