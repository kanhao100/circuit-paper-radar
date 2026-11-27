"""Keyword-filtered general journals (Nature Communications, Science Advances, Nature, Science, Nature sub-journals).

Nothing is downloaded wholesale. Each keyword group in config/general.yaml becomes OpenAlex searches over the titles
and abstracts of these journals only, so only matching papers come back (with abstract and date in the same reply).
A local check then records where the words matched and how strong the evidence is:
  strong  = a term in the title
  medium  = abstract only, 2+ different terms
  weak    = abstract only, 1 term (mostly noise in the 2026-11 trial; dropped by default)
  hidden  = no abstract we can see, but OpenAlex matched its own copy (Nature-family journals hide abstracts
            for licensing reasons; OpenAlex still searches them). Mixed: often relevant
  stem    = we have the abstract, none of the terms is in it; OpenAlex matched a looser word stem. Mostly noise
  hidden_weak = hidden, and the title has no hardware/computing word (config hidden_title_context), unless the
            journal is in hidden_admit_all (Nature Electronics, Nature Sensors, Nature MI: electronics/AI journals)
  weak_title  = weak, but the title has an explicit computing-hardware word (config weak_title_context): kept
Terms listed in a group's `title_only` count only in titles (materials papers use "CMOS" as background).
A group with `context` (bioelectronics) only counts when one of its context words also appears.
Plural and dash variants of a term count once.

python -m radar.general --recheck OUT
    re-run only the local check on OUT/hits.json with the current config (no requests)
python -m radar.general --import [--from 2018-01-01] [--prune]
    search and put the admitted papers into the archive (data/papers); --prune also removes general-journal papers
    in that date range that the current rules no longer admit. The weekly update calls update_store() itself.

python -m radar.general --dry-run OUT [--from 2018-01-01] [--until YYYY-MM-DD]
    writes OUT/hits.json and OUT/summary.json for review; the archive is not touched
"""
import argparse
import collections
import datetime as dt
import json
import os
import re

from . import openalex, util
from .classify import Rules, normalize
from .run import is_front_matter

API = "https://api.openalex.org/works"
CHUNK = 15            # terms per OpenAlex query (keeps URLs short)
STRENGTH = ["strong", "medium", "hidden", "weak_title", "weak", "stem", "hidden_weak"]


def load():
    return util.load_yaml("general.yaml")


def _rx(term, cs=False):
    t = re.escape(normalize(term))
    t = t.replace(r"\-", r"[-\s]?").replace(r"\ ", r"[-\s]+")
    return re.compile(r"(?<![A-Za-z0-9])" + t + r"(?:e?s)?(?![A-Za-z0-9])", 0 if cs else re.I)


def _canon(term):
    """One key for plural and dash variants ("integrated circuits" = "integrated circuit")."""
    t = normalize(term).lower().replace("-", " ")
    return re.sub(r"(?:es|s)$", "", t)


class Matcher:
    def __init__(self, cfg):
        self.groups = []
        for g in cfg["groups"]:
            pats = [(t, _rx(t)) for t in g["terms"]] + [(t, _rx(t, cs=True)) for t in g.get("cs") or []]
            ctx = re.compile(g["context"], re.I) if g.get("context") else None
            tonly = {t.lower() for t in g.get("title_only") or []}
            self.groups.append((g["id"], pats, ctx, tonly))
        self.hidden_ctx = re.compile(cfg["hidden_title_context"], re.I) if cfg.get("hidden_title_context") else None
        self.weak_ctx = re.compile(cfg["weak_title_context"], re.I) if cfg.get("weak_title_context") else None
        self.hidden_all = set(cfg.get("hidden_admit_all") or [])

    def match(self, title, abstract, venue=None):
        """{group: {"title": [terms], "abstract": [terms], "no_context": bool}} and the overall strength."""
        t, a = normalize(title), normalize(abstract or "")
        found = {}
        for gid, pats, ctx, tonly in self.groups:
            ti = sorted({term.lower() for term, rx in pats if rx.search(t)})
            ab = sorted({term.lower() for term, rx in pats if a and term.lower() not in tonly and rx.search(a)} - set(ti))
            if ti or ab:
                found[gid] = {"title": ti, "abstract": ab}
                if ctx is not None and not ctx.search(t + " " + a):
                    found[gid]["no_context"] = True
        counted = {g: v for g, v in found.items() if not v.get("no_context")}
        if any(v["title"] for v in counted.values()):
            s = "strong"
        else:
            terms = {_canon(x) for v in counted.values() for x in v["abstract"]}
            if len(terms) >= 2:
                s = "medium"
            elif terms or found:
                s = "weak_title" if self.weak_ctx is not None and self.weak_ctx.search(t) else "weak"
            elif a:
                s = "stem"
            else:
                ok = venue in self.hidden_all or self.hidden_ctx is None or self.hidden_ctx.search(t)
                s = "hidden" if ok else "hidden_weak"
        return found, s


def _query(terms):
    return " OR ".join(f'"{normalize(t)}"' for t in terms)


