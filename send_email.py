"""
Email the tender report via SendGrid.

Set SENDGRID_API_KEY (+ EMAIL_TO / EMAIL_FROM) in .env, then:
    python send_email.py tenders_yazilim_2026-07-01.json
"""

import argparse
import base64
import json
import os
import sys

import requests

import config
from report import build_dashboard, build_email, subject_line

API = "https://api.sendgrid.com/v3/mail/send"


def payload(html, subject, recipients, sender):
    """SendGrid request body — one personalization per recipient, so
    recipients never see each other's addresses."""
    return {
        "personalizations": [{"to": [{"email": e}]} for e in recipients],
        "from": {"email": sender},
        "subject": subject,
        "content": [{"type": "text/html", "value": html}],
    }


def send(html, subject, to=None, sender=None, attachment=None):
    """Send an HTML email (attachment = (filename, content) tuple).
    Returns False without error when no API key is set."""
    key = os.environ.get("SENDGRID_API_KEY")
    if not key:
        print("SENDGRID_API_KEY not set — skipping email.")
        return False

    recipients = [to] if isinstance(to, str) else (to or config.EMAIL_TO)
    if not recipients:
        print("No recipient: set EMAIL_TO or pass --to — skipping email.")
        return False
    body = payload(html, subject, recipients, sender or config.EMAIL_FROM or recipients[0])
    if attachment:
        name, content = attachment
        body["attachments"] = [{
            "content": base64.b64encode(content.encode()).decode(),
            "type": "text/html",
            "filename": name,
            "disposition": "attachment",
        }]

    resp = requests.post(API, timeout=30,
        headers={"Authorization": f"Bearer {key}"}, json=body)
    if not resp.ok:  # SendGrid returns readable JSON errors (e.g. unverified sender)
        sys.exit(f"SendGrid {resp.status_code}: {resp.text[:300]}")
    print(f"Report emailed to {', '.join(recipients)}.")
    return True


def main():
    ap = argparse.ArgumentParser(description="Email a tender report via SendGrid")
    ap.add_argument("input", help="Filtered tenders JSON file")
    ap.add_argument("--to", nargs="+", help="Recipients (default: EMAIL_TO)")
    ap.add_argument("--preview", nargs="?", const="email_preview.html", metavar="FILE",
                    help="Write the email HTML to a file instead of sending")
    args = ap.parse_args()

    with open(args.input, encoding="utf-8") as f:
        data = json.load(f)

    if args.preview:
        with open(args.preview, "w", encoding="utf-8") as f:
            f.write(build_email(data))
        print(f"{args.preview} written — subject: {subject_line(data)}")
        return

    if not send(build_email(data), subject_line(data), to=args.to,
                attachment=("report.html", build_dashboard(data))):
        sys.exit(1)


if __name__ == "__main__":
    main()
