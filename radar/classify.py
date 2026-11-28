"""Keyword classifier. Rules live in config/rules.yaml; venues in config/venues.yaml.

classify(title, abstract, venue_short) -> {"tags": [...ids...], "node_nm": [...], "tier": str, "evidence": {...}}

Two stages, so a build can redo only what changed (see radar/classcache.py):
  base(title, abstract)   per-tag pattern pass; the expensive part (regexes over title and abstract)
  resolve(base, venue)    combine tags (any_of_tags / requires / excludes) and pick the tier; no regexes
"""
import hashlib
import html
import json
import os
import re

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(os.path.dirname(HERE), "config")

_DASHES = dict.fromkeys(map(ord, "‐‑‒–—―−﹘﹣－"), "-")
# a real tag only (name, then name="value" attributes): "<1 mW ... >90%" is text and must survive
_TAG = re.compile(r"""<\?[^<>]*\?>|<!--.*?-->|</?[A-Za-z][\w:.-]*(?:\s+[\w:.-]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s<>"']+))*\s*/?>""")


def _sha(obj):
    return hashlib.sha1(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def normalize(text):
    """Strip markup and unify the spellings the rules rely on."""
    if not text:
        return ""
    s = _TAG.sub(" ", text)
    s = html.unescape(html.unescape(s))
    s = s.translate(_DASHES)
    s = re.sub(r"(?<=[A-Za-z]{2})×(?=[A-Za-z])", " x ", s)       # LUTs×s must not become the word "LUTsxs"
    s = s.replace("µ", "u").replace("μ", "u").replace("×", "x")
    s = re.sub(r"Δ\s*-?\s*Σ", "delta-sigma", s)
    s = re.sub(r"Σ\s*-?\s*Δ", "sigma-delta", s)
    s = s.replace("Δ", "delta ").replace("Σ", "sigma ")
    s = s.replace("₂", "2").replace("²", "2")
    s = re.sub(r"-{2,}", "-", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


class Rules:
    def __init__(self, rules_path=None, venues_path=None):
        rules_path = rules_path or os.path.join(CONFIG, "rules.yaml")
        venues_path = venues_path or os.path.join(CONFIG, "venues.yaml")
        cfg = yaml.safe_load(open(rules_path, encoding="utf-8"))
        self.scoring = cfg["scoring"]
        self.dimensions = cfg["dimensions"]
        self.tier_cfg = cfg["tiers"]
        self.tags = []
        for t in cfg["tags"]:
            pats, raw = [], []
            for flag, key in ((re.I, "ci"), (0, "cs")):
                for p in t.get(key, []) or []:
                    raw.append([key, p])
                    if isinstance(p, dict):
                        pats.append((re.compile(p["re"], flag),
                                     re.compile(p["unless"], re.I) if p.get("unless") else None,
                                     re.compile(p["only_if"], re.I) if p.get("only_if") else None,
                                     bool(p.get("title_only"))))
                    else:
                        pats.append((re.compile(p, flag), None, None, False))
            self.tags.append({
                "id": t["id"], "dim": t.get("dim"), "name": t.get("name", t["id"]), "desc": t.get("desc", ""),
                "pats": pats, "raw_pats": raw, "title_only": bool(t.get("title_only")),
                "any_of_tags": t.get("any_of_tags", []) or [], "requires": t.get("requires", []) or [],
                "requires_any": t.get("requires_any", []) or [], "excludes": t.get("excludes", []) or [],
            })
        self.by_id = {t["id"]: t for t in self.tags}
        if len(self.by_id) != len(self.tags):
            dup = sorted({t["id"] for t in self.tags if sum(1 for u in self.tags if u["id"] == t["id"]) > 1})
            raise ValueError(f"rules.yaml: duplicate tag id(s) {dup}")
        self.venues = {}
        if os.path.exists(venues_path):
            vy = yaml.safe_load(open(venues_path, encoding="utf-8"))
            for v in (vy.get("journals", []) or []) + (vy.get("conferences", []) or []):
                self.venues[v["short"]] = v

    # --- pattern scoring -------------------------------------------------
    @staticmethod
    def _hits(pats, text, is_abstract=False):
        found = []
        for rx, unless, only_if, title_only in pats:
            if is_abstract and title_only:
                continue
            if unless is not None and unless.search(text):
                continue
            if only_if is not None and not only_if.search(text):
                continue
            for m in rx.finditer(text):
                found.append(m.group(0).lower())
        return found

    def _pattern_pass(self, tag, title, abstract):
        if not tag["pats"]:
            return None, []
        th = self._hits(tag["pats"], title)
        ah = [] if tag["title_only"] or not abstract else self._hits(tag["pats"], abstract, is_abstract=True)
        sc = self.scoring
        distinct = {re.sub(r"(?:es|s)$", "", h.replace("-", " ")) for h in ah}  # singular/plural and hyphen variants count once
        score = (sc["title_points"] if th else 0) + min(len(distinct) * sc["abstract_points_per_term"], sc["abstract_max_points"])
        ev = sorted(set(th)) + [f"摘要:{h}" for h in sorted(set(ah))]
        return score >= sc["threshold"], ev

    # --- fingerprints for incremental builds ------------------------------
    def pattern_keys(self):
        """{tag id: fingerprint of everything its pattern pass depends on} for tags that have patterns."""
        sc = self.scoring
        return {t["id"]: _sha([t["raw_pats"], t["title_only"], sc]) for t in self.tags if t["pats"]}

    def composite_key(self):
        """Fingerprint of everything resolve() depends on besides the pattern results."""
        spec = [[t["id"], bool(t["pats"]), t["any_of_tags"], t["requires"], t["requires_any"], t["excludes"]] for t in self.tags]
        flags = {k: sorted(v.get("flags") or []) for k, v in self.venues.items()}
        return _sha([spec, self.tier_cfg, flags])

    # --- stage 1: pattern pass ---------------------------------------------
    def base(self, title, abstract, only=None):
        """Ids of tags whose patterns fire. title/abstract must already be normalize()d. `only`: limit to these tags."""
        out = set()
        for t in self.tags:
            if t["pats"] and (only is None or t["id"] in only):
                if self._pattern_pass(t, title, abstract)[0]:
                    out.add(t["id"])
        return out

    # --- stage 2: combine and tier -------------------------------------------
    def resolve(self, base_true, venue=None):
        """(tag ids in rule order, tier) from the stage-1 result."""
        base = {t["id"]: (t["id"] in base_true) if t["pats"] else None for t in self.tags}
        present = self._combine(base, venue)
        return [t["id"] for t in self.tags if t["id"] in present], self.tier(present)

    def _combine(self, base, venue):
        present = set()
        v = self.venues.get(venue or "")
        for f in (v or {}).get("flags", []) or []:
            present.add(f"venue/{f}")
        for _ in range(6):  # resolve composite tags until stable
            changed = False
            for t in self.tags:
                ok = base[t["id"]]
                via = any(x in present for x in t["any_of_tags"])
                if ok is None and not t["any_of_tags"]:
                    hit = True  # pure composite: decided by requires/excludes
                else:
                    hit = bool(ok) or via
                hit = hit and all(r in present for r in t["requires"])
                hit = hit and (not t["requires_any"] or any(r in present for r in t["requires_any"]))
                hit = hit and not any(e in present for e in t["excludes"])
                if hit and t["id"] not in present:
                    present.add(t["id"]); changed = True
                elif not hit and t["id"] in present:
                    present.discard(t["id"]); changed = True
            if not changed:
                break
        return present

    # --- main ------------------------------------------------------------
    def classify(self, title, abstract="", venue=None):
        """Everything in one go (no cache). Same result as base() + resolve()."""
        title, abstract = normalize(title), normalize(abstract)
        base, evidence = {}, {}
        for t in self.tags:
            ok, ev = self._pattern_pass(t, title, abstract)
            base[t["id"]] = ok
            if ev:
                evidence[t["id"]] = ev
        present = self._combine(base, venue)
        return {"tags": [t["id"] for t in self.tags if t["id"] in present],
                "venue_flags": sorted(p for p in present if p.startswith("venue/")),
                "node_nm": self.tech_nodes(title + " . " + abstract),
                "tier": self.tier(present),
                "evidence": {k: v for k, v in evidence.items() if k in present}}

    def tier(self, present):
        sets = {k: any(x in present for x in v) for k, v in self.tier_cfg["sets"].items()}
        for rule in self.tier_cfg["order"]:
            if all(sets[a] for a in rule.get("all", [])) and (not rule.get("any") or any(sets[a] for a in rule["any"])):
                return rule["name"]
        return "其他"

    @staticmethod
    def tech_nodes(text):
        """Process nodes such as '28-nm CMOS' or 'A 65 nm ...'; wavelengths (>350 nm) are ignored."""
        out = []
        for m in re.finditer(r"\b(\d+(?:\.\d+)?) ?-?nm\b", text, re.I):
            if float(m.group(1)) > 350:
                continue
            after = text[m.end():m.end() + 22].lower()
            before = text[max(0, m.start() - 4):m.start()].lower()
            if re.search(r"cmos|finfet|soi|bulk|bcd|process|technolog|gaa|node", after) or re.search(r"(?:^|\s)(?:an?|in) $", " " + before):
                label = m.group(1) + "nm"
                if label not in out:
                    out.append(label)
        return out

    def label(self, tag_id):
        t = self.by_id.get(tag_id)
        return t["name"] if t else tag_id
