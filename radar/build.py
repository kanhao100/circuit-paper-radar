"""Regenerate site/data/ from the archive. Tags are computed here, from config/rules.yaml, every time.

site/data/index.json      one light entry per paper (no abstract), newest first
site/data/abs/YYYY-MM.json  {doi: abstract} for papers that went online in that month
site/data/meta.json       tiers, areas, venues, run summaries
"""
import datetime as dt
import glob
import json
import os

from . import util
from .classify import Rules
from .store import Store, shard_of

OUT = os.path.join(util.SITE, "data")


def build():
    rules, store = Rules(), Store()
    venues = util.load_yaml("venues.yaml")["journals"]
    os.makedirs(os.path.join(OUT, "abs"), exist_ok=True)
    index, abstracts = [], {}
    for r in store.records():
        res = rules.classify(r["title"], r.get("abstract") or "", r["venue"])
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
                      "ab": r.get("abstract_status"), "tries": r.get("abstract_attempts", 0), "m": m})
        if r.get("abstract"):
            abstracts.setdefault(m, {})[r["doi"]] = r["abstract"]
    index.sort(key=lambda x: (x["d"] or "", x["id"]), reverse=True)
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in index) + "\n]\n")
    keep = set()
    for m, d in abstracts.items():
        p = os.path.join(OUT, "abs", f"{m}.json")
        keep.add(os.path.abspath(p))
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(d, fh, ensure_ascii=False, sort_keys=True)
    for p in glob.glob(os.path.join(OUT, "abs", "*.json")):
        if os.path.abspath(p) not in keep:
            os.remove(p)
    runs = []
    for p in sorted(glob.glob(os.path.join(util.DATA, "runs", "*.json")), reverse=True):
        with open(p, encoding="utf-8") as fh:
            lg = json.load(fh)
        runs.append({"date": lg["date"], "backfill": lg.get("backfill", False), "new": len(lg["new"]),
                     "filled": len(lg["filled"]), "pending": lg.get("pending_after"), "errors": lg["errors"][:5],
                     "tier_changes": lg["tier_changes"]})
    meta = {"generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "total": len(index),
            "tiers": [o["name"] for o in rules.tier_cfg["order"]],
            "areas": [t["name"] for t in rules.tags if t["dim"] == "area"],
            "dims": rules.dimensions, "venues": [{"short": v["short"], "name": v["name"]} for v in venues], "runs": runs}
    with open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    print(f"build: {len(index)} papers, {sum(len(d) for d in abstracts.values())} abstracts in {len(abstracts)} month files")
