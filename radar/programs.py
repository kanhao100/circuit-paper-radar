"""Fetch conference paper lists from the conferences' own program sites, before dblp/Crossref list them. Run by hand:

python -m radar.programs                 # list editions in config/programs.yaml and their status
python -m radar.programs A-SSCC 2026     # scrape one edition into data/programs/A-SSCC-2026.jsonl
python -m radar.programs merge           # put staged papers into the archive as prog:VENUE:YEAR:ID entries,
                                         # and drop entries whose real (DOI) record has arrived since

Output is a staging file, one paper per line: {pid, venue, year, title, authors, session, session_code,
abstract, keywords, url, scraped}. pid = "prog:VENUE:YEAR:ID". Merging into the archive (and replacing the
entry once dblp/Crossref gives it a DOI) is a separate step.
Parsers are chosen by `format` in config/programs.yaml; so far: epapers (epapers2.org).
"""
import argparse
import datetime as dt
import glob
import html
import json
import os
import re
import sys
import time
import urllib.request

from . import util

OUT = os.path.join(util.DATA, "programs")
UA = util.SETTINGS.get("user_agent", "circuit-paper-radar/1.0")
DELAY = 1.0


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read().decode("utf-8", errors="replace")
            time.sleep(DELAY)
            return body
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            print(f"  retry {url}: {e}", file=sys.stderr)
            time.sleep(5 * (i + 1))


def text(s):
    s = re.sub(r"<br\s*/?>", " ", s or "", flags=re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).replace("\xa0", " ").strip()


# ---------- epapers2.org ----------
def epapers(ed, log):
    m = re.match(r"(https?://[^/]+)(/[^/]+/ESR)/", ed["url"])
    host, base = m.group(1), m.group(2)
    idx = get(ed["url"])
    sids = sorted({int(x) for x in re.findall(r"session_view\.php\?session_id=(\d+)", idx)})
    log(f"{len(sids)} sessions")
    rows = {}
    for sid in sids:
        page = get(f"{host}{base}/session_view.php?session_id={sid}")
        title = text((re.search(r'class="BodyTitle">(.*?)</td>', page, re.S) or [None, ""])[1])
        code = text((re.search(r"Session Code:.*?</td>\s*<td>(.*?)</td>", page, re.S) or [None, ""])[1])
        n = 0
        for pid, cell in re.findall(r"paper_details\.php\?paper_id=(\d+)'(.*?)</tr>", page, re.S):
            last = re.findall(r'<td[^>]*text-align: left;[^>]*>(.*?)(?:</td>|$)', cell, re.S)
            if not last:
                continue
            parts = re.split(r"<br\s*/?>", last[-1], maxsplit=1)
            t = text(parts[0])
            au = [a.strip() for a in text(parts[1] if len(parts) > 1 else "").split(",") if a.strip()]
            if pid not in rows:
                rows[pid] = {"id": pid, "title": t, "authors": au, "session": title, "session_code": code}
                n += 1
        log(f"  session {sid} {code} {title[:50]}: {n} papers")
    for i, (pid, r) in enumerate(rows.items(), 1):
        d = get(f"{host}{base}/paper_details.php?paper_id={pid}")
        f = {}
        for k, v in re.findall(r"<b>([^<:]+):</b></td>\s*<td[^>]*>(.*?)</td>", d, re.S):
            f[k.strip()] = text(v)
        r["abstract"] = f.get("Abstract") or None
        r["keywords"] = [k.strip() for k in (f.get("Keywords") or "").split(",") if k.strip()]
        r["title"] = f.get("Paper Title") or r["title"]
        r["decision"] = f.get("Final Decision")
        r["url"] = f"{host}{base}/paper_details.php?paper_id={pid}"
        if i % 25 == 0:
            log(f"  details {i}/{len(rows)}")
    return list(rows.values())


