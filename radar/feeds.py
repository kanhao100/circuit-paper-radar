"""RSS 2.0 feeds of new papers, written by the build to site/feeds/ (config/feeds.yaml).

One file per feed and language, overwritten every build: a rolling window of what entered the feed in the last
window_days, so the number and size of files never grow. Readers poll the file themselves and skip items they have
seen (guid = DOI link).

When a paper enters a feed: when it first appears with an abstract; if the abstract only arrives later (OpenAlex or
Semantic Scholar), on that day; if none arrives, grace_days after it first appeared, marked "abstract pending".
Papers of publishers that never release abstracts enter at once. Only papers online within max_age_days count as new,
so a backfill of old papers does not flood the feeds. Conference papers arrive a whole edition at a time (dblp), so a
conference gets one item per edition ("ISSCC 2027: 230 papers listed") instead of one per paper.

Items carry Dublin Core and PRISM fields (dc:creator per author, prism:doi, prism:publicationName, volume, issue,
pages), so Zotero's feed reader can turn an item into a complete journal article.
"""
import datetime as dt
import email.utils
import glob
import html
import json
import os
import urllib.parse

from . import util

OUT = os.path.join(util.SITE, "feeds")


def _date(s):
    try:
        return dt.date.fromisoformat(str(s)[:10]) if s else None
    except ValueError:
        return None


def _rfc822(d):
    return email.utils.format_datetime(dt.datetime(d.year, d.month, d.day, 12, 0, tzinfo=dt.timezone.utc))


def _x(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def _cdata(s):
    return "<![CDATA[" + s.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def entered(x, r, today, grace):
    """Date the paper enters the feeds, or None if it is still waiting for its abstract."""
    fs = _date(x.get("fs"))
    if not fs:
        return None
    if x.get("ab") == "ok":
        filled = _date(r.get("abstract_last_try")) if r.get("abstract_source") not in (None, "crossref") else None
        return max(fs, filled) if filled else fs
    if x.get("ab") == "closed":
        return fs
    later = fs + dt.timedelta(days=grace)
    return later if later <= today else None


LABELS = {
    "zh": {"online": "上线", "authors": "作者", "more": "等 {n} 人", "tier": "方向档", "ab_wait": "摘要还没有取到（两周内没补到），请看出版社页面。",
           "ab_closed": "出版社没有开放这篇的摘要，请看出版社页面。", "view": "在电路论文雷达里查看", "doi": "出版社页面",
           "matched": "筛入", "site": "电路论文雷达", "edition": "{v} {y}：已收录 {n} 篇",
           "edition_desc": "{name} {y} 的论文目录已经收录，共 {n} 篇。", "edition_link": "在电路论文雷达里看这一届的论文",
           "desc": "每周更新的电路、体系结构、EDA 与 FPGA 新论文（{name}）。没有摘要的论文会等补到摘要再推送，最多等两周。"},
    "en": {"online": "Online", "authors": "Authors", "more": "et al. ({n} authors)", "tier": "Tier", "ab_wait": "Abstract not available yet (none within two weeks); see the publisher's page.",
           "ab_closed": "The publisher does not release this abstract; see the publisher's page.", "view": "View in Circuit Paper Radar", "doi": "Publisher's page",
           "matched": "Matched", "site": "Circuit Paper Radar", "edition": "{v} {y}: {n} papers listed",
           "edition_desc": "The paper list of {name} {y} is now in the catalogue: {n} papers.", "edition_link": "See this edition's papers in Circuit Paper Radar",
           "desc": "New papers in circuits, computer architecture, EDA and FPGAs, updated weekly ({name}). Papers without an abstract wait until one is found, at most two weeks."},
}
DIM_ORDER = ["signal", "task", "hw", "method", "learn", "kind", "eval"]


def write(index, by_doi, venues, rules, today=None):
    if not os.path.exists(os.path.join(util.CONFIG, "feeds.yaml")):
        return
    cfg = util.load_yaml("feeds.yaml")
    en = (util.load_yaml("en.yaml") if os.path.exists(os.path.join(util.CONFIG, "en.yaml")) else {}).get("names") or {}
    today = today or util.today()
    site = cfg["site_url"].rstrip("/") + "/"
    since = today - dt.timedelta(days=cfg.get("window_days", 28))
    young = today - dt.timedelta(days=cfg.get("max_age_days", 60))
    grace = cfg.get("grace_days", 14)
    vmap = {v["short"]: v for v in venues}
    dimname = rules.dimensions

    # papers (journals and keyword-filtered general journals) that entered the feeds within the window
    papers = []
    for x in index:
        v = vmap.get(x["v"], {})
        if v.get("kind") == "conference":
            continue
        online = _date(x.get("d"))
        if not online or online < young:
            continue
        when = entered(x, by_doi.get(x["id"], {}), today, grace)
        if when and since <= when <= today:
            papers.append((when, online, x))
    papers.sort(key=lambda p: (p[0], p[1], p[2]["id"]), reverse=True)

    # conference editions that appeared within the window
    eds = {}
    for r in by_doi.values():
        if (r.get("dblp") or r.get("conf")) and r.get("year") and r.get("venue") in vmap:
            e = eds.setdefault((r["venue"], int(r["year"])), {"n": 0, "first": None, "ys": set()})
            e["n"] += 1
            e["ys"].add(str(r.get("online_date") or r["year"])[:4])     # list-page years its papers sit in
            fs = _date(r.get("first_seen"))
            if fs and (e["first"] is None or fs < e["first"]):
                e["first"] = fs
    editions = sorted(((e["first"], v, y, e["n"], ",".join(sorted(e["ys"]))) for (v, y), e in eds.items()
                       if e["first"] and since <= e["first"] <= today and y >= today.year - cfg.get("conference_years_back", 1)),
                      reverse=True)

    os.makedirs(OUT, exist_ok=True)
    keep = set()
    for f in cfg["feeds"]:
        items_p = [p for p in papers if fits(f, p[2], vmap)]
        items_e = [e for e in editions if fits_ed(f, e[1], vmap)]
        for lang in ("zh", "en"):
            name = f["name"] if lang == "zh" else (f.get("name_en") or en.get(f["name"]) or f["name"])
            path = os.path.join(OUT, f"{f['slug']}{'' if lang == 'zh' else '.en'}.xml")
            keep.add(os.path.abspath(path))
            xml = _feed(f, lang, name, items_p, items_e, site, today, cfg, by_doi, vmap, en, dimname)
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(xml)
    for p in glob.glob(os.path.join(OUT, "*.xml")):
        if os.path.abspath(p) not in keep:
            os.remove(p)
    # list of feeds for the help page
    listing = [{"slug": f["slug"], "name": f["name"], "name_en": f.get("name_en") or en.get(f["name"]) or f["name"],
                "n": min(cfg.get("max_items", 500), sum(1 for p in papers if fits(f, p[2], vmap)) + sum(1 for e in editions if fits_ed(f, e[1], vmap)))}
               for f in cfg["feeds"]]
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"generated": today.isoformat(), "site_url": site, "feeds": listing}, fh, ensure_ascii=False, indent=1)
    print(f"feeds: {len(cfg['feeds'])} feeds × 2 languages, {len(papers)} papers and {len(editions)} conference editions in the last {cfg.get('window_days', 28)} days")


