# ekap-tender-digest

[![CI](https://github.com/ugurtheiron/ekap-tender-digest/actions/workflows/ci.yml/badge.svg)](https://github.com/ugurtheiron/ekap-tender-digest/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)

Finds software and IT tenders on EKAP (Turkey's public procurement portal), ranks them by deadline and
delivers them as an interactive HTML dashboard and an email digest.

![Dashboard with synthetic sample tenders](docs/dashboard.png)

*The screenshot shows made-up sample tenders.*

## Features

- Searches EKAP for several Turkish terms (`yazılım`, `bilişim`, `siber güvenlik`, ...) in one browser session.
- Keyword-based relevance scoring (`high` / `medium`; everything else is dropped) with an exclusion list
  for false positives. Matching is Turkish-aware (`İ`, `ı`, `ş` ... are folded to ASCII before comparing).
- Drops tenders whose deadline has already passed, de-duplicates by tender ID (İKN) and sorts by deadline.
- Marks urgency: `critical` (7 days or fewer), `soon` (14 days or fewer), `normal`.
- Remembers tender IDs between runs (`history.json`) so each report can flag what is new.
- Self-contained dashboard (`report.html`, no external assets) with search, city / type filters and a
  "new only" toggle, plus a plain inline-styled HTML email with the dashboard attached.
- The only third-party dependency is `requests`.

## How it works

| Step | Module | What happens |
|------|--------|--------------|
| 1. Scrape | `scrape_ekap.py` | Opens EKAP through the Firecrawl interact API (stealth proxy), applies the filters from `config.FILTERS`, searches each term and asks the agent for the visible tender cards as JSON. |
| 2. Filter | `parse_tenders.py` | Normalises each card, scores relevance, drops expired and duplicate tenders, adds `days_left` and `urgency`, sorts by deadline. |
| 3. Remember | `history.py` | Compares tender IDs with `history.json` and sets `is_new`. |
| 4. Render | `report.py` | Builds `report.html` and the email body. |
| 5. Deliver | `send_email.py` | Sends the email through the SendGrid REST API, one personalization per recipient. |

Steps 2, 4 and the email preview run entirely offline, so they can be tried without any account.

## Quickstart (offline, no API keys)

Requires Python 3.12 or newer.

```bash
python -m venv .venv
# activate it: `source .venv/bin/activate` (Linux/macOS) or `.venv\Scripts\activate` (Windows)
pip install -r requirements.txt

python tests.py                       # 7 assertion tests, no network

# Run the pipeline on synthetic sample data:
python parse_tenders.py examples/sample_raw_tenders.json -o tenders_sample.json
python report.py tenders_sample.json -o report.html          # open report.html in a browser
python send_email.py tenders_sample.json --preview email_preview_sample.html
```

The sample file contains four made-up tenders. Their deadlines are in the year 2099 so they never expire;
the last one is expired on purpose, so the filter step reports `4 scraped -> 3 relevant`. Because of the
far-future dates, every sample tender is marked `normal` urgency. The generated files are git-ignored.
On a Windows console, set `PYTHONUTF8=1` if Turkish characters in the terminal output look garbled
(the files themselves are always UTF-8).

## Live scraping and email (needs FIRECRAWL_API_KEY / SendGrid key; not run by CI)

These steps call external services and are not covered by the tests or by CI.

```bash
cp .env.example .env                  # then fill in the values below
python scrape_ekap.py                 # scrape every term in config.SEARCH_TERMS
python scrape_ekap.py --terms yazılım bilişim -o out.json
python scrape_ekap.py --email         # also email the report via SendGrid
python send_email.py out.json --to someone@example.com
```

`scrape_ekap.py` writes `tenders_yazilim_<date>.json` and `report.html` (both git-ignored) and updates
`history.json`. Without `FIRECRAWL_API_KEY` it exits immediately; without `SENDGRID_API_KEY` the email step
prints a notice and sends nothing.

| Variable | Purpose |
|----------|---------|
| `FIRECRAWL_API_KEY` | Required for scraping. |
| `SENDGRID_API_KEY` | Required for `--email` / `send_email.py` without `--preview`. |
| `EMAIL_TO` | Comma-separated recipients; each one gets a separate copy. There is no default: without it (or `--to`) nothing is sent. |
| `EMAIL_FROM` | Sender address, which must be verified in SendGrid. Defaults to the first `EMAIL_TO` entry. |

Search terms, EKAP panel filters and the relevance / exclusion keyword lists live in `config.py`.

## Project layout

```
config.py          .env loading, search terms, EKAP filters, relevance keywords
scrape_ekap.py     end-to-end pipeline (needs Firecrawl; never run by tests or CI)
parse_tenders.py   pure functions: normalise, score, enrich, dedupe, sort
history.py         tender-ID memory across runs
report.py          HTML dashboard and email body
send_email.py      SendGrid delivery, --preview writes the email HTML instead
tests.py           assertion tests, no dependencies, no network
examples/          synthetic sample input for the offline demo
```

## Tech

Python (stdlib plus `requests`), the [Firecrawl](https://www.firecrawl.dev/) API for browser automation,
the [SendGrid](https://sendgrid.com/) v3 API for mail, vanilla JavaScript in the dashboard.
CI runs `ruff` and the test script on Python 3.12.

## Known limits

- EKAP is a single-page app, so there are no per-tender deep links. The email explains how to find an
  announcement by pasting its İKN into the EKAP search box.
- Only the result cards visible after each search are read; further result pages are not opened, so a term
  with many matches is covered only partly.
- EKAP does not serve direct automated requests, and the live step reaches it through Firecrawl's stealth proxy.
  Check EKAP's terms of use before running it, and keep the request rate low. The offline demo sends nothing to EKAP.
- Scraping is driven by an AI browser agent and depends on EKAP's current UI labels (`config.FILTERS`);
  an EKAP redesign or a malformed agent answer can reduce results until the prompts or labels are updated.
- Relevance is plain keyword matching on the title and authority, so expect some false positives and misses.
- Dashboard and email text are in Turkish.
- Live scraping and delivery are not covered by tests.
- This project is not affiliated with EKAP or its operators.

## License

[MIT](LICENSE) © 2026 Uğur Özdemir
