"""Update log: data/changelog.jsonl, one line per run or import (written by util.log_event), shown on the overview page.

python -m radar.changelog --seed     once: rebuild entries for the runs and imports before the log existed, from the git
                                     history of data/papers (marked "reconstructed"); refuses if seed entries exist
The build copies the log to site/data/changelog.json, newest first.
"""
import argparse
import json
import os
import re
import subprocess
from collections import Counter

from . import util

# manual commits: what kind of change each was, judged from the commit message
KINDS = [(r"radar\.procs|proceedings", "procs"), (r"dblp", "dblp"), (r"General journals", "general"),
         (r"Semantic Scholar", "abstracts"), (r"^Initial", "weekly")]


def load():
    if not os.path.exists(util.CHANGELOG):
        return []
    with open(util.CHANGELOG, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def export(out_dir):
    """site/data/changelog.json: every entry, newest first."""
    log = sorted(load(), key=lambda e: e["time"], reverse=True)
    with open(os.path.join(out_dir, "changelog.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(log, fh, ensure_ascii=False, separators=(",", ":"))
    return len(log)


def git(*args):
    return subprocess.run(["git", *args], cwd=util.ROOT, capture_output=True, check=True).stdout.decode("utf-8")


def seed():
    old = load()
    if any(e.get("reconstructed") for e in old):
        raise SystemExit("changelog already has reconstructed entries; not seeding twice")
    # which run files each commit wrote (history runs write YYYY-MM-DD-history.json)
    runfiles, cur = {}, None
    for line in git("log", "--format=@%H", "--name-only", "--", "data/runs").splitlines():
        if line.startswith("@"):
            cur = line[1:]
        elif line.strip():
            runfiles.setdefault(cur, []).append(line.strip())
    state = {}            # doi -> (venue, abstract_status) as of the commit being replayed
    entries = []
    proc = subprocess.Popen(["git", "log", "--reverse", "-p", "-U0", "--no-color", "--format=@@@%H\t%aI\t%an\t%s",
                             "--", "data/papers"], cwd=util.ROOT, stdout=subprocess.PIPE)

    def close(c):
        if not c:
            return
        h, when, author, subject = c["head"]
        new, filled, per = [], [], {}
        for d, r in c["plus"].items():
            prev = state.get(d)
            if prev is None:
                new.append(d)
                per.setdefault(r[0], [0, 0])[0] += 1
            elif prev[1] != "ok" and r[1] == "ok":
                filled.append(d)
                per.setdefault(r[0], [0, 0])[1] += 1
            state[d] = r
        gone = [d for d in c["minus"] if d not in c["plus"]]
        for d in gone:
            state.pop(d, None)
        if not (new or filled or gone):
            return
        if author == "github-actions[bot]":
            files = runfiles.get(h, [])
            # a fetch writes data/runs/<date>.json, a history run <date>-history.json; a push run only fills abstracts
            kind = "history" if any(f.endswith("-history.json") for f in files) else "weekly" if files else "push"
            errs = 0
            for f in files:
                try:
                    errs += len(json.loads(git("show", f"{h}:{f}")).get("errors") or [])
                except (subprocess.CalledProcessError, ValueError):
                    pass
        else:
            kind = next((k for pat, k in KINDS if re.search(pat, subject)), "manual")
            errs = 0
        e = {"time": util.dt.datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone(util.dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
             "kind": kind, "new": len(new), "filled": len(filled),
             "pending": sum(1 for v in state.values() if v[1] == "pending")}
        if gone:
            e["removed"] = len(gone)
        if per:
            e["per_venue"] = {v: per[v] for v in sorted(per, key=lambda v: (-per[v][0], -per[v][1], v))}
        if errs:
            e["errors"] = errs
        e.update({"note": subject[:300], "commit": h[:7], "reconstructed": True})
        entries.append(e)

    c = None
    for raw in proc.stdout:
        line = raw.decode("utf-8", "replace").rstrip("\n")
        if line.startswith("@@@"):
            close(c)
            c = {"head": line[3:].split("\t", 3), "plus": {}, "minus": set()}
        elif line[:2] in ("+{", "-{") and c is not None:
            try:
                r = json.loads(line[1:])
            except ValueError:
                continue
            if line[0] == "+":
                c["plus"][r["doi"]] = (r.get("venue") or "?", r.get("abstract_status"))
            else:
                c["minus"].add(r["doi"])
    close(c)
    proc.wait()
    # keep the file in time order: reconstructed entries go before anything already logged
    with open(util.CHANGELOG, "w", encoding="utf-8", newline="\n") as fh:
        for e in entries + old:
            fh.write(json.dumps(e, ensure_ascii=False) + "\n")
    for e in entries:
        print(f"{e['time']} {e['kind']:9} new {e['new']:6} filled {e['filled']:5} removed {e.get('removed', 0):6} "
              f"pending {e['pending']:6}  {e['note'][:70]}")
    print(f"seeded {len(entries)} entries from git history; {len(old)} existing entries kept")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", action="store_true")
    a = ap.parse_args(argv)
    if a.seed:
        seed()
    else:
        for e in load()[-20:]:
            print(json.dumps(e, ensure_ascii=False)[:200])


if __name__ == "__main__":
    main()
