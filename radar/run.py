"""Entry point.

python -m radar.run update   fetch new papers + retry missing abstracts, write data/
python -m radar.run build    re-tag everything with config/rules.yaml and regenerate site/data/
python -m radar.run all      update, then build  (what the weekly workflow runs)
Options: --date YYYY-MM-DD (pretend today, for testing), --only JSSC,TCAS-I (limit venues),
         --verify (build: check the incremental classification against a from-scratch run)
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

from . import build, crossref, openalex, util
from .classify import Rules
from .store import Store

STATE = os.path.join(util.DATA, "state.json")
RUNS = os.path.join(util.DATA, "runs")


def load_state():
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as fh:
            return json.load(fh)
    return {"venues": {}}


def save_state(state):
    with open(STATE, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=1, sort_keys=True)


_CONF_FRONT = re.compile(util.SETTINGS["front_matter_conference_regex"]) if util.SETTINGS.get("front_matter_conference_regex") else None
_VENUE_FRONT = {k: re.compile(v) for k, v in (util.SETTINGS.get("front_matter_by_venue") or {}).items()}


def is_front_matter(rec, front, jnames):
    """Covers, tables of contents, society notices, editorials, corrections: no authors or a front-matter title.
    Conference records (a dblp key, or conf: crossref from radar.procs) also drop keynotes and tutorials; some venues have extra patterns."""
    t = (rec.get("title") or "").strip()
    if not t or not rec.get("authors") or front.search(t) or t.lower() in jnames:
        return True
    if (rec.get("dblp") or rec.get("conf")) and _CONF_FRONT is not None and _CONF_FRONT.search(t):
        return True
    vf = _VENUE_FRONT.get(rec.get("venue"))
    return bool(vf is not None and vf.search(t))


def configured_venues():
    """Every venue the site shows: journals and conferences in venues.yaml, plus the keyword-filtered general journals."""
    vy = util.load_yaml("venues.yaml")
    known = {v["short"] for v in (vy.get("journals") or []) + (vy.get("conferences") or [])}
    if os.path.exists(os.path.join(util.CONFIG, "general.yaml")):
        known |= {j["short"] for j in util.load_yaml("general.yaml")["journals"]}
    return known


def purge(store, front, jnames, known=None):
    """Drop archived entries that the current front-matter rules reject, and (with `known`) papers of
    venues no longer listed in config/venues.yaml. Returns the number removed."""
    gone = [r["doi"] for r in store.records()
            if is_front_matter(r, front, jnames) or (known is not None and r.get("venue") not in known)]
    for doi in gone:
        store.remove(doi)
    return len(gone)


def clean():
    s = util.SETTINGS
    venues = util.load_yaml("venues.yaml")["journals"]
    store = Store()
    n = purge(store, re.compile(s["front_matter_regex"]), {v["name"].lower() for v in venues}, configured_venues())
    store.save()
    print(f"clean: removed {n} front-matter or unlisted-venue entries, {len(store)} papers left")


def update(run_date, only=None):
    s = util.SETTINGS
    venues = util.load_yaml("venues.yaml")["journals"]
    if only:
        venues = [v for v in venues if v["short"] in only]
    front = re.compile(s["front_matter_regex"])
    jnames = {v["name"].lower() for v in venues}
    rules = Rules()
    store, state = Store(), load_state()
    log = {"date": run_date.isoformat(), "new": [], "updated": 0, "filled": [], "tier_changes": [],
           "gave_up": 0, "errors": [], "per_venue": {}}
    backfill = not state["venues"]
    log["backfill"] = backfill
    log["purged"] = purge(store, front, {v["name"].lower() for v in util.load_yaml("venues.yaml")["journals"]},
                          configured_venues())

    for v in venues:
        vs = state["venues"].get(v["short"], {})
        last_ok = util.parse_date(vs.get("last_ok"))
        if last_ok:
            since = last_ok - dt.timedelta(days=s["overlap_days"])
            update_since = since
        else:
            since, update_since = util.parse_date(str(s["backfill_from"])), None
        try:
            recs = crossref.fetch_venue(v, since.isoformat(), run_date.isoformat(),
                                        update_since and update_since.isoformat(), errors=log["errors"])
        except util.HttpError as e:
            log["errors"].append(f"Crossref {v['short']}: {e}")
            continue
        n_new = 0
        for r in recs:
            if is_front_matter(r, front, jnames):
                continue
            abstract = r.pop("_abstract")
            old = store.get(r["doi"])
            if old is None and (r.get("online_date") or "9999") < str(s["backfill_from"]):
                continue  # an old paper that only showed up because its metadata was re-deposited
            if old is None:
                r.update({"first_seen": run_date.isoformat(), "abstract": abstract,
                          "abstract_source": "crossref" if abstract else None,
                          "abstract_status": "ok" if abstract else "pending",
                          "abstract_attempts": 0, "abstract_last_try": None, "updated": run_date.isoformat()})
                store.put(r)
                log["new"].append(r["doi"])
                n_new += 1
            else:
                changed = False
                for k in ("title", "authors", "issue_date", "volume", "issue", "pages"):
                    if r.get(k) and r[k] != old.get(k):
                        old[k] = r[k]; changed = True
                if not old.get("online_date") and r.get("online_date"):
                    old["online_date"] = r["online_date"]; changed = True
                if abstract and old.get("abstract_status") != "ok":
                    before = rules.classify(old["title"], old.get("abstract") or "", old["venue"])["tier"]
                    old.update({"abstract": abstract, "abstract_source": "crossref", "abstract_status": "ok"})
                    after = rules.classify(old["title"], abstract, old["venue"])["tier"]
                    log["filled"].append(old["doi"])
                    if before != after:
                        log["tier_changes"].append({"doi": old["doi"], "from": before, "to": after})
                    changed = True
                if changed:
                    old["updated"] = run_date.isoformat()
                    store.put(old)
                    log["updated"] += 1
        state["venues"][v["short"]] = {"last_ok": run_date.isoformat()}
        log["per_venue"][v["short"]] = {"fetched": len(recs), "new": n_new}
        print(f"  {v['short']:12} fetched {len(recs):4}  new {n_new:4}", flush=True)

    # general journals (Nature Communications, Science Advances, ...): keyword search on OpenAlex, admitted papers only.
    # The window looks back 30 days, since OpenAlex can index a paper some days after its publication date.
    if os.path.exists(os.path.join(util.CONFIG, "general.yaml")):
        from . import general
        if not only or set(only) & set(general.shorts()):
            gs = state.setdefault("general", {})
            last = util.parse_date(gs.get("last_ok"))
            gsince = (last - dt.timedelta(days=30)) if last else util.parse_date(str(s["backfill_from"]))
            try:
                g = general.update_store(store, run_date, gsince.isoformat(), run_date.isoformat())
                log["new"] += g["new"]
                log["general"] = dict(g, new=len(g["new"]))
                gs["last_ok"] = run_date.isoformat()
            except util.HttpError as e:
                log["errors"].append(f"OpenAlex general journals: {e}")

    # retry missing abstracts (new papers are included: most get one within a few days)
    pending_before = {r["doi"]: rules.classify(r["title"], "", r["venue"])["tier"]
                      for r in store.records() if r.get("abstract_status") == "pending"}
    filled, gave_up, tried = openalex.fill_abstracts(store, run_date, log)
    for doi in filled:
        r = store.get(doi)
        after = rules.classify(r["title"], r["abstract"], r["venue"])["tier"]
        if pending_before.get(doi) and pending_before[doi] != after and doi not in log["new"]:
            log["tier_changes"].append({"doi": doi, "from": pending_before[doi], "to": after})
    log["filled"] += filled
    log["gave_up"] = len(gave_up)
    log["abstract_tried"] = tried
    log["pending_after"] = sum(1 for r in store.records() if r.get("abstract_status") == "pending")
    log["total"] = len(store)

    shards = store.save()
    save_state(state)
    os.makedirs(RUNS, exist_ok=True)
    with open(os.path.join(RUNS, f"{run_date.isoformat()}.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(log, fh, ensure_ascii=False, indent=1)
    util.log_event("weekly", store, new=log["new"], filled=log["filled"], removed=log["purged"], errors=log["errors"],
                   note=f"{len(venues)} journals" + (f", only {','.join(sorted(only))}" if only else ""))
    print(f"update {run_date}: new {len(log['new'])}, metadata updates {log['updated']}, abstracts filled {len(log['filled'])} "
          f"(tried {tried}), still pending {log['pending_after']}, gave up {log['gave_up']}, tier changes {len(log['tier_changes'])}, "
          f"shards written {shards}, errors {len(log['errors'])}")
    for e in log["errors"]:
        print("  error:", e)
    return log


def history(run_date):
    """Run pending requests from config/backfill.yaml (older papers for chosen journals), then fill abstracts."""
    cfg = util.load_yaml("backfill.yaml") if os.path.exists(os.path.join(util.CONFIG, "backfill.yaml")) else {}
    state = load_state()
    done = state.setdefault("backfills", {})
    reqs = cfg.get("requests") or []
    cancelled = {r["id"] for r in reqs if r.get("cancel")}
    if cancelled:
        st0 = Store()
        gone = [x["doi"] for x in st0.records() if x.get("history") in cancelled]
        for d in gone:
            st0.remove(d)
        st0.save()
        for c in cancelled:
            done[c] = {"complete": True, "cancelled": True}
        save_state(state)
        print(f"history: removed {len(gone)} papers from cancelled requests {sorted(cancelled)}")
    todo = [r for r in reqs if not r.get("cancel") and not done.get(r["id"], {}).get("complete")]
    if not todo:
        print("history: no pending backfill requests")
        return None
    s = util.SETTINGS
    allv = {v["short"]: v for v in util.load_yaml("venues.yaml")["journals"]}
    front = re.compile(s["front_matter_regex"])
    jnames = {v["name"].lower() for v in allv.values()}
    store, rules = Store(), Rules()
    log = {"date": run_date.isoformat(), "new": [], "updated": 0, "filled": [], "tier_changes": [],
           "gave_up": 0, "errors": [], "per_venue": {}, "backfill": True, "history": [r["id"] for r in todo]}
    log["purged"] = purge(store, front, jnames, configured_venues())
    for req in todo:
        st = done.setdefault(req["id"], {"venues_done": []})
        for short in req["venues"]:
            if short in st["venues_done"]:
                continue
            v = allv.get(short)
            if not v:
                log["errors"].append(f"backfill {req['id']}: unknown venue {short}")
                continue
            try:
                recs = crossref.fetch_venue(v, str(req["from"]), str(req["until"]))
            except util.HttpError as e:
                log["errors"].append(f"Crossref {short} ({req['id']}): {e}")
                continue
            n_new = 0
            for r in recs:
                if is_front_matter(r, front, jnames) or store.get(r["doi"]):
                    continue
                if (r.get("online_date") or "9999") < str(req["from"]):
                    continue          # an older paper whose DOI was only re-registered in the window

                abstract = r.pop("_abstract")
                r.update({"first_seen": run_date.isoformat(), "abstract": abstract, "history": req["id"],
                          "abstract_source": "crossref" if abstract else None,
                          "abstract_status": "ok" if abstract else "pending",
                          "abstract_attempts": 0, "abstract_last_try": None, "updated": run_date.isoformat()})
                store.put(r)
                log["new"].append(r["doi"])
                n_new += 1
            st["venues_done"].append(short)
            log["per_venue"][short] = {"fetched": len(recs), "new": n_new}
            print(f"  history {short:14} fetched {len(recs):6}  new {n_new:6}", flush=True)
            store.save()                      # keep progress if a later venue fails or the job times out
            save_state(state)
        st["complete"] = all(x in st["venues_done"] for x in req["venues"])
    filled, gave_up, tried = openalex.fill_abstracts(store, run_date, log)
    log["filled"] += filled
    log["gave_up"] = len(gave_up)
    log["abstract_tried"] = tried
    log["pending_after"] = sum(1 for r in store.records() if r.get("abstract_status") == "pending")
    log["total"] = len(store)
    store.save()
    save_state(state)
    os.makedirs(RUNS, exist_ok=True)
    with open(os.path.join(RUNS, f"{run_date.isoformat()}-history.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(log, fh, ensure_ascii=False, indent=1)
    util.log_event("history", store, new=log["new"], filled=log["filled"], removed=log["purged"], errors=log["errors"],
                   note=", ".join(log["history"]))
    print(f"history {run_date}: new {len(log['new'])}, abstracts filled {len(filled)} (tried {tried}), "
          f"still pending {log['pending_after']}, errors {len(log['errors'])}")
    for e in log["errors"]:
        print("  error:", e)
    return log


def fill_new(run_date):
    """Abstracts for papers never tried yet (for example just imported from dblp), so they need not wait for Sunday.
    Run on push; tries every pending paper that is due, the same as the weekly run."""
    store = Store()
    if not any(r.get("abstract_status") == "pending" and not r.get("abstract_attempts") for r in store.records()):
        return
    log = {"errors": []}
    filled, gave_up, tried = openalex.fill_abstracts(store, run_date, log)
    store.save()
    pending = sum(1 for r in store.records() if r.get("abstract_status") == "pending")
    if tried:
        util.log_event("push", store, filled=filled, errors=log["errors"])
    print(f"abstracts for new papers: filled {len(filled)} (tried {tried}), still pending {pending}, errors {len(log['errors'])}")
    for e in log["errors"]:
        print("  error:", e)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["update", "build", "all", "clean", "history", "push"])
    ap.add_argument("--date", help="pretend today is this date (YYYY-MM-DD)")
    ap.add_argument("--only", help="comma-separated venue short names")
    ap.add_argument("--verify", action="store_true", help="build: also classify everything from scratch and compare with the cached result")
    a = ap.parse_args(argv)
    run_date = util.parse_date(a.date) if a.date else util.today()
    only = set(a.only.split(",")) if a.only else None
    if a.cmd in ("update", "all"):
        log = update(run_date, only)
        if not log["per_venue"]:
            print("every Crossref query failed; not rebuilding")
            sys.exit(1)
    if a.cmd == "clean":
        clean()
    if a.cmd in ("history", "push"):          # push: run pending history requests (if any), then rebuild
        history(run_date)
    if a.cmd == "push":                        # papers added by hand (dblp import) get their abstracts now
        fill_new(run_date)
    if a.cmd in ("build", "all", "clean", "history", "push"):
        build.build(verify=a.verify)


if __name__ == "__main__":
    main()