# ---------- ISSCC advance program (PDF) ----------
AUTH = re.compile(r"\b[A-Z](?:[-.][A-Z])*\.\s?[A-Z][\w'\-]")       # "J. Lerdworatawee", "H-H. Yu"
PAPER = re.compile(r"^(\d{1,2}\.\d{1,2})\s+(\S.*)$")
STOPL = re.compile(r"^\s*(?:\d{1,2}:\d\d\s*[AP]M|Break\b|Conclusion\b|\d{1,3}\s*$|SESSION\s+\d+|Session (?:Co-)?Chair)", re.I)


def pdf_text(url):
    import subprocess
    import tempfile
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r, tempfile.TemporaryDirectory() as d:
        pdf = os.path.join(d, "p.pdf")
        open(pdf, "wb").write(r.read())
        subprocess.run(["pdftotext", "-layout", pdf, os.path.join(d, "p.txt")], check=True)
        return open(os.path.join(d, "p.txt"), encoding="utf-8", errors="replace").read()


def isscc_pdf(ed, log):
    lines = pdf_text(ed["url"]).splitlines()
    rows, sessions, i = {}, {}, 0
    while i < len(lines):
        ln = lines[i]
        m = re.match(r"^\s*SESSION\s+(\d+)(?:\s+\w+day,.*)?\s*$", ln)     # "SESSION 2" or "SESSION 10  Tuesday, ..."
        if m:                                   # session title: the lines up to "Session Chair"
            j, tl = i + 1, []
            while j < len(lines) and not re.search(r"Session (?:Co-)?Chair", lines[j]) and j < i + 8:
                if lines[j].strip():
                    tl.append(lines[j].strip())
                j += 1
            sessions.setdefault(m.group(1), f"Session {m.group(1)}: " + " ".join(tl))
            i += 1
            continue
        m = PAPER.match(ln)
        if not m:
            i += 1
            continue
        pid, title, au, af = m.group(1), [m.group(2).strip()], [], []
        i += 1
        while i < len(lines) and not STOPL.match(lines[i]) and not PAPER.match(lines[i]):
            s_ = lines[i].strip()
            if not s_:
                if af:
                    break
            elif not au and not AUTH.search(s_):
                title.append(s_)
            elif not af and (not au or au[-1].endswith(",")):
                au.append(s_)
            else:
                af.append(re.sub(r"^\d+", "", s_))
            i += 1
        names = [re.sub(r"[\d,]+$", "", a).strip() for a in ", ".join(au).split(",")]
        names = [n for n in names if n and not n.isdigit()]
        if pid not in rows and names:
            t = re.sub(r"^\d{1,2}:\d\d\s*[AP]M\s+", "", re.sub(r"\s+", " ", " ".join(title)))
            rows[pid] = {"id": pid, "title": t.replace("�", "×"),
                         "authors": names, "affiliations": af, "session": pid.split(".")[0],
                         "session_code": pid.split(".")[0], "abstract": None, "keywords": [], "url": ed["url"]}
    for r in rows.values():
        r["session"] = sessions.get(r["session"], f"Session {r['session']}")
    log(f"{len(rows)} papers in {len({r['session'] for r in rows.values()})} sessions")
    return list(rows.values())


def split_affil_groups(s):
    """'A, B (Univ X); C (Univ Y)' -> (authors, affiliations)"""
    au, af = [], []
    for grp in re.findall(r"([^()]+?)\s*\(([^()]*)\)\s*;?", s) or [(s, "")]:
        names = [n.strip() for n in re.split(r",| and ", grp[0]) if n.strip()]
        au += names
        if grp[1].strip() and grp[1].strip() not in af:
            af.append(grp[1].strip())
    return au, af


