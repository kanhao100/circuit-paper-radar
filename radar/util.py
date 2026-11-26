"""Shared helpers: settings, polite HTTP with backoff, dates."""
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config")
DATA = os.path.join(ROOT, "data")
SITE = os.path.join(ROOT, "site")


def load_yaml(name):
    with open(os.path.join(CONFIG, name), encoding="utf-8") as fh:
        return yaml.safe_load(fh)


SETTINGS = load_yaml("settings.yaml")


class HttpError(Exception):
    pass


def get_json(url, params=None, delay=None):
    """GET JSON with a fixed delay before each call and exponential backoff on 429/5xx/network errors."""
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    delay = SETTINGS["request_delay_s"] if delay is None else delay
    req = urllib.request.Request(url, headers={"User-Agent": SETTINGS["user_agent"], "Accept": "application/json"})
    last = None
    for attempt in range(SETTINGS["max_retries"] + 1):
        time.sleep(delay)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503, 504):
                retry_after = e.headers.get("Retry-After")
                wait = float(retry_after) if retry_after and retry_after.isdigit() else 5 * (2 ** attempt)
                if wait > 300:  # a long ban (e.g. daily quota): give up for this run, the caller keeps state
                    raise HttpError(f"{e.code} with Retry-After {retry_after}s: {url[:120]}") from e
                time.sleep(wait)
                continue
            raise HttpError(f"HTTP {e.code}: {url[:120]}") from e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
            time.sleep(5 * (2 ** attempt))
    raise HttpError(f"giving up after retries: {last}: {url[:120]}")


def today():
    return dt.datetime.now(dt.timezone.utc).date()


def parse_date(s):
    return dt.date.fromisoformat(s) if s else None


def date_parts(obj):
    """Crossref {'date-parts': [[y, m, d]]} -> 'YYYY-MM-DD' / 'YYYY-MM' / 'YYYY' or None."""
    try:
        parts = (obj or {}).get("date-parts", [[None]])[0]
    except (AttributeError, IndexError, TypeError):
        return None
    parts = [p for p in parts if p]
    if not parts:
        return None
    fmt = ["{:04d}", "{:04d}-{:02d}", "{:04d}-{:02d}-{:02d}"][len(parts[:3]) - 1]
    return fmt.format(*parts[:3])