def fits(f, x, vmap):
    v = vmap.get(x["v"], {})
    if f.get("group") and v.get("group") != f["group"]:
        return False
    if f.get("highlight") and not v.get("highlight"):
        return False
    if f.get("areas") and not set(f["areas"]) & set(x["tags"].get("area", [])):
        return False
    return True


def fits_ed(f, short, vmap):
    v = vmap[short]
    if f.get("areas"):
        return False            # an edition has no per-paper areas
    if f.get("group") and v.get("group") != f["group"]:
        return False
    return not f.get("highlight") or v.get("highlight")


def _feed(f, lang, name, papers, editions, site, today, cfg, by_doi, vmap, en, dimname):
    L = LABELS[lang]
    nm = (lambda s: en.get(s, s)) if lang == "en" else (lambda s: s)
    title = f"{L['site']} · {name}"
    self_url = f"{site}feeds/{f['slug']}{'' if lang == 'zh' else '.en'}.xml"
    rows = []
    for when, v, y, n, ys in editions:
        ven = vmap[v]
        link = f"{site}index.html?venue={urllib.parse.quote(v)}&years={ys}" + ("&lang=en" if lang == "en" else "")
        desc = f"<p>{_x(L['edition_desc'].format(name=ven.get('name', v), y=y, n=n))}</p><p><a href=\"{_x(link)}\">{_x(L['edition_link'])}</a></p>"
        rows.append((when, f"""<item>
<title>{_x(L['edition'].format(v=v, y=y, n=n))}</title>
<link>{_x(link)}</link>
<guid isPermaLink="false">edition:{_x(v)}:{y}</guid>
<pubDate>{_rfc822(when)}</pubDate>
<category>{_x(v)}</category>
<description>{_cdata(desc)}</description>
</item>"""))
    for when, online, x in papers:
        r = by_doi.get(x["id"], {})
        ven = vmap.get(x["v"], {})
        doi_url = x.get("url") or f"https://doi.org/{x['id']}"     # program-site entries have no DOI yet
        authors = r.get("authors") or x.get("au") or []
        shown = ", ".join(authors[:6]) + (" " + L["more"].format(n=len(authors)) if len(authors) > 6 else "")
        tags = x["tags"]
        areas = " · ".join(nm(a) for a in tags.get("area", []))
        dims = "；".join(f"{nm(dimname.get(d, d))} {', '.join(nm(t) for t in tags[d])}" for d in DIM_ORDER if tags.get(d)) if lang == "zh" else \
            "; ".join(f"{nm(dimname.get(d, d))}: {', '.join(nm(t) for t in tags[d])}" for d in DIM_ORDER if tags.get(d))
        year = (x.get("d") or x.get("m") or "")[:4]
        view = f"{site}index.html?q={urllib.parse.quote('DO=' + x['id'])}&years={year}" + ("&lang=en" if lang == "en" else "")
        if x.get("ab") == "ok" and r.get("abstract"):
            ab = f"<p>{_x(r['abstract'])}</p>"
        elif x.get("ab") == "closed":
            ab = f"<p><i>{_x(L['ab_closed'])}</i></p>"
        else:
            ab = f"<p><i>{_x(L['ab_wait'])}</i></p>"
        meta = [f"<b>{_x(x['v'])}</b>", _x(ven.get("name", "")), f"{L['online']} {_x(x.get('d'))}"] + ([_x(x["vi"])] if x.get("vi") else [])
        parts = [f"<p>{' · '.join(m for m in meta if m)}</p>", f"<p>{_x(L['authors'])}: {_x(shown)}</p>"]
        tagline = " · ".join(s for s in (f"{_x(L['tier'])} {_x(nm(x['tier']))}" if x.get("tier") and x["tier"] != "其他" else "", _x(areas)) if s)
        if tagline:
            parts.append(f"<p>{tagline}</p>")
        if dims:
            parts.append(f"<p>{_x(dims)}</p>")
        if x.get("kw"):
            parts.append(f"<p>{_x(L['matched'])}: {_x(', '.join(nm(k) for k in x['kw']))}</p>")
        parts.append(ab)
        parts.append(f"<p><a href=\"{_x(doi_url)}\">{_x(L['doi'])}</a> · <a href=\"{_x(view)}\">{_x(L['view'])}</a></p>")
        pages = str(r.get("pages") or "")
        sp, _, ep = pages.partition("-")
        extra = "".join(s for s in (
            f"<prism:volume>{_x(r['volume'])}</prism:volume>\n" if r.get("volume") else "",
            f"<prism:number>{_x(r['issue'])}</prism:number>\n" if r.get("issue") else "",
            f"<prism:startingPage>{_x(sp)}</prism:startingPage>\n" if sp else "",
            f"<prism:endingPage>{_x(ep)}</prism:endingPage>\n" if ep else ""))
        cats = [x["v"]] + [nm(a) for a in tags.get("area", [])]
        rows.append((when, f"""<item>
<title>{_x(x['t'])}</title>
<link>{_x(doi_url)}</link>
<guid isPermaLink="true">{_x(doi_url)}</guid>
<pubDate>{_rfc822(when)}</pubDate>
{''.join(f'<dc:creator>{_x(a)}</dc:creator>' for a in authors)}
<dc:date>{_x(x.get('d'))}</dc:date>
<dc:identifier>doi:{_x(x['id'])}</dc:identifier>
<prism:doi>{_x(x['id'])}</prism:doi>
<prism:publicationName>{_x(ven.get('name', x['v']))}</prism:publicationName>
<prism:publicationDate>{_x(x.get('d'))}</prism:publicationDate>
{extra}{''.join(f'<category>{_x(c)}</category>' for c in cats)}
<description>{_cdata(''.join(parts))}</description>
</item>"""))
    rows.sort(key=lambda r: r[0], reverse=True)
    rows = rows[:cfg.get("max_items", 500)]
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:prism="http://prismstandard.org/namespaces/basic/2.0/">
<channel>
<title>{_x(title)}</title>
<link>{_x(site + 'index.html' + ('?lang=en' if lang == 'en' else ''))}</link>
<atom:link href="{_x(self_url)}" rel="self" type="application/rss+xml"/>
<description>{_x(L['desc'].format(name=name))}</description>
<language>{'zh-cn' if lang == 'zh' else 'en'}</language>
<lastBuildDate>{_rfc822(today)}</lastBuildDate>
<ttl>{cfg.get('ttl_minutes', 1440)}</ttl>
{chr(10).join(r[1] for r in rows)}
</channel>
</rss>
"""
