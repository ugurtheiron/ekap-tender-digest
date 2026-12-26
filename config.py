"""Configuration for the EKAP tender pipeline."""

import os


def _load_dotenv():
    """Load KEY=VALUE lines from .env next to this file (no dependency)."""
    path = os.path.join(os.path.dirname(__file__), ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()

EKAP_URL = "https://ekapv2.kik.gov.tr/ekap/search"

# EKAP does not serve plain automated requests; the page is loaded through
# Firecrawl's stealth proxy. Check EKAP's terms of use before running it.
SCRAPE_OPTIONS = {
    "proxy": "stealth",
    "waitFor": 10000,
    "location": {"country": "TR", "languages": ["tr"]},
}

# Seconds the interact agent may spend per step (server-side, max 300).
INTERACT_TIMEOUT = 120

# EKAP filters applied once before searching. Keys are the labels in the
# EKAP left panel; a string = single choice (radio), a list = options to
# tick (buttons/dropdown). Empty = keep EKAP's default. Values must match
# the EKAP UI labels exactly.
FILTERS = {
    "Alım Türü": ["Mal", "Hizmet", "Danışmanlık"],  # or "Yapım"
    "İhale Tarihi": "Bugünden İtibaren",             # or "Tarih Aralığı"
    "İhale Durumu": [],  # "Teklif Vermeye Açık", "Teklifler Değerlendiriliyor",
                         # "Teklif Değerlendirme Tamamlanmış", "Sözleşme İmzalanmış", "İptal Edilmiş"
    "İhale Usulü": [],   # "Açık", "Belli İstekliler Arasında", "Pazarlık (Hepsi)", "Tasarım Yarışması"
    "İhale İli": [],     # "ANKARA", "İSTANBUL", "İZMİR", ...
    "Teklif Türü": [],   # "Götürü-Anahtar Teslimi Götürü", "Birim Fiyat", "Karma"
    "Kapsam": [],        # "4734 Kapsamında" (EKAP default), "İstisna", "Kapsam Dışı"
}

# Turkish search terms for software / IT tenders.
SEARCH_TERMS = [
    "yazılım",
    "bilişim",
    "siber güvenlik",
    "bilgi sistemi",
    "bilgi teknolojileri",
    "dijital",
]

# A tender is software-related if its title/authority contains these.
SOFTWARE_KEYWORDS = [
    "yazılım", "bilişim", "bilgi sistemi", "bilgi teknoloji", "bilgi işlem",
    "siber güvenlik", "dijital", "otomasyon", "veri tabanı", "erp", "crm",
    "web", "mobil uygulama", "e-devlet", "bulut", "lisans", "entegrasyon",
    "yapay zeka", "sunucu", "donanım",
]

# Drop a tender even if it mentions software (false positives).
EXCLUDE_KEYWORDS = [
    "mama üretimi", "kıyafet", "taşıma", "yemek", "temizlik",
    "inşaat", "asfalt", "köprü",
]

# Email report — set in .env or the environment.
# EMAIL_TO is a comma-separated list; every recipient gets their own copy
# (they never see each other's addresses).
# There is no default recipient: without EMAIL_TO (or --to) nothing is sent.
EMAIL_TO = [e.strip() for e in os.environ.get("EMAIL_TO", "").split(",") if e.strip()]
EMAIL_FROM = os.environ.get("EMAIL_FROM") or (EMAIL_TO[0] if EMAIL_TO else "")
