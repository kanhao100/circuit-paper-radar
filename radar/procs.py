"""Fill conference editions that dblp lacks from Crossref, by the exact proceedings (container) title.

Run locally by hand, like radar.dblp; the weekly run does not call it.
config/proceedings.yaml lists the editions: venue, year, container title(s), optional DOI stem.
New papers enter with abstract_status=pending; the next run fills abstracts and dates (OpenAlex, then Semantic Scholar).
Papers already in the archive are skipped, so re-running, or a later dblp import of the same edition, adds nothing twice.

python -m radar.procs --find VENUE YEAR    print the proceedings titles Crossref has near that edition, to add to the list
python -m radar.procs --dry-run            count what each listed edition would add, with the titles dropped as front matter
python -m radar.procs                      import every listed edition, then save the archive
"""
import argparse
import re
from collections import Counter

from . import util
from .crossref import API, SELECT, to_record
from .run import is_front_matter, load_state, save_state
from .store import Store


def iter_container(title):
    """Every proceedings-article whose container title is exactly this, following the cursor."""
    cursor = "*"
    while True:
        data = util.get_json(API, {"filter": f"container-title:{title},type:proceedings-article",
                                   "rows": 200, "cursor": cursor, "select": SELECT}, delay=1.0)
        items = data["message"].get("items", [])
        yield from items
        cursor = data["message"].get("next-cursor")
        if not items or not cursor or len(items) < 200:
            break


def stem(doi):
    return doi.rsplit(".", 1)[0] + "."


def find(venue, year):
    """Top-ranked proceedings titles for '<year> <conference name>', with how many papers each has."""
    params = {"query.container-title": f"{year} {venue['name']}", "rows": 60, "select": "DOI,container-title",
              "filter": f"type:proceedings-article,from-pub-date:{year - 1}-07-01,until-pub-date:{year + 1}-06-30"}
    items = util.get_json(API, params, delay=1.0)["message"]["items"]
    seen = Counter(((i.get("container-title") or [""])[0], stem(i["DOI"].lower())) for i in items)
    for (ct, st), _ in seen.most_common(6):
        n = util.get_json(API, {"filter": f"container-title:{ct},type:proceedings-article", "rows": 0}, delay=1.0)
        print(f"{n['message']['total-results']:6}  {ct}\n        DOI stem {st}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--find", nargs=2, metavar=("VENUE", "YEAR"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    confs = {c["short"]: c for c in util.load_yaml("venues.yaml").get("conferences", [])}
    if a.find:
        find(confs[a.find[0]], int(a.find[1]))
        return
    front = re.compile(util.SETTINGS["front_matter_regex"])
    store, today = Store(), util.today().isoformat()
    total_added, new, editions = 0, [], []
    for ed in util.load_yaml("proceedings.yaml")["editions"]:
        venue, year = confs[ed["venue"]], int(ed["year"])
        titles = ed["container"] if isinstance(ed["container"], list) else [ed["container"]]
        items = {}
        for t in titles:
            for it in iter_container(t):
                if not ed.get("stem") or it["DOI"].lower().startswith(ed["stem"]):
                    items[it["DOI"].lower()] = it
        stems = Counter(stem(d) for d in items)
        added, dropped, present = 0, [], 0
        for it in items.values():
            rec = to_record(it, venue)
            ab = rec.pop("_abstract")
            rec.update({"year": year, "issue_date": str(year), "conf": "crossref"})
            if is_front_matter(rec, front, set()):
                dropped.append(rec["title"])
                continue
            if store.get(rec["doi"]):
                present += 1
                continue
            rec.update({"first_seen": today, "abstract": ab, "abstract_source": "crossref" if ab else None,
                        "abstract_status": "ok" if ab else "pending", "abstract_attempts": 0,
                        "abstract_last_try": None, "updated": today})
            if not a.dry_run:
                store.put(rec)
                new.append(rec["doi"])
            added += 1
        total_added += added
        if added:
            editions.append(f"{venue['short']} {year}")
        print(f"{venue['short']} {year}: Crossref {len(items)}, front matter {len(dropped)}, already in archive {present}, "
              f"{'would add' if a.dry_run else 'added'} {added}" + (f"  (DOI stems: {dict(stems)})" if len(stems) > 1 else ""))
        for t in dropped[:12]:
            print(f"    dropped: {t[:100]}")
        if len(dropped) > 12:
            print(f"    … {len(dropped) - 12} more")
    if a.dry_run:
        print(f"dry run: would add {total_added}")
        return
    from .programs import retire
    retire(store)                       # program-site entries (prog:...) whose real record has now arrived
    shards = store.save()
    state = load_state()
    state["procs"] = {"imported": today}
    save_state(state)
    util.log_event("procs", store, new=new, note=", ".join(editions))
    print(f"Crossref proceedings import: added {total_added}, archive now {len(store)}, shards written {shards}")


if __name__ == "__main__":
    main()
