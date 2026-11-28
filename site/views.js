/* One page, three views: the paper list, the overview and the help. The address says which: nothing, "#overview",
   "#help", or a section inside one of them ("#query", "#areas"). The list is never left, so what was chosen, ticked,
   opened and scrolled to is still there on return. A view fetches its data the first time it is shown. */
"use strict";
const Views = (() => {
  try { sessionStorage.removeItem("cpr.reload"); } catch (e) { /* private mode */ }   // page and scripts match (app.js)
  const TITLES = {
    list: "电路论文雷达 Circuit Paper Radar · 每周更新的电路、体系结构、EDA、FPGA 论文",
    overview: "概览 · 电路论文雷达 Circuit Paper Radar",
    help: "帮助 · 电路论文雷达 Circuit Paper Radar",
  };
  const box = v => document.getElementById("view-" + v);
  const first = { list: [], overview: [], help: [] }, every = { list: [], overview: [], help: [] };
  const visited = new Set(), scroll = {};
  let current = null, pending = null;      // pending: a section to go to again once its view has its data
  // What app.js provides: snapshot() -> what the list shows now; restore(snapshot) puts that back;
  // apply() shows what the address asks for, from scratch (a link into the list).
  const list = {};
  // Every history entry carries a number. It goes up when a link replaces what the list shows; "back" across that
  // point brings back what the list showed before. Otherwise the list simply stays as it is.
  let gen = (history.state && history.state.gen) || 0, maxGen = gen;
  const saved = {};
  // The list's part of the address ("?q=..."). It follows what the list shows, also on the other views and when
  // "back" reaches an older entry of the list, so that a reload or a shared link shows the same thing.
  let listSearch = location.search;
  const keep = () => { if (current === "list" && list.snapshot) saved[gen] = Object.assign(list.snapshot(), { search: listSearch }); };
  const showAddress = () => history.replaceState(history.state, "", location.pathname + listSearch + location.hash);

  // which view a fragment belongs to; anything unknown is the list
  function resolve(hash) {
    let id = hash.replace(/^#/, "");
    try { id = decodeURIComponent(id); } catch (e) { /* keep it as typed */ }
    if (id === "overview" || id === "help") return { view: id, target: null };
    const el = id ? document.getElementById(id) : null, v = el && el.closest(".view");
    return v ? { view: v.id.slice(5), target: el } : { view: "list", target: null };
  }
  function jump(el) {
    const fold = el.querySelector(":scope > details.secfold");     // a folded section opens when a link points at it
    if (fold) fold.open = true;
    el.scrollIntoView();
  }

  // Shows a view. target: a section to go to; y: a position to go to; neither: a view comes back where it was left.
  function show(view, target, y) {
    const changed = view !== current;
    if (changed && current) scroll[current] = scrollY;
    current = view;
    Object.keys(TITLES).forEach(v => { box(v).hidden = v !== view; });
    document.querySelectorAll("[data-for]").forEach(e => { e.hidden = e.dataset.for !== view; });
    document.querySelectorAll(".nav [data-nav]").forEach(a =>
      a.dataset.nav === view ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
    document.documentElement.dataset.view = view;
    STATIC.title = TITLES[view];           // i18n.js sets the title from this on every language switch
    document.title = t(TITLES[view]);
    const tip = document.getElementById("tip");
    if (tip) tip.hidden = true;
    if (!visited.has(view)) { visited.add(view); first[view].splice(0).forEach(f => f()); }
    if (changed) every[view].forEach(f => f());
    pending = target || null;
    if (target) jump(target);
    else if (y !== undefined) scrollTo(0, y);
    else if (changed) scrollTo(0, scroll[view] || 0);
    if (changed) dispatchEvent(new CustomEvent("cpr:view", { detail: view }));
  }

  // a new history entry inside the page
  function push(url) {
    keep();
    history.pushState({ gen }, "", url);
  }
  function go(hash) {
    const r = resolve(hash);
    const again = r.view === current;
    if (location.hash !== hash) push(location.pathname + location.search + hash);
    show(r.view, r.target, !r.target && again ? 0 : undefined);     // tapping the open tab goes to its top
  }
  function toList() {
    if (current === "list") { scrollTo({ top: 0, behavior: "smooth" }); return; }
    push(location.pathname + listSearch);
    show("list");
  }
  // a link such as "index.html?venue=JSSC": what a fresh page at that address would show, without leaving the page
  function openList(search) {
    keep();
    gen = ++maxGen;
    listSearch = search;
    history.pushState({ gen }, "", location.pathname + search);
    list.apply();
    show("list", null, 0);
  }

  document.addEventListener("click", e => {
    const a = e.target.closest && e.target.closest("a[href]");
    // new tab, new window and downloads stay the browser's business
    if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey
        || a.target === "_blank" || a.hasAttribute("download")) return;
    const href = a.getAttribute("href");
    if (href.length > 1 && href.startsWith("#")) { e.preventDefault(); go(href); }
    else if (href === "index.html") { e.preventDefault(); toList(); }
    else if (href.startsWith("index.html?") && list.apply) { e.preventDefault(); openList(href.slice("index.html".length)); }
  });
  addEventListener("popstate", e => {
    keep();
    const g = (e.state && e.state.gen) || 0, r = resolve(location.hash);
    if (r.view === "list" && g !== gen) {      // across a link into the list
      gen = g;
      const snap = saved[g];
      if (snap) { listSearch = snap.search; showAddress(); show("list", null, snap.y); list.restore(snap); }
      else { listSearch = location.search; list.apply(); show("list", null, 0); }    // reloaded since: as the address says
      return;
    }
    if (r.view === "list") showAddress();
    show(r.view, scroll[r.view] === undefined ? r.target : null);
  });

  onLang(() => {      // a language switch rewrites lang= in the address; the list's part follows
    const q = new URLSearchParams(listSearch);
    if (q.has("lang")) { q.set("lang", LANG); listSearch = "?" + q; }
  });
  if ("scrollRestoration" in history) history.scrollRestoration = "manual";   // each view keeps its own position
  history.replaceState({ gen }, "");
  const start = resolve(location.hash);
  show(start.view, start.target);

  return {
    list,
    current: () => current,
    // app.js has rewritten the list's address
    addressChanged() { if (current === "list") listSearch = location.search; },
    // f runs when the view is first shown (at once if it already has been)
    whenFirstShown(view, f) { if (visited.has(view)) f(); else first[view].push(f); },
    // f runs every time the view is switched to
    onShow(view, f) { every[view].push(f); if (current === view) f(); },
    // a view whose data did not arrive: f runs again the next time it is switched to
    again(view, f) { visited.delete(view); first[view].push(f); },
    // a view's data has been drawn: a section asked for before that is gone to again
    drawn(view) { if (pending && current === view && box(view).contains(pending)) { jump(pending); pending = null; } },
  };
})();
