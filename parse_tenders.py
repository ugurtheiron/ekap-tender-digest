"""
Parse and filter EKAP tender data scraped via Firecrawl.

Scores, filters, de-duplicates and sorts a raw tender list. scrape_ekap.py calls
process() directly; this command line works on a list saved as JSON.

Usage:
    python parse_tenders.py raw_tenders.json -o tenders_yazilim_2026-07-01.json
"""

import argparse
import json
import re
from datetime import date

from config import EXCLUDE_KEYWORDS, SOFTWARE_KEYWORDS


def normalize(text):
    """Lower-case text, mapping Turkish letters to ASCII for matching.
    Translate before lower() so İ doesn't decompose into 'i' + combining dot."""
    table = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return text.translate(table).lower()


def relevance(tender):
    """Rate software relevance as 'high', 'medium' or 'low'."""
    text = normalize(tender["title"] + " " + tender["contracting_authority"])
    if any(normalize(k) in text for k in EXCLUDE_KEYWORDS):
        return "low"
    hits = sum(normalize(k) in text for k in SOFTWARE_KEYWORDS)
    return "high" if hits >= 2 else "medium" if hits == 1 else "low"


def parse_deadline(location_date):
    """Split 'CITY, DD.MM.YYYY HH:MM' into (city, ISO datetime)."""
    m = re.search(r"([A-Za-zÇĞİÖŞÜçğıöşü]+).*?(\d{2})\.(\d{2})\.(\d{4})\s+(\d{2}):(\d{2})", location_date)
    if not m:
        return "", ""
    city, d, mo, y, h, mi = m.groups()
    return city.upper(), f"{y}-{mo}-{d}T{h}:{mi}"


def clean(raw):
    """Normalise one raw tender dict into the standard schema.
    Agent-scraped cards can carry null/odd-typed fields — coerce to str
    so one broken card can't crash the whole run."""
    raw = {k: "" if v is None else str(v) for k, v in raw.items()}
    city, deadline = parse_deadline(raw.get("location_date", ""))
    tender = {
        "tender_id": raw.get("tender_id", ""),
        "title": raw.get("title", ""),
        "status": raw.get("status", ""),
        "procurement_type": raw.get("procurement_type", ""),
        "procedure": raw.get("procedure", ""),
        "city": city or raw.get("city", ""),
        "deadline": deadline or raw.get("deadline", ""),
        "contracting_authority": raw.get("contracting_authority", ""),
    }
    tender["software_relevance"] = relevance(tender)
    return tender


def enrich(tender, today):
    """Add days_left and urgency (critical <= 7d, soon <= 14d) to a tender."""
    days = None
    if tender["deadline"]:
        try:
            days = (date.fromisoformat(tender["deadline"][:10]) - today).days
        except ValueError:  # the agent returned a date we cannot read
            tender["deadline"] = ""
    tender["days_left"] = days
    tender["urgency"] = (
        "normal" if days is None
        else "expired" if days < 0
        else "critical" if days <= 7
        else "soon" if days <= 14
        else "normal"
    )
    return tender


def process(raw_data, today=None):
    """Clean, keep future software tenders, dedupe by ID, sort by deadline.
    Expired tenders are dropped here because the EKAP-side date filter
    (interact agent clicking the panel) is best-effort only."""
    today = today or date.today()
    tenders = [clean(t) for t in raw_data.get("tenders", []) if isinstance(t, dict)]

    by_id = {}
    for t in tenders:
        if t["tender_id"] and t["software_relevance"] != "low":
            enrich(t, today)
            if t["urgency"] != "expired":
                by_id.setdefault(t["tender_id"], t)

    result = sorted(by_id.values(), key=lambda t: t["deadline"] or "9999")
    return {
        "scrape_date": raw_data.get("scrape_date", str(today)),
        "search_terms": raw_data.get("search_terms", []),
        "total_scraped": len(tenders),
        "total_relevant": len(result),
        "tenders": result,
    }


def main():
    ap = argparse.ArgumentParser(description="Filter EKAP tenders for software relevance")
    ap.add_argument("input", help="Raw tenders JSON file")
    ap.add_argument("-o", "--output", required=True, help="Output JSON file")
    args = ap.parse_args()

    with open(args.input, encoding="utf-8") as f:
        raw = json.load(f)

    result = process(raw)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"{result['total_scraped']} scraped -> {result['total_relevant']} relevant")
    for t in result["tenders"][:10]:
        print(f"  {t['deadline']}  {t['tender_id']}  {t['title'][:60]}")


if __name__ == "__main__":
    main()
