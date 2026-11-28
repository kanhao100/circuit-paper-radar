"""Discover new papers (and metadata updates) per journal from the Crossref REST API."""
import html
import re

from . import util

API = "https://api.crossref.org/works"
SELECT = ("DOI,title,subtitle,author,container-title,ISSN,issued,published-online,published-print,"
          "volume,issue,page,created,type,abstract")


def clean_text(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(html.unescape(s))
    return re.sub(r"\s+", " ", s).strip()


def clean_abstract(s):
    s = clean_text(s)
    s = re.sub(r"^(?:abstract|summary)[\s:.-]*", "", s, flags=re.I)
    return s if len(s) >= 80 else None


def full_title(item):
    """The title with its subtitle. Crossref keeps the two in separate fields, and ACM journals use both:
    title "ReSC", subtitle "An RFID-Enabled Solution ...". The rule: join them with a colon; never repeat text
    that one already holds (letters and digits are compared, not punctuation or case)."""
    title = clean_text((item.get("title") or [""])[0])
    sub = clean_text((item.get("subtitle") or [""])[0]).lstrip(":-–— ")

    def key(x):
        return "".join(c for c in x.lower() if c.isalnum())
    if not key(sub) or key(sub) in key(title):
        return title
    if key(title) and key(sub).startswith(key(title)):         # the subtitle field holds the whole title again
        return sub
    return f"{title} {sub}" if title.endswith((":", "?", "!", ".", "-", "—")) else f"{title}: {sub}"


def iter_works(issn, date_filter):
    """Yield every journal-article for one ISSN matching a date filter, following the cursor."""
    cursor, use_select = "*", True
    while True:
        params = {"filter": f"issn:{issn},type:journal-article,{date_filter}", "rows": 200, "cursor": cursor}
        if use_select:
            params["select"] = SELECT
        try:
            data = util.get_json(API, params)
        except util.HttpError as e:
            if use_select and "HTTP 400" in str(e):   # a field name Crossref no longer accepts: fetch full records
                use_select = False
                continue
            raise
        msg = data["message"]
        items = msg.get("items", [])
        yield from items
        cursor = msg.get("next-cursor")
        if not items or not cursor or len(items) < 200:
            break


BATCH = 50          # DOIs per request in publisher_dates()


def publisher_dates(dois, errors=None):
    """{doi: {"date", "field", "created"}} as the publisher registered it, asking for BATCH DOIs per request.
    date is a full YYYY-MM-DD: published, else published-online, else the day the DOI was registered. published comes
    first (unlike to_record for journals): it is the date the rest of a proceedings carries, while published-online
    can be months later for single papers. Partial dates are never padded. DOIs Crossref does not know are left out."""
    dois = [d for d in dois if not d.startswith("prog:") and "," not in d]
    out = {}
    for i in range(0, len(dois), BATCH):
        part = dois[i:i + BATCH]
        params = {"filter": ",".join("doi:" + d for d in part), "select": "DOI,published-online,published,created",
                  "rows": len(part)}
        try:
            items = util.get_json(API, params)["message"]["items"]
        except util.HttpError as e:        # outage: stop asking; the papers simply stay as they are
            if errors is not None:
                errors.append(f"Crossref dates: {e}")
            break
        for it in items:
            created = (it.get("created") or {}).get("date-time", "")[:10]
            choices = ((f, util.date_parts(it.get(f))) for f in ("published", "published-online"))
            field, date = next(((f, d) for f, d in choices if d and len(d) == 10), ("created", created))
            if len(date) == 10:
                out[it["DOI"].lower()] = {"date": date, "field": field, "created": created or date}
    return out


def to_record(item, venue):
    """Crossref item -> archive fields (no bookkeeping fields)."""
    created = (item.get("created") or {}).get("date-time", "")[:10] or None
    online = util.date_parts(item.get("published-online"))
    online = online if online and len(online) == 10 else created
    authors = []
    for a in item.get("author") or []:
        name = " ".join(x for x in (a.get("given"), a.get("family")) if x) or a.get("name")
        if name:
            authors.append(clean_text(name))
    doi = item["DOI"].lower()
    return {
        "doi": doi,
        "title": full_title(item),
        "authors": authors,
        "venue": venue["short"],
        "online_date": online,
        "issue_date": util.date_parts(item.get("published-print")) or util.date_parts(item.get("issued")),
        "volume": item.get("volume"),
        "issue": item.get("issue"),
        "pages": item.get("page"),
        "url": f"https://doi.org/{doi}",
        "_abstract": clean_abstract(item.get("abstract")),
    }


def fetch_venue(venue, since, until, update_since=None, errors=None):
    """New works registered in [since, until], plus works updated since update_since (issue assignment etc.).
    A failure of the update query only loses metadata updates; the new-paper query must succeed."""
    seen = {}
    for it in iter_works(venue["issn"], f"from-created-date:{since},until-created-date:{until}"):
        seen[it["DOI"].lower()] = it
    if update_since:
        try:
            for it in iter_works(venue["issn"], f"from-update-date:{update_since},until-update-date:{until}"):
                seen.setdefault(it["DOI"].lower(), it)
        except util.HttpError as e:
            if errors is not None:
                errors.append(f"Crossref update query {venue['short']}: {e}")
    return [to_record(it, venue) for it in seen.values()]
