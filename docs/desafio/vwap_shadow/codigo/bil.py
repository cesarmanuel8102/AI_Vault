"""Point-in-time BIL SEC yield. Raw issuer pages stay in the private evidence folder."""
import argparse
import hashlib
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import exchange_calendars as xcals
import requests
from bs4 import BeautifulSoup

URL = "https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-bloomberg-1-3-month-t-bill-etf-bil"
ET = ZoneInfo("America/New_York")


def parse_issuer(body):
    page = BeautifulSoup(body, "html.parser")
    section = page.select_one("#yields")
    if section is None:
        raise ValueError("BIL yield section missing")
    as_of = re.search(r"Yields\s+as of\s+([A-Z][a-z]{2})\s+(\d{1,2})\s*,?\s*(\d{4})", section.get_text(" ", strip=True))
    if not as_of:
        raise ValueError("BIL as-of date missing")
    month, day, year = as_of.groups()
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    stamp = date(int(year), months.index(month) + 1, int(day))
    rates = []
    for row in section.select("tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        if len(cells) != 2:
            continue
        label = cells[0].get_text(" ", strip=True).split("\ufeff")[0].strip()
        value = cells[1].get_text(strip=True)
        if label == "30 Day SEC Yield" and re.fullmatch(r"-?\d+(\.\d+)?%", value):
            rates.append(float(value[:-1]) / 100)
    if len(rates) != 1:
        raise ValueError("BIL 30 Day SEC Yield missing or ambiguous")
    return stamp, rates[0]


def capture(private_dir):
    response = requests.get(URL, timeout=(5, 20))
    response.raise_for_status()
    if response.url != URL:
        raise ValueError("Unexpected issuer page")
    observed = datetime.now(timezone.utc)
    stamp, rate = parse_issuer(response.content)
    if stamp > observed.astimezone(ET).date():
        raise ValueError("Yield dated in the future")
    folder = Path(private_dir) / "bil"
    folder.mkdir(parents=True, exist_ok=True)
    key = observed.strftime("%Y%m%dT%H%M%S%fZ")
    raw = folder / (key + ".html")
    with raw.open("xb") as out:
        out.write(response.content)
    record = dict(as_of=stamp.isoformat(), annual_rate=rate,
                  captured_utc=observed.isoformat(), source=URL,
                  sha256=hashlib.sha256(response.content).hexdigest())
    with (folder / (key + ".json")).open("x", encoding="utf-8") as out:
        json.dump(record, out, sort_keys=True)
    return record


def load_yield(private_dir, at):
    if at.tzinfo is None:
        raise ValueError("An aware event timestamp is required")
    day = at.astimezone(ET).date()
    cal = xcals.get_calendar("XNYS")
    for path in sorted((Path(private_dir) / "bil").glob("*.json"), reverse=True):
        with path.open(encoding="utf-8") as stream:
            item = json.load(stream)
        ts = datetime.fromisoformat(item["captured_utc"])
        asof = date.fromisoformat(item["as_of"])
        if ts > at or asof > day or (day - asof).days > 15:
            continue
        age = sum(t.date() > asof for t in cal.sessions_in_range(asof.isoformat(),day.isoformat()))
        if age > 5:
            continue
        body = path.with_suffix(".html").read_bytes()
        if hashlib.sha256(body).hexdigest() != item["sha256"] or item["source"] != URL or parse_issuer(body) != (asof, item["annual_rate"]):
            raise ValueError("BIL source evidence mismatch")
        return {**item, "stale_yield": day != asof}
    return None


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("private_dir", type=Path)
    print(json.dumps(capture(p.parse_args().private_dir)))
