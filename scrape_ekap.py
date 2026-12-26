"""
Scrape EKAP for software/IT tenders via the Firecrawl scrape+interact API,
filter the results, build report.html, and optionally email the report.

Set FIRECRAWL_API_KEY in .env or the environment, then:
    python scrape_ekap.py
    python scrape_ekap.py --terms yazılım bilişim
    python scrape_ekap.py --email          # also send via SendGrid
"""

import argparse
import json
import os
import re
import sys
import time
from datetime import date

import requests

import config
from history import mark_new
from parse_tenders import process
from report import build_dashboard, build_email, subject_line
from send_email import send

API = "https://api.firecrawl.dev/v2"


def call(api_key, method, path, **payload):
    """One Firecrawl API request with backoff on rate limits."""
    for attempt in range(1, 5):
        resp = requests.request(method, API + path, json=payload or None,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=config.INTERACT_TIMEOUT + 60)
        if resp.status_code != 429:
            resp.raise_for_status()
            return resp.json()
        wait = int(resp.headers.get("Retry-After", 30 * attempt))
        print(f"  rate limited, retrying in {wait}s")
        time.sleep(wait)
    resp.raise_for_status()


def interact(api_key, sid, prompt):
    """Run one natural-language step in the browser session."""
    return call(api_key, "post", f"/scrape/{sid}/interact",
                prompt=prompt, timeout=config.INTERACT_TIMEOUT)


def extract_tenders(output):
    """Pull the tender JSON array out of an interact 'output' string."""
    match = re.search(r"\[.*\]", output, re.S)
    if not match:
        return []
    try:
        return json.loads(match.group())
    except json.JSONDecodeError:
        print("  WARNING: the agent returned malformed JSON, results of this term are skipped")
        return []


def filter_prompt():
    """Describe config.FILTERS as instructions for the interact agent."""
    steps = []
    for label, wanted in config.FILTERS.items():
        if isinstance(wanted, str) and wanted:
            steps.append(f'- Under "{label}", select the "{wanted}" option.')
        elif wanted:
            steps.append(f'- In "{label}", select: {", ".join(wanted)}. Close the dropdown if one opened.')
    if not steps:
        return None
    return ("Apply these filters in the left filter panel:\n" + "\n".join(steps)
            + '\nFinally click the "Filtrele" button below the panel and wait for the results to reload.')


def open_session(api_key):
    """Scrape EKAP (stealth proxy) to open a browser session, apply filters."""
    resp = call(api_key, "post", "/scrape",
                url=config.EKAP_URL, formats=[], **config.SCRAPE_OPTIONS)
    sid = resp["data"]["metadata"]["scrapeId"]
    fp = filter_prompt()
    if fp:
        interact(api_key, sid, fp)
    return sid


def search_term(api_key, sid, term):
    """Search one term and return the raw tender cards."""
    interact(api_key, sid, (
        f'Clear the "Ara" search box, type "{term}", click the search '
        "button, and wait for the results to reload."))
    time.sleep(2)
    result = interact(api_key, sid, (
        "Return ONLY a JSON array of the visible tender cards. Each item "
        "must have: status, procurement_type, procedure, location_date, "
        "tender_id, title, contracting_authority."))
    return extract_tenders(result.get("output", ""))


def scrape(api_key, terms):
    """Search every term on EKAP and collect the raw tender cards."""
    sid = open_session(api_key)
    tenders = []
    try:
        for term in terms:
            print(f"  searching {term!r}")
            try:
                tenders += search_term(api_key, sid, term)
            except (requests.HTTPError, requests.Timeout):
                print("  retrying with a fresh session")
                sid = open_session(api_key)  # expired (10 min TTL) or stuck
                try:
                    tenders += search_term(api_key, sid, term)
                except (requests.HTTPError, requests.Timeout):
                    print(f"  WARNING: {term!r} skipped after two attempts")
    finally:
        requests.delete(f"{API}/scrape/{sid}/interact",
                        headers={"Authorization": f"Bearer {api_key}"}, timeout=30)
    return tenders


def main():
    ap = argparse.ArgumentParser(description="Scrape EKAP for software tenders")
    ap.add_argument("--terms", nargs="+", default=config.SEARCH_TERMS)
    ap.add_argument("-o", "--output", default=f"tenders_yazilim_{date.today()}.json")
    ap.add_argument("--report", default="report.html", help="Dashboard output file")
    ap.add_argument("--email", action="store_true", help="Send the report via SendGrid")
    args = ap.parse_args()

    api_key = os.environ.get("FIRECRAWL_API_KEY")
    if not api_key:
        sys.exit("Set FIRECRAWL_API_KEY in .env or the environment.")

    raw = scrape(api_key, args.terms)
    result = process({
        "scrape_date": str(date.today()),
        "search_terms": args.terms,
        "tenders": raw,
    })
    mark_new(result["tenders"])

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    with open(args.report, "w", encoding="utf-8") as f:
        f.write(build_dashboard(result))

    new = sum(t["is_new"] for t in result["tenders"])
    print(f"{result['total_scraped']} scraped -> {result['total_relevant']} relevant "
          f"({new} new) -> {args.output} + {args.report}")
    for t in result["tenders"][:10]:
        print(f"  {t['deadline']}  {t['tender_id']}  {t['title'][:60]}")

    if args.email:
        send(build_email(result), subject_line(result),
             attachment=("report.html", build_dashboard(result)))


if __name__ == "__main__":
    main()
