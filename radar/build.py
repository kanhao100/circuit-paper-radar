"""Regenerate site/data/ from the archive. Tags come from config/rules.yaml; radar/classcache.py re-runs only
what changed since the last build (papers with new text, tags whose rules changed).

site/data/index/YYYY.json one light entry per paper (no abstract), newest first, one file per year;
                          the list page loads the last 12 months by default and other years on request.
                          Tags are numbers into meta.tagnames, the tier a number into meta.tiers.
site/data/recent.json     same entries, only those of the cutoff year (meta.recent) that are within the last 12 months
site/data/detail/YYYY-MM.json  {doi: {ab, au, vol, iss, pg}} for papers that went online in that month
site/data/stats.json      aggregates for the overview page
site/data/meta.json       tiers, areas, venues, run summaries
site/data/changelog.json  the update log (data/changelog.jsonl), newest first
"""
import datetime as dt
import glob
import json
import os
import re

from . import changelog, classcache, feeds, textfix, util
from .classify import Rules
from .store import Store, shard_of

OUT = os.path.join(util.SITE, "data")
GENERAL_GROUP = "综合期刊（关键词筛入）"


def compact(x, tidx, tiers):
    """Index entry as written to site/data/index/YYYY.json: empty fields left out, tags and tier as numbers."""
    e = {"id": x["id"], "t": x["t"], "v": x["v"], "m": x["m"], "tr": tiers.index(x["tier"]),
         "g": [tidx[(d, n)] for d, ns in x["tags"].items() for n in ns]}
    for k in ("au", "na", "d", "fs", "vi", "node", "ab", "tries", "kw", "ver", "url", "cy"):
        if x.get(k):
            e[k] = x[k]
    return e


def year_before(day):
    """The same date a year earlier; Feb 29 becomes Mar 1, as the page's JavaScript date arithmetic does."""
    try:
        return day.replace(year=day.year - 1)
    except ValueError:
        return dt.date(day.year - 1, 3, 1)


def versions_map(store, listed):
    """data/versions.json (made by hand with python -m radar.versions): conference paper <-> journal version.
    Returns {doi: [[other doi, venue, year], ...]} for both sides, only when both papers are shown."""
    p = os.path.join(util.DATA, "versions.json")
    out = {}
    if not os.path.exists(p):
        return out
    with open(p, encoding="utf-8") as fh:
        pairs = json.load(fh)["pairs"]
    for x in pairs:
        a, b = store.get(x["conf"]), store.get(x["journal"])
        if x["conf"].startswith("prog:"):
            continue
        if not a or not b or a.get("venue") not in listed or b.get("venue") not in listed:
            continue
        for me, other in ((a, b), (b, a)):
            y = (other.get("online_date") or str(other.get("year") or ""))[:4]
            out.setdefault(me["doi"], []).append([other["doi"], other["venue"], y])
    return out


ASSETS = ("style.css", "perf.js", "visits.js", "i18n.js", "query.js", "app.js", "overview.js")


