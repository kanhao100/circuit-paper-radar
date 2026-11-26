"""Incremental classification for build(): reuse earlier results and redo only what changed.

The cache lives in .cache/classify.json (not in git; GitHub Actions keeps it between runs with actions/cache).
If it is missing or unreadable, everything is classified from scratch, so it is always safe to delete it.

What triggers what:
  radar/classify.py edited (normalising, scoring code), or cache format changed
      -> every paper from scratch
  a paper's title, abstract or venue changed (abstract arrived, title corrected)
      -> that paper from scratch
  a tag's patterns changed (ci/cs, unless/only_if, title_only), a tag added, or the scoring section changed
      -> that tag's pattern pass on every paper; other tags reuse their cached results
  tag composition changed (any_of_tags / requires / requires_any / excludes, order, removed tags), tiers, venue flags
      -> the combine-and-tier step on every paper (no regexes, so cheap)
  anything else (tag names, descriptions, dimensions, site code)
      -> nothing is re-run; names are looked up at build time

`verify=True` also classifies every paper from scratch and reports any difference (should be none).
"""
import hashlib
import json
import os
import time

from . import classify as C
from . import util

DIR = os.path.join(util.ROOT, ".cache")
PATH = os.path.join(DIR, "classify.json")
CHANGES = os.path.join(DIR, "last-changes.json")
VERSION = 1


def _code_key():
    with open(C.__file__, encoding="utf-8") as fh:
        return hashlib.sha1(fh.read().encode("utf-8")).hexdigest()[:16]


def paper_key(r):
    s = "\x00".join([r.get("title") or "", r.get("abstract") or "", r.get("venue") or ""])
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:16]


def _load():
    try:
        with open(PATH, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def run(rules, records, verify=False):
    """{doi: {"tags": [...], "tier": str, "node_nm": [...]}} for the given records; prints what was redone."""
    t0 = time.time()
    code, pkeys, ckey = _code_key(), rules.pattern_keys(), rules.composite_key()
    old = _load()
    why = None
    if old.get("version") != VERSION:
        why = "no cache yet" if not old else "cache format changed"
    elif old.get("code") != code:
        why = "radar/classify.py changed"
    if why:
        old = {}
    cached = old.get("papers", {})
    old_pk = old.get("pattern_keys", {})
    rerun = {t for t, k in pkeys.items() if old_pk.get(t) != k} if not why else set()
    recombine_all = (old.get("composite") != ckey) and not why
    n = {"reused": 0, "recombined": 0, "tag_rerun": 0, "new": 0, "text": 0}
    out, keep, changes = {}, {}, []
    for r in records:
        doi, h = r["doi"], paper_key(r)
        c = cached.get(doi)
        if c is None or c["h"] != h:
            tn, an = C.normalize(r.get("title")), C.normalize(r.get("abstract") or "")
            base = rules.base(tn, an)
            nodes = rules.tech_nodes(tn + " . " + an)
            tags, tier = rules.resolve(base, r.get("venue"))
            n["new" if c is None else "text"] += 1
        else:
            base = set(c["b"]) & pkeys.keys()
            nodes = c["n"]
            if rerun:
                tn, an = C.normalize(r.get("title")), C.normalize(r.get("abstract") or "")
                base = (base - rerun) | rules.base(tn, an, only=rerun)
                n["tag_rerun"] += 1
            if recombine_all or base != set(c["b"]):
                tags, tier = rules.resolve(base, r.get("venue"))
                n["recombined"] += 1
            else:
                tags, tier = c["t"], c["tier"]
                n["reused"] += 1
        if c is not None and c["h"] == h and (tags != c["t"] or tier != c["tier"]):
            changes.append({"doi": doi, "venue": r.get("venue"), "title": r.get("title"),
                            "tier_from": c["tier"], "tier_to": tier,
                            "added": [x for x in tags if x not in c["t"]], "removed": [x for x in c["t"] if x not in tags]})
        keep[doi] = {"h": h, "b": sorted(base), "n": nodes, "t": tags, "tier": tier}
        out[doi] = {"tags": tags, "tier": tier, "node_nm": nodes}

    os.makedirs(DIR, exist_ok=True)
    tmp = PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"version": VERSION, "code": code, "pattern_keys": pkeys, "composite": ckey, "papers": keep},
                  fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, PATH)
    with open(CHANGES, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"rules_changed": sorted(rerun), "recombine_all": recombine_all, "from_scratch": why,
                   "changes": changes}, fh, ensure_ascii=False, indent=1)

    if why:
        msg = f"all {len(records)} from scratch ({why})"
    else:
        msg = (f"{n['reused']} reused, {n['new']} new, {n['text']} with changed title/abstract"
               + (f", {len(rerun)} changed tag(s) re-run on {n['tag_rerun']} papers" if rerun else "")
               + (f", combine step redone for {n['recombined']}" if n["recombined"] else ""))
    print(f"classify: {msg}; results changed for {len(changes)} papers "
          f"(tier {sum(1 for c in changes if c['tier_from'] != c['tier_to'])}) [{time.time() - t0:.1f}s]", flush=True)
    if rerun:
        print("  re-run tags:", ", ".join(sorted(rerun)[:12]) + (" …" if len(rerun) > 12 else ""))
    for c in [c for c in changes if c["tier_from"] != c["tier_to"]][:15]:
        print(f"  {c['tier_from']} -> {c['tier_to']}  {c['venue']}  {c['title'][:90]}")
    if changes:
        print(f"  full list: {CHANGES}")

    if verify:
        bad = 0
        for r in records:
            f = rules.classify(r.get("title"), r.get("abstract") or "", r.get("venue"))
            g = out[r["doi"]]
            if f["tags"] != g["tags"] or f["tier"] != g["tier"] or f["node_nm"] != g["node_nm"]:
                bad += 1
                if bad <= 5:
                    print("  verify MISMATCH", r["doi"], set(f["tags"]) ^ set(g["tags"]), f["tier"], g["tier"])
        print(f"verify: {len(records) - bad}/{len(records)} identical to a from-scratch run", flush=True)
        if bad:
            raise SystemExit("verify failed")
    return out
