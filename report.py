"""
Render filtered tenders as an interactive HTML dashboard and a plain
HTML email body. Both are self-contained (no external assets).

Usage:
    python report.py tenders_yazilim_2026-07-01.json -o report.html
"""

import argparse
import html
import json

from config import EKAP_URL

COLORS = {"critical": "#dc2626", "soon": "#d97706", "normal": "#16a34a", "expired": "#9ca3af"}


def counts(data):
    """Return (new, critical) tender counts."""
    tenders = data["tenders"]
    return (sum(t.get("is_new", False) for t in tenders),
            sum(t.get("urgency") == "critical" for t in tenders))


def subject_line(data):
    new, critical = counts(data)
    return (f"EKAP İhale Raporu {data['scrape_date']} — "
            f"{len(data['tenders'])} ihale, {new} yeni, {critical} acil")


def build_email(data, limit=20):
    """Simple inline-styled table that renders in any mail client."""
    active = [t for t in data["tenders"] if t.get("urgency") != "expired"]
    rows = []
    for t in active:
        color = COLORS.get(t.get("urgency"), "#ccc")
        badge = ' <b style="color:#2563eb">[YENİ]</b>' if t.get("is_new") else ""
        days = f"{t['days_left']} gün" if t.get("days_left") is not None else ""
        rows.append(
            f'<tr><td style="padding:8px;border-left:4px solid {color};white-space:nowrap">'
            f'<b>{html.escape(t["deadline"][:10])}</b><br><small>{days}</small></td>'
            f'<td style="padding:8px">{html.escape(t["tender_id"])}{badge}<br>'
            f'<b>{html.escape(t["title"])}</b><br>'
            f'<small>{html.escape(t["contracting_authority"])} — {html.escape(t["city"])}</small></td></tr>')
        if len(rows) == limit:
            break

    new, critical = counts(data)
    example = active[0]["tender_id"] if active else "2026/123456"
    return (
        f"<h2>EKAP Yazılım İhaleleri — {data['scrape_date']}</h2>"
        f"<p><b>{len(data['tenders'])}</b> ilgili ihale &bull; "
        f'<b style="color:#2563eb">{new} yeni</b> &bull; '
        f'<b style="color:#dc2626">{critical} tanesi 7 gün içinde kapanıyor</b></p>'
        f'<table style="border-collapse:collapse;font-family:sans-serif">{"".join(rows)}</table>'
        f'<p style="margin-top:16px;padding:10px 12px;background:#f3f4f6;'
        f'border-left:4px solid #2563eb;font-size:13px;font-family:sans-serif">'
        f'<b>İlana nasıl ulaşırım?</b> <a href="{EKAP_URL}">EKAP arama sayfasını</a> açın ve '
        f'ilgilendiğiniz ihalenin İKN numarasını (örn. {example}) arama kutusuna yapıştırın — '
        f'ilan doğrudan görüntülenir.</p>'
        f'<p><small>Filtrelenebilir tam liste ekteki report.html dosyasındadır.</small></p>')


def build_dashboard(data):
    """Self-contained interactive page: search, filters, urgency colors."""
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.replace("__DATA__", payload)


