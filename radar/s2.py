"""Second abstract source: Semantic Scholar (graph API, batch endpoint, no key needed).

OpenAlex has no abstract for some IEEE and ACM papers (and does not know some conference DOIs at all); Semantic Scholar
often does (a 2026-11-27 sample: 10 of 10). openalex.fill_abstracts() sends whatever it could not fill here, up to
500 DOIs per request. Missing dates of conference papers are filled from Semantic Scholar's publicationDate too.

python -m radar.s2      fill every pending paper now (ignores the retry schedule), then save the archive
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from . import util

API = "https://api.semanticscholar.org/graph/v1/paper/batch"
BATCH = 500


def post_json(url, params, body, delay=2.0):
    """POST JSON with the same polite backoff as util.get_json (429/5xx/network errors)."""
    url = url + "?" + urllib.parse.urlencode(params)
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers={
        "User-Agent": util.SETTINGS["user_agent"], "Accept": "application/json", "Content-Type": "application/json"})
    last = None
    for attempt in range(util.SETTINGS["max_retries"] + 1):
        time.sleep(delay)
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503, 504):
                ra = e.headers.get("Retry-After")
                wait = float(ra) if ra and ra.isdigit() else 5 * (2 ** attempt)
                if wait > 300:
                    raise util.HttpError(f"{e.code} with Retry-After {ra}s: Semantic Scholar batch") from e
                time.sleep(wait)
                continue
            raise util.HttpError(f"HTTP {e.code}: Semantic Scholar batch") from e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
            time.sleep(5 * (2 ** attempt))
    raise util.HttpError(f"giving up after retries: {last}: Semantic Scholar batch")


def fill(recs, store, log):
    """Try Semantic Scholar for these pending records. Returns the DOIs that got an abstract."""
    filled = []
    for i in range(0, len(recs), BATCH):
        batch = recs[i:i + BATCH]
        try:
            data = post_json(API, {"fields": "abstract,publicationDate"}, {"ids": ["DOI:" + r["doi"] for r in batch]})
        except util.HttpError as e:          # rate limit or outage: the papers stay pending for the next run
            log["errors"].append(f"Semantic Scholar: {e}")
            break
        for r, p in zip(batch, data or []):
            if not p:
                continue
            ab = (p.get("abstract") or "").strip()
            if len(ab) >= 80 and r.get("abstract_status") != "ok":
                r["abstract"], r["abstract_source"], r["abstract_status"] = ab, "s2", "ok"
                filled.append(r["doi"])
            if not r.get("online_date") and p.get("publicationDate"):
                store.remove(r["doi"])          # moves from the per-year shard to its month shard
                r["online_date"] = p["publicationDate"]
                store.put(r)
            else:
                store.touch(r)
    return filled


def main():
    from .store import Store
    store = Store()
    todo = [r for r in store.records() if r.get("abstract_status") == "pending"]
    log = {"errors": []}
    filled = fill(todo, store, log)
    store.save()
    util.log_event("abstracts", store, filled=filled, errors=log["errors"], note="Semantic Scholar")
    left = sum(1 for r in store.records() if r.get("abstract_status") == "pending")
    print(f"Semantic Scholar: tried {len(todo)}, filled {len(filled)}, still pending {left}, errors {log['errors']}")


if __name__ == "__main__":
    main()
