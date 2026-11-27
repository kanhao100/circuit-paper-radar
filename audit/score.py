"""Score tagging rules against blind human-style labels (audit/labels_*.jsonl) of the sample in audit/ai_sample_index.json.

python audit/score.py [--holdout] [--show] [rules.yaml ...]      default: config/rules.yaml

Gold, from the labels:
  AI 加速器 (area/aihw)            ai_hw is true, or listed as a topic
  AI 算法/应用 (area/aisw)        ML method with no hardware design (hw none or deploy), or listed as a topic; not SNN
  other areas                     the labeler's "areas" list
Prints precision / recall per rule file, and the papers each rule file gets wrong for the two AI areas.
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from radar.classify import Rules  # noqa: E402
from radar.store import Store  # noqa: E402

AREA = {"snn": "area/snn", "cim": "area/cim", "aihw": "area/aihw", "aisw": "area/aisw", "biomed": "area/biomed",
        "sensor": "area/sensor", "imager": "area/imager", "dataconv": "area/dataconv", "analog": "area/analog",
        "rf": "area/rf", "wireline": "area/wireline", "clock": "area/clock", "power": "area/power",
        "memory": "area/memory", "proc": "area/proc", "arch": "area/arch", "eda": "area/eda", "test": "area/test",
        "security": "area/security", "arith": "area/arith", "comm": "area/comm", "emerging": "area/emerging",
        "quantum": "area/quantum", "powerelec": "area/powerelec", "systems": "area/systems",
        "device": "area/device", "display": "area/display"}


def load(holdout=False):
    """holdout=False: the 120-paper sample the rules were tuned on; True: the 80 held-out papers (never used for tuning)."""
    sample = json.load(open(os.path.join(HERE, "holdout_index.json" if holdout else "ai_sample_index.json"), encoding="utf-8"))
    labels = {}
    for p in sorted(glob.glob(os.path.join(HERE, "labels_c.jsonl" if holdout else "labels_[ab].jsonl"))):
        for line in open(p, encoding="utf-8"):
            if line.strip():
                d = json.loads(line)
                labels[int(d["n"])] = d
    # labels_d.jsonl: AI papers without own hardware re-judged after the user's decision (2026-11-27) that work ABOUT AI
    # hardware platforms (scheduling, compilers, DSE, characterization, serving) counts as AI 加速器
    redo = os.path.join(HERE, "labels_d.jsonl")
    if os.path.exists(redo):
        for line in open(redo, encoding="utf-8"):
            if line.strip():
                d = json.loads(line)
                if int(d["n"]) in labels:
                    labels[int(d["n"])]["cls"] = d["cls"]
    recs = {r["doi"]: r for r in Store().records()}
    return sample, labels, recs


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else float("nan")
    r = tp / (tp + fn) if tp + fn else float("nan")
    return p, r


def score(rules_path, sample, labels, recs, show=True):
    R = Rules(rules_path)
    rows = []
    for s in sample:
        lab = labels.get(s["n"])
        if not lab:
            continue
        r = recs[s["doi"]]
        tags = set(R.classify(r["title"], r.get("abstract") or "", r["venue"])["tags"])
        gold = {AREA[a] for a in lab.get("areas", []) if a in AREA}
        # areas are topics: AI accelerator if the labeler says the hardware runs AI, or lists it as a topic;
        # AI algorithm if an ML method with no hardware design of its own (deploying on GPU/MCU counts), or listed as a
        # topic; SNN algorithms belong to the SNN area in this taxonomy, so they are not counted here
        if lab.get("ai_hw"):
            gold.add("area/aihw")
        if ("area/aisw" in gold or (lab.get("ai_role") == "method" and lab.get("hw") in ("none", "deploy")))                 and "area/snn" not in gold and "area/aihw" not in gold:   # the two AI areas exclude each other
            gold.add("area/aisw")
        else:
            gold.discard("area/aisw")
        if lab.get("cls"):                       # re-judged under the 2026-11-27 definition: this decides the AI area
            gold.discard("area/aihw"); gold.discard("area/aisw")
            if lab["cls"] in ("aihw", "aisw"):
                gold.add("area/" + lab["cls"])
            if lab.get("ai_hw"):
                gold.add("area/aihw")
        rows.append((s, lab, r, tags, gold))
    out = {}
    print(f"\n=== {os.path.relpath(rules_path, ROOT)}   ({len(rows)} labeled papers)")
    for name, ids in (("AI 加速器", ["area/aihw"]), ("AI 算法/应用", ["area/aisw"])):
        a = ids[0]
        for scope, sel in (("all", rows), ("random 30", [x for x in rows if x[0]["bucket"] == "random"])):
            tp = sum(1 for x in sel if a in x[3] and a in x[4]); fp = sum(1 for x in sel if a in x[3] and a not in x[4])
            fn = sum(1 for x in sel if a not in x[3] and a in x[4])
            p, rc = prf(tp, fp, fn)
            print(f"  {name:10} {scope:9}  precision {p:5.0%}  recall {rc:5.0%}   (tp {tp}, fp {fp}, fn {fn})")
            out[(a, scope)] = (tp, fp, fn)
    # hardware-contradiction check: aisw while the labeler says the paper designs hardware
    contra = sum(1 for x in rows if "area/aisw" in x[3] and x[1].get("hw") == "design")
    deploy = sum(1 for x in rows if "area/aisw" in x[3] and x[1].get("hw") == "deploy")
    print(f"  AI 算法/应用 on papers the labeler says design hardware: {contra}; on deploy-only papers: {deploy}")
    # all other areas, all 120 (the strata are AI-heavy, so the random 30 is the unbiased view)
    tot = {}
    for x in rows:
        for a in AREA.values():
            if a in ("area/aihw", "area/aisw"):
                continue
            t = tot.setdefault(a, [0, 0, 0])
            t[0] += a in x[3] and a in x[4]; t[1] += a in x[3] and a not in x[4]; t[2] += a not in x[3] and a in x[4]
    worst = sorted(((a, *prf(*t), t) for a, t in tot.items() if sum(t)), key=lambda z: (min(z[1] if z[1] == z[1] else 1, z[2] if z[2] == z[2] else 1)))
    print("  other areas (all labeled papers): precision / recall (tp, fp, fn)")
    for a, p, rc, t in worst:
        print(f"    {a:15} {p:5.0%} / {rc:5.0%}  {tuple(t)}")
    if show:
        for a in ("area/aihw", "area/aisw"):
            for x in rows:
                if (a in x[3]) != (a in x[4]):
                    kind = "FP" if a in x[3] else "FN"
                    print(f"  [{kind} {a[5:]}] #{x[0]['n']} {x[2]['venue']} | {x[2]['title'][:85]} | lab: {x[1].get('ai_role')}/{x[1].get('hw')}/ai_hw={x[1].get('ai_hw')} {x[1].get('note','')}")
    return out, rows


def score_areas(paths):
    """Per-area precision/recall on the truly random sample (audit/area_sample_index.json, labels_e/f.jsonl)."""
    sample = json.load(open(os.path.join(HERE, "area_sample_index.json"), encoding="utf-8"))
    labels = {}
    for p in sorted(glob.glob(os.path.join(HERE, "labels_[ef].jsonl"))):
        for line in open(p, encoding="utf-8"):
            if line.strip():
                d = json.loads(line); labels[int(d["n"])] = d
    recs = {r["doi"]: r for r in Store().records()}
    res = {}
    for path in paths:
        R = Rules(path)
        tot, none_ = {}, 0
        for s in sample:
            lab = labels.get(s["n"])
            if not lab:
                continue
            r = recs[s["doi"]]
            tags = set(R.classify(r["title"], r.get("abstract") or "", r["venue"])["tags"])
            gold = {AREA[a] for a in lab.get("areas", []) if a in AREA}
            none_ += not any(t.startswith("area/") for t in tags)
            for a in AREA.values():
                t = tot.setdefault(a, [0, 0, 0])
                t[0] += a in tags and a in gold; t[1] += a in tags and a not in gold; t[2] += a not in tags and a in gold
        res[path] = (tot, none_)
    print(f"random sample, {len(labels)} papers; precision / recall (tp, fp, fn) per rule file")
    print("  " + " | ".join(os.path.basename(p) for p in paths))
    first = res[paths[0]][0]
    micro = [[0, 0, 0] for _ in paths]
    for a in sorted(first, key=lambda a: -(first[a][0] + first[a][2])):
        if not any(sum(res[p][0][a]) for p in paths):
            continue
        cells = []
        for i, p in enumerate(paths):
            tp, fp, fn = res[p][0][a]
            micro[i] = [micro[i][0] + tp, micro[i][1] + fp, micro[i][2] + fn]
            pr, rc = prf(tp, fp, fn)
            cells.append(f"{pr:4.0%}/{rc:4.0%} ({tp},{fp},{fn})")
        print(f"  {a:15} " + " | ".join(cells))
    for i, p in enumerate(paths):
        pr, rc = prf(*micro[i])
        print(f"  ALL {os.path.basename(p):25} precision {pr:.0%} recall {rc:.0%}; papers with no area: {res[p][1]}")


if __name__ == "__main__":
    if "--areas" in sys.argv:
        score_areas([a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(ROOT, "config", "rules.yaml")])
        sys.exit()
    holdout = "--holdout" in sys.argv
    sample, labels, recs = load(holdout)
    paths = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(ROOT, "config", "rules.yaml")]
    print("held-out papers (never used for tuning)" if holdout else "tuning sample")
    for p in paths:
        score(os.path.abspath(p), sample, labels, recs, show=len(paths) == 1 or "--show" in sys.argv)