TEMPLATE = """<!doctype html>
<html lang="tr"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>EKAP İhale Raporu</title>
<style>
  body{font-family:system-ui,sans-serif;margin:0;background:#f3f4f6;color:#111}
  header{background:#1e3a8a;color:#fff;padding:16px 24px}
  header h1{margin:0;font-size:20px} header p{margin:4px 0 0;opacity:.8;font-size:13px}
  .wrap{max-width:1100px;margin:0 auto;padding:16px}
  .stats{display:flex;gap:12px;margin-bottom:12px;flex-wrap:wrap}
  .stat{background:#fff;border-radius:8px;padding:10px 18px;box-shadow:0 1px 3px rgba(0,0,0,.1)}
  .stat b{font-size:22px;display:block}
  .controls{display:flex;gap:8px;margin-bottom:12px;flex-wrap:wrap;align-items:center}
  .controls input[type=text],.controls select{padding:8px;border:1px solid #d1d5db;border-radius:6px;font-size:14px}
  .controls input[type=text]{flex:1;min-width:180px}
  table{width:100%;border-collapse:collapse;background:#fff;border-radius:8px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.1)}
  th{background:#f9fafb;text-align:left;padding:10px;font-size:12px;text-transform:uppercase;color:#6b7280}
  td{padding:10px;border-top:1px solid #f3f4f6;font-size:14px;vertical-align:top}
  tr td:first-child{border-left:4px solid var(--u,#ccc);white-space:nowrap}
  small{color:#6b7280}
  .new{background:#2563eb;color:#fff;border-radius:4px;padding:1px 6px;font-size:11px;font-weight:700}
</style></head><body>
<header><h1>🏛️ EKAP Yazılım İhaleleri</h1><p id="meta"></p></header>
<div class="wrap">
  <div class="stats" id="stats"></div>
  <div class="controls">
    <input type="text" id="q" placeholder="Ara: başlık, kurum, İKN…">
    <select id="city"><option value="">Tüm İller</option></select>
    <select id="type"><option value="">Tüm Türler</option></select>
    <label><input type="checkbox" id="onlynew"> Sadece yeni</label>
    <span id="count"></span>
  </div>
  <table><thead><tr>
    <th>Son Tarih</th><th>İKN</th><th>İhale</th><th>İl</th><th>Tür</th>
  </tr></thead><tbody id="rows"></tbody></table>
</div>
<script>
const DATA = __DATA__, T = DATA.tenders;
const COLORS = {critical:"#dc2626", soon:"#d97706", normal:"#16a34a", expired:"#9ca3af"};
const $ = id => document.getElementById(id);
const esc = s => (s||"").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const lower = s => (s||"").toLocaleLowerCase("tr");

$("meta").textContent = `Tarama: ${DATA.scrape_date} • Terimler: ${(DATA.search_terms||[]).join(", ")}`;
const newCount = T.filter(t => t.is_new).length;
const critCount = T.filter(t => t.urgency === "critical").length;
$("stats").innerHTML =
  `<div class="stat"><b>${T.length}</b>ilgili ihale</div>` +
  `<div class="stat"><b style="color:#2563eb">${newCount}</b>yeni</div>` +
  `<div class="stat"><b style="color:#dc2626">${critCount}</b>7 gün içinde</div>`;

for (const [id, key] of [["city","city"], ["type","procurement_type"]])
  [...new Set(T.map(t => t[key]).filter(Boolean))].sort()
    .forEach(v => $(id).insertAdjacentHTML("beforeend", `<option>${esc(v)}</option>`));

function row(t) {
  const days = t.days_left == null ? "" : t.days_left < 0 ? "süresi geçti" : t.days_left + " gün";
  return `<tr><td style="--u:${COLORS[t.urgency]||"#ccc"}"><b>${esc((t.deadline||"").slice(0,10))}</b><br><small>${days}</small></td>
    <td>${t.is_new ? '<span class="new">YENİ</span><br>' : ""}<a href="https://ekapv2.kik.gov.tr/ekap/search" target="_blank" rel="noopener">${esc(t.tender_id)}</a></td>
    <td><b>${esc(t.title)}</b><br><small>${esc(t.contracting_authority)}</small></td>
    <td>${esc(t.city)}</td><td>${esc(t.procurement_type)}</td></tr>`;
}

function render() {
  const q = lower($("q").value);
  const rows = T.filter(t =>
    (!$("city").value || t.city === $("city").value) &&
    (!$("type").value || t.procurement_type === $("type").value) &&
    (!$("onlynew").checked || t.is_new) &&
    (!q || lower(t.title + t.contracting_authority + t.tender_id).includes(q)));
  $("rows").innerHTML = rows.map(row).join("");
  $("count").textContent = rows.length + " ihale";
}
["q","city","type","onlynew"].forEach(id => $(id).addEventListener("input", render));
render();
</script></body></html>
"""


def main():
    ap = argparse.ArgumentParser(description="Render tender JSON as an HTML dashboard")
    ap.add_argument("input", help="Filtered tenders JSON file")
    ap.add_argument("-o", "--output", default="report.html")
    args = ap.parse_args()

    with open(args.input, encoding="utf-8") as f:
        data = json.load(f)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(build_dashboard(data))
    print(f"{args.output} written ({len(data['tenders'])} tenders)")


if __name__ == "__main__":
    main()
