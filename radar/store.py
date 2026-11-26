"""Paper archive: JSON Lines files sharded by online month (data/papers/YYYY/YYYY-MM.jsonl), keyed by DOI.

Only shards that changed are rewritten. Lines are sorted by (online_date, doi) and keys are sorted,
so git diffs stay small and readable.
"""
import glob
import json
import os

from .util import DATA

PAPERS = os.path.join(DATA, "papers")


def shard_of(rec):
    if rec.get("online_date"):
        return rec["online_date"][:7]
    if rec.get("year"):                      # conference paper not yet dated: one shard per year
        return f"{rec['year']}-conf"
    return (rec.get("first_seen") or "0000-00")[:7]


class Store:
    def __init__(self):
        self.by_doi = {}
        self.dirty = set()
        for path in sorted(glob.glob(os.path.join(PAPERS, "*", "*.jsonl"))):
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        rec = json.loads(line)
                        self.by_doi[rec["doi"]] = rec

    def __len__(self):
        return len(self.by_doi)

    def get(self, doi):
        return self.by_doi.get(doi)

    def put(self, rec):
        old = self.by_doi.get(rec["doi"])
        if old is not None and shard_of(old) != shard_of(rec):
            self.dirty.add(shard_of(old))
        self.by_doi[rec["doi"]] = rec
        self.dirty.add(shard_of(rec))

    def remove(self, doi):
        rec = self.by_doi.pop(doi, None)
        if rec is not None:
            self.dirty.add(shard_of(rec))

    def touch(self, rec):
        self.dirty.add(shard_of(rec))

    def records(self):
        return self.by_doi.values()

    def save(self):
        groups = {}
        for rec in self.by_doi.values():
            groups.setdefault(shard_of(rec), []).append(rec)
        for month in sorted(self.dirty):
            path = os.path.join(PAPERS, month[:4], f"{month}.jsonl")
            recs = sorted(groups.get(month, []), key=lambda r: (r.get("online_date") or "", r["doi"]))
            if not recs:
                if os.path.exists(path):
                    os.remove(path)
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                for rec in recs:
                    fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
        n = len(self.dirty)
        self.dirty.clear()
        return n
