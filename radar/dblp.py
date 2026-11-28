"""Import conference papers from the dblp full dump (dblp.xml.gz) into the archive.

python -m radar.dblp path/to/dblp.xml.gz [--from-year 2018]

Venues come from config/venues.yaml -> conferences (field `dblp`: list of dblp keys such as isscc).
New papers enter with abstract_status=pending; the weekly run fills abstracts (and dates) from OpenAlex.
Papers already in the archive are left alone, so re-running with a newer dump only adds new ones.
"""
import argparse
import gzip
import html
import re

from . import util
from .run import is_front_matter
from .store import Store

FIELD = re.compile(r"<(author|title|year|pages|booktitle|ee|crossref)(?: [^>]*)?>(.*?)</\1>", re.S)
TAG = re.compile(r"<[^>]+>")
# dblp.xml often ends one record and starts the next on the same line ("</inproceedings><inproceedings key=...>").
# Read line by line without splitting those and the new record looks finished at once and is lost (about half of them).
SPLIT = re.compile(r"(</(?:article|inproceedings|proceedings|book|incollection|phdthesis|mastersthesis|www|data)>)(?=\s*<)")


def _lines(fh):
    for raw in fh:
        if "><" in raw:
            yield from SPLIT.sub(r"\1\n", raw).splitlines(keepends=True)
        else:
            yield raw


def iter_dblp(path, keys):
    keyrx = re.compile(r'<inproceedings [^>]*key="conf/(' + "|".join(map(re.escape, keys)) + r')/([^"]+)"')
    buf, cur = [], None
    with gzip.open(path, "rt", encoding="iso-8859-1", errors="replace") as fh:
        for line in _lines(fh):
            if cur is None:
                m = keyrx.search(line)
                if not m:
                    continue
                cur, buf = (m.group(1), m.group(2)), [line]
            else:
                buf.append(line)
            if "</inproceedings>" in line:
                rec, (k, rest), cur = "".join(buf), cur, None
                f = {"authors": [], "ee": []}
                for tag, val in FIELD.findall(rec):
                    val = html.unescape(TAG.sub("", val)).strip()
                    if tag == "author":
                        f["authors"].append(re.sub(r" \d{4}$", "", val))   # dblp disambiguation suffix
                    elif tag == "ee":
                        f["ee"].append(val)
                    else:
                        f[tag] = val
                f["dblp_key"] = f"conf/{k}/{rest}"
                f["dblp_venue"] = k
                yield f


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dump")
    ap.add_argument("--from-year", type=int, default=2018)
    a = ap.parse_args(argv)
    confs = util.load_yaml("venues.yaml").get("conferences", [])
    short_of = {k: c["short"] for c in confs for k in c["dblp"]}
    front = re.compile(util.SETTINGS["front_matter_regex"])
    left_out = tuple(util.SETTINGS.get("exclude_doi_prefixes") or [])
    store, today = Store(), util.today().isoformat()
    added = skipped = nodoi = 0
    new = []
    for f in iter_dblp(a.dump, list(short_of)):
        year = int(f.get("year") or 0)
        if year < a.from_year:
            continue
        title = f.get("title", "").rstrip(".").strip()
        doi = next((re.sub(r"^https?://(dx\.)?doi\.org/", "", e).lower() for e in f["ee"] if "doi.org/" in e), None)
        if not doi:
            nodoi += 1
            continue
        if is_front_matter({"title": title, "authors": f["authors"], "venue": short_of[f["dblp_venue"]], "dblp": f["dblp_key"]},
                           front, set()):
            skipped += 1
            continue
        if store.get(doi) or doi.startswith(left_out):
            continue
        store.put({"doi": doi, "title": title, "authors": f["authors"], "venue": short_of[f["dblp_venue"]],
                   "year": year, "online_date": None, "issue_date": str(year), "volume": None, "issue": None,
                   "pages": f.get("pages"), "url": f"https://doi.org/{doi}", "dblp": f["dblp_key"],
                   "first_seen": today, "abstract": None, "abstract_source": None, "abstract_status": "pending",
                   "abstract_attempts": 0, "abstract_last_try": None, "updated": today})
        added += 1
        new.append(doi)
    from .programs import retire
    retire(store)                       # program-site entries (prog:...) now listed by dblp
    shards = store.save()
    import datetime as dt, json, os
    from .run import load_state, save_state
    state = load_state()
    state["dblp"] = {"imported": today, "dump_date": dt.date.fromtimestamp(os.path.getmtime(a.dump)).isoformat()}
    save_state(state)
    util.log_event("dblp", store, new=new, note=f"dblp dump {state['dblp']['dump_date']}")
    print(f"dblp import: added {added}, skipped {skipped} (front matter/no authors), no DOI {nodoi}, "
          f"archive now {len(store)}, shards written {shards}")


if __name__ == "__main__":
    main()
