"""Online dates of conference papers: use the publisher's date, never a preprint's.

dblp gives conference papers no date, so openalex.py and s2.py fill it in while looking for abstracts. For a paper that
was posted on arXiv first, their date can be the preprint's (a DAC 2018 paper dated 2017). So a date from them is not
written when it falls before the edition year, or when the paper has an arXiv version (known from Semantic Scholar).
Those papers are looked up on Crossref instead, all of them together at the end of the fill, many DOIs per request.
A paper Crossref cannot date stays undated and is listed under its edition year.

Dates taken from a conference's own program (DOI "prog:...") are intended and never touched.

python -m radar.confdates [--dry-run]
    re-check the archived conference papers dated before their edition year, and move those whose DOI was registered
    two or more months after that date to the publisher's date. Running it again changes nothing.
"""
import sys

from . import crossref, util

LATE_MONTHS = 2


def is_conference(rec):
    return bool(rec.get("year") and (rec.get("dblp") or rec.get("conf")) and not rec["doi"].startswith("prog:"))


def doubtful(rec, date, arxiv=False):
    """Should this date from OpenAlex / Semantic Scholar be checked with the publisher instead of being written?"""
    return is_conference(rec) and (arxiv or int(date[:4]) < int(rec["year"]))


def set_date(store, rec, date):
    store.remove(rec["doi"])          # first, while the record still points at its old shard file
    rec["online_date"] = date
    store.put(rec)


def resolve(recs, store, log):
    """Date the papers held back during a fill, from Crossref. Returns how many got a date."""
    recs = [r for r in recs if not r.get("online_date")]
    if not recs:
        return 0
    found = crossref.publisher_dates([r["doi"] for r in recs], errors=log["errors"])
    n = 0
    for r in recs:
        if r["doi"] in found:
            set_date(store, r, found[r["doi"]]["date"])
            n += 1
    return n


def months_between(a, b):
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])


def main(argv=None):
    from .store import Store
    dry = "--dry-run" in (sys.argv[1:] if argv is None else argv)
    store = Store()
    recs = sorted((r for r in store.records() if is_conference(r) and r.get("online_date")
                   and int(r["online_date"][:4]) < int(r["year"])), key=lambda r: (r["online_date"], r["doi"]))
    errors = []
    found = crossref.publisher_dates([r["doi"] for r in recs], errors=errors)
    fixed = kept = missing = 0
    for r in recs:
        c = found.get(r["doi"])
        if not c:
            missing += 1
        elif months_between(r["online_date"], c["created"]) >= LATE_MONTHS and c["date"] > r["online_date"]:
            print(f"  {r['venue']:8} {r['year']}  {r['online_date']} -> {c['date']} ({c['field']})  {r['title'][:60]}")
            fixed += 1
            if not dry:
                r["updated"] = util.today().isoformat()
                set_date(store, r, c["date"])
        else:
            kept += 1
    if not dry:
        store.save()
    print(f"conference papers dated before their edition year: {len(recs)}; "
          f"{'would fix' if dry else 'fixed'} {fixed}, kept {kept}, not on Crossref {missing}, errors {errors}")


if __name__ == "__main__":
    main()