# ---------- MICRO-style static program page (session panels with paper-title / paper-authors) ----------
def micro_html(ed, log):
    page = get(ed["url"])
    rows, n = [], 0
    for blk in re.split(r'<h4 class="panel-title">', page)[1:]:
        st = text((re.search(r"(Session\s+\w+:.*?)</a>", blk, re.S) or [None, ""])[1])
        if not st:
            continue
        for t, a in re.findall(r'class="paper-title">(.*?)</div>\s*<div class="paper-authors">(.*?)</div>', blk, re.S):
            t = text(re.sub(r'<span class="ae-badges">.*', "", t, flags=re.S))
            au, af = split_affil_groups(text(a))
            n += 1
            code = st.split(":")[0].replace("Session", "").strip()
            rows.append({"id": f"{code}.{n}", "title": t, "authors": au, "affiliations": af, "session": st,
                         "session_code": code, "abstract": None, "keywords": [], "url": ed["url"]})
    log(f"{len(rows)} papers")
    return rows


# ---------- EasyChair smart program: one page per day ----------
SKIP_SESSION = re.compile(r"keynote|opening|closing|panel|tutorial|banquet|award|break|lunch|reception", re.I)


def easychair(ed, log):
    base = ed["url"].rsplit("/", 1)[0]
    first = dt.date.fromisoformat(ed["url"].rsplit("/", 1)[1][:10])
    days = [(first + dt.timedelta(days=k)).isoformat() for k in range(ed.get("days", 4))]
    rows = []
    for d in days:
        page = get(f"{base}/{d}.html")
        for sess in page.split('<div class="session">')[1:]:
            st = text((re.search(r'<div class="heading">.*?<span class="title">(.*?)</span>', sess, re.S) or [None, ""])[1])
            if not st or SKIP_SESSION.search(st):
                continue
            for tid, body in re.findall(r'<a name="talk:(\d+)">(.*?)</tr>', sess, re.S):
                au = [text(x) for x in re.findall(r'class="person"[^>]*>(.*?)</a>|<a[^>]*class="person">(.*?)</a>', body) for x in x if x]
                au = au or [text(x) for x in re.findall(r'person\d+\.html"[^>]*>(.*?)</a>', body)]
                t = text((re.search(r'<div class="title">(.*?)</div>', body, re.S) or [None, ""])[1])
                ab = text((re.search(r'<div class="abstract">(.*?)</div>', body, re.S) or [None, ""])[1]) or None
                if t and au:
                    rows.append({"id": tid, "title": t, "authors": au, "affiliations": [], "session": st,
                                 "session_code": st.split(":")[0].replace("Session", "").strip(),
                                 "abstract": ab, "keywords": [], "url": f"{base}/{d}.html#talk:{tid}"})
        log(f"  {d}: {len(rows)} so far")
    return rows


# ---------- ICCAD program PDF: "1476: Title" / authors with {n} / "{1}Affil; {2}..." ----------
def iccad_pdf(ed, log):
    lines = [l.strip() for l in pdf_text(ed["url"]).splitlines()]
    rows, session, i = [], "", 0
    while i < len(lines):
        ln = lines[i]
        if re.match(r"^\d{1,2}:\d\d\s*-\s*\d{1,2}:\d\d$", ln) and i + 1 < len(lines):
            session = lines[i + 1]
        m = re.match(r"^(\d{3,5}):\s+(.+)$", ln)
        if not m:
            i += 1
            continue
        pid, blk = m.group(1), [m.group(2)]
        i += 1
        while i < len(lines) and lines[i] and not re.match(r"^\d{1,2}:\d\d", lines[i]) and not re.match(r"^\d{3,5}:\s", lines[i]):
            blk.append(lines[i])
            i += 1
        af_at = next((k for k, x in enumerate(blk) if k and x.startswith("{")), None)
        au_at = next((k for k, x in enumerate(blk) if k and re.search(r"\S\{\d", x)), None)
        if au_at is not None and af_at is not None and au_at < af_at:
            title, au_l, af_l = blk[:au_at], blk[au_at:af_at], blk[af_at:]
        elif len(blk) >= 3:                     # one affiliation, no {n} marks: title..., authors, affiliation
            title, au_l, af_l = blk[:-2], [blk[-2]], [blk[-1]]
        else:
            continue
        au = [re.sub(r"\{[\d,\s]+\}", "", x).strip() for x in " ".join(au_l).split(",")]
        af = [re.sub(r"^\{\d+\}", "", x).strip() for x in re.split(r";\s*(?=\{\d)|;\s*$", " ".join(af_l))] \
            if any("{" in x for x in af_l) else [" ".join(af_l)]
        t = re.sub(r"(?i)^invited paper:\s*", "", " ".join(title).replace("\ufffd", "-"))
        rows.append({"id": pid, "title": t, "authors": [x for x in au if x], "affiliations": [x for x in af if x],
                     "session": session, "session_code": "", "abstract": None, "keywords": [], "url": ed["url"]})
    log(f"{len(rows)} papers")
    return rows

