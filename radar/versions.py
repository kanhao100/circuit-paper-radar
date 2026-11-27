"""Link conference papers to their later journal versions (e.g. ISSCC paper -> JSSC extension). Run by hand:

python -m radar.versions            # match and write data/versions.json
python -m radar.versions --sample 40  # also print random pairs per score band, to check the threshold

A pair needs: half the authors' family names shared (of the shorter list), journal version online
in the conference year or up to 2 years later, and title similarity >= MIN_SIM.
Each journal paper keeps only its best conference match. Not part of the weekly run; build.py reads the file.
"""
import argparse
import collections
import difflib
import json
import os
import random
import re

from .store import Store
from .util import DATA

OUT = os.path.join(DATA, "versions.json")
MIN_SIM = 0.75
MIN_AUTHORS = 0.5
STOP = {"a", "an", "the", "of", "for", "and", "with", "in", "on", "using", "based", "to", "by"}


def fam(authors):
    return {a.split()[-1].lower() for a in authors or [] if a.split()}


def norm(t):
    return " ".join(w for w in re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).split() if w not in STOP)


def year_of(r):
    return int((r.get("online_date") or str(r.get("year") or ""))[:4] or 0)


def match(store, kinds):
    conf, jour = [], []
    for r in store.records():
        k = kinds.get(r.get("venue"))
        (conf if k == "conference" else jour if k == "journal" else []).append(r)
    by_name = collections.defaultdict(list)
    for c in conf:
        c["_f"], c["_t"], c["_y"] = fam(c.get("authors")), norm(c["title"]), year_of(c)
        for n in c["_f"]:
            by_name[n].append(c)
    pairs = []
    for j in jour:
        jf = fam(j.get("authors"))
        if not jf:
            continue
        jt, jy, best = norm(j["title"]), year_of(j), None
        seen = set()
        for n in jf:
            for c in by_name[n]:
                if id(c) in seen:
                    continue
                seen.add(id(c))
                if not (0 <= jy - c["_y"] <= 2):
                    continue
                if len(jf & c["_f"]) / min(len(jf), len(c["_f"])) < MIN_AUTHORS:
                    continue
                sm = difflib.SequenceMatcher(None, jt, c["_t"])
                if sm.real_quick_ratio() < 0.6 or sm.quick_ratio() < 0.6:
                    continue
                s = sm.ratio()
                if s >= 0.6 and (best is None or s > best[0]):
                    best = (s, c)
        if best:
            pairs.append((round(best[0], 3), best[1], j))
    return pairs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=0)
    a = ap.parse_args(argv)
    from . import util
    v = util.load_yaml("venues.yaml")
    kinds = {x["short"]: "journal" for x in v.get("journals", [])}
    kinds.update({x["short"]: "conference" for x in v.get("conferences", [])})
    pairs = match(Store(), kinds)
    if a.sample:
        random.seed(1)
        for lo, hi in [(0.6, 0.7), (0.7, 0.75), (0.75, 0.85), (0.85, 1.01)]:
            band = [p for p in pairs if lo <= p[0] < hi]
            print(f"\n=== {lo}-{hi}: {len(band)} pairs ===")
            for s, c, j in random.sample(band, min(a.sample, len(band))):
                print(f"{s:.2f} {c['venue']} {c['_y']} | {c['title'][:90]}\n     {j['venue']} {year_of(j)} | {j['title'][:90]}")
    kept = [p for p in pairs if p[0] >= MIN_SIM]
    links = [{"conf": c["doi"], "journal": j["doi"], "score": s} for s, c, j in
             sorted(kept, key=lambda p: (p[1]["doi"], p[2]["doi"]))]
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"min_sim": MIN_SIM, "pairs": links}, fh, ensure_ascii=False, indent=0)
    from . import util as _u
    _u.log_event("versions", note=f"会议版↔期刊版匹配 {len(kept)} 对（标题相似度 ≥ {MIN_SIM}）")
    cnt = collections.Counter((c["venue"], j["venue"]) for s, c, j in kept)
    print(f"\nversions: {len(pairs)} candidates, {len(kept)} kept (score >= {MIN_SIM}) -> {OUT}")
    print(", ".join(f"{a}->{b} {n}" for (a, b), n in cnt.most_common(12)))


if __name__ == "__main__":
    main()