def search(cfg, since, until, log=print):
    """Yield (group id, OpenAlex work) for every hit of every keyword query, paging with a cursor."""
    issns = "|".join(i for j in cfg["journals"] for i in j["issn"])
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    for g in cfg["groups"]:
        terms = list(g["terms"]) + list(g.get("cs") or [])
        for k in range(0, len(terms), CHUNK):
            q = _query(terms[k:k + CHUNK])
            params = {"filter": f"primary_location.source.issn:{issns},from_publication_date:{since},"
                                f"to_publication_date:{until},type:article|review,title_and_abstract.search:{q}",
                      "per-page": 200,
                      "select": "id,doi,title,publication_date,type,authorships,abstract_inverted_index,primary_location,biblio"}
            # OpenAlex (2026): cursor paging past the first page needs an API key; without one, use page numbers
            # (up to 10,000 results per query). A keyword search costs $0.001 per request; budget: $0.10/day per IP
            # without a key, $1/day with a free key.
            if key:
                params["api_key"] = key
                params["cursor"] = "*"
            else:
                params["page"] = 1
            n = 0
            while True:
                d = util.get_json(API, params)
                res = d.get("results", [])
                for w in res:
                    n += 1
                    yield g["id"], w
                meta = d.get("meta") or {}
                if not res:
                    break
                if key:
                    params["cursor"] = meta.get("next_cursor")
                    if not params["cursor"]:
                        break
                else:
                    if params["page"] * 200 >= (meta.get("count") or 0) or params["page"] >= 50:
                        break
                    params["page"] += 1
            log(f"  {g['id']:9} terms {k + 1:2}-{min(k + CHUNK, len(terms)):2}: {n} hits")


def collect(cfg, since, until, log=print):
    """Merge hits by DOI, check them locally, return records ready to review (or to store)."""
    by_issn = {i: j for j in cfg["journals"] for i in j["issn"]}
    front = re.compile(util.SETTINGS["front_matter_regex"])
    jnames = {j["name"].lower() for j in cfg["journals"]}
    m, rules = Matcher(cfg), Rules()
    recs, dropped = {}, collections.Counter()
    for gid, w in search(cfg, since, until, log):
        doi = (w.get("doi") or "").lower().replace("https://doi.org/", "")
        if not doi:
            dropped["no DOI"] += 1
            continue
        if doi in recs:
            recs[doi]["server_groups"].append(gid)
            continue
        src = ((w.get("primary_location") or {}).get("source") or {})
        j = next((by_issn[i] for i in (src.get("issn") or []) if i in by_issn), None)
        if j is None:
            dropped["other journal"] += 1
            continue
        r = {"doi": doi, "title": (w.get("title") or "").strip(), "venue": j["short"], "online_date": w.get("publication_date"),
             "authors": [a["author"]["display_name"] for a in (w.get("authorships") or []) if (a.get("author") or {}).get("display_name")],
             "abstract": openalex.rebuild(w.get("abstract_inverted_index")), "oa_type": w.get("type"),
             "openalex": w.get("id"), "server_groups": [gid], "biblio": w.get("biblio") or {}}
        if is_front_matter(r, front, jnames):
            dropped["front matter / no authors"] += 1
            continue
        recs[doi] = r
    return check(cfg, list(recs.values()), m, rules), dropped


def check(cfg, recs, m=None, rules=None):
    """Local check of fetched records: matched terms, strength, flags, our own area tags."""
    m, rules = m or Matcher(cfg), rules or Rules()
    admit = set(cfg.get("admit") or ["strong", "medium"])
    for r in recs:
        r["match"], r["strength"] = m.match(r["title"], r["abstract"], r["venue"])
        r["admit"] = r["strength"] in admit
        # short commentary (News & Views, research highlights, "How we made …"): few authors and no real abstract
        r["comment_like"] = len(r["authors"]) <= 2 and len(r.get("abstract") or "") < 400
        res = rules.classify(r["title"], r["abstract"] or "", r["venue"])
        r["areas"] = [rules.by_id[t]["name"] for t in res["tags"] if t.startswith("area/")]
        r["tier"] = res["tier"]
    return recs


def shorts():
    return [j["short"] for j in load()["journals"]]


def to_record(r, run_date):
    """Archive record (same fields as Crossref records) for an admitted hit."""
    b = r.get("biblio") or {}
    fp, lp = b.get("first_page"), b.get("last_page")
    groups = {g["id"]: g["name"] for g in load()["groups"]}
    ab = r.get("abstract")
    return {"doi": r["doi"], "title": r["title"], "authors": r["authors"], "venue": r["venue"],
            "online_date": r.get("online_date"), "issue_date": None, "volume": b.get("volume"), "issue": b.get("issue"),
            "pages": f"{fp}-{lp}" if fp and lp and fp != lp else fp, "url": f"https://doi.org/{r['doi']}",
            "first_seen": run_date, "abstract": ab, "abstract_source": "openalex" if ab else None,
            "abstract_status": "ok" if ab else "pending", "abstract_attempts": 0, "abstract_last_try": None,
            "updated": run_date, "openalex": r.get("openalex"),
            "kw": {"groups": [groups.get(g, g) for g, m in r["match"].items() if not m.get("no_context")] or ["OpenAlex 摘要命中"],
                   "strength": r["strength"]}}


