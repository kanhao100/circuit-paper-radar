"""Fill missing abstracts from OpenAlex (then Semantic Scholar for the rest), with a retry schedule kept in each record."""
import os

from . import confdates, util

API = "https://api.openalex.org/works"


def rebuild(inverted):
    pos = {}
    for word, idxs in (inverted or {}).items():
        for i in idxs:
            pos[i] = word
    text = " ".join(pos[k] for k in sorted(pos))
    return text if len(text) >= 80 else None


def due(rec, run_date, policy):
    """Is this pending record due for another try this run? Returns 'try', 'wait' or 'give_up'."""
    first = util.parse_date(rec.get("first_seen")) or run_date
    age = (run_date - first).days
    if age > policy["give_up_days"]:
        return "give_up"
    if age <= policy["every_run_days"]:
        return "try"
    last = util.parse_date(rec.get("abstract_last_try"))
    if last is None or (run_date - last).days >= policy["monthly_after_days"]:
        return "try"
    return "wait"


def fill_abstracts(store, run_date, log):
    policy = util.SETTINGS["abstract_retry"]
    todo, gave_up = [], []
    for rec in store.records():
        if rec.get("abstract_status") != "pending":
            continue
        d = due(rec, run_date, policy)
        if d == "try":
            todo.append(rec)
        elif d == "give_up":
            rec["abstract_status"] = "gave_up"
            store.touch(rec)
            gave_up.append(rec["doi"])
    filled = []
    held = {}            # conference papers whose date must come from the publisher (see confdates.py)
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    size = policy["batch_size"]
    for i in range(0, len(todo), size):
        batch = [r for r in todo[i:i + size] if "|" not in r["doi"] and "," not in r["doi"]]
        if not batch:
            continue
        params = {"filter": "doi:" + "|".join("https://doi.org/" + r["doi"] for r in batch),
                  "per-page": size, "select": "doi,abstract_inverted_index,publication_date"}
        if key:
            params["api_key"] = key
        try:
            data = util.get_json(API, params)
        except util.HttpError as e:  # quota or outage: keep the rest pending, do not count as an attempt
            log["errors"].append(f"OpenAlex: {e}")
            break
        found, dates = {}, {}
        for w in data.get("results", []):
            if w.get("doi"):
                d = w["doi"].lower().replace("https://doi.org/", "")
                found[d] = rebuild(w.get("abstract_inverted_index"))
                dates[d] = w.get("publication_date")
        for r in batch:
            r["abstract_attempts"] = r.get("abstract_attempts", 0) + 1
            r["abstract_last_try"] = run_date.isoformat()
            text = found.get(r["doi"])
            if text:
                r["abstract"], r["abstract_source"], r["abstract_status"] = text, "openalex", "ok"
                filled.append(r["doi"])
            d = dates.get(r["doi"])
            if not r.get("online_date") and d:
                if confdates.doubtful(r, d):
                    held[r["doi"]] = r
                    store.touch(r)
                else:
                    confdates.set_date(store, r, d)          # moves from the per-year shard to its month shard
            else:
                store.touch(r)
    # what OpenAlex could not fill: try Semantic Scholar (one request per 500 DOIs)
    rest = [r for r in todo if r.get("abstract_status") == "pending"]
    if rest:
        from . import s2
        filled += s2.fill(rest, store, log, held)
    confdates.resolve(held.values(), store, log)             # one batched Crossref pass for the whole run
    return filled, gave_up, len(todo)
