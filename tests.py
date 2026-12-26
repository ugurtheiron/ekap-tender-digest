"""
Assertion tests for the EKAP pipeline — no dependencies, no network.

Run after every change:
    python tests.py
"""

import os
import tempfile
from datetime import date

import history
from parse_tenders import normalize, parse_deadline, process
from report import build_dashboard, build_email, subject_line

TODAY = date(2026, 7, 1)


def raw_tender(tid, title, loc="ANKARA, 10.07.2026 10:00", authority="BİLGİ İŞLEM"):
    return {"tender_id": tid, "title": title, "location_date": loc,
            "contracting_authority": authority, "status": "Katılıma Açık",
            "procurement_type": "Hizmet", "procedure": "Açık"}


def fixture():
    return {"scrape_date": str(TODAY), "search_terms": ["yazılım"], "tenders": [
        raw_tender("2026/1", "KİMLİK YAZILIM ALIMI", "ANKARA, 03.07.2026 10:00"),
        raw_tender("2026/2", "DİJİTAL DÖNÜŞÜM YAZILIMI", "İSTANBUL, 10.07.2026 11:30"),
        raw_tender("2026/3", "YAZILIM BAKIM BİLİŞİM", "BURSA, 30.06.2026 09:00"),
        raw_tender("2026/4", "KIYAFET ALIMI", "TRABZON, 12.08.2026 10:30"),  # excluded
        raw_tender("2026/1", "KİMLİK YAZILIM ALIMI (kopya)"),                # duplicate
        # broken cards the interact agent occasionally returns:
        {"tender_id": "2026/5", "title": None, "location_date": None,
         "contracting_authority": None, "status": None},                     # null fields
        "çıplak string kart",                                                # not even a dict
    ]}


def test_parse():
    assert normalize("YAZILIM Bilişim İŞİ") == "yazilim bilisim isi"
    assert parse_deadline("ANKARA, 03.07.2026 10:00") == ("ANKARA", "2026-07-03T10:00")
    assert parse_deadline("bozuk veri") == ("", "")

    r = process(fixture(), today=TODAY)
    assert r["total_scraped"] == 6 and r["total_relevant"] == 2  # dedup + exclude + expired drop
    by = {t["tender_id"]: t for t in r["tenders"]}
    assert by["2026/1"]["days_left"] == 2 and by["2026/1"]["urgency"] == "critical"
    assert by["2026/2"]["days_left"] == 9 and by["2026/2"]["urgency"] == "soon"
    assert "2026/3" not in by, "expired tenders are dropped in process()"
    assert "2026/5" not in by, "null-field card is survived and filtered out"
    deadlines = [t["deadline"] for t in r["tenders"]]
    assert deadlines == sorted(deadlines)

    odd = {"tender_id": "2026/6", "title": "YAZILIM", "deadline": "yarın sabah"}
    r = process({"tenders": [odd]}, today=TODAY)
    assert r["tenders"][0]["days_left"] is None, "an unreadable deadline must not stop the run"


def test_history():
    path = os.path.join(tempfile.gettempdir(), "ekap_hist_test.json")
    if os.path.exists(path):
        os.remove(path)

    first = history.mark_new([{"tender_id": "2026/1"}, {"tender_id": "2026/2"}], path)
    assert all(t["is_new"] for t in first), "first run: everything is new"

    second = history.mark_new([{"tender_id": "2026/1"}, {"tender_id": "2026/2"}], path)
    assert not any(t["is_new"] for t in second), "second run: nothing is new"

    third = history.mark_new([{"tender_id": "2026/2"}, {"tender_id": "2026/9"}], path)
    assert [t["is_new"] for t in third] == [False, True], "only the unseen ID is new"

    with open(path, "w") as f:
        f.write("bozuk json")
    fourth = history.mark_new([{"tender_id": "2026/1"}], path)
    assert fourth[0]["is_new"], "corrupt history resets gracefully"
    os.remove(path)


def test_report():
    r = process(fixture(), today=TODAY)
    for t in r["tenders"]:
        t["is_new"] = t["tender_id"] == "2026/2"

    mail = build_email(r)
    assert "<a href" in mail and "İKN numarasını" in mail  # footer guidance link only
    assert mail.count("<a href") == 1, "tender rows must not contain links"
    assert "2026/3" not in mail, "expired tenders stay out of the email"
    assert "[YENİ]" in mail and "ekteki report.html" in mail

    dash = build_dashboard(r)
    assert "__DATA__" not in dash and "Sadece yeni" in dash

    assert subject_line(r) == "EKAP İhale Raporu 2026-07-01 — 2 ihale, 1 yeni, 1 acil"


def test_email_skip():
    from send_email import send
    saved = os.environ.pop("SENDGRID_API_KEY", None)
    try:
        assert send("<b>x</b>", "test") is False, "no API key -> graceful skip"
    finally:
        if saved:
            os.environ["SENDGRID_API_KEY"] = saved


def test_email_payload():
    from send_email import payload
    p = payload("<b>x</b>", "konu", ["a@x.com", "b@y.com", "c@z.com"], "me@s.com")
    assert len(p["personalizations"]) == 3, "one personalization per recipient"
    assert p["personalizations"][1]["to"] == [{"email": "b@y.com"}]
    assert all(len(pers["to"]) == 1 for pers in p["personalizations"]), \
        "recipients must never share a 'to' line"


def test_email_needs_recipient():
    import config
    from send_email import send
    saved_key, saved_to = os.environ.get("SENDGRID_API_KEY"), config.EMAIL_TO
    os.environ["SENDGRID_API_KEY"], config.EMAIL_TO = "test", []
    try:
        assert send("<b>x</b>", "test") is False, "no recipient -> nothing is sent"
    finally:
        config.EMAIL_TO = saved_to
        if saved_key is None:
            del os.environ["SENDGRID_API_KEY"]
        else:
            os.environ["SENDGRID_API_KEY"] = saved_key


def test_extract_tenders():
    from scrape_ekap import extract_tenders
    assert extract_tenders('Result: [{"tender_id": "2026/1"}] done') == [{"tender_id": "2026/1"}]
    assert extract_tenders("nothing here") == []
    assert extract_tenders("[{broken]") == [], "malformed agent answer must not stop the run"


if __name__ == "__main__":
    for test in (test_parse, test_history, test_report, test_email_skip, test_email_payload,
                 test_email_needs_recipient, test_extract_tenders):
        test()
        print(f"{test.__name__} OK")
    print("All tests passed.")
