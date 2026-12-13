"""Tabel skenario yang masuk dan tidak masuk (komentar reviewer #3), langsung dari berkas pra-registrasi yang dibekukan
(scenarios/prereg-ablation.json). Alasan asli berbahasa Indonesia dipertahankan di kolom reason_original_id;
kolom reason_en adalah terjemahan penulis (kata demi kata, tanpa menambah isi).
Run dari akar repo:  python3 -I reanalysis/scenario_selection.py   ->  appendix/scenario_selection.csv"""
import csv, json, os

EN = {
    "S-SMOKE-01": "page title and main heading (HTTP status not reachable -> partial)",
    "S-NAV-02": "hover menu, click item, expectURL, destination heading",
    "S-HOME-01": "href attribute of the 'Daftar PSB' button",
    "S-HOME-02": "click 'Info Terbaru', expectURL, heading 'Berita Terbaru'",
    "S-HOME-03": "click statistic link, expectURL contains anchor (HTTP status of the alumni page not reachable -> partial)",
    "S-HOME-04": "click 'Selengkapnya', modal title visible (number of controls and modal closing not reachable -> partial)",
    "S-HOME-05": "click news card, article heading equals the card title read on the page",
    "S-HOME-06": "click FAQ question, answer visible",
    "S-NEWS-01": "page 1 shows cards (comparison of page 1 and page 2 not reachable -> partial)",
    "S-NEWS-05": "click card, expectURL, heading equals card title (date comparison not reachable -> partial)",
    "S-NEWS-06": "breadcrumb visible, share-link href contains the article URL (starts at RAQA_ARTICLE_PATH)",
    "S-NEWS-07": "'Artikel Terkait' list not empty (condition 'does not contain its own URL' not reachable -> partial; starts at RAQA_ARTICLE_PATH)",
    "S-NEWS-09": "click student article, heading equals card title",
    "S-AUTH-01": "username/password inputs visible, type=password (enabled button and CSRF not reachable -> partial)",
    "S-AUTH-02": "submit empty form, stays on /login, validation message",
    "S-AUTH-03": "enter wrong credentials, stays on /login, error message (ground truth: FAIL, real defect)",
    "S-AUTH-05": "click 'Kembali ke Landing Page', expectURL portal",
    "S-PAGE-01": "parameterised over 48 pages; requires iterating over many pages",
    "S-NAV-01": "checks all menu items at once (many elements)",
    "S-NEWS-02": "requires counting/aggregation across pages",
    "S-NEWS-03": "requires counting and comparing two URLs",
    "S-NEWS-04": "checks the dates of all cards (many elements)",
    "S-NEWS-08": "numeric comparison after reload",
    "S-NEWS-10": "reads the clipboard",
    "S-AUTH-04": "requires a test account (also skipped by B1)",
    "S-LINK-01": "HTTP requests to all links",
    "S-LINK-02": "checks all links (ground truth FAIL, but outside the vocabulary)",
    "S-LINK-03": "HTTP requests to all images",
    "S-QUAL-01": "axe-core scan (not a UI action)",
    "S-QUAL-02": "<link rel=canonical> tag is not in the accessibility tree",
    "S-QUAL-03": "mobile viewport measurement",
}
pre = json.load(open("scenarios/prereg-ablation.json"))
cat = json.load(open("scenarios/catalog.json"))["scenarios"]
gt = json.load(open("scenarios/ground-truth.json"))["expected"]
assert set(pre["in"]) | set(pre["out"]) == {s["id"] for s in cat} and not set(pre["in"]) & set(pre["out"]), "prereg tidak menutup katalog"
assert set(EN) == {s["id"] for s in cat}, "terjemahan tidak lengkap"
os.makedirs("appendix", exist_ok=True)
with open("appendix/scenario_selection.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["scenario_id", "feature", "goal", "acceptance_criteria", "ground_truth", "included", "reason_en", "reason_original_id"])
    for s in cat:
        inc = s["id"] in pre["in"]
        w.writerow([s["id"], s["feature"], s["goal"], " | ".join(s["acceptance_criteria"]), gt.get(s["id"], "PASS"),
                    "yes" if inc else "no", EN[s["id"]], (pre["in"] if inc else pre["out"])[s["id"]]])
print(f"included {len(pre['in'])}, excluded {len(pre['out'])}; rule: {pre['note'][:160]}...")