def stamp_assets():
    """Write ?v=<content hash> after the site's own CSS/JS in the HTML pages. A browser then fetches a file again
    exactly when it changed, instead of pairing a new page with a cached old script. Run on every build, so the
    stamps in git match the committed files; a page edit with no asset change leaves the HTML untouched."""
    import hashlib
    ver = {}
    for a in ASSETS:
        p = os.path.join(util.SITE, a)
        if os.path.exists(p):
            with open(p, "rb") as fh:
                ver[a] = hashlib.sha1(fh.read()).hexdigest()[:8]
    pat = re.compile(r'(src|href)="(' + "|".join(re.escape(a) for a in ver) + r')(?:\?v=[0-9a-f]+)?"')
    for page in glob.glob(os.path.join(util.SITE, "*.html")):
        with open(page, encoding="utf-8") as fh:
            s = fh.read()
        s2 = pat.sub(lambda m: f'{m[1]}="{m[2]}?v={ver[m[2]]}"', s)
        if s2 != s:
            with open(page, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(s2)


def popup_notice():
    """meta.json's popup notice from config/notice.yaml, or None while it is off (no id, or no text)."""
    n = util.load_yaml("notice.yaml") if os.path.exists(os.path.join(util.CONFIG, "notice.yaml")) else None
    if not n or not n.get("id"):
        return None
    zh, en = n.get("zh") or {}, n.get("en") or {}

    def both(k):          # a language left empty shows the other one's text
        a, b = (str(x.get(k) or "").strip() for x in (zh, en))
        return {"zh": a or b, "en": b or a}
    title, body = both("title"), both("body")
    if not (title["zh"] or body["zh"]):
        return None
    return {"id": str(n["id"]), "title": title, "body": body, "link": str(n.get("link") or ""),
            "linkText": both("link_text")}


def readme_coverage(venues, st):
    """Rewrite the coverage tables in README.md (between the coverage markers): short name, full name and number of
    papers for every venue, one table per topic group. No column per year: that many columns read badly on GitHub.
    Counted from settings.yaml first_year, conferences by edition (upcoming editions from the conference program included).
    Runs on every build, so the weekly run keeps README current."""
    p = os.path.join(util.ROOT, "README.md")
    start, end = "<!-- coverage:start -->", "<!-- coverage:end -->"
    if not os.path.exists(p):
        return
    with open(p, encoding="utf-8") as fh:
        s = fh.read()
    if start not in s or end not in s:
        return
    en = (util.load_yaml("en.yaml") or {}).get("names", {}) if os.path.exists(os.path.join(util.CONFIG, "en.yaml")) else {}
    per = {v["short"]: (st["conf_year"] if v["kind"] == "conference" else st["venue_year"]).get(v["short"], {}) for v in venues}
    first = int(util.SETTINGS["first_year"])
    papers = {s: sum(n for y, n in d.items() if y.isdigit() and int(y) >= first) for s, d in per.items()}
    out = [f"**{len(venues)} venues · {sum(papers.values()):,} papers** since {first}, including upcoming conference "
           "papers already listed in the program. Updated automatically every week.", ""]
    for g in dict.fromkeys(v["group"] for v in venues):
        out += [f"#### {en.get(g, g)}", "",
                "| Venue | Full name | Papers |",
                "|:--|:--|--:|"]
        for v in (x for x in venues if x["group"] == g):
            kind = " *(conference)*" if v["kind"] == "conference" else ""
            out.append(f"| **{v['short']}** | {v['name']}{kind} | {papers[v['short']]:,} |")
        out.append("")
    new = s[:s.index(start) + len(start)] + "\n" + "\n".join(out) + s[s.index(end):]
    if new != s:
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(new)


def write_sitemap(site_url, day):
    """site/sitemap.xml for search engines (generated on every build, not in git): the three pages, modified today."""
    if not site_url:
        return
    base = site_url.rstrip("/") + "/"
    urls = "".join(f"  <url><loc>{u}</loc><lastmod>{day}</lastmod></url>\n"
                   for u in (base, base + "overview.html", base + "help.html"))
    with open(os.path.join(util.SITE, "sitemap.xml"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                 '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")


def commit_id():
    """Short id of the commit the site is built from (GitHub Actions: GITHUB_SHA; locally: git HEAD), or ''."""
    if os.environ.get("GITHUB_SHA"):
        return os.environ["GITHUB_SHA"][:7]
    try:
        import subprocess
        return subprocess.run(["git", "rev-parse", "--short=7", "HEAD"], cwd=util.ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def build(verify=False):
    rules, store = Rules(), Store()
    vy = util.load_yaml("venues.yaml")
    venues = [dict(v, kind="journal") for v in vy["journals"]] + [dict(v, kind="conference") for v in vy.get("conferences", [])]
    if os.path.exists(os.path.join(util.CONFIG, "general.yaml")):     # keyword-filtered general journals: one group of their own
        venues += [dict(j, kind="journal", group=GENERAL_GROUP, general=True) for j in util.load_yaml("general.yaml")["journals"]]
    # within each topic group, journals then conferences, each in this site's rating order (config/ratings.yaml), so the
    # overview table, the list filter and the chart menu all follow the ratings; groups keep their venues.yaml order
    if os.path.exists(os.path.join(util.CONFIG, "ratings.yaml")):
        rpos = {s: i for i, s in enumerate(util.load_yaml("ratings.yaml").get("venues") or {})}
        gpos = {g: i for i, g in enumerate(dict.fromkeys(v["group"] for v in venues))}
        venues.sort(key=lambda v: (gpos[v["group"]], v["kind"] != "journal", rpos.get(v["short"], len(rpos))))
    os.makedirs(os.path.join(OUT, "detail"), exist_ok=True)
    index, details = [], {}
    listed = {v["short"] for v in venues}
    recs = [r for r in store.records() if r.get("venue") in listed]   # venues removed from venues.yaml are not shown
    # publisher TeX in titles and abstracts -> plain text (radar/textfix.py). Copies: the archive keeps the original.
    # Everything below reads these, so tagging, the site, the RIS export and the feeds all get the same text.
    recs = [textfix.clean_record(r) for r in recs]
    closed = set(util.load_yaml("general.yaml").get("abstract_closed") or []) if os.path.exists(os.path.join(util.CONFIG, "general.yaml")) else set()
    results = classcache.run(rules, recs, verify=verify)
    ver = versions_map(store, listed)
    for r in recs:
        res = results[r["doi"]]
        tags = {}
        for tid in res["tags"]:
            t = rules.by_id[tid]
            if not tid.startswith("x/") and t["dim"]:
                tags.setdefault(t["dim"], []).append(t["name"])
        vi = ", ".join(x for x in (f"Vol. {r['volume']}" if r.get("volume") else "",
                                   f"No. {r['issue']}" if r.get("issue") else "",
                                   f"pp. {r['pages']}" if r.get("pages") else "") if x)
        m = shard_of(r)
        index.append({"id": r["doi"], "t": r["title"], "au": r.get("authors", [])[:3], "na": len(r.get("authors", [])),
                      "v": r["venue"], "d": r.get("online_date"), "fs": r.get("first_seen"), "vi": vi,
                      "tier": res["tier"], "tags": tags, "node": res["node_nm"],
                      # "closed": the publisher does not release this abstract (still retried quietly in the background)
                      "ab": "closed" if r.get("abstract_status") == "pending" and r["venue"] in closed else r.get("abstract_status"),
                      "tries": r.get("abstract_attempts", 0), "m": m,
                      "kw": (r.get("kw") or {}).get("groups"), "ver": ver.get(r["doi"]),
                      # entry from the conference's own program site, no DOI yet: link to the program page
                      "url": r.get("url") if r["doi"].startswith("prog:") else None,
                      # conference edition year (dblp year), shown as ISSCC'27; the online date can fall in another year
                      "cy": r.get("year") if r.get("dblp") or r.get("conf") or r["doi"].startswith("prog:") else None})
        det = {"au": r.get("authors", []), "vol": r.get("volume"), "iss": r.get("issue"), "pg": r.get("pages")}
        if r.get("abstract"):
            det["ab"] = r["abstract"]
        details.setdefault(m, {})[r["doi"]] = {k: v for k, v in det.items() if v}
    index.sort(key=lambda x: (x["d"] or "", x["id"]), reverse=True)
    tagnames = [[t["dim"], t["name"]] for t in rules.tags if not t["id"].startswith("x/") and t["dim"]]
    tidx = {(d, n): i for i, (d, n) in enumerate(tagnames)}
    tiers = [o["name"] for o in rules.tier_cfg["order"]]
    by_year = {}
    for x in index:
        by_year.setdefault((x["d"] or x["m"] or x["fs"] or "0000")[:4], []).append(x)
    os.makedirs(os.path.join(OUT, "index"), exist_ok=True)
    keep = set()
    for y, xs in by_year.items():
        p = os.path.join(OUT, "index", f"{y}.json")
        keep.add(os.path.abspath(p))
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("[\n" + ",\n".join(json.dumps(compact(x, tidx, tiers), ensure_ascii=False, separators=(",", ":")) for x in xs) + "\n]\n")
    for p in glob.glob(os.path.join(OUT, "index", "*.json")):
        if os.path.abspath(p) not in keep:
            os.remove(p)
    if os.path.exists(os.path.join(OUT, "index.json")):      # single-file index from before the per-year split
        os.remove(os.path.join(OUT, "index.json"))
    now = dt.datetime.now(dt.timezone.utc)                  # also meta.generated, which the page derives its cutoff from
    cutoff = year_before(now.date()).isoformat()
    cut_year = cutoff[:4]
    # the part of the cutoff year inside the last 12 months: the default view loads this instead of that whole year
    tail = [x for x in by_year.get(cut_year, []) if (x["d"] or f"{cut_year}-07-01") >= cutoff]
    with open(os.path.join(OUT, "recent.json"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("[\n" + ",\n".join(json.dumps(compact(x, tidx, tiers), ensure_ascii=False, separators=(",", ":")) for x in tail) + "\n]\n")
    keep = set()
    for m, d in details.items():
        p = os.path.join(OUT, "detail", f"{m}.json")
        keep.add(os.path.abspath(p))
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(d, fh, ensure_ascii=False, sort_keys=True)
    for p in glob.glob(os.path.join(OUT, "detail", "*.json")) + glob.glob(os.path.join(OUT, "abs", "*.json")):
        if os.path.abspath(p) not in keep:
            os.remove(p)
    if os.path.isdir(os.path.join(OUT, "abs")) and not os.listdir(os.path.join(OUT, "abs")):
        os.rmdir(os.path.join(OUT, "abs"))
    # conference papers per edition year (the dblp year, i.e. the year the conference was held)
    conf_year, conf_crossref, conf_listyears, conf_prog = {}, {}, {}, {}
    for r in recs:
        prog = r["doi"].startswith("prog:")       # from the conference's own program site, no DOI yet
        if (r.get("dblp") or r.get("conf") or prog) and r.get("year"):
            if prog:
                p = conf_prog.setdefault(r["venue"], {})
                p[str(r["year"])] = p.get(str(r["year"]), 0) + 1
            d = conf_year.setdefault(r["venue"], {})
            d[str(r["year"])] = d.get(str(r["year"]), 0) + 1
            # list-page years the edition's papers sit in (a November conference can be dated the next January)
            conf_listyears.setdefault(r["venue"], {}).setdefault(str(r["year"]), set()).add(str(r.get("online_date") or r["year"])[:4])
            if r.get("conf") == "crossref":          # editions dblp lacks, filled by radar.procs
                conf_crossref.setdefault(r["venue"], set()).add(str(r["year"]))
    state_path = os.path.join(util.DATA, "state.json")
    state = json.load(open(state_path, encoding="utf-8")) if os.path.exists(state_path) else {}
    dblp_info, procs_info = state.get("dblp") or {}, state.get("procs") or {}
    runs = []
    shown = {x["id"] for x in index}          # count only papers still on the site (venues can be removed later)
    for p in sorted(glob.glob(os.path.join(util.DATA, "runs", "*.json")), reverse=True):
        with open(p, encoding="utf-8") as fh:
            lg = json.load(fh)
        runs.append({"date": lg["date"], "backfill": lg.get("backfill", False),
                     "new": sum(1 for d in lg["new"] if d in shown),
                     "filled": sum(1 for d in lg["filled"] if d in shown),
                     "pending": lg.get("pending_after") if runs else sum(1 for x in index if x["ab"] == "pending"),
                     "errors": lg["errors"][:5],
                     "tier_changes": [c for c in lg["tier_changes"] if c["doi"] in shown]})
    # this site's venue ratings (config/ratings.yaml): grade and a one-line reason per venue, shown on the overview
    rcfg = util.load_yaml("ratings.yaml") if os.path.exists(os.path.join(util.CONFIG, "ratings.yaml")) else {}
    grades = rcfg.get("grades") or []
    # rorder: position in ratings.yaml, the order venues are shown within a grade
    rated = {s: {"rating": x["grade"], "rnote": x.get("note", ""), "rnote_en": x.get("note_en", ""), "rorder": i}
             for i, (s, x) in enumerate((rcfg.get("venues") or {}).items())}
    unrated = [v["short"] for v in venues if v["short"] not in rated]
    if grades and unrated:
        print(f"build: {len(unrated)} venues have no rating yet (config/ratings.yaml): {', '.join(unrated)}")
    # rated venues this site does not collect (TIM, IEEE Access, MDPI, ...): shown for reference, marked as not collected
    listed_shorts = {v["short"] for v in venues}
    rating_extra = [dict(rated[s], short=s, name=x.get("name") or s) for s, x in (rcfg.get("venues") or {}).items()
                    if s not in listed_shorts]
    nameless = [x["short"] for x in rating_extra if not (rcfg["venues"][x["short"]] or {}).get("name")]
    if nameless:
        print(f"build: ratings for venues not on this site need a name (config/ratings.yaml): {', '.join(nameless)}")
    meta = {"generated": now.strftime("%Y-%m-%d %H:%M UTC"), "total": len(index),
            "recent": {"year": cut_year, "from": cutoff, "n": len(tail)},   # what data/recent.json covers
            "tiers": tiers, "tagnames": tagnames,
            "years": [{"y": y, "n": len(by_year[y])} for y in sorted(by_year, reverse=True)],
            "areas": [{"name": t["name"], "desc": t.get("desc", "")} for t in rules.tags if t["dim"] == "area"],
            "dims": rules.dimensions,
            "venues": [dict({k: v.get(k, "") for k in ("short", "name", "group", "publisher", "desc", "kind", "general", "month", "note")},
                            **rated.get(v["short"], {})) for v in venues],
            "ratings": grades, "rating_extra": rating_extra,
            "notice": popup_notice(),   # config/notice.yaml; null while no notice is on
            # public address (config/feeds.yaml site_url): the list page's "Ask AI" prompt points agents at its llms.txt
            "site_url": (util.load_yaml("feeds.yaml").get("site_url") or "") if os.path.exists(os.path.join(util.CONFIG, "feeds.yaml")) else "",
            "repo": util.SETTINGS.get("repo", ""), "commit": commit_id(),   # shown at the bottom of the overview
            "from_year": int(util.SETTINGS["first_year"]),
            "runs": runs, "backfill_from": str(util.SETTINGS["backfill_from"]), "dblp": dblp_info, "procs": procs_info,
            "en": english_names(tagnames, tiers, rules, venues)}
    with open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "stats.json"), "w", encoding="utf-8", newline="\n") as fh:
        st = stats(index, venues, conf_year)
        st["conf_crossref"] = {v: sorted(ys) for v, ys in conf_crossref.items()}
        st["conf_prog"] = conf_prog
        st["conf_listyears"] = {v: {y: ",".join(sorted(s)) for y, s in d.items()} for v, d in conf_listyears.items()}
        json.dump(st, fh, ensure_ascii=False)
    readme_coverage(venues, st)
    print(f"build: {len(index)} papers, {sum(1 for d in details.values() for x in d.values() if x.get('ab'))} abstracts in {len(details)} month files")
    changelog.export(OUT)
    stamp_assets()
    write_sitemap(meta["site_url"], util.today().isoformat())
    feeds.write(index, {r["doi"]: r for r in recs}, venues, rules)



def english_names(tagnames, tiers, rules, venues):
    """English labels for the site's language switch (config/en.yaml); lists Chinese names that still lack one."""
    path = os.path.join(util.CONFIG, "en.yaml")
    en = util.load_yaml("en.yaml") if os.path.exists(path) else {}
    names = en.get("names") or {}
    shown = {n for _, n in tagnames} | set(tiers) | set(rules.dimensions.values()) | {v.get("group", "") for v in venues}
    shown |= {g["name"] for g in (util.load_yaml("general.yaml").get("groups") or [])} if os.path.exists(os.path.join(util.CONFIG, "general.yaml")) else set()
    cjk = re.compile(r"[一-鿿]")
    missing = sorted(n for n in shown if n and cjk.search(n) and n not in names)
    missing += [f"desc of {v['short']}" for v in venues if v.get("desc") and v["short"] not in (en.get("venue_desc") or {})]
    if missing:
        print(f"build: {len(missing)} names have no English yet (config/en.yaml): {', '.join(missing[:12])}")
    return {k: en.get(k) or {} for k in ("names", "area_desc", "venue_desc", "venue_note")}


def stats(index, venues, conf_year=None):
    """Aggregates for the overview page: per-journal monthly counts, abstract coverage, areas with examples."""
    group_of = {v["short"]: v.get("group", "") for v in venues}
    seen = sorted({(x["d"] or "")[:7] for x in index if x["d"]})
    months = []                                  # every month from the first to the last, gaps included
    if seen:
        y, m = int(seen[0][:4]), int(seen[0][5:7])
        while f"{y:04d}-{m:02d}" <= seen[-1]:
            months.append(f"{y:04d}-{m:02d}")
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    vm, vt, gm, ac, av, ex, tc = {}, {}, {}, {}, {}, {}, {}
    vy = {}       # venue -> {year: n}; undated conference papers count in their conference year
    for x in index:
        y = (x["d"] or x["m"] or "")[:4]
        vy.setdefault(x["v"], {})[y] = vy.setdefault(x["v"], {}).get(y, 0) + 1
        m, v = (x["d"] or "")[:7], x["v"]
        vm.setdefault(v, {})[m] = vm.setdefault(v, {}).get(m, 0) + 1
        g = group_of.get(v, "")
        gm.setdefault(g, {})[m] = gm.setdefault(g, {}).get(m, 0) + 1
        t = vt.setdefault(v, {"n": 0, "ok": 0, "pending": 0, "gave_up": 0, "closed": 0})
        t["n"] += 1
        t[x["ab"] if x["ab"] in ("ok", "pending", "gave_up", "closed") else "pending"] += 1
        tc[x["tier"]] = tc.get(x["tier"], 0) + 1
        for a in x["tags"].get("area", []):
            ac[a] = ac.get(a, 0) + 1
            av.setdefault(a, {})[v] = av.setdefault(a, {}).get(v, 0) + 1
            ex.setdefault(a, []).append(x)
    examples = {}
    for a, xs in ex.items():
        # representative examples: papers that belong to this area only, newest first
        best = sorted(xs, key=lambda x: (len(x["tags"].get("area", [])) != 1, -int((x["d"] or "0000-00-00").replace("-", ""))))[:3]
        examples[a] = [{"id": x["id"], "t": x["t"], "v": x["v"], "tier": x["tier"], "url": x.get("url")} for x in best]
    return {"months": months, "venue_month": vm, "venue_year": vy, "venue_totals": vt, "group_month": gm,
            "years": sorted({y for d in vy.values() for y in d if y.isdigit()}),
            "undated": sum(1 for x in index if not x["d"]),
            "groups": list(dict.fromkeys(group_of[v["short"]] for v in venues)),
            "area_counts": ac, "area_venues": {a: sorted(d.items(), key=lambda kv: -kv[1])[:4] for a, d in av.items()},
            "area_examples": examples, "tier_counts": tc,
            "no_area": sum(1 for x in index if not x["tags"].get("area")),
            "conf_year": conf_year or {}}
