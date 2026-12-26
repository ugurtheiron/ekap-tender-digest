# Contributing to ekap-tender-digest

Thanks for taking the time to improve this project. Bug reports, fixes, tests and documentation
improvements are all welcome. Please read the [Code of Conduct](CODE_OF_CONDUCT.md) first.

## Before you start

- For anything larger than a small fix, open an issue first so we can agree on the approach.
- Search existing issues and pull requests to avoid duplicates.
- Never include secrets (API keys, `.env` contents) or personal data in issues, commits or logs.

## Development setup

You need Python 3.12 or newer. Nothing below needs an API key or network access.

```bash
python -m venv .venv
# activate it: `source .venv/bin/activate` (Linux/macOS) or `.venv\Scripts\activate` (Windows)
pip install -r requirements.txt
pip install ruff

python tests.py        # assertion tests, no network
ruff check .           # lint
```

Both commands must pass before you open a pull request. CI runs the same checks.

## Making a change

1. Fork the repository and create a branch from `main` (for example `fix/deadline-parsing`).
2. Keep the change small and focused; unrelated cleanups belong in a separate pull request.
3. Add or update tests in `tests.py` for any behavior change. Tests must stay offline: no real
   Firecrawl, SendGrid or EKAP requests. Use small synthetic fixtures like the ones already in the file.
4. Update `README.md` if you change commands, configuration or behavior.
5. Commit with [Conventional Commits](https://www.conventionalcommits.org/) messages, such as
   `fix: handle missing deadline`, `feat: add city filter` or `docs: clarify setup`.
6. Open a pull request and fill in the template.

## Project conventions

- Keep pure logic (`parse_tenders.py`, `report.py`, `history.py`) free of network calls and side effects
  so it stays testable; network code belongs in `scrape_ekap.py` and `send_email.py`.
- Do not commit generated output (`tenders_*.json`, `report.html`, `history.json`) or real credentials.
  The `.gitignore` already covers them.
- Sample data must be synthetic. Do not paste real tender announcements into fixtures or issues.
- Search terms, EKAP filters and keyword lists live in `config.py`.

## Reporting bugs and requesting features

Use the issue forms. For a bug, include the command you ran, what you expected, what happened and your
Python version and OS. For security problems, do not open a public issue; see [SECURITY.md](SECURITY.md).

## License

By contributing you agree that your contributions are licensed under the [MIT License](LICENSE).