def update_store(store, run_date, since, until, log=print, prune=False):
    """Search the general journals for since..until, add admitted papers, refresh known ones. Returns a summary."""
    cfg = load()
    recs, dropped = collect(cfg, since, until, log)
    run_date = run_date if isinstance(run_date, str) else run_date.isoformat()
    new, refreshed, keep = [], 0, set()
    for r in recs:
        if not r["admit"]:
            continue
        keep.add(r["doi"])
        old = store.get(r["doi"])
        if old is None:
            store.put(to_record(r, run_date))
            new.append(r["doi"])
            continue
        rec = to_record(r, run_date)
        changed = old.get("kw") != rec["kw"]
        old["kw"] = rec["kw"]
        if rec["abstract"] and old.get("abstract_status") != "ok":
            old.update({"abstract": rec["abstract"], "abstract_source": "openalex", "abstract_status": "ok"})
            changed = True
        for k in ("volume", "issue", "pages"):
            if rec[k] and not old.get(k):
                old[k] = rec[k]; changed = True
        if changed:
            old["updated"] = run_date
            store.put(old)
            refreshed += 1
    pruned = []
    if prune:
        mine = set(j["short"] for j in cfg["journals"])
        pruned = [r["doi"] for r in store.records() if r.get("venue") in mine and r["doi"] not in keep
                  and since <= (r.get("online_date") or "") <= until]
        for d in pruned:
            store.remove(d)
    out = {"hits": len(recs), "admitted": len(keep), "new": new, "refreshed": refreshed, "pruned": len(pruned),
           "dropped": dict(dropped)}
    log(f"general journals {since}..{until}: {len(recs)} hits, {len(keep)} admitted, {len(new)} new, "
        f"{refreshed} refreshed, {len(pruned)} pruned")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", metavar="OUT", help="write hits for review to this folder; the archive is not touched")
    ap.add_argument("--recheck", metavar="OUT", help="redo only the local check on OUT/hits.json (no requests)")
    ap.add_argument("--import", dest="do_import", action="store_true", help="put admitted papers into the archive")
    ap.add_argument("--prune", action="store_true", help="with --import: drop general-journal papers the rules no longer admit")
    ap.add_argument("--from", dest="since", default="2018-01-01")
    ap.add_argument("--until", default=util.today().isoformat())
    a = ap.parse_args(argv)
    cfg = load()
    if a.do_import:
        from .run import load_state, save_state
        from .store import Store
        store, state = Store(), load_state()
        g = update_store(store, util.today(), a.since, a.until, prune=a.prune)
        store.save()
        util.log_event("general", store, new=g["new"], removed=g["pruned"], note=f"{a.since}..{a.until}")
        if a.until >= util.today().isoformat():
            state.setdefault("general", {})["last_ok"] = util.today().isoformat()
            save_state(state)
        return
    if a.recheck:
        a.dry_run = a.recheck
        recs = check(cfg, json.load(open(os.path.join(a.recheck, "hits.json"), encoding="utf-8")))
        old = json.load(open(os.path.join(a.recheck, "summary.json"), encoding="utf-8"))
        dropped, a.since, a.until = old["dropped"], old["from"], old["until"]
    else:
        recs, dropped = collect(cfg, a.since, a.until)
    recs.sort(key=lambda r: (STRENGTH.index(r["strength"]), -(int((r["online_date"] or "0000-00-00").replace("-", "")))))
    os.makedirs(a.dry_run, exist_ok=True)
    with open(os.path.join(a.dry_run, "hits.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(recs, fh, ensure_ascii=False)
    summ = collections.defaultdict(collections.Counter)
    for r in recs:
        summ[r["venue"]][r["strength"]] += 1
        summ[r["venue"]]["admit" if r["admit"] else "reject"] += 1
        for gid in r["match"]:
            summ[r["venue"]]["g:" + gid] += 1
    summary = {"generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "from": a.since, "until": a.until,
               "total": len(recs), "dropped": dict(dropped), "by_journal": {k: dict(v) for k, v in summ.items()},
               "journals": cfg["journals"], "groups": [{"id": g["id"], "name": g["name"]} for g in cfg["groups"]],
               "admit_rule": cfg.get("admit"), "admitted": sum(1 for r in recs if r["admit"])}
    with open(os.path.join(a.dry_run, "summary.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    c = collections.Counter(r["strength"] for r in recs)
    print(f"{'recheck' if a.recheck else 'dry run'} {a.since}..{a.until}: {len(recs)} papers ({dict(c)}), "
          f"admitted {summary['admitted']}, comment-like {sum(1 for r in recs if r['comment_like'])}, dropped {dict(dropped)}")


if __name__ == "__main__":
    main()
