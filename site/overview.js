/* The overview (one of the three views of index.html): monthly stacked chart, journal table, area cards, tier
   explanations. Everything is wrapped so its short names stay apart from the list's (app.js). */
"use strict";
(() => {
// A browser can still hold the page from before it had views (cached for ten minutes, longer in a restored tab) and
// run this newer script with it. That page lacks views.js and would stay on the loading text: load it again, once,
// to get the page that matches.
if (typeof Views === "undefined") {
  let tried = true;       // without storage there is no telling whether this was tried: do not risk a reload loop
  try { tried = !!sessionStorage.getItem("cpr.reload"); sessionStorage.setItem("cpr.reload", "1"); } catch (e) { /* private mode */ }
  if (!tried) location.reload();
  else document.getElementById("sub").textContent = "页面有新版本，请刷新页面。 A new version of this page is out: please reload.";
  return;
}
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const SERIES = ["--s1", "--s2", "--s3", "--s4", "--s5", "--s6"];
const TIER_DESC = {
  "S": "SNN/神经形态 × 医疗 × 硬件，三者都有",
  "A": "SNN/神经形态 × 医疗，没看到硬件实现",
  "B": "SNN/神经形态 × 硬件或边缘低功耗，没有医疗",
  "C": "医疗 × 硬件或边缘，但不是 SNN",
  "E": "AI 加速器、存算一体、超维计算等通用 AI 硬件",
  "D": "SNN/神经形态，但没看到硬件和医疗（算法、理论）",
  "O": "以上都不符合",
};
const tierDesc = code => LANG === "en" ? t("TIER_" + code) : TIER_DESC[code];
const monthLabel = (m, multiYear) => m.length === 4 ? m : multiYear ? m : LANG === "en" ? EN_MON[+m.slice(5) - 1] : `${+m.slice(5)}月`;
// Links to the list page carry no years, so it opens on the last 12 months (loading every year is slow). The numbers
// here count every year; the link texts say what opens.
// {month: n} -> {year: n}
const toYears = vals => { const o = {}; Object.entries(vals || {}).forEach(([m, n]) => { if (m) o[m.slice(0, 4)] = (o[m.slice(0, 4)] || 0) + n; }); return o; };

function niceMax(v) {
  const p = Math.pow(10, Math.floor(Math.log10(Math.max(v, 1))));
  for (const k of [1, 2, 2.5, 5, 10]) if (k * p >= v) return k * p;
  return 10 * p;
}

const tip = $("tip");
function showTip(e, html) { tip.innerHTML = html; tip.hidden = false; moveTip(e); }
function moveTip(e) {
  const w = tip.offsetWidth, h = tip.offsetHeight;
  let x = e.clientX + 14, y = e.clientY + 14;
  if (x + w > innerWidth - 8) x = e.clientX - w - 14;
  if (y + h > innerHeight - 8) y = e.clientY - h - 14;
  tip.style.left = x + "px"; tip.style.top = y + "px";
}
function hideTip() { tip.hidden = true; }

// series: [{name, color, values: {month: n}}]
function drawStack(months, series) {
  const W = 960, H = 300, ml = 44, mr = 12, mt = 22, mb = 30;
  const iw = W - ml - mr, ih = H - mt - mb;
  const totals = months.map(m => series.reduce((s, x) => s + (x.values[m] || 0), 0));
  const ymax = niceMax(Math.max(...totals, 1));
  const ticks = 4, band = iw / months.length, bw = Math.min(54, band * 0.62);
  const y = v => mt + ih - (v / ymax) * ih;
  const multiYear = new Set(months.map(m => m.slice(0, 4))).size > 1;
  const many = months.length > 24;              // many months: label years only, totals in the tooltip
  let svg = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg">`;
  for (let i = 0; i <= ticks; i++) {
    const v = ymax * i / ticks, yy = y(v);
    svg += `<line x1="${ml}" x2="${W - mr}" y1="${yy}" y2="${yy}" stroke="var(--grid)" stroke-width="1"/>`;
    svg += `<text x="${ml - 6}" y="${yy + 4}" text-anchor="end">${Math.round(v)}</text>`;
  }
  months.forEach((m, i) => {
    const x = ml + band * i + (band - bw) / 2;
    let acc = 0;
    const segs = series.map(s => ({ s, v: s.values[m] || 0 })).filter(o => o.v > 0);
    segs.forEach((o, j) => {
      const y0 = y(acc), y1 = y(acc + o.v), hgt = Math.max(0, y0 - y1 - (j < segs.length - 1 ? 2 : 0));
      const top = y0 - hgt;
      const r = j === segs.length - 1 ? Math.min(4, hgt, bw / 2) : 0;
      const d = r ? `M${x},${y0} V${top + r} Q${x},${top} ${x + r},${top} H${x + bw - r} Q${x + bw},${top} ${x + bw},${top + r} V${y0} Z`
                  : `M${x},${y0} V${top} H${x + bw} V${y0} Z`;
      svg += `<path d="${d}" fill="var(${o.s.color})" data-m="${m}" data-s="${esc(nm(o.s.name))}" data-v="${o.v}" data-t="${totals[i]}"/>`;
      acc += o.v;
    });
    if (!many) svg += `<text class="tot" x="${x + bw / 2}" y="${y(totals[i]) - 6}" text-anchor="middle">${totals[i]}</text>`;
    if (!many) svg += `<text x="${x + bw / 2}" y="${H - 10}" text-anchor="middle">${monthLabel(m, multiYear)}</text>`;
    else if (m.endsWith("-01") || i === 0) svg += `<text x="${ml + band * i}" y="${H - 10}" text-anchor="start">${m.slice(0, 4)}</text>`;
    // wide invisible hit target for the whole month
    svg += `<rect x="${ml + band * i}" y="${mt}" width="${band}" height="${ih}" fill="transparent" data-month="${m}" data-t="${totals[i]}"/>`;
  });
  svg += `</svg>`;
  const box = $("chart");
  box.innerHTML = svg;
  box.querySelectorAll("rect[data-month]").forEach(rc => {
    rc.addEventListener("mousemove", e => {
      const m = rc.dataset.month;
      const rows = series.filter(s => s.values[m]).map(s => `<div><i style="display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px;background:var(${s.color})"></i>${esc(nm(s.name))}${t("：")}<b>${s.values[m]}</b></div>`).reverse().join("");
      showTip(e, `<div><b>${m.length === 4 ? esc(t("{y} 年", { y: m })) : m}</b> ${t("共 <b>{n}</b> 篇", { n: rc.dataset.t })}</div>${series.length > 1 ? rows : ""}`);
    });
    rc.addEventListener("mouseleave", hideTip);
  });
  $("legend").innerHTML = series.length > 1 ? series.map(s => `<span><i style="background:var(${s.color})"></i>${esc(nm(s.name))}</span>`).join("") : "";
}

function spark(values, months) {   // values: {year: n}; months: the years to draw
  const w = 150, h = 26, n = months.length, bw = Math.max(0.8, w / n - (n > 40 ? 0.4 : 2)), mx = Math.max(...months.map(m => values[m] || 0), 1);
  return `<svg class="spark" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true">${months.map((m, i) => {
    const v = values[m] || 0, hh = v ? Math.max(2, (v / mx) * (h - 2)) : 0;
    return `<rect x="${i * (w / n)}" y="${h - hh}" width="${bw}" height="${hh}" rx="1" fill="var(--s1)"><title>${esc(t("{m} 年：{v} 篇", { m, v }))}</title></rect>`;
  }).join("")}</svg>`;
}

// venue table: topic groups start folded
const openGroups = new Set();
function setGroup(tr, open) {
  const g = tr.dataset.g;
  open ? openGroups.add(tr.dataset.name) : openGroups.delete(tr.dataset.name);
  tr.setAttribute("aria-expanded", open);
  tr.querySelector(".caret").textContent = open ? "▾" : "▸";
  document.querySelectorAll(`#venueRows tr[data-g="${g}"]:not(.grp)`).forEach(r => { r.hidden = !open; });
}
function syncFoldAll() {
  const all = [...document.querySelectorAll("#venueRows tr.grp")];
  $("ovVenueAll").textContent = all.length && all.every(r => r.getAttribute("aria-expanded") === "true") ? t("全部收起") : t("全部展开");
}
$("venueRows").addEventListener("click", e => {
  const tr = e.target.closest("tr.grp");
  if (!tr || e.target.closest("a")) return;
  setGroup(tr, tr.getAttribute("aria-expanded") !== "true");
  syncFoldAll();
});
$("venueRows").addEventListener("keydown", e => {
  const tr = e.target.closest("tr.grp");
  if (!tr || (e.key !== "Enter" && e.key !== " ")) return;
  e.preventDefault();
  setGroup(tr, tr.getAttribute("aria-expanded") !== "true");
  syncFoldAll();
});
$("ovVenueAll").addEventListener("click", () => {
  const all = [...document.querySelectorAll("#venueRows tr.grp")];
  const open = !all.every(r => r.getAttribute("aria-expanded") === "true");
  all.forEach(r => setGroup(r, open));
  syncFoldAll();
});

// this site's venue ratings (config/ratings.yaml via meta.ratings and venue.rating / rnote): one row per grade
// Ratings: this site's grades, overridden by the reader's own adjustments (MY_GRADES in i18n.js, kept in this browser).
// "调整我的评级" switches the pills from links to movable items: drag them to another grade, or tap a pill and then a grade.
let RATE = { meta: null, stats: null, edit: false, picked: null };
function renderRatings(meta = RATE.meta, stats = RATE.stats) {
  RATE.meta = meta; RATE.stats = stats;
  const grades = meta.ratings || [];
  if (!grades.length) { $("rating").hidden = true; return; }
  const en = LANG === "en", edit = RATE.edit;
  const note = v => (en ? v.rnote_en : v.rnote) || "";
  const tip = v => v.name + (note(v) ? "\n" + note(v) : "") + (MY_GRADES[v.short] ? "\n" + t("你调整过（默认：{s}）", { s: v.rating }) : "");
  const cls = v => (MY_GRADES[v.short] ? " mine" : "") + (RATE.picked === v.short ? " picked" : "");
  const n = v => `<span class="n">${(stats.venue_totals[v.short] || {}).n || 0}</span>`;
  const pill = v => edit
    ? `<span class="chip rpill${cls(v)}" draggable="true" data-short="${esc(v.short)}" title="${esc(tip(v))}">${esc(v.short)}${n(v)}</span>`
    : `<a class="chip${cls(v)}" href="index.html?venue=${encodeURIComponent(v.short)}" title="${esc(tip(v) + "\n" + t("点开看近 12 个月"))}">${esc(v.short)}${n(v)}</a>`;
  // venues this site does not collect (meta.rating_extra): reference only, no link or count
  const xpill = v => `<span class="chip ext${edit ? " rpill" : ""}${cls(v)}"${edit ? ` draggable="true" data-short="${esc(v.short)}"` : ""} title="${esc(tip(v))}">${esc(v.short)}</span>`;
  const part = (label, vs, f = pill) => vs.length ? `<span class="vkind">${label}</span>${vs.map(f).join("")}` : "";
  // compact: badge + pills (each venue's note on hover)
  const row = (badge, vs, xs = [], tip = "") => `<div class="rrow${edit ? " droppable" : ""}" data-grade="${esc(badge)}"><span class="grade ${gradeCls(badge)}"${tip ? ` title="${esc(tip)}"` : ""}>${esc(badge)}</span>
      <div class="vchips">${part(t("期刊"), vs.filter(v => v.kind !== "conference"))}${part(t("会议"), vs.filter(v => v.kind === "conference"))}${part(t("本站不收录"), xs, xpill)}</div></div>`;
  const known = new Set(grades.map(g => g.grade));
  const unrated = meta.venues.filter(v => !known.has(gradeOf(v)));
  const extra = meta.rating_extra || [];
  // within a grade, the order of config/ratings.yaml
  const byOrder = (a, b) => (a.rorder ?? 1e9) - (b.rorder ?? 1e9);
  $("ratingRows").innerHTML = grades.map(g => row(g.grade, meta.venues.filter(v => gradeOf(v) === g.grade).sort(byOrder),
                                                  extra.filter(v => gradeOf(v) === g.grade).sort(byOrder))).join("")
    + (unrated.length ? row("—", unrated, [], t("未评级")) : "");
  const mine = Object.keys(MY_GRADES).length > 0;
  $("myGradesNote").hidden = $("gradeReset").hidden = !mine;
  $("gradeEdit").textContent = edit ? t("完成") : t("调整我的评级");
  $("gradeEditHint").hidden = !edit;
  $("ratingRows").classList.toggle("editing", edit);
}
function moveGrade(short, grade) {
  const v = RATE.meta.venues.find(x => x.short === short) || (RATE.meta.rating_extra || []).find(x => x.short === short);
  if (!v || !grade || grade === "—") return;
  if (grade === v.rating) delete MY_GRADES[short]; else MY_GRADES[short] = grade;
  saveMyGrades();
  RATE.picked = null;
  renderRatings();
  dispatchEvent(new Event("cpr:grades"));
}
$("gradeEdit").addEventListener("click", () => { RATE.edit = !RATE.edit; RATE.picked = null; renderRatings(); });
$("gradeReset").addEventListener("click", () => { MY_GRADES = {}; saveMyGrades(); RATE.picked = null; renderRatings(); dispatchEvent(new Event("cpr:grades")); });
$("ratingRows").addEventListener("dragstart", e => {
  const p = e.target.closest(".rpill");
  if (!p) return;
  e.dataTransfer.setData("text/plain", p.dataset.short);
  e.dataTransfer.effectAllowed = "move";
});
$("ratingRows").addEventListener("dragover", e => {
  const r = RATE.edit && e.target.closest(".rrow");
  if (!r) return;
  e.preventDefault();
  document.querySelectorAll("#ratingRows .rrow.over").forEach(x => x !== r && x.classList.remove("over"));
  r.classList.add("over");
});
$("ratingRows").addEventListener("dragleave", e => { const r = e.target.closest(".rrow"); if (r && !r.contains(e.relatedTarget)) r.classList.remove("over"); });
$("ratingRows").addEventListener("drop", e => {
  const r = RATE.edit && e.target.closest(".rrow");
  if (!r) return;
  e.preventDefault();
  moveGrade(e.dataTransfer.getData("text/plain"), r.dataset.grade);
});
// tap to pick a venue, tap a grade to put it there (touch screens have no drag and drop)
$("ratingRows").addEventListener("click", e => {
  if (!RATE.edit) return;
  const p = e.target.closest(".rpill");
  if (p) { RATE.picked = RATE.picked === p.dataset.short ? null : p.dataset.short; renderRatings(); return; }
  const r = e.target.closest(".rrow");
  if (r && RATE.picked) moveGrade(RATE.picked, r.dataset.grade);
});

// area cards: start folded, same pattern as the venue groups
const openAreas = new Set();
function setArea(card, open) {
  open ? openAreas.add(card.dataset.name) : openAreas.delete(card.dataset.name);
  const h = card.querySelector("h3.fold");
  h.setAttribute("aria-expanded", open);
  h.querySelector(".caret").textContent = open ? "▾" : "▸";
  card.querySelector(".more").hidden = !open;
}
function syncAreaAll() {
  const all = [...document.querySelectorAll("#areaCards .card")];
  $("ovAreaAll").textContent = all.length && all.every(c => openAreas.has(c.dataset.name)) ? t("全部收起") : t("全部展开");
}
const areaToggle = e => {
  const h = e.target.closest("h3.fold");
  if (!h) return;
  if (e.type === "keydown") { if (e.key !== "Enter" && e.key !== " ") return; e.preventDefault(); }
  const card = h.closest(".card");
  setArea(card, !openAreas.has(card.dataset.name));
  syncAreaAll();
};
$("areaCards").addEventListener("click", areaToggle);
$("areaCards").addEventListener("keydown", areaToggle);
$("ovAreaAll").addEventListener("click", () => {
  const all = [...document.querySelectorAll("#areaCards .card")];
  const open = !all.every(c => openAreas.has(c.dataset.name));
  all.forEach(c => setArea(c, open));
  syncAreaAll();
});

// update log (site/data/changelog.json): one row per run or import, newest first; a row opens its per-venue numbers
const LOG_KIND = { weekly: "每周抓取", history: "历史回填", push: "推送后补摘要", dblp: "dblp 导入", procs: "Crossref 补会议",
  general: "综合期刊导入", abstracts: "补摘要", programs: "会议官网日程", versions: "论文版本匹配", manual: "手动调整" };
const logKind = k => LANG === "en" ? t("LOG_" + k) : LOG_KIND[k] || k;
const fmtTime = s => {   // UTC "2026-11-27T14:28Z" -> reader's local "2026-11-27 22:28"
  const d = new Date(s);
  if (isNaN(d)) return s;
  const p = n => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
};
// the reader's time zone, e.g. "UTC+8", shown in the log's time column header (times are converted to local time)
const tzLabel = () => {
  const m = -new Date().getTimezoneOffset(), h = Math.floor(Math.abs(m) / 60), mm = Math.abs(m) % 60;
  return "UTC" + (m ? (m > 0 ? "+" : "−") + h + (mm ? ":" + String(mm).padStart(2, "0") : "") : "");
};
function renderLog(log) {
  const th = document.querySelector(".logt thead th");
  if (th) th.textContent = `${t("时间")}（${tzLabel()}）`;
  if (!log.length) { $("logRows").innerHTML = `<tr><td class="l hint" colspan="6">${t("还没有更新记录。")}</td></tr>`; return; }
  $("logRows").innerHTML = log.map((e, i) => {
    const per = Object.entries(e.per_venue || {});
    const list = k => per.filter(([, c]) => c[k]).map(([v, c]) => `${esc(v)} ${c[k]}`).join(" · ");
    const detail = [
      list(0) && `<div>${t("新论文：")}${list(0)}</div>`,
      list(1) && `<div>${t("补到摘要：")}${list(1)}</div>`,
      e.removed && `<div>${esc(t("移除 {n} 篇", { n: e.removed }))}</div>`,
      e.note && `<div>${t("说明：")}${esc(e.note)}</div>`,
      (e.error_samples || []).length && `<div>${t("错误：")}${e.error_samples.map(esc).join("<br>")}</div>`,
      e.commit && `<div class="hint">${esc(t("按 git 提交 {c} 重建", { c: e.commit }))}</div>`,
    ].filter(Boolean).join("");
    return `<tr class="ev" data-i="${i}" tabindex="0" aria-expanded="false">
      <td class="l mono">${esc(fmtTime(e.time))}</td>
      <td class="l"><span class="caret" aria-hidden="true">▸</span>${esc(logKind(e.kind))}${e.reconstructed ? ` <span class="kind">${t("重建")}</span>` : ""}</td>
      <td class="mono">${e.new ? "+" + e.new : "0"}${e.removed ? ` <span class="hint">−${e.removed}</span>` : ""}</td>
      <td class="mono">${e.filled || 0}</td><td class="mono">${e.pending ?? ""}</td>
      <td class="mono${e.errors ? " warn" : ""}">${e.errors || 0}</td></tr>
      <tr class="evd" data-i="${i}" hidden><td class="l" colspan="6">${detail || "—"}</td></tr>`;
  }).join("");
}
function toggleLog(tr) {
  const open = tr.getAttribute("aria-expanded") !== "true";
  tr.setAttribute("aria-expanded", open);
  tr.querySelector(".caret").textContent = open ? "▾" : "▸";
  tr.nextElementSibling.hidden = !open;
}
$("logRows").addEventListener("click", e => { const tr = e.target.closest("tr.ev"); if (tr) toggleLog(tr); });
$("logRows").addEventListener("keydown", e => {
  const tr = e.target.closest("tr.ev");
  if (tr && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); toggleLog(tr); }
});

let draw = () => {};
function render(meta, stats) {
  setNames(meta);
  const total = meta.total;
  const ok = Object.values(stats.venue_totals).reduce((s, v) => s + v.ok, 0);
  const months = stats.months;
  const nj = meta.venues.filter(v => v.kind !== "conference").length, nc = meta.venues.length - nj;
  $("ovSub").textContent = t("{nj} 本期刊", { nj }) + (nc ? t("、{nc} 个会议", { nc }) : "")
    + t(" · {n} 篇论文 · {p}% 有摘要 · {a} 到 {b} · 数据更新于 {g}", { n: total, p: Math.round(ok / Math.max(total, 1) * 100), a: months[0], b: months[months.length - 1], g: meta.generated });

  const groups = stats.groups;
  const kindOf = v => v.kind === "conference" ? "conference" : "journal";
  // one fixed color per topic group (journals and conferences of a topic share it); never more than the palette
  // keyword-filtered general journals are not a topic: they get a neutral gray instead of a seventh hue
  const GEN = (meta.venues.find(v => v.general) || {}).group;
  const topical = groups.filter(g => g !== GEN).slice(0, SERIES.length);
  const groupSeries = (kind, byYear) => topical.map((g, i) => [g, SERIES[i]]).concat(GEN ? [[GEN, "--s-other"]] : []).map(([g, color]) => {
    const vals = {};
    meta.venues.filter(v => v.group === g && (!kind || kindOf(v) === kind)).forEach(v =>
      Object.entries((byYear ? stats.venue_year : stats.venue_month)[v.short] || {}).forEach(([k, n]) => { if (k) vals[k] = (vals[k] || 0) + n; }));
    return { name: g, color, values: vals };
  }).filter(s => Object.keys(s.values).length);
  const sel = $("monthView"), keep = sel.value;
  sel.querySelector("optgroup")?.remove();
  sel.insertAdjacentHTML("beforeend", `<optgroup label="${t("单本期刊或会议")}">${meta.venues.map(v => `<option value="${esc(v.short)}">${esc(v.short)}${kindOf(v) === "conference" ? t("（会议）") : ""}${t("：")}${esc(v.name)}</option>`).join("")}</optgroup>`);
  sel.value = keep || "__all";
  const years = stats.years;
  draw = () => {
    const v = sel.value, byYear = $("grain").value === "year";
    const ser = v.startsWith("__") ? groupSeries({ __all: null, __journal: "journal", __conference: "conference" }[v], byYear)
      : [{ name: v, color: "--s1", values: (byYear ? stats.venue_year : stats.venue_month)[v] || {} }];
    drawStack(byYear ? years : months, ser);
  };
  draw();
  const last = months[months.length - 1];
  $("chartNote").textContent = t("颜色按方向分，同一方向的期刊和会议同色；右边可以切换只看期刊或只看会议。期刊和会议论文都按上线日期统计（期刊的 Early Access 也算上线）。{y} 年只统计到 {last}（最近一次更新）。", { y: last.slice(0, 4), last })
    + (stats.undated ? t("还有 {n} 篇会议论文暂时只有年份、没有具体日期：按年统计时计入当年，按月统计时不计入。", { n: stats.undated }) : "");

  // topic groups fold: only the group rows show until one is opened (state kept across language switches)
  const rows = [];
  groups.forEach((g, gi) => {
    const vs = meta.venues.filter(v => v.group === g);
    const n = vs.reduce((s, v) => s + ((stats.venue_totals[v.short] || {}).n || 0), 0);
    const nj = vs.filter(v => kindOf(v) === "journal").length, nc = vs.length - nj;
    const open = openGroups.has(g);
    rows.push(`<tr class="grp fold" data-g="${gi}" data-name="${esc(g)}" tabindex="0" aria-expanded="${open}"><td colspan="7"><span class="caret" aria-hidden="true">${open ? "▾" : "▸"}</span>${esc(nm(g))} · ${[nj ? t("{nj} 本期刊_", { nj }) : "", nc ? t("{nc} 个会议_", { nc }) : ""].filter(Boolean).join(t("、"))} · ${t("{n} 篇_", { n })}${
      g === GEN ? `<span class="hint" style="font-weight:400">${t("　不整本收录，只收标题或摘要命中电路、体系结构、SNN/神经形态等关键词的论文")}</span>` : ""}</td></tr>`);
    vs.forEach(v => {
      const tot = stats.venue_totals[v.short] || { n: 0, ok: 0 };
      rows.push(`<tr data-g="${gi}"${open ? "" : " hidden"}><td class="l"><b>${esc(v.short)}</b>${kindOf(v) === "conference" ? ` <span class="kind">${t("会议_kind")}</span>` : ""}</td><td class="l">${esc(v.name)}<div class="full">${esc(vdesc(v))}</div></td><td class="l">${esc(v.publisher)}</td>
        <td class="mono">${tot.n}</td><td class="mono">${tot.n ? Math.round(tot.ok / tot.n * 100) : 0}%</td><td class="l">${spark(stats.venue_year[v.short] || {}, years)}</td>
        <td><a href="index.html?venue=${encodeURIComponent(v.short)}">${t("看近 12 个月")}</a></td></tr>`);
    });
  });
  $("venueRows").innerHTML = rows.join("");
  syncFoldAll();
  renderRatings(meta, stats);

  const counts = stats.area_counts, maxA = Math.max(...Object.values(counts), 1);
  $("areaNote").textContent = t("领域按标题和摘要里的明确说法判断，部分刊会的论文直接归入对应领域（如 TCAD、ICCAD 归入 EDA），一篇论文可以属于多个领域。点领域名展开说明和例子。另有 {n} 篇没有归入任何领域，可以在论文列表的\"领域\"里选\"未归入领域\"查看。", { n: stats.no_area });
  // area cards fold to name, count and share bar; the name opens the description, top venues and examples
  $("areaCards").innerHTML = meta.areas.filter(a => counts[a.name]).sort((a, b) => counts[b.name] - counts[a.name]).map(a => {
    const tops = (stats.area_venues[a.name] || []).map(([v, n]) => `${esc(v)} ${n}`).join(" · ");
    const ex = (stats.area_examples[a.name] || []).map(x => `<li><a href="${esc(x.url || "https://doi.org/" + x.id)}" target="_blank" rel="noopener">${esc(x.t)}</a> <span class="hint">${esc(x.v)}</span></li>`).join("");
    const open = openAreas.has(a.name);
    return `<div class="card" data-name="${esc(a.name)}"><h3 class="fold" tabindex="0" role="button" aria-expanded="${open}"><span><span class="caret" aria-hidden="true">${open ? "▾" : "▸"}</span>${esc(nm(a.name))}</span><span class="mono">${counts[a.name]}</span></h3>
      <div class="share"><span style="width:${(counts[a.name] / maxA * 100).toFixed(1)}%"></span></div>
      <div class="more"${open ? "" : " hidden"}><p>${esc(adesc(a))}</p><p>${t("主要来自：")}${tops}</p><ul>${ex}</ul>
      <a href="index.html?area=${encodeURIComponent(a.name)}">${t("看这个领域近 12 个月的论文")}</a></div></div>`;
  }).join("");
  syncAreaAll();

  $("tierRows").innerHTML = meta.tiers.map(tr => {
    const code = /^[SABCDE] /.test(tr) ? tr[0] : "O";
    const n = stats.tier_counts[tr] || 0;
    return `<div class="row"><span class="tier ${code}" style="min-width:7.5rem">${esc(nm(code === "O" ? "其他" : tr))}</span>
      <span class="mono" style="min-width:3.5rem;text-align:right">${n}</span><span>${esc(tierDesc(code))}</span>
      ${n ? `<a href="index.html?tier=${encodeURIComponent(tr)}">${t("看近 12 个月")}</a>` : ""}</div>`;
  }).join("");

  renderConfs(meta, stats);

  const runs = meta.runs;
  $("dataNotes").innerHTML = [
    t("期刊：新论文来自 Crossref（按期刊 ISSN 和 DOI 登记日期查询，包括 Early Access），每周日 22:00 UTC 自动更新。"),
    t("综合期刊（Nature Communications 等 8 本）：每周在 OpenAlex 上按关键词检索最近 30 天，只收命中电路、体系结构、SNN/神经形态等方向的论文。"),
    t("会议：论文目录来自 dblp，一年一届；dblp 没有收录的届次从 Crossref 补。"),
    t("摘要：出版社在 Crossref 里提供了就直接用；没有的去 OpenAlex 按 DOI 补拿。首次见到后 8 周内每次更新都重试，之后每月一次，满一年仍没有就只按标题打标签。Springer Nature 订阅刊的摘要出版社不开放，只按标题打标签。"),
    SHOW_TIERS ? t("分类、领域和方向档由关键词规则自动判断。改了规则以后，只重新计算受影响的部分。") : t("分类和领域由关键词规则自动判断。改了规则以后，只重新计算受影响的部分。"),
    esc(t("已运行 {n} 次，最近一次 {d}。", { n: runs.length, d: runs[0] ? runs[0].date : "—" })),
  ].map(x => `<li>${x}</li>`).join("");
}

// conferences: one row per conference, one column per edition year; tells which edition is due for import
function renderConfs(meta, stats) {
  const today = meta.generated.slice(0, 10), Y = +today.slice(0, 4), M = +today.slice(5, 7);
  const cp = stats.conf_prog || {};
  const ahead = Object.values(cp).some(ys => ys[String(Y + 1)]);    // next year's program already scraped (e.g. ISSCC in November)
  const years = []; for (let y = meta.from_year || 2018; y <= Y + (ahead ? 1 : 0); y++) years.push(y);
  const confs = meta.venues.filter(v => v.kind === "conference");
  const cr = stats.conf_crossref || {};
  const cell = (v, y) => {
    const n = ((stats.conf_year || {})[v.short] || {})[String(y)] || 0;
    const viaCr = (cr[v.short] || []).includes(String(y));
    const np = (cp[v.short] || {})[String(y)] || 0;
    const tip = np ? t("其中 {p} 篇来自会议官网的日程（还没有 DOI，dblp/出版社收录后自动换成正式条目）", { p: np }) : viaCr ? t("dblp 没收录这一届，论文目录来自 Crossref") : "";
    if (n) return `<td class="mono"${tip ? ` title="${esc(tip)}"` : ""}><a href="index.html?venue=${encodeURIComponent(v.short)}&years=${((stats.conf_listyears || {})[v.short] || {})[String(y)] || y}">${n}</a>${np ? `<span class="pv">${t("预")}</span>` : viaCr ? '<span class="cr">*</span>' : ""}</td>`;
    if (y > Y) return "<td></td>";
    if (y < Y || (v.month && v.month + 2 < M)) {
      if (y === Y) return `<td><span class="cst due" title="${esc(t("按惯例 {mon}开会，现在应该开完了，但还没有这一届的论文目录", { mon: mon(v.month) }))}">${t("待收录")}</span></td>`;
      return `<td><span class="cst gap" title="${t("dblp 和 Crossref 都没有这一届，或者这一年没开会")}">${t("缺")}</span></td>`;
    }
    if (v.month && v.month <= M) return `<td><span class="cst due" title="${t("刚开完，dblp 一般会后 1–3 个月收录")}">${t("刚开完")}</span></td>`;
    return `<td><span class="cst" title="${esc(t("今年通常 {mon}开", { mon: mon(v.month) }))}">${t("未开")}</span></td>`;
  };
  const next = v => {
    if ((cp[v.short] || {})[String(Y + 1)]) return t("{y} 届论文已从官网日程抓到，等正式收录", { y: Y + 1 });
    if ((cp[v.short] || {})[String(Y)]) return t("{y} 届论文已从官网日程抓到，等 dblp 收录", { y: Y });
    const have = ((stats.conf_year || {})[v.short] || {})[String(Y)];
    if (have) return t("下一届 {y} 年 {mon}左右", { y: Y + 1, mon: mon(v.month) });
    if (v.month && v.month <= M) return t("{y} 届开完了，等 dblp 或 Crossref 收录后导入", { y: Y });
    return t("{y} 届约 {mon}召开", { y: Y, mon: mon(v.month) });
  };
  const groups = [...new Set(confs.map(v => v.group))];
  $("confTable").innerHTML = `<thead><tr><th class="l">${t("会议_col")}</th><th>${t("通常")}</th>${years.map(y => `<th>${y}</th>`).join("")}<th class="l">${t("下一步")}</th></tr></thead><tbody>`
    + groups.map(g => `<tr class="grp"><td colspan="${years.length + 3}">${esc(nm(g))}</td></tr>`
      + confs.filter(v => v.group === g).map(v => `<tr><td class="l"><b title="${esc(v.name)}">${esc(v.short)}</b>${v.note ? ` <span class="kind" title="${esc(vnote(v))}">${t("说明")}</span>` : ""}</td>
        <td class="mono">${v.month ? mon(v.month) : ""}</td>${years.map(y => cell(v, y)).join("")}<td class="l">${esc(next(v))}</td></tr>`).join("")).join("")
    + "</tbody>";
}

// the data is fetched when the overview is first shown
function load() {
  const timed = typeof Perf !== "undefined";
  if (timed) Perf.overviewStart();
  // meta.json was already asked for by every view (i18n.js); only if that failed is it asked for again
  const meta = SITE_META.catch(() => fetchRows("data/meta.json"));
  Promise.all([meta, fetchRows("data/stats.json")])
    .then(([m, s]) => {
      const arrivedAt = timed ? Perf.now() : 0;
      $("monthView").addEventListener("change", () => draw());
      $("grain").addEventListener("change", () => draw());
      render(m, s);
      Views.drawn("overview");
      if (timed) Perf.overviewDone(arrivedAt);
      onLang(() => render(m, s));
      // the log loads on its own; an old build without it simply hides the section
      fetch("data/changelog.json", {cache: "no-cache"}).then(r => r.ok ? r.json() : Promise.reject())
        .then(log => { renderLog(log); Views.drawn("overview"); onLang(() => renderLog(log)); })
        .catch(() => { $("log").hidden = true; });
    })
    .catch(e => { $("ovSub").textContent = t("数据没有载入（{e}）。", { e: e.message }); if (timed) Perf.overviewFailed(e.message); Views.again("overview", load); });
}
Views.whenFirstShown("overview", load);
})();