# ---------- WordPress "list of accepted papers": <h2> per track, <li>"#ID, Long Paper, Title (Authors: A, B)" ----------
def wp_list(ed, log):
    """ed["tracks"]: the <h2> track headings to keep (others, e.g. a journal track, are skipped)."""
    page = get(ed["url"])
    keep = [k.lower() for k in ed.get("tracks") or []]
    rows, n = [], 0
    for blk in re.split(r"<h2[^>]*>", page)[1:]:
        head = text(blk.split("</h2>", 1)[0])
        if keep and not any(k in head.lower() for k in keep):
            continue
        for li in re.findall(r"<li[^>]*>(.*?)</li>", blk, re.S):
            s = text(li)
            m = re.match(r"(?:#(\d+),\s*)?(?:(?:Long|Short) Paper,\s*)?(.*?)\s*\(Authors?:\s*(.*)\)\s*$", s)
            if not m:
                continue
            n += 1
            au = [x.strip() for x in re.split(r",\s*|\s+and\s+", m.group(3)) if x.strip()]
            rows.append({"id": m.group(1) or f"{head.split()[0].lower()}{n}", "title": m.group(2), "authors": au,
                         "affiliations": [], "session": head, "session_code": head.split()[0],
                         "abstract": None, "keywords": [], "url": ed["url"]})
    log(f"{len(rows)} papers")
    return rows


PARSERS = {"epapers": epapers, "isscc_pdf": isscc_pdf, "micro_html": micro_html, "easychair": easychair, "iccad_pdf": iccad_pdf,
           "wp_list": wp_list}



# ---------- merge staging files into the archive, retire them once the real record arrives ----------
def _norm(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def _same(a, b):
    import difflib
    na, nb = _norm(a), _norm(b)
    return na == nb or (min(len(na), len(nb)) > 30 and difflib.SequenceMatcher(None, na, nb).ratio() >= 0.92)


def _real_by_venue(store):
    out = {}
    for r in store.records():
        if not r["doi"].startswith("prog:"):
            out.setdefault(r.get("venue"), []).append(r)
    return out


def _find(real, rec):
    yr = int(rec.get("year") or 0)
    for r in real.get(rec["venue"], []):
        ry = int(r.get("year") or (r.get("online_date") or "0")[:4] or 0)
        if abs(ry - yr) <= 1 and _same(r["title"], rec["title"]):
            return r
    return None


def retire(store, log=print):  # noqa: C901
    """Program entries whose real record (with DOI) is now in the archive: move the abstract over if the real one
    has none, then drop the program entry. Call after any import that adds conference papers."""
    real, gone, lent = _real_by_venue(store), 0, []
    for rec in [r for r in store.records() if r["doi"].startswith("prog:")]:
        hit = _find(real, rec)
        if not hit:
            continue
        if rec.get("abstract") and not hit.get("abstract"):
            hit.update(abstract=rec["abstract"], abstract_source="program", abstract_status="ok")
            store.touch(hit)
            lent.append(hit["doi"])
        store.remove(rec["doi"])
        gone += 1
    log(f"programs: retired {gone} program entries now listed with a DOI")
    retire.lent = lent
    return gone


def merge(log=print):
    from .run import is_front_matter
    from .store import Store
    store = Store()
    retired = retire(store, log)
    new_ids, lent = [], list(retire.lent)
    real = _real_by_venue(store)
    front = re.compile(util.SETTINGS["front_matter_regex"])
    today = dt.date.today().isoformat()
    added = filled = known = skipped = 0
    published = {(e["venue"], int(e["year"])): str(e["published"]) for e in util.load_yaml("programs.yaml")["editions"]
                 if e.get("published")}
    for path in sorted(glob.glob(os.path.join(OUT, "*.jsonl"))):
        for line in open(path, encoding="utf-8"):
            p = json.loads(line)
            if not p.get("title") or not p.get("authors") or \
                    is_front_matter({"title": p["title"], "authors": p["authors"], "venue": p["venue"]}, front, set()):
                skipped += 1
                continue
            hit = _find(real, p)
            if hit:                                  # already in the archive with a DOI: only lend the abstract
                known += 1
                if p.get("abstract") and not hit.get("abstract"):
                    hit.update(abstract=p["abstract"], abstract_source="program", abstract_status="ok")
                    store.touch(hit)
                    lent.append(hit["doi"])
                    filled += 1
                continue
            old = store.get(p["pid"])
            rec = {"doi": p["pid"], "title": p["title"], "authors": p["authors"], "venue": p["venue"], "year": p["year"],
                   # "online" = when the program was first published (config/programs.yaml), else the scrape date
                   "online_date": published.get((p["venue"], int(p["year"]))) or p.get("scraped") or today,
                   "issue_date": str(p["year"]), "volume": None, "issue": None, "pages": None,
                   "url": p.get("url"), "program": {"session": p.get("session"), "affiliations": p.get("affiliations") or [],
                                                     "keywords": p.get("keywords") or [], "scraped": p.get("scraped")},
                   "first_seen": (old or {}).get("first_seen") or today,
                   "abstract": p.get("abstract"), "abstract_source": "program" if p.get("abstract") else None,
                   # "program": no DOI yet, so OpenAlex/S2 cannot be asked; the real record brings the abstract later
                   "abstract_status": "ok" if p.get("abstract") else "program",
                   "abstract_attempts": 0, "abstract_last_try": None, "updated": today}
            if old:
                store.remove(p["pid"])
            else:
                added += 1
                new_ids.append(p["pid"])
            store.put(rec)
    shards = store.save()
    eds = sorted({tuple(x.split(":")[1:3]) for x in new_ids})
    if new_ids or lent or retired:                # re-runs that change nothing stay out of the update log
        util.log_event("programs", store, new=new_ids, filled=lent, removed=retired,
                       note="会议官网日程：" + ("、".join(f"{v} {y}" for v, y in eds) or "无新增"))
    log(f"programs: {added} new program entries, {known} already listed with a DOI ({filled} abstracts lent), "
        f"{skipped} skipped; archive now {len(store)}, shards written {shards}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("venue", nargs="?")
    ap.add_argument("year", nargs="?", type=int)
    a = ap.parse_args(argv)
    eds = util.load_yaml("programs.yaml")["editions"]
    if a.venue == "merge":
        merge()
        return
    if not a.venue:
        for e in eds:
            print(f"{e['venue']:8} {e['year']}  {e['status']:8} {e.get('format', '?'):10} {e['url']}")
        return
    ed = next((e for e in eds if e["venue"] == a.venue and e["year"] == a.year), None)
    if not ed:
        sys.exit(f"{a.venue} {a.year} is not in config/programs.yaml")
    parser = PARSERS.get(ed.get("format"))
    if not parser:
        sys.exit(f"no parser for format {ed.get('format')!r} yet")
    log = lambda s: print(s, flush=True)
    rows = parser(ed, log)
    today = dt.date.today().isoformat()
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{ed['venue']}-{ed['year']}.jsonl")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            rec = {"pid": f"prog:{ed['venue']}:{ed['year']}:{r.pop('id')}", "venue": ed["venue"], "year": ed["year"],
                   **r, "scraped": today}
            fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    na = sum(1 for r in rows if r.get("abstract"))
    print(f"{ed['venue']} {ed['year']}: {len(rows)} papers, {na} with abstract -> {path}")


if __name__ == "__main__":
    main()
