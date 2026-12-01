#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import re
import json
import html
import shutil
import hashlib
import subprocess
from collections import Counter
from datetime import date

BASE_DIR = os.environ.get("HUB_DIR", "/var/www/hub")  # HUB_DIR tylko do testów
DOMAIN = "https://mojniezbednik.pl"
TODAY = date.today().isoformat()
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(SCRIPT_DIR, ".build-state.json")

def _site_updated():
    """Data ostatniej zmiany w repozytorium (commit), a nie dzień uruchomienia generatora."""
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cs"], cwd=SCRIPT_DIR,
                             capture_output=True, text=True, timeout=10).stdout.strip()
        return out or TODAY
    except Exception:
        return TODAY

SITE_UPDATED = _site_updated()

# Stan z poprzedniego uruchomienia: skrót treści i data ostatniej realnej zmiany każdej strony
try:
    with open(STATE_FILE, encoding="utf-8") as f:
        BUILD_STATE = json.load(f)
except Exception:
    BUILD_STATE = {}

def pl_plural(n, one, few, many):
    if n == 1:
        return one
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return few
    return many

# 1. Tworzenie katalogów
for sub in ["", "kuchnia", "warsztat", "rower", "listy", "en", "en/workshop", "en/cycling", "en/kitchen", "en/checklists"]:
    os.makedirs(os.path.join(BASE_DIR, sub), exist_ok=True)

def save_file(rel_path, content):
    full_path = os.path.join(BASE_DIR, rel_path)
    data = content.strip() + "\n"
    # Data w stopce nie liczy się jako zmiana treści strony
    digest = hashlib.sha256(data.replace(SITE_UPDATED, "").encode("utf-8")).hexdigest()
    prev = BUILD_STATE.get(rel_path, {})
    lastmod = prev.get("lastmod", TODAY) if prev.get("hash") == digest else TODAY
    BUILD_STATE[rel_path] = {"hash": digest, "lastmod": lastmod}
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(data)

# 2. Główny arkusz stylów (Poprawiony selektor * + styl przycisku języka)
STYLE_CSS = """
:root {
    --bg: #0f172a;
    --card: #1e293b;
    --text: #f8fafc;
    --muted: #cbd5e1;
    --accent: #f59e0b;
    --accent-hover: #d97706;
    --border: #334155;
    --success: #10b981;
    --danger: #ef4444;
    --warning-bg: rgba(245, 158, 11, 0.12);
    --danger-bg: rgba(239, 68, 68, 0.12);
    --on-accent: #000;
    --soft: rgba(255,255,255,0.04);
    --soft-2: rgba(255,255,255,0.08);
    --soft-line: rgba(255,255,255,0.06);
    --secondary: #334155;
    --secondary-hover: #475569;
    --shadow: 0 4px 12px rgba(0,0,0,0.35);
    color-scheme: dark;
}
@media (prefers-color-scheme: light) {
    :root {
        --bg: #f8fafc;
        --card: #ffffff;
        --text: #0f172a;
        --muted: #475569;
        --accent: #b45309;
        --accent-hover: #92400e;
        --border: #e2e8f0;
        --success: #047857;
        --danger: #b91c1c;
        --warning-bg: rgba(245, 158, 11, 0.13);
        --danger-bg: rgba(239, 68, 68, 0.09);
        --on-accent: #fff;
        --soft: rgba(15,23,42,0.04);
        --soft-2: rgba(15,23,42,0.08);
        --soft-line: rgba(15,23,42,0.08);
        --secondary: #e2e8f0;
        --secondary-hover: #cbd5e1;
        --shadow: 0 4px 14px rgba(15,23,42,0.10);
        color-scheme: light;
    }
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
    font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background-color: var(--bg);
    color: var(--text);
    line-height: 1.6;
    padding-bottom: 3rem;
}
a:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible {
    outline: 3px solid var(--accent);
    outline-offset: 2px;
}
header {
    background: var(--card);
    border-bottom: 1px solid var(--border);
    padding: 1rem;
    position: sticky;
    top: 0;
    z-index: 100;
}
.nav-container {
    max-width: 960px;
    margin: 0 auto;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.75rem;
}
.logo {
    font-size: 1.25rem;
    font-weight: 800;
    color: var(--accent);
    text-decoration: none;
    letter-spacing: -0.5px;
}
nav { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; }
nav a {
    color: var(--text);
    text-decoration: none;
    font-size: 0.9rem;
    font-weight: 600;
    padding: 0.35rem 0.65rem;
    border-radius: 0.4rem;
    background: var(--soft);
    white-space: nowrap;
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
}
nav a:hover { color: var(--accent); background: var(--soft-2); }
.lang-btn {
    background: transparent;
    color: var(--accent);
    border: 1px solid var(--accent);
    padding: 0.3rem 0.6rem;
    font-size: 0.82rem;
    font-weight: 700;
    border-radius: 0.4rem;
    cursor: pointer;
    margin: 0;
}
.lang-btn:hover { background: var(--accent); color: var(--on-accent); }
a.lang-btn { text-decoration: none; display: inline-block; }
.en-hint {
    max-width: 960px;
    margin: 1rem auto 0;
    padding: 0.6rem 1rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    background: var(--warning-bg);
    border: 1px solid var(--accent);
    border-radius: 0.5rem;
}
.en-hint[hidden] { display: none; }
.en-hint a { color: var(--accent); font-weight: 700; text-decoration: none; }
.en-hint-x { background: transparent; border: none; color: var(--muted); font-size: 1.1rem; cursor: pointer; padding: 0 0.25rem; }
main {
    max-width: 960px;
    margin: 1.5rem auto;
    padding: 0 1rem;
}
h1 { font-size: 1.75rem; margin-bottom: 0.75rem; line-height: 1.3; }
h2 { font-size: 1.3rem; margin: 1.5rem 0 0.75rem; color: var(--accent); }
p { margin-bottom: 1rem; color: var(--muted); }
.grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 1rem;
    margin-top: 1rem;
}
.card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 0.75rem;
    padding: 1.25rem;
    text-decoration: none;
    color: var(--text);
    transition: transform 0.15s ease, border-color 0.15s ease;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
.card:hover {
    transform: translateY(-2px);
    border-color: var(--accent);
    box-shadow: var(--shadow);
}
.card h3 { font-size: 1.1rem; margin-bottom: 0.5rem; color: var(--text); line-height: 1.35; }
.card .card-val {
    font-size: 0.92rem;
    font-weight: 700;
    color: var(--accent);
    margin-bottom: 0;
    padding-top: 0.5rem;
    border-top: 1px solid var(--soft-line);
}
.badge {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    padding: 0.2rem 0.5rem;
    border-radius: 0.3rem;
    background: rgba(245, 158, 11, 0.15);
    color: var(--accent);
    margin-bottom: 0.5rem;
    width: fit-content;
}
.param-box {
    background: var(--card);
    border: 2px solid var(--accent);
    border-radius: 0.75rem;
    padding: 1.5rem;
    margin: 1.25rem 0;
    display: flex;
    justify-content: space-around;
    flex-wrap: wrap;
    gap: 1.25rem;
    text-align: center;
}
.param-item .label { font-size: 0.85rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 0.25rem; }
.param-item .val { font-size: 1.9rem; font-weight: 800; color: var(--accent); line-height: 1.2; }
.alert-box {
    background: var(--warning-bg);
    border-left: 4px solid var(--accent);
    padding: 1rem 1.25rem;
    border-radius: 0.5rem;
    margin: 1.25rem 0;
    color: var(--text);
    font-size: 0.95rem;
}
.alert-danger {
    background: var(--danger-bg);
    border-left: 4px solid var(--danger);
}
.timer-box {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 0.75rem;
    padding: 1.25rem;
    text-align: center;
    margin: 1.5rem 0;
}
.timer-display {
    font-size: 3rem;
    font-weight: 800;
    font-variant-numeric: tabular-nums;
    margin: 0.5rem 0;
    color: var(--success);
}
.wakelock-status {
    font-size: 0.85rem;
    color: var(--muted);
    margin-bottom: 0.5rem;
}
button, .btn {
    background: var(--accent);
    color: var(--on-accent);
    border: none;
    padding: 0.65rem 1.1rem;
    font-size: 0.92rem;
    font-weight: 700;
    border-radius: 0.5rem;
    cursor: pointer;
    margin: 0.2rem;
    display: inline-block;
    text-decoration: none;
}
button:hover, .btn:hover { background: var(--accent-hover); }
.btn-secondary { background: var(--secondary); color: var(--text); }
.btn-secondary:hover { background: var(--secondary-hover); }
.share-bar { display: flex; align-items: center; flex-wrap: wrap; gap: 0.5rem; margin-top: 2rem; padding-top: 1rem; border-top: 1px solid var(--border); }
.share-btn { display: inline-flex; align-items: center; gap: 0.45rem; min-height: 44px; margin: 0; }
.share-msg { font-size: 0.9rem; color: var(--muted); }
.print-url { display: none; }
.filter-bar {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin-bottom: 1rem;
}
.filter-btn {
    background: var(--card);
    color: var(--muted);
    border: 1px solid var(--border);
    padding: 0.45rem 0.85rem;
    font-size: 0.85rem;
    border-radius: 2rem;
    cursor: pointer;
    margin: 0;
}
.filter-btn.active, .filter-btn:hover {
    background: var(--accent);
    color: var(--on-accent);
    border-color: var(--accent);
}
label {
    display: block;
    font-size: 0.92rem;
    font-weight: 600;
    margin-bottom: 0.35rem;
    color: var(--text);
}
input, select {
    width: 100%;
    padding: 0.75rem;
    background: var(--bg);
    border: 1px solid var(--border);
    color: var(--text);
    border-radius: 0.5rem;
    font-size: 1rem;
    margin-bottom: 1rem;
}
.form-row {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 0.75rem;
}
.info-box {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 0.5rem;
    padding: 1.15rem;
    margin-bottom: 0.85rem;
}
.info-box h3 { font-size: 1.05rem; margin-bottom: 0.4rem; color: var(--text); }
.info-box p, .info-box ul { margin-bottom: 0; font-size: 0.95rem; color: var(--muted); }
.info-box ul { padding-left: 1.25rem; }
.info-box li { margin-bottom: 0.35rem; }
.breadcrumbs { font-size: 0.85rem; color: var(--muted); margin-bottom: 1rem; }
.breadcrumbs a { color: var(--accent); text-decoration: none; }
.no-results {
    display: none;
    padding: 1.5rem;
    text-align: center;
    background: var(--card);
    border: 1px dashed var(--border);
    border-radius: 0.5rem;
    color: var(--muted);
    margin-top: 1rem;
}

/* --- IKONY, NAGŁÓWEK I TELEFON --- */
.ico { width: 1.05em; height: 1.05em; flex-shrink: 0; vertical-align: -0.15em; }
.logo { display: inline-flex; align-items: center; gap: 0.4rem; }
.logo .ico { width: 1.25em; height: 1.25em; }
.nav-container .lang-btn { order: 3; }
.cat-card h3 { display: flex; align-items: center; gap: 0.55rem; font-size: 1.2rem; }
.cat-card h3 .ico { width: 1.5rem; height: 1.5rem; color: var(--accent); }
.cat-card p { margin-bottom: 0; }
@media (max-width: 640px) {
    header { position: static; padding: 0.65rem 0.85rem 0.5rem; }
    .nav-container { gap: 0.5rem; }
    .nav-container .lang-btn { order: 1; margin-left: auto; }
    nav {
        order: 2;
        flex-basis: 100%;
        flex-wrap: nowrap;
        overflow-x: auto;
        scrollbar-width: none;
        -webkit-overflow-scrolling: touch;
        padding-bottom: 0.15rem;
    }
    nav::-webkit-scrollbar { display: none; }
    main { margin-top: 1rem; }
    h1 { font-size: 1.45rem; }
    h2 { font-size: 1.2rem; }
    .param-box { padding: 1.1rem; }
    .param-item .val { font-size: 1.6rem; }
    .checklist-action-bar { top: 0.5rem; }
    .en-hint { margin: 0.75rem 0.75rem 0; }
}

/* --- TABELE POWIĄZANYCH POZYCJI --- */
.table-wrap { overflow-x: auto; margin-bottom: 1rem; }
.rel-table { width: 100%; border-collapse: collapse; font-size: 0.92rem; background: var(--card); border: 1px solid var(--border); border-radius: 0.5rem; overflow: hidden; }
.rel-table th { text-align: left; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.4px; color: var(--muted); padding: 0.55rem 0.8rem; border-bottom: 1px solid var(--border); }
.rel-table td { padding: 0.55rem 0.8rem; border-bottom: 1px solid var(--soft-line); vertical-align: top; color: var(--text); }
.rel-table td:last-child { color: var(--accent); font-weight: 700; white-space: nowrap; }
.rel-table tr:last-child td { border-bottom: none; }
.rel-table a { color: var(--text); text-decoration: none; }
.rel-table a:hover { color: var(--accent); text-decoration: underline; }
.rel-table tr.current td { background: var(--warning-bg); font-weight: 700; }
.rel-table tr.current td:first-child { box-shadow: inset 3px 0 0 var(--accent); }
@media (max-width: 640px) { .rel-table td:last-child { white-space: normal; } }

/* --- STYLE DLA INTERAKTYWNYCH CHECKLIST --- */
.checklist-action-bar {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin: 1.25rem 0;
    padding: 1rem;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 0.75rem;
    justify-content: space-between;
    align-items: center;
    position: sticky;
    top: 68px;
    z-index: 90;
    box-shadow: var(--shadow);
}
.progress-wrap {
    width: 100%;
    background: var(--bg);
    height: 8px;
    border-radius: 4px;
    overflow: hidden;
    margin-top: 0.4rem;
}
.progress-bar {
    height: 100%;
    background: var(--success);
    width: 0%;
    transition: width 0.2s ease;
}
.checklist-group { margin-bottom: 1.5rem; }
.group-title {
    color: var(--accent);
    font-size: 1.15rem;
    font-weight: 700;
    margin: 1.25rem 0 0.5rem;
    padding-bottom: 0.25rem;
    border-bottom: 1px solid var(--border);
}
.item-list { list-style: none; padding: 0; }
.item-row {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 0.5rem;
    padding: 0.65rem 1rem;
    margin-bottom: 0.4rem;
    display: flex;
    align-items: center;
    gap: 0.75rem;
    cursor: pointer;
    user-select: none;
    transition: background 0.12s ease;
}
.item-row:hover { border-color: var(--accent); }
.item-row input[type="checkbox"] {
    width: 1.25rem;
    height: 1.25rem;
    margin: 0;
    accent-color: var(--accent);
    cursor: pointer;
    flex-shrink: 0;
}
.item-row.checked span {
    text-decoration: line-through;
    opacity: 0.45;
}
.add-custom-box {
    display: flex;
    gap: 0.5rem;
    margin: 1.25rem 0;
}
.add-custom-box input { margin-bottom: 0; }

footer {
    max-width: 960px;
    margin: 3rem auto 0;
    padding: 1.5rem 1rem 0;
    border-top: 1px solid var(--border);
    font-size: 0.85rem;
    color: var(--muted);
}
.footer-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
    gap: 1.5rem;
    margin-bottom: 1.5rem;
}
.footer-grid h4 { color: var(--text); margin-bottom: 0.5rem; font-size: 0.95rem; }

@media print {
    body { background: #fff !important; color: #000 !important; font-size: 10.5pt; padding: 0; line-height: 1.35; }
    header, footer, .checklist-action-bar, .add-custom-box, .breadcrumbs, .btn, button, .alert-box, .rel-table, .table-wrap { display: none !important; }
    main { max-width: 100%; margin: 0; padding: 0; }
    h1 { font-size: 15pt; margin-bottom: 0.25rem; color: #000 !important; }
    h2, .group-title { color: #000 !important; border-bottom: 1px solid #999; font-size: 11.5pt; margin: 0.75rem 0 0.25rem; }
    p { color: #333 !important; margin-bottom: 0.4rem; font-size: 9.5pt; }
    .item-row {
        background: transparent !important;
        border: none !important;
        border-bottom: 1px dotted #ccc !important;
        border-radius: 0;
        padding: 0.22rem 0;
        margin: 0;
        color: #000 !important;
        page-break-inside: avoid;
    }
    .item-row.checked span { text-decoration: none; opacity: 1; }
    .share-bar { display: none !important; }
    .print-url { display: block !important; margin-top: 0.8rem; padding-top: 0.4rem; border-top: 1px solid #999; font-size: 9pt; color: #000 !important; }
}
"""
save_file("style.css", STYLE_CSS)
# Wersja arkusza w adresie: każda zmiana stylów wymusza pobranie nowego pliku (omija pamięć podręczną)
STYLE_VER = hashlib.sha256(STYLE_CSS.encode("utf-8")).hexdigest()[:10]

# Ikony SVG (proste, własne); dziedziczą kolor tekstu (currentColor)
def _svg(inner, sw=2):
    return (f'<svg class="ico" width="1em" height="1em" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{inner}</svg>')
ICON = {
    "bolt": '<svg class="ico" width="1em" height="1em" viewBox="0 0 64 64" aria-hidden="true"><path d="M38 6 16 36h14l-4 22 22-30H34z" fill="currentColor"/></svg>',
    "kitchen": _svg('<path d="M4 10h16v3a6 6 0 0 1-6 6h-4a6 6 0 0 1-6-6z"/><path d="M2 10h2M20 10h2"/><path d="M9 6c0-1 1-1 1-2M14 6c0-1 1-1 1-2"/>'),
    "workshop": _svg('<path d="M14.7 6.3a4 4 0 0 0 5 5l-9.4 9.4a2.1 2.1 0 0 1-3-3z"/><path d="M14.7 6.3 17 4l3 3-2.3 2.3"/>'),
    "bike": _svg('<circle cx="5.5" cy="16.5" r="3.5"/><circle cx="18.5" cy="16.5" r="3.5"/><path d="M5.5 16.5 9 9h6l3.5 7.5M9 9l3 7.5h-6.5M15 9l-1.5-3H11"/>'),
    "share": _svg('<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/>'),
    "lists": _svg('<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V3h6v1"/><path d="m9 12 2 2 4-4M9 17h6"/>'),
}

def related_table(rows, current_href, heading, col1, col2):
    """Tabela pozycji z tej samej kategorii; bieżąca strona wyróżniona i bez linku."""
    if len(rows) < 2:
        return ""
    trs = []
    for href, label, value in rows:
        if href == current_href:
            trs.append(f'<tr class="current" aria-current="page"><td>{label}</td><td>{value}</td></tr>')
        else:
            trs.append(f'<tr><td><a href="{href}">{label}</a></td><td>{value}</td></tr>')
    return (f'<h2>{heading}</h2>\n    <div class="table-wrap"><table class="rel-table">'
            f'<thead><tr><th>{col1}</th><th>{col2}</th></tr></thead><tbody>{"".join(trs)}</tbody></table></div>')

def _is_meat(slug):
    return any(k in slug for k in ["kurczak", "udka", "skrzydelka", "nuggetsy", "karkowka", "schabowy", "mielone", "stek", "burger", "losos", "dorsz", "krewetki", "paluszki", "boczek", "kielbasa"])

def _badge_group(badge):
    return badge.split(" ", 1)[-1]

# 3. Wspólny szablon HTML. Wersja PL i EN (My Toolbelt) to osobne strony:
#    polska pod "/", angielska pod "/en/", powiązane przez hreflang.
ALT_PL2EN = {}   # wypełniane przed generowaniem stron (sekcja 4b)
ALT_EN2PL = {}

def wrap_html(title, desc, body, canonical_path="", noindex=False, lang="pl"):
    canonical_url = f"{DOMAIN}/{canonical_path}"   # katalogi z "/" na końcu, tak jak w sitemap.xml
    t_attr = html.escape(title, quote=True)
    d_attr = html.escape(desc, quote=True)
    alt_path = (ALT_EN2PL if lang == "en" else ALT_PL2EN).get(canonical_path)
    if noindex:
        head_index = '<meta name="robots" content="noindex">'
        og_url = f"{DOMAIN}/en/" if lang == "en" else f"{DOMAIN}/"
    else:
        head_index = f'<link rel="canonical" href="{canonical_url}">'
        og_url = canonical_url
    hreflang = ""
    if alt_path is not None and not noindex:
        pl_url = canonical_url if lang == "pl" else f"{DOMAIN}/{alt_path}"
        en_url = canonical_url if lang == "en" else f"{DOMAIN}/{alt_path}"
        hreflang = (f'\n    <link rel="alternate" hreflang="pl" href="{pl_url}">'
                    f'\n    <link rel="alternate" hreflang="en" href="{en_url}">'
                    f'\n    <link rel="alternate" hreflang="x-default" href="{pl_url}">')
    # Udostępnianie (telefon: menu systemowe; komputer: kopiowanie linku) i adres strony na wydruku
    share_html, share_script = "", ""
    if not noindex:
        if lang == "en":
            sh_btn, sh_ok, sh_err, sh_print = "Share", "Link copied", "Copy this link:", "Printed from"
        else:
            sh_btn, sh_ok, sh_err, sh_print = "Udostępnij", "Skopiowano link", "Skopiuj link:", "Wydrukowano z"
        share_html = (f'<div class="share-bar"><button type="button" class="btn-secondary share-btn" id="siteShareBtn">'
                      f'{ICON["share"]}{sh_btn}</button><span class="share-msg" id="siteShareMsg" aria-live="polite"></span></div>\n'
                      f'<p class="print-url">{sh_print}: {canonical_url}</p>')
        share_script = f"""
(function () {{
    var b = document.getElementById("siteShareBtn"), m = document.getElementById("siteShareMsg");
    if (!b) return;
    var url = "{canonical_url}";
    b.addEventListener("click", function () {{
        if (navigator.share) {{
            navigator.share({{ title: document.title, url: url }}).catch(function () {{}});
            return;
        }}
        if (navigator.clipboard && navigator.clipboard.writeText) {{
            navigator.clipboard.writeText(url).then(function () {{ m.textContent = "{sh_ok} ✓"; }},
                function () {{ m.textContent = "{sh_err} " + url; }});
        }} else {{
            m.textContent = "{sh_err} " + url;
        }}
    }});
}})();
"""
    if alt_path is not None:
        switch_href = "/" + alt_path
    else:
        switch_href = "/en/" if lang == "pl" else "/"

    if lang == "en":
        title_suffix = "My Toolbelt (MójNiezbędnik.pl)"
        og_locale = "en_GB"
        site_name = "My Toolbelt (MójNiezbędnik.pl)"
        header_html = f"""<header>
    <div class="nav-container">
        <a href="/en/" class="logo" id="siteLogo">{ICON['bolt']}My Toolbelt</a>
        <nav aria-label="Main navigation">
            <a href="/en/kitchen/">{ICON['kitchen']}Kitchen ({N_KUCH_EN})</a>
            <a href="/en/workshop/">{ICON['workshop']}Workshop ({N_WARS_EN})</a>
            <a href="/en/cycling/">{ICON['bike']}Cycling ({N_ROW_EN})</a>
            <a href="/en/checklists/">{ICON['lists']}Checklists ({N_LIST_EN})</a>
        </nav>
        <a class="lang-btn" href="{switch_href}" hreflang="pl" lang="pl" title="Wersja polska">🇵🇱 PL</a>
    </div>
</header>"""
        footer_html = f"""<footer>
    <div class="footer-grid">
        <div>
            <h4>About My Toolbelt</h4>
            <p>A no-fluff collection of practical workshop and cycling tables, calculators, air fryer times and printable checklists. Last updated: <strong>{SITE_UPDATED}</strong>.</p>
        </div>
        <div>
            <h4>Methodology &amp; safety</h4>
            <p>All values are starting reference points. Always check the manufacturer's documentation and your local codes and standards before doing the work.</p>
        </div>
        <div>
            <h4>Contact &amp; feedback</h4>
            <p>Found a mistake or want to suggest a new tool? Email: <a href="mailto:kontakt@mojniezbednik.pl" style="color:var(--accent);">kontakt@mojniezbednik.pl</a></p>
        </div>
    </div>
    <p style="text-align:center; border-top:1px solid var(--border); padding-top:1rem;">© {SITE_UPDATED[:4]} My Toolbelt (MójNiezbędnik.pl) – No tracking cookies. Your settings stay on your device. <a href="/" hreflang="pl" lang="pl" style="color:var(--accent);">Wersja polska</a></p>
</footer>"""
        en_hint = ""
        en_hint_script = ""
    else:
        title_suffix = "Mój Niezbędnik / My Toolbelt"
        og_locale = "pl_PL"
        site_name = "MójNiezbędnik.pl"
        header_html = f"""<header>
    <div class="nav-container">
        <a href="/" class="logo" id="siteLogo">{ICON['bolt']}MójNiezbędnik.pl</a>
        <nav aria-label="Główna nawigacja">
            <a href="/kuchnia/">{ICON['kitchen']}Kuchnia ({N_KUCH})</a>
            <a href="/warsztat/">{ICON['workshop']}Warsztat ({N_WARS})</a>
            <a href="/rower/">{ICON['bike']}Rower ({N_ROW})</a>
            <a href="/listy/">{ICON['lists']}Listy ({N_LIST})</a>
        </nav>
        <a class="lang-btn" href="{switch_href}" hreflang="en" lang="en" title="English version">🇬🇧 EN</a>
    </div>
</header>"""
        footer_html = f"""<footer>
    <div class="footer-grid">
        <div>
            <h4>O projekcie MójNiezbędnik.pl</h4>
            <p>Zbiór praktycznych tabel, punktów startowych, kalkulatorów oraz interaktywnych list pakowania (checklist). Ostatnia aktualizacja: <strong>{SITE_UPDATED}</strong>.</p>
        </div>
        <div>
            <h4>Metodologia i bezpieczeństwo</h4>
            <p>Podane wartości mają charakter orientacyjny (punkty wyjścia). Przed wykonaniem prac elektrycznych, obróbki cieplnej czy montażu komponentów rowerowych zawsze sprawdź dokumentację producenta i normy branżowe.</p>
        </div>
        <div>
            <h4>Kontakt i zgłaszanie uwag</h4>
            <p><span>Znalazłeś błąd w tabeli lub chcesz zasugerować nową listę? Napisz:</span> <a href="mailto:kontakt@mojniezbednik.pl" style="color:var(--accent);">kontakt@mojniezbednik.pl</a></p>
        </div>
    </div>
    <p style="text-align:center; border-top:1px solid var(--border); padding-top:1rem;">© {SITE_UPDATED[:4]} MójNiezbędnik.pl (My Toolbelt) – Brak ciasteczek śledzących. Zaznaczenia list zapisywane są lokalnie na Twoim urządzeniu.</p>
</footer>"""
        hint_txt = "This page is also available in English" if alt_path is not None else "MójNiezbędnik is also available in English (My Toolbelt)"
        en_hint = f"""<div class="en-hint" id="enHint" hidden><a href="{switch_href}" hreflang="en" lang="en">🇬🇧 {hint_txt} →</a><button type="button" class="en-hint-x" aria-label="Close" onclick="document.getElementById('enHint').hidden=true;try{{localStorage.setItem('mn_hide_en','1')}}catch(e){{}}">✕</button></div>
"""
        en_hint_script = """try {
    if (!localStorage.getItem('mn_hide_en') && /^en\\b/i.test(navigator.language || '')) {
        document.getElementById('enHint').hidden = false;
    }
} catch (e) {}
"""

    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="p:domain_verify" content="a242838156994feb4772dc978734e369">
    <title>{title} | {title_suffix}</title>
    <meta name="description" content="{d_attr}">
    {head_index}{hreflang}
    <link rel="stylesheet" href="/style.css?v={STYLE_VER}">
    <link rel="icon" href="/favicon.ico" sizes="32x32">
    <link rel="icon" href="/favicon.svg" type="image/svg+xml">
    <link rel="apple-touch-icon" href="/apple-touch-icon.png">
    <meta name="theme-color" content="#1e293b" media="(prefers-color-scheme: dark)">
    <meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
    <meta property="og:type" content="website">
    <meta property="og:site_name" content="{site_name}">
    <meta property="og:locale" content="{og_locale}">
    <meta property="og:title" content="{t_attr}">
    <meta property="og:description" content="{d_attr}">
    <meta property="og:url" content="{og_url}">
    <meta property="og:image" content="{DOMAIN}/og.png">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="630">
    <meta name="twitter:card" content="summary_large_image">
    <script>
    const currentLang = "{lang}";
    function normStr(s) {{
        return (s || "").toLowerCase()
            .normalize("NFD").replace(/[\\u0300-\\u036f]/g, "")
            .replace(/ł/g, "l")
            .replace(/[-_\\s]+/g, "");
    }}
    // Licznik odwiedzin bez ciasteczek: tylko adres strony i domena, z której ktoś przyszedł.
    // Wejście z ?ja=1 wyłącza liczenie na tym urządzeniu (?ja=0 włącza z powrotem).
    (function () {{
        try {{
            var q = location.search;
            if (/[?&]ja=1/.test(q)) localStorage.setItem("mn_ja", "1");
            if (/[?&]ja=0/.test(q)) localStorage.removeItem("mn_ja");
            if (localStorage.getItem("mn_ja") || navigator.webdriver) return;
            var r = "";
            try {{ if (document.referrer) r = new URL(document.referrer).hostname; }} catch (e) {{}}
            fetch("/hit?p=" + encodeURIComponent(location.pathname) + "&r=" + encodeURIComponent(r),
                  {{ keepalive: true, cache: "no-store", credentials: "omit" }});
        }} catch (e) {{}}
    }})();
    </script>
</head>
<body>
{header_html}
{en_hint}<main>
{body}
{share_html}
</main>
{footer_html}
<script>
{en_hint_script}{share_script}</script>
</body>
</html>"""

# 4. Baza danych: Kuchnia, Warsztat (+ 2 kalkulatory), Rower, Listy – liczniki liczone automatycznie (N_*)
KUCHNIA_ITEMS = [
    ("frytki-mrozone", "Frytki mrożone w Airfryerze", 200, 16, "Porcja ok. 300–400 g (jedna warstwa, bez rozmrażania). Potrząśnij koszem w połowie czasu (po 8 min). Czas zależy od grubości frytek (cienkie 12–14 min, grube stekowe do 18 min)."),
    ("frytki-domowe", "Frytki z surowych ziemniaków w Airfryerze", 195, 22, "Słupki ok. 1x1 cm, porcja 350 g. Namocz pokrojone ziemniaki w zimnej wodzie przez 20 minut, dokładnie osusz ręcznikiem papierowym i wymieszaj z 1 łyżką oleju."),
    ("piers-z-kurczaka", "Pierś z kurczaka (filet) w Airfryerze", 190, 14, "Czas orientacyjny dla pojedynczego surowego filetu (ok. 180–220 g, grubość ok. 2–2.5 cm). Kryterium bezpieczeństwa: przed podaniem zmierz temperaturę w najgrubszym miejscu termometrem – musi osiągnąć minimum 74°C."),
    ("udka-z-kurczaka", "Udka i pałki z kurczaka w Airfryerze", 195, 25, "Surowe pałki lub podudzia z kością (ok. 400–500 g). Ułóż skórką do góry i obróć w 15. minucie. Bezpieczna temperatura wewnętrzna przy kości mierzona termometrem to minimum 75–77°C."),
    ("skrzydelka-z-kurczaka", "Chrupiące skrzydełka z kurczaka w Airfryerze", 200, 20, "Surowe skrzydełka ułożone w jednej warstwie (ok. 500 g). Przewróć po 10 minutach. Sprawdź gotowość termometrem (minimum 74°C wewnątrz przy kości)."),
    ("nuggetsy-mrozone", "Nuggetsy z kurczaka (mrożone) w Airfryerze", 200, 10, "Produkt głęboko mrożony, ułożony w pojedynczej warstwie. Przewróć po 5 minutach. Wewnątrz muszą być gorące (min. 74°C)."),
    ("losos-filet", "Filet z łososia (świeży) w Airfryerze", 190, 9, "Surowy filet ze skórą (ok. 150–200 g, grubość 2.5 cm). Piecz skórką do dołu. Dla stopnia średnio wypieczonego wewnętrzna temperatura powinna wynieść ok. 55–60°C (pełne ścięcie białka: 63°C)."),
    ("dorsz-filet", "Dorsz (świeży lub rozmrożony) w Airfryerze", 185, 11, "Rozmrożony i dokładnie osuszony ręcznikiem papierowym filet (ok. 150–180 g). Ryba jest gotowa, gdy mięso łatwo dzieli się na płatki pod widelcem (min. 63°C wewnątrz)."),
    ("paluszki-rybne", "Paluszki rybne mrożone w Airfryerze", 200, 9, "Produkt mrożony (nie rozmrażaj wcześniej). Ułóż z zachowaniem odstępów i przewróć na drugą stronę po 5 minutach."),
    ("krewetki", "Krewetki surowe lub mrożone w Airfryerze", 195, 7, "Rozdziel warianty: krewetki surowe (chłodzone, obrane) piecz 6–7 minut; krewetki mrożone (bez glazury lodowej) potrzebują 8–10 minut. Są gotowe, gdy zmienią kolor na różowy i ułożą się w kształt litery C."),
    ("kielbasa-slaska", "Kiełbasa z Airfryera (jak z grilla)", 190, 10, "Kiełbasa parzona z lodówki (2–3 sztuki). Natnij skórkę w kratkę przed włożeniem i obróć w połowie czasu."),
    ("boczek-plastry", "Chrupiący boczek (bekon) w plastrach z Airfryera", 200, 8, "Cienkie plastry (2–3 mm) ułożone płasko na kratce. Na dno szuflady pod kratką możesz wlać łyżkę wody, aby wytapiający się tłuszcz nie dymił."),
    ("karkowka-plastry", "Karkówka w plastrach z Airfryera", 190, 15, "Surowe plastry o grubości ok. 1.5 cm. Zamarynuj mięso wcześniej i przewróć plastry w 8. minucie (temperatura wewnętrzna min. 65–70°C)."),
    ("schabowy-panierowany", "Kotlet schabowy w panierce z Airfryera", 195, 12, "Rozbity kotlet surowy w tradycyjnej panierce. Spryskaj obie strony mgiełką oleju przed pieczeniem, aby bułka tarta nie pozostała sucha."),
    ("kotlety-mielone", "Kotlety mielone w Airfryerze", 190, 14, "Surowe uformowane kotlety (ok. 80–100 g sztuka, lekko spłaszczone). Przed podaniem upewnij się, że w środku osiągnęły min. 71°C."),
    ("stek-wolowy", "Stek wołowy (Antrykot / Rostbef) w Airfryerze", 200, 9, "Stek o grubości ok. 2.5 cm wyjęty z lodówki 30 min wcześniej (rozgrzej pusty Airfryer przez 3 minuty). Czas orientacyjny dla Medium Rare (54–57°C na termometrze). Po wyjęciu odczekaj 5 minut."),
    ("burger-wolowy", "Burger wołowy w Airfryerze", 195, 10, "Surowy krążek wołowy (ok. 150 g, grubość 1.5–2 cm). Dla pełnego bezpieczeństwa mięsa mielonego piecz do osiągnięcia 71°C wewnątrz."),
    ("ziemniaki-pieczone-cwiartki", "Ziemniaki w ćwiartkach (łódeczki) z Airfryera", 200, 20, "Surowe ziemniaki pokrojone w równe łódeczki (porcja 400 g), wymieszane z łyżką oliwy i przyprawami. Przemieszaj po 10 minutach."),
    ("ziemniak-w-mundurku", "Cały pieczony ziemniak (Jacket Potato) w Airfryerze", 200, 38, "Średniej wielkości ziemniak (ok. 200–250 g). Nakłuj skórkę widelcem w kilku miejscach i natrzyj odrobiną oleju. Sprawdź miękkość wykałaczką."),
    ("bataty-frytki", "Frytki z batatów w Airfryerze", 190, 15, "Surowe bataty pokrojone w słupki 1 cm. Nie przepełniaj kosza – bataty zawierają więcej cukrów i przypalają się szybciej niż zwykłe ziemniaki."),
    ("brokul-rozyczki", "Brokuł pieczony w Airfryerze", 180, 8, "Świeże różyczki brokuła wymieszane z łyżką oliwy. Wlej 1 łyżkę wody na dno misy pod koszem, aby para zapobiegła przypaleniu końcówek."),
    ("kalafior-pieczony", "Różyczki kalafiora z Airfryera", 190, 12, "Świeże różyczki wielkości ok. 3–4 cm wymieszane z oliwą i kurkumą. Przemieszaj w połowie czasu do uzyskania miękkości al dente."),
    ("pieczarki-cale", "Pieczarki w całości z Airfryera", 190, 10, "Średnie świeże pieczarki (ok. 300 g), umyte, osuszone i wymieszane z łyżeczką masła klarowanego lub oliwy."),
    ("cukinia-plastry", "Cukinia w plastrach z Airfryera", 195, 9, "Plastry o grubości ok. 7–8 mm ułożone luźno. Posól bezpośrednio przed pieczeniem, aby nie puściła zbyt dużo wody wcześniej."),
    ("papryka-pieczona", "Papryka pieczona w paskach z Airfryera", 195, 11, "Świeża papryka pokrojona w szerokie paski, skropiona oliwą. Piecz do lekkiego skarmelizowania brzegów skórki."),
    ("szparagi-zielone", "Zielone szparagi w Airfryerze", 195, 7, "Świeże zielone szparagi ze średniej grubości łodygą (odłam zdrewniałe końcówki i skrop oliwą). Cienkie szparagi są gotowe już po 5–6 minutach."),
    ("brukselka", "Chrupiąca brukselka w połówkach z Airfryera", 190, 13, "Świeża brukselka przekrojona na pół i wymieszana z oliwą. Jeśli używasz mrożonej, wydłuż czas do 16–18 minut."),
    ("kukurydza-kolba", "Kolba kukurydzy z Airfryera", 195, 12, "Surowa, świeża kolba kukurydzy cukrowej posmarowana masłem. Obróć w połowie czasu."),
    ("jajka-na-miekko", "Jajka na miękko z Airfryera (bez wody)", 135, 9, "Jajka rozmiar M wyjęte prosto z lodówki (4–5°C). Dla jajek rozmiaru L wydłuż czas o 1 minutę. Po wyjęciu natychmiast przelej zimną wodą."),
    ("jajka-na-twardo", "Jajka na twardo z Airfryera (bez gotowania w wodzie)", 135, 14, "Jajka rozmiar M/L z lodówki. Po zakończeniu odliczania przełóż od razu do zimnej wody na 3 minuty, aby łatwo obrać skorupkę."),
    ("tofu-kostka", "Chrupiące tofu w kostce z Airfryera", 195, 13, "Tofu naturalne/wędzone odsączone z zalewy, pokrojone w kostkę 2 cm i obtoczone w łyżeczce skrobi ziemniaczanej z sosem sojowym."),
    ("ser-halloumi", "Plastry sera Halloumi w Airfryerze", 195, 8, "Plastry o grubości ok. 1 cm. Nie wymaga dodawania tłuszczu – przewróć po 4 minutach."),
    ("camembert-pieczony", "Pieczony Camembert w całości z Airfryera", 180, 9, "Krążek 120 g z naciętą na krzyż górną skórką. Piecz w małej foremce żaroodpornej lub na papierze do pieczenia, aby ser nie wypłynął przez kratkę."),
    ("zapiekanka-bagietka", "Zapiekanka z pieczarkami i serem w Airfryerze", 185, 8, "Rozdziel warianty: domowa zapiekanka (świeża bagietka) piecze się 6–7 minut w 185°C; zapiekanka głęboko mrożona wymaga 9–11 minut w 180°C."),
    ("pizza-mrozona", "Pizza mrożona vs odgrzewana w Airfryerze", 190, 8, "Rozdziel warianty: mrożona mini-pizza piecze się 8–10 minut w 190°C; odgrzewanie kawałka upieczonej pizzy z poprzedniego dnia zajmuje tylko 3–4 minuty w 180°C."),
    ("krokiety-z-kapusta", "Krokiety lub sajgonki w Airfryerze", 190, 10, "Krokiety chłodzone z lodówki (2–3 sztuki). Posmaruj delikatnie olejem z zewnątrz, aby panierka się zazłociła i nie pękała."),
    ("pierogi-pieczone", "Chrupiące pierogi (ugotowane) w Airfryerze", 190, 9, "Ugotowane i ostudzone pierogi obtoczone w odrobinie roztopionego masła lub oleju przed włożeniem do kosza."),
    ("bulki-do-odpieku", "Bułki do odpieku (kajzerki / bagietki) w Airfryerze", 185, 6, "Bułki wstępnie podpieczone (chłodzone: 5–6 min, mrożone: 7–8 min). Zwilż górę odrobiną wody przed włożeniem.")
]

WARSZTAT_ITEMS = [
    ("wiertlo-pod-gwint-m2", "Jakie wiertło pod gwint M2?", "1.6 mm", "Skok zwykły P = 0.4 mm (ISO DIN 13)", "Wymiar dla gwintu nacinanego (gwintownik skrawający). Używaj oleju i wycofuj gwintownik co pół obrotu.", "gwinty"),
    ("wiertlo-pod-gwint-m2-5", "Jakie wiertło pod gwint M2.5?", "2.05 mm (lub 2.1 mm)", "Skok zwykły P = 0.45 mm (ISO DIN 13)", "Popularny rozmiar w elektronice i blokach grzejnych drukarek 3D. Przy braku wiertła 2.05 mm w domowym warsztacie stosuje się 2.1 mm.", "gwinty"),
    ("wiertlo-pod-gwint-m3", "Jakie wiertło pod gwint M3?", "2.5 mm", "Skok zwykły P = 0.5 mm (ISO DIN 13)", "Wzór dla gwintów nacinanych: d - P (3.0 - 0.5 = 2.5 mm). Pod mosiężne inserty wtapiane na gorąco w druku 3D otwór zależy od producenta wkładki (zwykle 4.0–4.2 mm).", "gwinty"),
    ("wiertlo-pod-gwint-m4", "Jakie wiertło pod gwint M4?", "3.3 mm", "Skok zwykły P = 0.7 mm (ISO DIN 13)", "W twardej stali kwasoodpornej (A2/A4) dopuszcza się użycie wiertła 3.4 mm wraz z pastą do gwintowania, aby uniknąć ukręcenia gwintownika.", "gwinty"),
    ("wiertlo-pod-gwint-m5", "Jakie wiertło pod gwint M5?", "4.2 mm", "Skok zwykły P = 0.8 mm (ISO DIN 13)", "Standardowy gwint koszyków na bidon rowerowy oraz profili konstrukcyjnych V-Slot 2020.", "gwinty"),
    ("wiertlo-pod-gwint-m6", "Jakie wiertło pod gwint M6?", "5.0 mm", "Skok zwykły P = 1.0 mm (ISO DIN 13)", "Dla gwintu drobnozwojowego M6x0.75 zastosuj wiertło 5.2 mm. Pod gwintowniki wygniatające (bezwiórowe) otwór musi być większy (ok. 5.55 mm).", "gwinty"),
    ("wiertlo-pod-gwint-m8", "Jakie wiertło pod gwint M8?", "6.8 mm", "Skok zwykły P = 1.25 mm (ISO DIN 13)", "Dla gwintów drobnozwojowych: M8x1.0 wymaga wiertła 7.0 mm, a M8x0.75 wiertła 7.2 mm. Otwór przelotowy pod samą śrubę M8 (ISO 273, szereg średni) to 9.0 mm.", "gwinty"),
    ("wiertlo-pod-gwint-m10", "Jakie wiertło pod gwint M10?", "8.5 mm", "Skok zwykły P = 1.5 mm (ISO DIN 13)", "Dla gwintu drobnozwojowego M10x1.25 użyj wiertła 8.8 mm, a dla M10x1.0 (np. hak przerzutki rowerowej) wiertła 9.0 mm.", "gwinty"),
    ("wiertlo-pod-gwint-m12", "Jakie wiertło pod gwint M12?", "10.2 mm", "Skok zwykły P = 1.75 mm (ISO DIN 13)", "Dla gwintu drobnozwojowego M12x1.5 zastosuj wiertło 10.5 mm, a dla M12x1.25 wiertło 10.8 mm. Wierć wstępnie mniejszym wiertłem prowadzącym.", "gwinty"),
    ("wiertlo-pod-gwint-m14", "Jakie wiertło pod gwint M14?", "12.0 mm", "Skok zwykły P = 2.0 mm (ISO DIN 13)", "Dla gwintu drobnozwojowego M14x1.5 (śruby kół samochodowych, świece) zastosuj wiertło 12.5 mm.", "gwinty"),
    ("wiertlo-pod-gwint-m16", "Jakie wiertło pod gwint M16?", "14.0 mm", "Skok zwykły P = 2.0 mm (ISO DIN 13)", "Dla gwintu drobnozwojowego M16x1.5 użyj wiertła 14.5 mm. Wymaga wykonania fazki wejściowej 45° i smarowania olejem skrawającym.", "gwinty"),
    ("wiertlo-pod-gwint-m20", "Jakie wiertło pod gwint M20?", "17.5 mm", "Skok zwykły P = 2.5 mm (ISO DIN 13)", "Przy gwintowaniu ręcznym stosuj komplet 3 gwintowników (zdzierak, pośredni, wykańczający). Dla M20x1.5 użyj wiertła 18.5 mm.", "gwinty"),
    ("hartowanie-stali-1-2842-nmv", "Hartowanie stali narzędziowej 1.2842 (NMV / O2 / 90MnCrV8)", "790–820°C (olej)", "Odpuszczanie: 180–200°C (ok. 60–61 HRC)", "Niskostopowa stal narzędziowa do pracy na zimno. Podgrzej olej hartowniczy do ok. 50–60°C przed zanurzeniem i odpuszczaj niezwłocznie po ostygnięciu do ok. 50°C (2x po 1–2h).", "stal"),
    ("hartowanie-stali-1095-c105", "Hartowanie stali węglowej 1095 / C105 (1.1545 / W1)", "790–810°C (szybki olej / woda)", "Odpuszczanie: 190–210°C (ok. 60–62 HRC)", "Płytkohartująca stal węglowa (wymaga bardzo szybkiego chłodzenia w pierwszych sekundach). Świetna do hartowania selektywnego z glinką pod hamon.", "stal"),
    ("hartowanie-stali-50hs-51crv4", "Hartowanie stali sprężynowej 50HS (51CrV4 / 1.8159)", "830–860°C (olej)", "Odpuszczanie: 200–250°C (ok. 56–58 HRC)", "Wysoka udarność i sprężystość – stosowana na duże noże obozowe, maczety i narzędzia narażone na uderzenia.", "stal"),
    ("hartowanie-stali-d2-nc11lv", "Hartowanie stali narzędziowej D2 (NC11LV / 1.2379)", "1010–1040°C (olej / powietrze)", "Odpuszczanie: 200–220°C (ok. 59–61 HRC)", "Stal wysokochromowa (~12% Cr). Wymaga zabezpieczenia przed odwęgleniem (folia hartownicza) i wygrzewania przez 20–30 minut w temperaturze austenityzacji.", "stal"),
    ("hartowanie-stali-440c-n9e", "Hartowanie stali nierdzewnej 440C (N9E / 1.4125 / X105CrMo17)", "1030–1050°C (ciepły olej / sprężone powietrze)", "Odpuszczanie: 160–190°C (ok. 58–59 HRC)", "Martenzytyczna stal nierdzewna (nie mylić ze stalą narzędziową NMV 1.2842!). Wymaga dokładnej kontroli temperatury w piecu i folii ochronnej; wymrażanie redukuje austenit szczątkowy.", "stal"),
    ("hartowanie-stali-80crv2-ncv1", "Hartowanie stali 80CrV2 (NCV1 / 1.2235)", "810–840°C (olej)", "Odpuszczanie: 180–200°C (ok. 59–61 HRC)", "Stal węglowo-chromowo-wanadowa o drobnoziarnistej strukturze i szerokim oknie obróbki cieplnej.", "stal"),
    ("druk-3d-pla-temperatury", "Parametry druku 3D: Filament PLA (punkt startowy)", "Dysza: 200–220°C", "Stół: 55–60°C | Nawiew: 100%", "Wartości startowe: przy standardowych prędkościach (60 mm/s) zacznij od 205°C; przy szybkich drukarkach CoreXY / Input Shaper (200–300 mm/s) podnieś do 215–225°C zgodnie z rolką producenta.", "druk3d"),
    ("druk-3d-petg-temperatury", "Parametry druku 3D: Filament PETG (punkt startowy)", "Dysza: 230–245°C", "Stół: 70–80°C | Nawiew: 30–50%", "Zmniejsz prędkość pierwszej warstwy do 30 mm/s. Na gładkim szkle lub płycie PEI stosuj cienką warstwę separatora (klej), bo PETG może związać się ze stołem na stałe.", "druk3d"),
    ("druk-3d-abs-temperatury", "Parametry druku 3D: Filament ABS (punkt startowy)", "Dysza: 245–260°C", "Stół: 95–105°C | Nawiew: 0–20%", "Wymaga zamkniętej, dogrzanej komory roboczej i wentylacji pomieszczenia (opary styrenu).", "druk3d"),
    ("druk-3d-asa-temperatury", "Parametry druku 3D: Filament ASA – odporny na UV", "Dysza: 250–265°C", "Stół: 95–105°C | Nawiew: 10–25%", "Podobnie jak ABS wymaga osłonięcia od przeciągów (komory), ale wykazuje wysoką odporność na promieniowanie UV i warunki atmosferyczne.", "druk3d"),
    ("druk-3d-tpu-temperatury", "Parametry druku 3D: Filament elastyczny TPU (95A)", "Dysza: 220–230°C", "Stół: 40–60°C | Prędkość: 30–40 mm/s", "Ogranicz retrakcję (ok. 0.5–0.8 mm dla ekstruderów Direct Drive) i wyłącz z-hop, aby zminimalizować nitkowanie i blokowanie radełek.", "druk3d"),
    ("druk-3d-nylon-pa12", "Parametry druku 3D: Filament Nylon (PA12)", "Dysza: 255–275°C", "Stół: 80–100°C | Suszenie: 70°C przez min. 8h", "Silnie higroskopijny materiał – przed drukiem wysusz szpulę i podawaj filament bezpośrednio z aktywnej suszarki.", "druk3d"),
    ("jaki-kabel-do-plyty-indukcyjnej-7kw", "Przewód do płyty indukcyjnej 7.2 kW – dobór i warunki", "Orientacyjnie: 5×2.5 mm² lub 5×4 mm² (400V)", "Dobór zabezpieczenia wg DTR płyty i pomiarów (zwykle B16A 3P)", "Karta informacyjna (nie zastępuje projektu!). Ostateczny przekrój zależy od długości trasy, sposobu ułożenia (w tynku vs w rurze/ociepleniu) oraz dopuszczalnego spadku napięcia.", "elektryka"),
    ("jaki-kabel-do-gniazdek-230v", "Przewód do obwodu gniazd 230V – warunki doboru", "Typowo: 3×2.5 mm² Cu", "Zabezpieczenie dobierane do obciążalności długotrwałej Iz (często B16A)", "Dla długich tras lub przewodów prowadzonych w izolacji cieplnej budynku obciążalność prądowa spada – elektryk może wówczas zalecić przekrój 4 mm² lub obniżenie wartości zabezpieczenia.", "elektryka"),
    ("jaki-kabel-do-oswietlenia-led", "Przewód do obwodu oświetlenia 230V – warunki doboru", "Typowo: 3×1.5 mm² lub 4×1.5 mm² Cu", "Zabezpieczenie: dobierane przez elektryka (np. B6A lub B10A)", "Przy dużej liczbie zasilaczy impulsowych LED uwzględnia się prądy rozruchowe przy doborze charakterystyki wyłącznika nadprądowego.", "elektryka"),
    ("jaki-kabel-do-garazu-warsztatu-sila", "Kabel ziemny do garażu / warsztatu (400V) – warunki doboru", "Dobór zależny od mocy, długości i układu sieci", "Przykładowo YKY 5×4 mm² / 5×6 mm² / 5×10 mm²", "Sam próg odległości (np. 30 m) nie wystarcza do doboru kabla! Należy obliczyć spadek napięcia, sprawdzić warunek samoczynnego wyłączenia zasilania (impedancję pętli zwarcia) oraz uwzględnić przyszłe obciążenia.", "elektryka"),
    ("jaki-kabel-do-piekarnika-elektrycznego", "Obwód do piekarnika elektrycznego (ok. 3.5 kW) – warunki", "Typowo: dedykowany obwód 3×2.5 mm² Cu", "Zabezpieczenie wg instrukcji urządzenia i pomiarów (np. B16A)", "Urządzenia stałe o mocy powyżej 2 kW prowadzi się na wydzielonych obwodach z rozdzielnicy. Zawsze sprawdź wytyczne w instrukcji montażu producenta.", "elektryka"),
    ("jaki-kabel-do-ladowarki-wallbox-11kw", "Obwód do ładowarki Wallbox 11 kW (3×16A) – warunki i RCD", "Dobór wg trasy (często min. 5×4 mm² lub 5×6 mm² Cu)", "Wymagana ochrona przed prądem upływu DC > 6 mA!", "UWAGA: Zapis 'RCD typu A/B' jest błędnym skrótem! Zgodnie z normą PN-HD 60364-7-722 wymagany jest wyłącznik różnicowoprądowy typu B LUB wyłącznik typu A współpracujący z certyfikowanym członem detekcji prądu stałego 6 mA DC.", "elektryka"),
    ("proporcje-mieszanki-paliwowej-1-50", "Mieszanka 1:50 – ile oleju na 5 l benzyny? Tabela 1–5 l", "100 ml oleju na 5 L benzyny", "Na 1 litr: 20 ml | Na 2 litry: 40 ml | Na 3 litry: 60 ml", "Proporcja 1:50 (2%) dotyczy zazwyczaj markowych olejów syntetycznych/półsyntetycznych w nowoczesnych pilarkach i kosach. Zawsze nadrzędna jest instrukcja obsługi Twojego silnika.", "przeliczniki"),
    ("proporcje-mieszanki-paliwowej-1-40", "Mieszanka 1:40 – ile oleju na 5 l benzyny? Tabela 1–5 l", "125 ml oleju na 5 L benzyny", "Na 1 litr: 25 ml | Na 2 litry: 50 ml | Na 3 litry: 75 ml", "Proporcja 1:40 (2.5%) bywa stosowana w okresie docierania silnika lub przy ciężkiej pracy w wysokich temperaturach, jeśli zaleca to producent.", "przeliczniki"),
    ("proporcje-mieszanki-paliwowej-1-25", "Mieszanka 1:25 – ile oleju na 5 l benzyny? Tabela 1–5 l", "200 ml oleju na 5 L benzyny", "Na 1 litr: 40 ml | Na 2 litry: 80 ml | Na 3 litry: 120 ml", "Proporcja 1:25 (4%) wymagana w starszych konstrukcjach dwusuwowych oraz części budżetowych kos i pilarek spalinowych.", "przeliczniki"),
    ("rozmiar-klucza-do-sruby-m6-m8-m10-m12", "Tabela rozmiarów klucza do śrub M6, M8, M10, M12 (DIN vs ISO)", "M6=10mm | M8=13mm", "M10: 17mm (DIN 933) lub 16mm (ISO 4017) | M12: 19mm (DIN) lub 18mm (ISO)", "Zwróć uwagę na normę śruby: nowsza norma ISO 4017 zmniejsza wymiar pod klucz dla M10 (z 17 na 16 mm), M12 (z 19 na 18 mm) oraz M14 (z 22 na 21 mm) względem starszej normy DIN 933.", "przeliczniki"),
    ("przelicznik-momentu-nm-na-kgm", "Przelicznik momentu obrotowego: Nm na kgm (kGm)", "10 Nm ≈ 1.02 kgm", "1 kgm ≈ 9.81 Nm (100 Nm ≈ 10.20 kgm)", "Po zakończeniu pracy kluczem dynamometrycznym sprężynowym ustaw podziałkę na najniższą wartość skali, aby nie odkształcać sprężyny pomiarowej.", "przeliczniki"),
    ("wosk-do-lancucha-proporcje-parafina-ptfe", "Domowy wosk do łańcucha rowerowego: Proporcje i temperatura", "500 g parafiny + 5 g dodatku (PTFE / MoS2 / WS2)", "Temperatura kąpieli: 75–85°C (w wolnowarze lub kąpieli wodnej)", "Nie podgrzewaj parafiny bezpośrednio na otwartym ogniu ani płycie! Kluczem do trwałości jest 100% odtłuszczenie nowego łańcucha z fabrycznego smaru (w benzynie ekstrakcyjnej i alkoholu IPA).", "przeliczniki")
]

ROWER_ITEMS = [
    ("cisnienie-gravel-35c", "Ciśnienie startowe w oponach gravelowych 35c (35-622)", "2.6 – 3.4 bar (dętka)", "Tubeless: 2.2 – 2.9 bar (32–42 PSI)", "Wartości startowe dla masy całkowitej zestawu (kolarz + rower + ekwipunek) w przedziale 80–105 kg. Na tylne koło daj o ok. 0.2 bara więcej niż na przednie.", "opony"),
    ("cisnienie-gravel-38c", "Ciśnienie startowe w oponach gravelowych 38c (38-622)", "2.4 – 3.1 bar (dętka)", "Tubeless: 2.0 – 2.7 bar (29–39 PSI)", "Punkt wyjścia do dalszego dostrojenia w terenie dla masy całkowitej zestawu 80–105 kg.", "opony"),
    ("cisnienie-gravel-40c", "Ciśnienie startowe w oponach gravelowych 40c (40-622)", "2.2 – 2.9 bar (dętka)", "Tubeless: 1.8 – 2.5 bar (26–36 PSI)", "Dla masy całkowitej zestawu (kolarz + rower + ekwipunek) ok. 80–90 kg na trasę mieszaną (50% asfalt, 50% szuter) dobrym punktem startowym z dętką jest ok. 2.5 bar przód i 2.7 bar tył.", "opony"),
    ("cisnienie-gravel-42c", "Ciśnienie startowe w oponach gravelowych 42c (42-622)", "2.0 – 2.7 bar (dętka)", "Tubeless: 1.7 – 2.3 bar (25–33 PSI)", "Zbyt wysokie ciśnienie na szutrze zwiększa opory toczenia i zmęczenie, ponieważ opona odbija się od nierówności zamiast je tłumić.", "opony"),
    ("cisnienie-gravel-45c", "Ciśnienie startowe w oponach gravelowych 45c (45-622)", "1.8 – 2.5 bar (dętka)", "Tubeless: 1.5 – 2.1 bar (22–30 PSI)", "Przy bikepackingu z pełnym obciążeniem (masa całkowita zestawu >115 kg) podnieś ciśnienie w tylnym kole o 0.3–0.4 bara, pilnując limitu na boku opony.", "opony"),
    ("cisnienie-gravel-50c-monstercross", "Ciśnienie startowe w oponach 50c / 29×2.0 (50-622)", "1.6 – 2.2 bar (dętka)", "Tubeless: 1.3 – 1.9 bar (19–28 PSI)", "Na obręczach o szerokości wewnętrznej 23–25 mm opona 50 mm stabilnie pracuje na niskim ciśnieniu na leśnych korzeniach i piachu.", "opony"),
    ("cisnienie-szosa-25c", "Ciśnienie startowe w oponach szosowych 25c (25-622)", "6.0 – 7.2 bar (dętka, obręcz z haczykiem)", "Tubeless (Hooked): 5.0 – 6.0 bar | Hookless: MAX 5.0 bar!", "KRYTYCZNE OGRANICZENIE: Dla obręczy bezrantowych (Hookless) producenci (np. ETRTO, Schwalbe) określają bezwzględny maksymalny limit 5.0 bar (72.5 PSI) niezależnie od wagi kolarza oraz wymóg stosowania opon kompatybilnych z Hookless.", "opony"),
    ("cisnienie-szosa-28c", "Ciśnienie startowe w oponach szosowych 28c (28-622)", "5.0 – 6.2 bar (dętka)", "Tubeless (Hooked): 4.2 – 5.2 bar | Hookless: MAX 5.0 bar!", "Przy obręczach bezrantowych (Hookless) pod żadnym pozorem nie przekraczaj 5.0 bar (72.5 PSI).", "opony"),
    ("cisnienie-szosa-32c-road-plus", "Ciśnienie startowe w oponach szosowych 32c (Road Plus 32-622)", "3.8 – 4.8 bar (dętka)", "Tubeless: 3.2 – 4.1 bar (46–60 PSI)", "Znakomity kompromis na dziurawe asfalty. Pamiętaj o limicie 5.0 bar dla systemów Hookless.", "opony"),
    ("cisnienie-mtb-29x2-1", "Ciśnienie startowe w oponach MTB 29×2.1 (54-622)", "1.8 – 2.3 bar (dętka)", "Tubeless: 1.4 – 1.9 bar (20–28 PSI)", "Wartości wyjściowe dla masy całkowitej zestawu 80–105 kg na szybkie trasy XC i leśne dukty.", "opony"),
    ("cisnienie-mtb-29x2-25", "Ciśnienie startowe w oponach MTB 29×2.25 (57-622)", "1.6 – 2.1 bar (dętka)", "Tubeless: 1.2 – 1.7 bar (18–25 PSI)", "Uniwersalny punkt startowy do jazdy terenowej XC.", "opony"),
    ("cisnienie-mtb-29x2-4", "Ciśnienie startowe w oponach MTB 29×2.4 (61-622)", "1.4 – 1.9 bar (dętka)", "Tubeless: 1.1 – 1.5 bar (16–22 PSI)", "Wymaga odpowiednio szerokiej obręczy (najlepiej 25–30 mm wew.), aby opona nie podwijała się w szybkich zakrętach.", "opony"),
    ("cisnienie-mtb-27-5x2-1", "Ciśnienie startowe w oponach MTB 27.5×2.1 (54-584)", "1.9 – 2.4 bar (dętka, dorosły)", "Dla lżejszego zestawu (55–70 kg z rowerem): 1.5 – 1.8 bar", "Przy lżejszych rowerzystach i młodzieży niższe ciśnienie (1.5–1.8 bar) pozwala oponie pracować na korzeniach zamiast odbijać się jak piłka.", "opony"),
    ("cisnienie-rower-miejski-trekking-42c", "Ciśnienie w rowerze miejskim i trekkingowym (40-622 / 42-622)", "3.0 – 4.0 bar", "44 – 58 PSI (sprawdź zakres min–max na boku opony)", "Przy jeździe z obciążonymi sakwami (masa całkowita zestawu >115 kg) utrzymuj tylne koło bliżej górnej granicy (3.8–4.0 bar).", "opony"),
    ("ile-mleczka-tubeless-gravel-40c", "Ile mleczka uszczelniającego (Tubeless) do opony gravelowej 38c–45c?", "60 – 70 ml na koło (pierwsze zalanie)", "Uzupełnianie co 3–5 miesięcy: 30 – 40 ml", "Przy nowej oponie część mleczka wnika w mikropory ścianki bocznej, dlatego pierwsze zalanie powinno być nieco obfitsze.", "opony"),
    ("ile-mleczka-tubeless-mtb-29", "Ile mleczka uszczelniającego (Tubeless) do opony MTB 29 cali (2.0–2.4)?", "90 – 120 ml na koło (pierwsze zalanie)", "Uzupełnianie co 3–5 miesięcy: 50 ml", "Najwygodniej aplikować strzykawką z wężykiem bezpośrednio przez wentyl Presta po wykręceniu rdzenia zaworu.", "opony"),
    ("tabela-obwodow-kol-licznik-rowerowy", "Tabela obwodów kół do licznika rowerowego (mm): 700×38c, 700×40c, 29×2.0", "700×40c ≈ 2200 mm", "700×38c ≈ 2180 mm | 29×2.0 (50-622) ≈ 2265 mm", "Rzeczywisty obwód zależy od ciśnienia, szerokości wewnętrznej obręczy i ugięcia opony. Dla najwyższej dokładności wykonaj test toczenia (od wentyla do wentyla na podłodze pod obciążeniem).", "opony"),
    ("jaka-szerokosc-opony-do-obreczy-19mm-25mm", "Jaka szerokość opony do obręczy 19 mm, 21 mm i 25 mm (wewnętrzna ETRTO)?", "Obręcz 19 mm: zwykle 28–50 mm", "Obręcz 25 mm: zwykle 42–65 mm (sprawdź tabelę producenta obręczy)", "Zbyt wąska opona na szerokiej obręczy zmienia swój profil i naraża rant na uszkodzenie, a zbyt szeroka na wąskiej obręczy pływa w zakrętach.", "opony"),
    ("momenty-dokrecania-rower-mostek-kierownica", "Orientacyjne momenty dokręcania (Nm): Mostek, kierownica, sztyca, pedały", "Mostek/kierownica (Alu): zwykle 4–5 Nm", "Obejma sztycy: 5–6 Nm | Pedały: 35–40 Nm", "UWAGA: Wartości orientacyjne dla komponentów aluminiowych! Zawsze sprawdzaj nadruk 'MAX Nm' bezpośrednio na części. Dla karbonu często obowiązuje limit 4 Nm oraz wymóg stosowania pasty Carbon Grip.", "serwis"),
    ("momenty-dokrecania-kaseta-tarcze-centerlock", "Orientacyjne momenty dokręcania: Kaseta i tarcze hamulcowe", "Nakrętka kasety / tarczy Centerlock: 40 Nm", "Tarcza na 6 śrub (Torx T25): Shimano 2–4 Nm | SRAM 6,2 Nm", "Moment śrub tarczy zależy od producenta – Shimano podaje 2–4 Nm, SRAM/Avid 6,2 Nm; zawsze sprawdź instrukcję swojej tarczy. Dokręcaj kluczem dynamometrycznym w kolejności gwiazdowej (na krzyż), najlepiej z niebieskim klejem do gwintów.", "serwis"),
    ("zuzycie-lancucha-kiedy-wymienic-05-075", "Kiedy wymienić łańcuch rowerowy? (Przymiar 0.5% vs 0.75%)", "Napędy 10 / 11 / 12-rzędowe: przy 0.5%", "Napędy 8 / 9-rzędowe: przy 0.75%", "Używaj przymiaru trójpunktowego (eliminującego luz rolki, np. Park Tool CC-4 lub Pedro's) – zwykłe dwupunktowe blaszki potrafią zawyżać wynik.", "serwis"),
    ("jakie-klocki-hamulcowe-zywiczne-czy-polmetaliczne", "Klocki hamulcowe do roweru: Żywiczne, półmetaliczne czy metaliczne?", "Gravel / Trail: Półmetaliczne", "Góry / Błoto / Bikepacking: Metaliczne | Szosa / Sucho: Żywiczne", "Przed założeniem klocków półmetalicznych lub metalicznych upewnij się, że Twoja tarcza hamulcowa nie ma wybicia 'Resin Pad Only' (tylko pod klocki żywiczne).", "serwis"),
    ("rozmiar-ramy-gravel-wzrost-175-przekrok-80", "Rozmiar ramy gravelowej na wzrost 175 cm i przekrok 80 cm (punkt wyjścia)", "Orientacyjnie: 52–54 cm (S/M lub M)", "Porównuj parametry Stack i Reach (np. Reach 375–388 mm)", "Rozmiarówki producentów różnią się diametralnie. Przy przekroku 80 cm zwróć uwagę na przekrok ramy (Standover) oraz długość rury podsiodłowej.", "dopasowanie"),
    ("rozmiar-ramy-mtb-wzrost-175", "Rozmiar ramy MTB na wzrost 175 cm i przekrok 80 cm (punkt wyjścia)", "Orientacyjnie: M (17–18 cali)", "Współczesne geo MTB: Reach ok. 435–460 mm", "Przy wyborze rozmiaru uwzględnij długość skoku sztycy regulowanej (dropper post), aby mieściła się w rurze podsiodłowej przy Twoim przekroku.", "dopasowanie"),
    ("jak-ustawic-wysokosc-siodelka-wzor-lemonda", "Jak ustawić wysokość siodełka w rowerze? (Wzór LeMonda jako punkt startowy)", "Przekrok (w boso) × 0.883", "Dla przekroku 80 cm: ~70.6 cm (od środka osi suportu do góry siodła)", "Wzór LeMonda to wyłącznie punkt wyjścia! Skoryguj wysokość o ±3–5 mm w zależności od grubości podeszwy butów, bloków SPD i mobilności.", "dopasowanie"),
    ("kalkulator-ftp-w-kg-kolarstwo", "Jak obliczyć W/kg i strefy mocy FTP (Trenażer / Kolarstwo)?", "W/kg = FTP (W) ÷ Masa ciała kolarza (kg)", "Strefa Z2 (Tlenowa / Endurance wg Coggana): 56% – 75% FTP", "Uwaga: Do wyliczenia wskaźnika wydolnościowego W/kg dzieli się moc FTP przez samą masę ciała kolarza (bez wagi roweru).", "dopasowanie")
]

# 5. Pełne 12 Interaktywnych List i Niezbędników (/listy/)
LISTY_ITEMS = [
    ("oboz-kolonie-dziecko", "Co spakować dziecku na obóz letni i kolonie – Lista do druku", "🎒 Dzieci i Szkoła", "Kompletna checklista dla rodzica przed wyjazdem dziecka na kolonie lub obóz młodzieżowy.", [
        ("📄 Dokumenty i Pieniądze (Do podręcznego plecaka)", [
            "Wypełniona karta kwalifikacyjna uczestnika (jeśli nie oddana wcześniej)",
            "Ważna legitymacja szkolna + dowód osobisty lub paszport (przy wyjazdach zagranicznych / przygranicznych)",
            "Karta EKUZ (przy wyjazdach w UE)",
            "Kieszonkowe w drobnych nominałach (w podpisanej kopercie u wychowawcy lub na karcie przedpłaconej)",
            "Leki przyjmowane na stałe wraz z pisemną instrukcją dawkowania dla pielęgniarki/wychowawcy"
        ]),
        ("👕 Odzież i Bielizna (Na 7–10 dni)", [
            "Bielizna osobista i skarpetki (liczba dni + 2 sztuki zapasu)",
            "Koszulki T-shirt (8–10 sztuk)",
            "Krótkie spodenki / szorty (3–4 pary)",
            "Długie spodnie (dresowe i jeansy / trekkingowe – min. 2 pary)",
            "Ciepła bluza z kapturem lub polar (min. 2 sztuki na chłodne wieczory)",
            "Kurtka przeciwdeszczowa i przeciwwiatrowa (z kapturem)",
            "Piżama (cieplejsza i lżejsza)",
            "Strój kąpielowy / kąpielówki (2 komplety)",
            "Nakrycie głowy od słońca (czapka z daszkiem / kapelusz) – OBOWIĄZKOWE!"
        ]),
        ("👟 Obuwie", [
            "Wygodne, rozchodzone buty sportowe / trekkingowe (2 pary)",
            "Sandały lub lekkie buty letnie",
            "Klapki pod prysznic i na basen/plażę"
        ]),
        ("🧴 Higiena i Zdrowie", [
            "Ręczniki: 1 duży kąpielowy, 1 średni do twarzy, 1 szybkoschnący na plażę",
            "Szczoteczka i pasta do zębów w etui",
            "Żel pod prysznic i szampon (najlepiej 2w1 w mniejszych butelkach)",
            "Krem z filtrem UV (SPF 30 lub 50) + pomadka ochronna",
            "Spray na komary i kleszcze",
            "Grzebień / szczotka do włosów + gumki do włosów",
            "Chusteczki higieniczne i nawilżane"
        ]),
        ("🎒 Akcesoria i Sprzęt", [
            "Mały plecak na wycieczki jednodniowe (ok. 15–20L)",
            "Bidon na wodę lub butelka filtrująca",
            "Okulary przeciwsłoneczne z filtrem UV",
            "Duża reklamówka lub tekstylny worek na brudną bieliznę",
            "Telefon + ładowarka (podpisana!) + powerbank"
        ])
    ]),
    ("zimowisko-narty-ferie", "Lista rzeczy na zimowisko i obóz narciarski / snowboardowy", "🎿 Dzieci i Szkoła", "Checklista pakowania na ferie zimowe w górach – odzież termoaktywna, sprzęt i apteczka.", [
        ("🎿 Sprzęt na stok i Bezpieczeństwo", [
            "Kask narciarski / snowboardowy (obowiązkowy na stoku!)",
            "Gogle narciarskie dopasowane do kasku",
            "Narty + kijki + buty (lub karta wypożyczenia / gotówka na wypożyczalnię)",
            "Rękawice narciarskie wodoodporne (2 pary – jedna zawsze schnie!)",
            "Kominiarka termoaktywna pod kask (min. 2 sztuki)"
        ]),
        ("🧥 Odzież zimowa i Termoaktywna", [
            "Kurtka narciarska z membraną i pasem śnieżnym",
            "Spodnie narciarskie (najlepiej dwie pary lub jedne + spodnie softshell)",
            "Bielizna termoaktywna – góra i dół (min. 3 komplety)",
            "Skarpety narciarskie wysokie (3–4 pary)",
            "Ciepły polar lub bluza techniczna (druga warstwa)",
            "Czapka zimowa i komin/szalik na spacery poza stokiem",
            "Ubrania po ośrodku: dresy, T-shirty, bielizna codzienna, kapcie"
        ]),
        ("🥾 Obuwie i Higiena Zimowa", [
            "Śniegowce lub wysokie, nieprzemakalne buty zimowe",
            "Klapki pod prysznic i na basen + strój kąpielowy (jeśli w planie są termy)",
            "Tłusty krem zimowy do twarzy (bez wody w składzie!) z filtrem UV",
            "Pomadka ochronna do ust na mróz",
            "Ręczniki, kosmetyczka, suszarka podróżna",
            "Mały termos na ciepłą herbatę do plecaka"
        ])
    ]),
    ("wycieczka-szkolna", "Co zabrać na wycieczkę szkolną (1-dniową i 3-dniową)", "🚌 Dzieci i Szkoła", "Szybka lista dla ucznia i rodzica na wycieczkę klasową lub zieloną szkołę.", [
        ("🎒 Wycieczka 1-dniowa (Do małego plecaka)", [
            "Ważna legitymacja szkolna",
            "Woda niegazowana (min. 1–1.5L, bez słodkich napojów gazowanych)",
            "Kanapki w sztywnym pudełku śniadaniowym (lunchbox)",
            "Przekąski, które się nie roztopią (jabłko, precelki, baton zbożowy – bez czekolady!)",
            "Kurtka przeciwdeszczowa lub peleryna",
            "Czapka z daszkiem i chusteczki higieniczne",
            "Leki na chorobę lokomocyjną (na drogę powrotną!) + mały woreczek foliowy",
            "Drobne kieszonkowe + naładowany telefon"
        ]),
        ("🧳 Dodatki na wycieczkę 2–3 dniową (Z noclegiem)", [
            "Bielizna, skarpetki i koszulki na każdy dzień + 1 komplet zapasowy",
            "Ciepła bluza i wygodne długie spodnie",
            "Piżama, klapki pod prysznic i ręcznik",
            "Szczoteczka do zębów, pasta i mały żel pod prysznic",
            "Ładowarka do telefonu / powerbank",
            "Worek na brudne rzeczy"
        ])
    ]),
    ("biwak-pod-namiotem", "Co zabrać na biwak pod namiot i kemping – Kompletna lista", "🏕️ Turystyka i Wyjazdy", "Praktyczny niezbędnik biwakowy: spanie, kuchnia polowa, oświetlenie i apteczka.", [
        ("⛺ Nocleg i Obozowisko", [
            "Namiot + komplet śledzi/szpilek, stelaż i odciągi",
            "Śpiwór dopasowany do temperatury nocnej",
            "Mata samopompująca, dmuchana lub karimata izolacyjna",
            "Poduszka turystyczna (lub poszewka na polar)",
            "Plandeka (tarp) lub folia ochronna pod podłogę namiotu"
        ]),
        ("🍳 Kuchnia biwakowa i Prowiant", [
            "Kuchenka turystyczna (palnik) + pełny kartusz z gazem",
            "Zapalniczka piezoelektryczna, zapałki sztormowe lub krzesiwo",
            "Menażka / lekki garnek z pokrywką + kubek stalowy/tytanowy",
            "Niezbędnik sztućcowy (spork) i ostry nóż obozowy / scyzoryk",
            "Zapas wody pitnej (min. 3L na osobę) lub filtr do wody",
            "Kawa, herbata, liofilizaty, owsianka, konserwy / batony energetyczne",
            "Gąbeczka, kropla biodegradowalnego płynu do naczyń i mocne worki na śmieci"
        ]),
        ("🔦 Oświetlenie, Narzędzia i Higiena", [
            "Latarka czołowa (czołówka) + zapasowe baterie lub kabel ładowania",
            "Powerbank o dużej pojemności (10 000 – 20 000 mAh)",
            "Taśma naprawcza (duct tape), kilka trytytek i linka paracord (5–10m)",
            "Repelent na komary i kleszcze + kleszczołapki",
            "Apteczka osobista + papier toaletowy w strunowym worku wodoodpornym",
            "Ręcznik szybkoschnący z mikrofibry"
        ])
    ]),
    ("bagaz-podreczny-samolot", "Bagaż podręczny do samolotu i na City Break (3–5 dni)", "✈️ Turystyka i Wyjazdy", "Lista rzeczy do plecaka kabinowego (40x30x20 / 55x40x20) zgodna z limitami linii lotniczych.", [
        ("🛂 Dokumenty i Kontrola Bezpieczeństwa", [
            "Dowód osobisty (UE/Schengen) lub ważny Paszport",
            "Karta pokładowa w aplikacji linii lotniczej (oraz pobrana offline w PDF)",
            "Karta EKUZ + polisa ubezpieczenia turystycznego",
            "Karta płatnicza wielowalutowa + drobna gotówka w lokalnej walucie",
            "Torebka strunowa 1L z płynami w pojemnikach max. 100 ml każdy!"
        ]),
        ("📱 Elektronika (Wyłącznie w bagażu podręcznym!)", [
            "Powerbank (do 100 Wh / ok. 27 000 mAh – zakaz wkładania do rejestrowanego!)",
            "Szybka ładowarka sieciowa (najlepiej wieloportowa) + kable USB",
            "Słuchawki dokanałowe + pobrane mapy offline i bilety",
            "Pusta butelka na wodę (do napełnienia po przejściu kontroli bezpieczeństwa)"
        ]),
        ("👕 Odzież kapsułowa (Na 3–4 dni)", [
            "Najcięższe buty, spodnie i bluza/kurtka założone NA SIEBIE do samolotu",
            "Bielizna i skarpetki na każdy dzień (zrolowane w organizerze)",
            "3–4 koszulki bazowe (T-shirt / merino)",
            "Lekka kurtka przeciwdeszczowa zwijana w kieszonkę",
            "Okulary przeciwsłoneczne"
        ]),
        ("🧴 Kosmetyczka Samolotowa (Bez problemu na bramkach)", [
            "Szczoteczka do zębów + mini-pasta (do 100 ml)",
            "Dezodorant w sztyfcie (stały – nie wlicza się do limitu płynów!)",
            "Szampon w kostce lub przelany do buteleczki podróżnej 50 ml",
            "Podstawowe leki (przeciwbólowe, plastry na otarcia od chodzenia)"
        ])
    ]),
    ("wyprawa-rowerowa-bikepacking", "Niezbędnik na wyprawę rowerową (Bikepacking / Sakwy)", "🚲 Rower i Hobby", "Lista sprzętu na wielodniowy wyjazd gravelowy lub szosowo-turystyczny.", [
        ("🔧 Narzędzia i Części Zapasowe w Trasie", [
            "2x dętka zapasowa (np. lekka TPU lub butylowa) + samoprzylepne łatki",
            "Zestaw naprawczy Tubeless (szydełko + sznurki/knoty butylowe) + 60 ml mleczka",
            "Multitool rowerowy ze skuwaczem do łańcucha + 2 spinki łańcucha (np. 10s/11s/12s)",
            "Pompka ręczna + łyżki do opon",
            "Zapasowy hak przerzutki dedykowany do Twojej ramy!",
            "1 para zapasowych klocków hamulcowych",
            "Wosk w płynie / oliwka do łańcucha + mała szmatka z mikrofibry",
            "Trytytki (opaski zaciskowe – różna długość) i kawałek taśmy izolacyjnej"
        ]),
        ("🚴 Odzież na Rower i Poza Rowerem", [
            "2 pary spodenek z wkładką (bibsy) + krem przeciw otarciom (chamois cream)",
            "2 koszulki rowerowe + potówka siatkowa (base layer)",
            "Kurtka przeciwdeszczowa / wiatrówka pakowana do kieszonki",
            "Rękawki i nogawki ocieplające (lub lekka bluza na poranki)",
            "Zestaw obozowy do spania i wyjścia do sklepu (lekki T-shirt, szorty, klapki/ultralight)",
            "Okulary fotochromatyczne + kask + rękawiczki"
        ]),
        ("⚡ Elektronika i Nawigacja", [
            "Komputer rowerowy GPS z wgranymi śladami GPX trasy",
            "Przednia lampka (z funkcją odciętej wiązki) + tylna lampka radar/ostrzegawcza",
            "Powerbank min. 10 000 mAh + krótkie kable USB-C do ładowania w torbie na ramie",
            "Szybka ładowarka sieciowa 2–3 portowa (żeby w noclegu naładować wszystko z 1 gniazdka)"
        ])
    ]),
    ("niezbednik-rowerowy-edc", "Niezbędnik rowerzysty na każdy wyjazd (Podsiodłówka EDC)", "🚲 Rower i Hobby", "Co wozić w torebce podsiodłowej lub kieszonce na co dzień (trasy 20–100 km).", [
        ("🛞 Naprawa Kapcia (Zestaw Minimum)", [
            "Dętka w odpowiednim rozmiarze (z właściwą długością wentyla Presta/Schrader)",
            "2 mocne łyżki do opon (np. kompozytowe)",
            "Mini-pompka przy ramie lub pompka na naboje CO2 + 2 naboje 16g/25g",
            "Szydełko i knoty do opon bezdętkowych (jeśli jeździsz na Tubeless)"
        ]),
        ("🔩 Awaria Mechaniczna i Bezpieczeństwo", [
            "Multitool z kluczami imbusowymi (2–8 mm), Torx T25 i skuwaczem",
            "Zapasowa spinka do łańcucha (odpowiednia do rzędowości napędu)",
            "2–3 opaski zaciskowe (trytytki) + banknot 50 zł (awaryjna gotówka i łatka na rozciętą oponę)",
            "Karta ICE / dowód i naładowana tylna lampka"
        ])
    ]),
    ("zestaw-startowy-druk-3d", "Niezbędnik do Druku 3D – Narzędzia i akcesoria obok drukarki", "🔧 Rower i Hobby", "Lista niezbędnych narzędzi do post-processingu, konserwacji i bezproblemowego drukowania.", [
        ("🧼 Utrzymanie stołu i Konserwacja", [
            "Alkohol izopropylowy (IPA 99%) w butelce z atomizerem + ściereczka bezpyłowa",
            "Płyn do mycia naczyń bez balsamów (do okresowego mycia płyt PEI w ciepłej wodzie)",
            "Klej w sztyfcie lub preparat adhezyjny (jako separator przy druku z PETG / TPU)",
            "Suszarka do filamentu + szczelne worki strunowe z pochłaniaczem wilgoci (Silica Gel)",
            "Zapasowe dysze (np. 0.4 mm ze stali hartowanej do filamentów CF/GF oraz 0.6 mm)"
        ]),
        ("🔪 Obróbka wydruków (Post-processing) i Pomiary", [
            "Gratownik (deburring tool) z wymiennymi ostrzami do szybkiego usuwania 'stopy słonia'",
            "Precyzyjne cążki boczne (flush cutters) do wycinania podpór",
            "Szczypce wydłużone (igłowe) do wyrywania supportów z głębokich otworów",
            "Suwmiarka elektroniczna (do projektowania własnych części w CAD)",
            "Lutownica z regulacją temperatury + zestaw mosiężnych insertów gwintowanych (M2.5, M3, M4, M5)",
            "Mały palnik gazowy lub opalarka (do szybkiego usuwania nitek / stringingu)"
        ])
    ]),
    ("domowy-warsztat-narzedzia", "Niezbędnik domowego majsterkowicza – Skrzynka narzędziowa", "🔧 Rower i Hobby", "Podstawowy zestaw narzędzi do mieszkania i domu, którym naprawisz 95% usterek.", [
        ("🪛 Narzędzia Ręczne (Podstawa)", [
            "Wkrętaki (śrubokręty): krzyżakowe PH1, PH2, PZ2 oraz płaskie + próbnik napięcia",
            "Komplet kluczy imbusowych (1.5–10 mm) z kulką oraz kluczy Torx (T10–T40)",
            "Zestaw kluczy płasko-oczkowych (8, 10, 13, 17, 19 mm) + klucz nastawny ('francuz')",
            "Kombinerki uniwersalne, obcinaczki boczne oraz szczypce nastawne do rur (Knipex Cobra / żabka)",
            "Młotek ślusarski (300–500g) + gumowy pobijak",
            "Nóż z łamanym ostrzem 18 mm + zapasowe ostrza"
        ]),
        ("⚡ Elektronarzędzia i Pomiary", [
            "Wkrętarka akumulatorowa (12V lub 18V) z udarem lub młotowiertarka SDS+ (do wielkiej płyty/żelbetu)",
            "Zestaw wierteł do metalu (HSS), drewna i betonu (6, 8, 10 mm) + zestaw bitów udarowych",
            "Miarka zwijana (3m lub 5m) z blokadą",
            "Poziomica (40–60 cm) oraz kątownik stolarski",
            "Multimetr cyfrowy (do sprawdzania baterii, ciągłości przewodów i napięcia 230V)"
        ]),
        ("📦 Materiały Eksploatacyjne (Zawsze pod ręką)", [
            "Uniwersalne kołki rozporowe (np. Fischer DuoPower 6x30 i 8x40) z wkrętami",
            "Taśma izolacyjna, taśma malarska, taśma teflonowa (do gwintów hydraulicznych) i szara taśma zbrojona",
            "Klej cyjanoakrylowy (Super Glue), klej do drewna (Wikol) oraz preparat penetrujący (WD-40 / CX80)",
            "Zestaw opasek zaciskowych (trytytek) i podkładek filcowych pod meble"
        ])
    ]),
    ("torba-do-szpitala", "Co zabrać do szpitala (Planowy pobyt / Zabieg) – Lista rzeczy", "🏥 Dom i Bezpieczeństwo", "Praktyczna checklista rzeczy do szpitala na 2–5 dni – dokumenty, higiena i wygoda.", [
        ("📋 Dokumentacja Medyczna i Formalności", [
            "Dowód osobisty oraz skierowanie do szpitala (oryginał)",
            "Komplet dotychczasowych wyników badań, wypisów ze szpitala i płyt CD/pendrive z obrazowaniem (RTG, TK, MRI)",
            "Spisana na kartce lista wszystkich przyjmowanych na stałe leków wraz z dawkowaniem",
            "Leki przyjmowane na stałe w oryginalnych opakowaniach",
            "NIP pracodawcy (jeśli potrzebne będzie zwolnienie lekarskie L4)"
        ]),
        ("👕 Odzież i Obuwie na Oddział", [
            "Piżamy (min. 2–3 komplety – najlepiej z rozpinaną górą dla łatwego dostępu do badań/kroplówki)",
            "Cienki szlafrok lub rozpinana bluza dresowa",
            "Wygodne spodenki / spodnie dresowe do chodzenia po korytarzu",
            "Klapki pod prysznic (antypoślizgowe) oraz osobne kapcie/wsuwane buty do chodzenia po sali",
            "Bielizna osobista i skarpetki bezuciskowe (na każdy dzień + zapas)"
        ]),
        ("🧴 Higiena i Komfort (Praktyczne patenty)", [
            "Długi kabel do ładowarki (2–3 metry!) lub powerbank – gniazdka w salach są często daleko od łóżka",
            "Słuchawki do telefonu oraz zatyczki do uszu i opaska na oczy (do spania w sali wieloosobowej)",
            "Woda mineralna niegazowana w małych butelkach 0.5L z dzióbkiem (wygodne picie na leżąco)",
            "Własny kubek, sztućce (łyżka, widelec, bezpieczny nóż) i mała ściereczka/płyn do ich przemycia",
            "2 ręczniki (duży i mały), papier toaletowy, chusteczki nawilżane i żel antybakteryjny",
            "Szczoteczka, pasta do zębów, szary żel pod prysznic / hipoalergiczny"
        ])
    ]),
    ("kosmetyczka-apteczka-podrozna", "Niezbędnik kosmetyczki i apteczki wyjazdowej (Urlop / Góry)", "🏥 Dom i Bezpieczeństwo", "Uniwersalna lista kosmetyków i leków na wyjazd wakacyjny, dzięki której niczego nie zapomnisz.", [
        ("🩹 Apteczka Wyjazdowa (Pierwsza Pomoc i Leki)", [
            "Leki przeciwbólowe i przeciwgorączkowe (paracetamol / ibuprofen)",
            "Leki na dolegliwości żołądkowe (elektrolity w saszetkach, probiotyk, węgiel/diosmektyt, krople żołądkowe)",
            "Środek do odkażania ran w małym atomizerze (np. z oktenidyną)",
            "Zestaw plastrów z opatrunkiem + plastry hydrokoloidowe na pęcherze i obtarcia pięt",
            "Bandaż elastyczny, jałowe gaziki i mała pęseta / kleszczołapki",
            "Tabletki na ból gardła i krople do nosa oraz leki przeciwhistaminowe (na alergię / ukąszenia)"
        ]),
        ("🧴 Kosmetyczka Podróżna", [
            "Szczoteczka do zębów w osłonce, pasta i nić dentystyczna",
            "Żel pod prysznic i szampon (przelane do mniejszych pojemników podróżnych)",
            "Antyperspirant / dezodorant",
            "Krem z filtrem UV do twarzy i ciała + balsam po opalaniu (np. z pantenolem)",
            "Maszynka do golenia, obcinaczki do paznokci / pilniczek",
            "Soczewki kontaktowe + płyn do soczewek + okulary korekcyjne (jeśli używasz)"
        ])
    ]),
    ("niezbednik-awaryjny-brak-pradu", "Niezbędnik awaryjny na brak prądu (Blackout / Dom 72h)", "🏥 Dom i Bezpieczeństwo", "Checklista domowego zabezpieczenia na wypadek kilkudniowej awarii zasilania, ogrzewania lub sieci.", [
        ("🔦 Oświetlenie, Energia i Komunikacja", [
            "Latarki czołowe dla domowników + lampka kempingowa stojąca (bezpieczniejsza niż świece!)",
            "Zapas baterii alkalicznych (AA, AAA) oraz naładowane powerbanki",
            "Radio zasilane na baterie lub z dynamem na korbkę (do odbioru komunikatów lokalnych przy braku internetu)",
            "Gotówka w niskich nominałach (10, 20, 50 zł – w czasie blackoutu bankomaty i terminale w sklepach nie działają!)"
        ]),
        ("💧 Woda, Żywność i Ciepło (Na 3 doby)", [
            "Zapas wody pitnej w zgrzewkach (min. 3 litry na osobę na dobę) + woda techniczna",
            "Kuchenka turystyczna na kartusze gazowe + zapas 2–3 kartuszy (do zagotowania wody w bloku z płytą indukcyjną)",
            "Żywność o długim terminie niewymagająca lodówki (konserwy, suchary, orzechy, masło orzechowe, dania gotowe, kawa)",
            "Ciepłe koce, śpiwory i odzież termiczna (w razie wyłączenia pomp obiegowych CO)",
            "Czujnik tlenku węgla (czadu) na baterie – jeśli dogrzewasz dom kominkiem lub używasz gazu"
        ]),
        ("📄 Dokumenty i Apteczka", [
            "Zapas leków przyjmowanych na stałe na minimum 14 dni",
            "Teczka z oryginałami ważnych dokumentów (akty, polisy, paszporty, pendrive z kopią zdjęć/danych)",
            "Naładowana gaśnica domowa i apteczka pierwszej pomocy"
        ])
    ]),
    ("torba-do-porodu", "Torba do porodu – co spakować do szpitala (lista do druku)", "🏥 Dom i Bezpieczeństwo", "Checklista torby do porodu: dokumenty, rzeczy dla mamy na poród i po porodzie, dla noworodka i dla osoby towarzyszącej. Najpierw sprawdź listę swojego szpitala – wiele placówek zapewnia pieluszki lub ubranka.", [
        ("📄 Dokumenty (najlepiej w jednej teczce)", [
            "Dowód osobisty",
            "Karta przebiegu ciąży",
            "Wyniki badań z ciąży: grupa krwi i Rh, przeciwciała, GBS, HIV, WZW B i C, kiła (VDRL), ostatnia morfologia i badanie moczu, opisy USG",
            "Skierowanie do szpitala (jeśli lekarz je wystawił) i plan porodu (jeśli go masz)",
            "Lista przyjmowanych leków i informacja o alergiach",
        ]),
        ("🤰 Dla mamy – na poród", [
            "Luźna koszula do porodu (najlepiej rozpinana z przodu) lub duży T-shirt",
            "Szlafrok i ciepłe skarpetki",
            "Klapki pod prysznic (antypoślizgowe)",
            "Woda niegazowana w butelce z dzióbkiem lub ze słomką",
            "Lekkie przekąski (sprawdź zasady szpitala dotyczące jedzenia w trakcie porodu)",
            "Gumka lub spinka do włosów, pomadka do ust",
            "Telefon i ładowarka z długim kablem (2–3 m) lub powerbank",
        ]),
        ("🛏️ Dla mamy – po porodzie", [
            "2–3 koszule do karmienia (rozpinane)",
            "Biustonosze do karmienia (2 sztuki) i wkładki laktacyjne",
            "Podkłady poporodowe i majtki poporodowe (siateczkowe lub jednorazowe)",
            "2 ręczniki (duży i mały)",
            "Kosmetyczka: szczoteczka, pasta, delikatny żel do higieny intymnej, dezodorant",
            "Maść na brodawki (np. z lanoliną)",
            "Luźne, wygodne ubranie na wyjście ze szpitala",
        ]),
        ("👶 Dla noworodka", [
            "Pieluszki dla noworodka (rozmiar 1) – jeśli szpital ich nie zapewnia",
            "Chusteczki nawilżane dla niemowląt lub waciki i woda",
            "3–4 body lub pajacyki (rozmiar 56–62)",
            "Czapeczka i skarpetki",
            "Ubranko na wyjście dopasowane do pogody + kocyk lub rożek",
            "Fotelik samochodowy – zamontowany w aucie przed porodem!",
        ]),
        ("🧑 Dla osoby towarzyszącej", [
            "Dokument tożsamości i wygodne ubranie na zmianę",
            "Kapcie lub obuwie na zmianę (jeśli szpital wymaga)",
            "Przekąski, woda, ładowarka do telefonu",
            "Drobne lub karta na parking i automaty",
        ]),
    ]),
    ("dom-przed-wyjazdem-na-urlop", "Zabezpieczenie mieszkania przed wyjazdem na urlop – Checklista", "🏠 Dom i Bezpieczeństwo", "Szybka lista kontrolna przed zamknięciem drzwi na wakacje lub dłuższy weekend.", [
        ("🚰 Woda, Gaz i Elektryka", [
            "Zakręcony główny zawór wody (oraz zawór dopływu do pralki i zmywarki)",
            "Wyłączone z gniazdek urządzenia w trybie stand-by (TV, komputer, ładowarki, ekspres do kawy, router)",
            "Sprawdzona i domknięta lodówka oraz zamrażarka (opróżniona z produktów psujących się)",
            "Zakręcony zawór gazu (jeśli posiadasz kuchenkę gazową)"
        ]),
        ("🪟 Okna, Drzwi i Porządek", [
            "Dokładnie zamknięte wszystkie okna (również z pozycji mikrowentylacji!) i drzwi balkonowe",
            "Wyrzucone wszystkie śmieci (szczególnie bio oraz kosz w łazience) i opróżniona zmywarka",
            "Wylana woda z podstawki pod ociekaczem i ekspresu do kawy",
            "Podlane kwiaty i zasłonięte częściowo rolety (ochrona przed nagrzewaniem)",
            "Zabrane klucze zapasowe, dokumenty i wyłączony budzik stacjonarny!"
        ])
    ]),
    ("niezbednik-malarski-remontowy", "Niezbędnik do malowania pokoju i szybkiego remontu", "🎨 Rower i Hobby", "Lista narzędzi i materiałów, o których najczęściej zapomina się w markecie budowlanym przed malowaniem.", [
        ("🛡️ Zabezpieczenie i Przygotowanie Ścian", [
            "Folia malarska (najlepiej grubsza LDPE na podłogę i cienka na meble)",
            "Taśma malarska papierowa (żółta/niebieska UV – min. 2–3 rolki o szerokości 30–38 mm)",
            "Masa szpachlowa naprawcza (gotowa w tubce/wiaderku) + szpachelka nierdzewna do ubytków po kołkach",
            "Papier ścierny / gąbka ścierna (gradacja 120–180) do zeszlifowania szpachli",
            "Mydło malarskie z wodą + szeroki pędzel ławkowiec lub gąbka do odtłuszczenia ścian",
            "Grunt podkładowy dopasowany do chłonności podłoża"
        ]),
        ("🖌️ Narzędzia do Malowania", [
            "Duży wałek z mikrofibry (18–25 cm) do ścian + mały wałek (10 cm) do trudno dostępnych miejsc",
            "Kij teleskopowy do wałka (oszczędza kręgosłup i zapewnia równy docisk!)",
            "Kuweta malarska + wymienne plastikowe wkłady do kuwety (lub kratka ociekowa do wiadra)",
            "Pędzel skośny (odcięciowy) do kątów, narożników i okolic gniazdek",
            "Mieszadło do farby (na wkrętarkę lub ręczne) + otwieracz do puszek",
            "Wkrętak (śrubokręt) do zdjęcia ramek gniazdek i włączników przed malowaniem"
        ])
    ])
]

# Wspólny widget HTML+JS dla kalkulatora Farby i Zaprawy/Betonu
PAINT_AND_MORTAR_WIDGET = """
<div class="timer-box" style="text-align:left;" id="paintCalcBox">
    <h2 style="margin-top:0;">🎨 Kalkulator Farby (Ile litrów na pokój / ściany?)</h2>
    <p style="font-size:0.9rem;">Wpisz łączną powierzchnię do pomalowania, odejmij okna/drzwi i oblicz potrzebną ilość farby wraz z 10% zapasem.</p>
    <div class="form-row">
        <div>
            <label for="pArea">Powierzchnia ścian/sufitu (m²):</label>
            <input type="number" id="pArea" value="45" min="1" step="1" oninput="calcPaint()">
        </div>
        <div>
            <label for="pOpenings">Liczba drzwi i okien (odlicza ~1.8 m²/szt.):</label>
            <input type="number" id="pOpenings" value="3" min="0" step="1" oninput="calcPaint()">
        </div>
    </div>
    <div class="form-row">
        <div>
            <label for="pLayers">Liczba warstw malowania:</label>
            <input type="number" id="pLayers" value="2" min="1" max="5" step="1" oninput="calcPaint()">
        </div>
        <div>
            <label for="pYield">Wydajność farby z puszki (m²/L):</label>
            <input type="number" id="pYield" value="12" min="1" step="0.5" oninput="calcPaint()">
        </div>
    </div>
    <button onclick="calcPaint()">Oblicz ilość farby</button>
    <div class="param-box" style="margin-top:1rem;" aria-live="polite">
        <div class="param-item"><div class="label">Powierzchnia netto (1 warstwa)</div><div class="val" id="pNetVal">39.6 m²</div></div>
        <div class="param-item"><div class="label">Potrzebna farba (+10% zapasu)</div><div class="val" id="pLitresVal">7.3 L</div></div>
    </div>
</div>

<div class="timer-box" style="text-align:left;" id="mortarCalcBox">
    <h2 style="margin-top:0;">🧱 Kalkulator Zaprawy i Betonu (Przelicznik na wiadra 10L i worki)</h2>
    <p style="font-size:0.9rem;">Praktyczne proporcje budowlane przeliczone na zwykłe wiadra budowlane (10 litrów) i worki cementu (25 kg).</p>
    <div class="form-row">
        <div>
            <label for="mType">Wybierz rodzaj mieszanki:</label>
            <select id="mType" onchange="calcMortar()">
                <option value="concrete">Beton roboczy B15/B20 – pod słupki, posadzkę, podmurówkę (1 : 2 : 3)</option>
                <option value="masonry">Zaprawa murarska / tynkarska cementowo-wapienna (1 : 1 : 6)</option>
                <option value="cement">Zaprawa czysto cementowa – mocna, podkładowa, reperacje (1 : 3)</option>
            </select>
        </div>
        <div>
            <label for="mBatches">Mnożnik zarobów (1 zarób = na 1 worek cementu 25 kg / ~20L):</label>
            <input type="number" id="mBatches" value="1" min="0.5" max="50" step="0.5" oninput="calcMortar()">
        </div>
    </div>
    <div id="mortarResBox" class="info-box" style="border-color:var(--accent); margin-top:0.5rem;"></div>
</div>

<script>
function calcPaint() {
    const area = parseFloat(document.getElementById('pArea').value) || 0;
    const openings = parseFloat(document.getElementById('pOpenings').value) || 0;
    const layers = parseFloat(document.getElementById('pLayers').value) || 1;
    const yieldL = parseFloat(document.getElementById('pYield').value) || 12;

    const netArea = Math.max(1, area - (openings * 1.8));
    const rawLitres = (netArea * layers) / yieldL;
    const totalWithMargin = rawLitres * 1.10;

    document.getElementById('pNetVal').textContent = netArea.toFixed(1) + " m²";
    document.getElementById('pLitresVal').textContent = totalWithMargin.toFixed(1) + " L";
}

function calcMortar() {
    const type = document.getElementById('mType').value;
    const b = parseFloat(document.getElementById('mBatches').value) || 1;
    const box = document.getElementById('mortarResBox');
    const isEn = (typeof currentLang !== 'undefined' && currentLang === 'en');

    if (type === 'concrete') {
        const cemBags = (1 * b).toFixed(1).replace('.0', '');
        const cemBuckets = (2 * b).toFixed(1).replace('.0', '');
        const sandBuckets = (4 * b).toFixed(1).replace('.0', '');
        const gravelBuckets = (6 * b).toFixed(1).replace('.0', '');
        const waterL = Math.round(11 * b);
        const yieldL = Math.round(80 * b);
        box.innerHTML = isEn
            ? `<h3>Proportion 1 : 2 : 3 (Output: ~${yieldL} L of wet concrete)</h3><ul><li><strong>Cement:</strong> ${cemBags} bag(s) 25 kg <em>(or ${cemBuckets} × 10L buckets)</em></li><li><strong>Sand (0–2 mm):</strong> ${sandBuckets} × 10L buckets</li><li><strong>Gravel / Aggregate (2–16 mm):</strong> ${gravelBuckets} × 10L buckets</li><li><strong>Water:</strong> approx. ${waterL} L (adjust for earth-moist consistency)</li></ul>`
            : `<h3>Proporcja objętościowa 1 : 2 : 3 (Uzyskasz ok. ${yieldL} litrów gotowego betonu)</h3><ul><li><strong>Cement:</strong> ${cemBags} worek 25 kg <em>(czyli ok. ${cemBuckets} wiadra 10L)</em></li><li><strong>Piasek płukany:</strong> ${sandBuckets} wiadra budowlane (po 10L)</li><li><strong>Żwir / Kruszywo (2–16 mm):</strong> ${gravelBuckets} wiader budowlanych (po 10L)</li><li><strong>Woda:</strong> ok. ${waterL} litrów (dolewaj stopniowo do konsystencji wilgotnej ziemi)</li></ul>`;
    } else if (type === 'masonry') {
        const cemBags = (1 * b).toFixed(1).replace('.0', '');
        const cemBuckets = (2 * b).toFixed(1).replace('.0', '');
        const limeBuckets = (2 * b).toFixed(1).replace('.0', '');
        const sandBuckets = (12 * b).toFixed(1).replace('.0', '');
        const waterL = Math.round(22 * b);
        box.innerHTML = isEn
            ? `<h3>Proportion 1 : 1 : 6 (Cement : Hydrated Lime : Sand)</h3><ul><li><strong>Cement:</strong> ${cemBags} bag(s) 25 kg <em>(${cemBuckets} × 10L buckets)</em></li><li><strong>Hydrated Lime:</strong> ${limeBuckets} × 10L buckets</li><li><strong>Sand:</strong> ${sandBuckets} × 10L buckets</li><li><strong>Water:</strong> approx. ${waterL} L</li></ul>`
            : `<h3>Proporcja objętościowa 1 : 1 : 6 (Cement : Wapno : Piasek)</h3><ul><li><strong>Cement:</strong> ${cemBags} worek 25 kg <em>(${cemBuckets} wiadra 10L)</em></li><li><strong>Wapno hydratyzowane:</strong> ${limeBuckets} wiadra budowlane (po 10L)</li><li><strong>Piasek:</strong> ${sandBuckets} wiader budowlanych (po 10L)</li><li><strong>Woda:</strong> ok. ${waterL} litrów</li></ul>`;
    } else {
        const cemBags = (1 * b).toFixed(1).replace('.0', '');
        const cemBuckets = (2 * b).toFixed(1).replace('.0', '');
        const sandBuckets = (6 * b).toFixed(1).replace('.0', '');
        const waterL = Math.round(10 * b);
        box.innerHTML = isEn
            ? `<h3>Proportion 1 : 3 (Pure Cement Mortar – High Strength)</h3><ul><li><strong>Cement:</strong> ${cemBags} bag(s) 25 kg <em>(${cemBuckets} × 10L buckets)</em></li><li><strong>Sand:</strong> ${sandBuckets} × 10L buckets</li><li><strong>Water:</strong> approx. ${waterL} L</li></ul>`
            : `<h3>Proporcja objętościowa 1 : 3 (Mocna zaprawa czysto cementowa)</h3><ul><li><strong>Cement:</strong> ${cemBags} worek 25 kg <em>(${cemBuckets} wiadra 10L)</em></li><li><strong>Piasek:</strong> ${sandBuckets} wiader budowlanych (po 10L)</li><li><strong>Woda:</strong> ok. ${waterL} litrów</li></ul>`;
    }
}
if (document.getElementById('pArea')) calcPaint();
if (document.getElementById('mType')) calcMortar();
</script>
"""

def _split_calc(widget):
    i_m = widget.index('<div class="timer-box" style="text-align:left;" id="mortarCalcBox">')
    i_s = widget.index("<script>")
    return widget[:i_m], widget[i_m:i_s], widget[i_s:]
PAINT_HTML, MORTAR_HTML, CALC_JS = _split_calc(PAINT_AND_MORTAR_WIDGET)

# Liczniki liczone automatycznie z danych (nie wpisuj liczb ręcznie)
N_KUCH = len(KUCHNIA_ITEMS) + 2           # + przelicznik piekarnik -> Airfryer i miar kuchennych
N_WARS = len(WARSZTAT_ITEMS) + 5          # + kalkulatory: farba, zaprawa, płytki, panele, mieszanka 2T
N_ROW = len(ROWER_ITEMS) + 1  # + przelicznik ETRTO
N_LIST = len(LISTY_ITEMS)
N_ALL = N_KUCH + N_WARS + N_ROW + N_LIST
SUBW = Counter(x[5] for x in WARSZTAT_ITEMS)

# --- Ciśnienie w oponach: jeden model dla kalkulatora i tabel na podstronach ---
# Ciśnienie TYŁ z dętką [bar] dla masy całkowitej zestawu 90 kg (kolarz + rower + ekwipunek),
# skalibrowane do typowych zaleceń producentów (szosa 25 mm ok. 90 PSI, gravel 40 mm ok. 37–41 PSI,
# 50 mm ok. 27–30 PSI, MTB 2.4" ok. 21–23 PSI). Tubeless: -10%. Przód: -8%.
# Masa: p ~ (0,3 + 0,7 * masa/90), czyli ok. 1–2 PSI na każde 4,5 kg (10 lb).
TYRE_P90 = [(25, 6.4), (28, 5.5), (32, 4.6), (35, 3.3), (38, 3.0), (40, 2.85), (42, 2.65),
            (45, 2.4), (50, 2.05), (54, 1.95), (57, 1.8), (61, 1.6)]
TYRE_WIDTH = {
    "cisnienie-gravel-35c": (35, "gravel"), "cisnienie-gravel-38c": (38, "gravel"),
    "cisnienie-gravel-40c": (40, "gravel"), "cisnienie-gravel-42c": (42, "gravel"),
    "cisnienie-gravel-45c": (45, "gravel"), "cisnienie-gravel-50c-monstercross": (50, "gravel"),
    "cisnienie-szosa-25c": (25, "szosa"), "cisnienie-szosa-28c": (28, "szosa"),
    "cisnienie-szosa-32c-road-plus": (32, "szosa"),
    "cisnienie-mtb-29x2-1": (54, "mtb"), "cisnienie-mtb-29x2-25": (57, "mtb"),
    "cisnienie-mtb-29x2-4": (61, "mtb"), "cisnienie-mtb-27-5x2-1": (54, "mtb"),
}
TYRE_MASSES = [60, 70, 80, 90, 100, 110, 120]

def _p90(width):
    pts = TYRE_P90
    if width <= pts[0][0]:
        return pts[0][1]
    for (w1, p1), (w2, p2) in zip(pts, pts[1:]):
        if width <= w2:
            return p1 + (p2 - p1) * (width - w1) / (w2 - w1)
    return pts[-1][1]

def tyre_pressure(width, mass, tubeless=False):
    rear = _p90(width) * (0.3 + 0.7 * mass / 90) * (0.9 if tubeless else 1.0)
    front = rear * 0.92
    return max(1.0, front), max(1.1, rear)

TYRE_TYPE_TIP = {
    "pl": {
        "gravel": "Na luźnym szutrze i korzeniach zejdź o 0,1–0,2 bar, na asfalcie możesz dodać tyle samo. Szeroka obręcz (wewn. 24–25 mm) pozwala jechać niżej bez „pływania” opony.",
        "szosa": "Na gładkim asfalcie trzymaj się środka tabeli, na dziurawych drogach zejdź o 0,2–0,3 bar – niższe ciśnienie na nierównościach zwykle nie spowalnia, a poprawia przyczepność i komfort.",
        "mtb": "Na technicznych zjazdach i przy agresywnej jeździe dodaj 0,1 bar z tyłu, żeby nie dobijać obręczy. Z wkładkami (np. CushCore) można zejść o kolejne 0,1–0,2 bar.",
    },
    "en": {
        "gravel": "On loose gravel and roots drop 0.1–0.2 bar; on tarmac you can add the same. A wide rim (24–25 mm internal) lets you run lower without the tyre squirming.",
        "szosa": "On smooth tarmac stay in the middle of the chart; on broken roads drop 0.2–0.3 bar – lower pressure on rough surfaces usually isn't slower and improves grip and comfort.",
        "mtb": "On technical descents and aggressive riding add 0.1 bar at the rear to avoid rim strikes. With inserts (e.g. CushCore) you can go another 0.1–0.2 bar lower.",
    },
}

def tyre_section(slug, lang):
    """Unikalna treść podstrony ciśnienia: zdanie startowe + tabela wg masy + wskazówka dla typu opony."""
    width, kind = TYRE_WIDTH[slug]
    pl = lang == "pl"
    fmt = (lambda x: f"{x:.1f}".replace(".", ",")) if pl else (lambda x: f"{x:.1f}")
    psi = lambda x: f"{x * 14.5038:.0f}"
    f90, r90 = tyre_pressure(width, 90)
    tf90, tr90 = tyre_pressure(width, 90, True)
    road = width <= 32
    rows = ""
    for m in TYRE_MASSES:
        f, r = tyre_pressure(width, m)
        tf, tr = tyre_pressure(width, m, True)
        hl = ' style="background:var(--soft);"' if m == 90 else ""
        rows += (f"<tr{hl}><td><strong>{m} kg</strong></td><td>{fmt(f)} / {fmt(r)}</td>"
                 f"<td>{fmt(tf)} / {fmt(tr)}</td><td>{psi(f)} / {psi(r)}</td></tr>")
    if pl:
        intro = (f"Dla opony o szerokości {width} mm i masy zestawu 90 kg punkt startowy to ok. "
                 f"<strong>{fmt(f90)} bar z przodu i {fmt(r90)} bar z tyłu</strong> na dętce "
                 f"({fmt(tf90)} / {fmt(tr90)} bar tubeless). Tabela niżej pokazuje, jak zmienia się to z masą.")
        head = ("<h2>📊 Ciśnienie według masy zestawu</h2>"
                "<p style=\"font-size:0.9rem;\">Masa zestawu = kolarz + rower + ekwipunek. Wartości przód / tył w barach, "
                "orientacyjnie – dostrój po pierwszej jeździe.</p>")
        th = "<tr><th>Masa zestawu</th><th>Dętka (bar)</th><th>Tubeless (bar)</th><th>Dętka (PSI)</th></tr>"
        notes = []
        if road:
            notes.append("Obręcze hookless: nigdy powyżej 5,0 bar, niezależnie od tabeli.")
        notes.append("Wynik dla dowolnej masy policzysz w <a href=\"/rower/\" style=\"color:var(--accent);\">kalkulatorze ciśnienia</a>.")
        notes.append("Nie wiesz, jaki masz rozmiar? <a href=\"/rower/przelicznik-rozmiaru-opon-etrto.html\" style=\"color:var(--accent);\">Przelicznik ETRTO</a>.")
        tip_h = "🛞 Jak dostroić"
    else:
        intro = (f"For a {width} mm tyre and a 90 kg total system weight the starting point is about "
                 f"<strong>{fmt(f90)} bar front and {fmt(r90)} bar rear</strong> with inner tubes "
                 f"({fmt(tf90)} / {fmt(tr90)} bar tubeless). The chart below shows how it changes with weight.")
        head = ("<h2>📊 Pressure by total system weight</h2>"
                "<p style=\"font-size:0.9rem;\">System weight = rider + bike + gear. Front / rear in bar, "
                "a starting point – fine-tune after the first ride.</p>")
        th = "<tr><th>System weight</th><th>Inner tube (bar)</th><th>Tubeless (bar)</th><th>Inner tube (PSI)</th></tr>"
        notes = []
        if road:
            notes.append("Hookless rims: never above 5.0 bar, whatever the chart says.")
        notes.append("Get a result for any weight in the <a href=\"/en/cycling/\" style=\"color:var(--accent);\">pressure calculator</a>.")
        notes.append("Not sure of your size? <a href=\"/en/cycling/tyre-size-converter-etrto.html\" style=\"color:var(--accent);\">ETRTO converter</a>.")
        tip_h = "🛞 How to fine-tune"
    table = (f'{head}<div class="table-wrap"><table>{th}{rows}</table></div>'
             f'<p style="font-size:0.85rem;">{" ".join(notes)}</p>'
             f'<h2>{tip_h}</h2><div class="info-box"><p>{TYRE_TYPE_TIP[lang][kind]}</p></div>')
    return intro, table

TYRE_JS_TABLE = "[" + ",".join(f"[{w},{p}]" for w, p in TYRE_P90) + "]"


# 8b. Przelicznik rozmiarów opon ETRTO (PL i EN)
# Średnice osadzenia stopki (BSD, mm) wg ISO 5775 / ETRTO
ETRTO_BSD = [
    # bsd, nazwy, zastosowanie PL, zastosowanie EN
    (622, '28" · 29" · 700c', "szosa, gravel, trekking, MTB 29", "road, gravel, touring, 29er MTB"),
    (635, '28×1½ (700B)', "stare rowery holenderskie i transportowe", "old Dutch and roadster bikes"),
    (630, '27" (27×1¼)', "stare szosówki do lat 80.", "old road bikes up to the 1980s"),
    (584, '27,5" · 650b · 26×1½', "MTB 27,5, gravel 650b, część miejskich", "27.5 MTB, 650b gravel, some city bikes"),
    (571, '650c · 26×1', "małe szosówki i triathlon", "small road and triathlon bikes"),
    (590, '26×1⅜ (650A)', "stare rowery miejskie (np. Ukraina, Wigry)", "old city bikes"),
    (559, '26" (26×1.50–2.60)', "starsze MTB, fatbike 26", "older MTB, 26 fat bikes"),
    (540, '24×1⅜', "wózki inwalidzkie, stare dziecięce", "wheelchairs, old kids' bikes"),
    (507, '24"', "MTB dziecięce 24", "24 kids' MTB"),
    (451, '20×1⅛ · 20×1⅜', "BMX race, niektóre składaki", "BMX race, some folding bikes"),
    (406, '20"', "BMX, składaki, dziecięce 20", "BMX, folding, 20 kids' bikes"),
    (349, '16×1⅜', "Brompton i podobne składaki", "Brompton and similar folders"),
    (305, '16"', "rowery dziecięce 16", "16 kids' bikes"),
    (203, '12" / 12½"', "rowerki dziecięce, biegówki", "kids' and balance bikes"),
]
# szerokość w calach (zapis dziesiętny) -> ETRTO mm, wg tabel producentów opon
ETRTO_INCH_W = [(1.00, 25), (1.10, 28), (1.25, 32), (1.35, 35), (1.40, 37), (1.50, 40), (1.60, 42),
                (1.75, 47), (1.90, 50), (1.95, 50), (2.00, 50), (2.10, 54), (2.20, 55), (2.25, 57),
                (2.30, 58), (2.35, 60), (2.40, 62), (2.50, 64), (2.60, 65), (2.80, 70), (3.00, 75)]
# średnica calowa w zapisie dziesiętnym -> BSD
ETRTO_DEC_DIAM = {"29": 622, "28": 622, "27.5": 584, "26": 559, "24": 507, "20": 406, "16": 305, "12": 203, "12.5": 203}
# zapis ułamkowy -> ETRTO (sprawdzone pary z norm/tabel producentów)
ETRTO_FRAC = {
    "28x1 5/8x1 3/8": "37-622", "28x1 5/8x1 1/4": "32-622", "28x1 5/8x1 1/8": "28-622",
    "28x1 3/8": "37-622", "28x1 1/2": "40-635", "27x1 1/4": "32-630", "27x1 1/8": "28-630",
    "26x1 3/8": "37-590", "26x1 1/2": "40-584", "26x1 1/4": "32-597", "24x1 3/8": "37-540",
    "20x1 3/8": "37-451", "20x1 1/8": "28-451", "16x1 3/8": "35-349",
}
# strony ciśnienia dla rozmiarów, które mamy
ETRTO_PRESSURE = {
    (25, 622): "cisnienie-szosa-25c", (28, 622): "cisnienie-szosa-28c", (32, 622): "cisnienie-szosa-32c-road-plus",
    (35, 622): "cisnienie-gravel-35c", (38, 622): "cisnienie-gravel-38c", (40, 622): "cisnienie-gravel-40c",
    (42, 622): "cisnienie-gravel-42c", (45, 622): "cisnienie-gravel-45c", (50, 622): "cisnienie-gravel-50c-monstercross",
    (54, 622): "cisnienie-mtb-29x2-1", (57, 622): "cisnienie-mtb-29x2-25", (61, 622): "cisnienie-mtb-29x2-4",
    (62, 622): "cisnienie-mtb-29x2-4", (54, 584): "cisnienie-mtb-27-5x2-1",
}


def etrto_widget(lang):
    pl = lang == "pl"
    data = {
        "bsd": {str(b): [n, (u if pl else ue)] for b, n, u, ue in ETRTO_BSD},
        "inch": ETRTO_INCH_W, "dec": ETRTO_DEC_DIAM, "frac": ETRTO_FRAC,
        "press": {f"{w}-{b}": (f"/rower/{s}.html" if pl else f"/en/cycling/{CYCLING_EN[s][0]}.html")
                  for (w, b), s in ETRTO_PRESSURE.items() if pl or s in CYCLING_EN},
    }
    L = {
        "pl": dict(
                   b_h2="🔁 Wszystkie oznaczenia dla szerokości", b_d="Średnica koła:", b_w="Szerokość opony:", b_mm="mm", b_in="cale",
                   n_etrto="ETRTO / ISO", n_dec="Cale (dziesiętnie)", n_fr="Francuski", n_frac="Ułamkowy (stary)",
                  h2="🛞 Masz już rozmiar? Rozpoznaj zapis", lab="Wpisz rozmiar z boku opony (dowolny zapis):",
                   ph="np. 40-622, 700x38c, 29x2.25, 26x1 3/8", bad="Nie rozpoznano zapisu. Spróbuj np. 40-622, 700x35c, 27.5x2.1 albo 28x1 5/8x1 3/8.",
                   etrto="ETRTO / ISO", inch="Szerokość w calach", diam="Średnica (nazwy)", use="Typowo", fr="Zapis francuski",
                   same="Pasuje każda opona z tą samą drugą liczbą ETRTO ({b}). Szerokość możesz zmienić w granicach, na które pozwala obręcz i rama.",
                   press="Ciśnienie dla tego rozmiaru →", rim_h2="📏 Jaka szerokość opony do obręczy?",
                   rim_lab="Szerokość wewnętrzna obręczy (mm):", rim_res="Typowy zakres opon: {a}–{b} mm ({ai}–{bi}\")",
                   rim_note="Reguła orientacyjna (ok. 1,4–2,4 × szerokość wewnętrzna). Dokładny zakres podaje producent obręczy – przy obręczach hookless sprawdź też minimalną szerokość opony.",
                   warn559="Uwaga: „26 cali” to kilka różnych obręczy. 26×2.1 (559), 26×1⅜ (590) i 26×1½ (584) nie są zamienne!",
                   warn622="28\", 29\" i 700c to ta sama obręcz 622 – różnią się tylko szerokością opony.",
                   warn584="27,5\", 650b i 26×1½ to ta sama obręcz 584.",
                   dec=","),
        "en": dict(
                   b_h2="🔁 Every size label for a width", b_d="Wheel diameter:", b_w="Tyre width:", b_mm="mm", b_in="inches",
                   n_etrto="ETRTO / ISO", n_dec="Inch (decimal)", n_fr="French", n_frac="Fractional (old)",
                  h2="🛞 Already have a size? Decode it", lab="Enter the size from the tyre sidewall (any format):",
                   ph="e.g. 40-622, 700x38c, 29x2.25, 26x1 3/8", bad="Format not recognised. Try e.g. 40-622, 700x35c, 27.5x2.1 or 28x1 5/8x1 3/8.",
                   etrto="ETRTO / ISO", inch="Width in inches", diam="Diameter (names)", use="Typically", fr="French size",
                   same="Any tyre with the same second ETRTO number ({b}) fits. You can change the width within what the rim and frame allow.",
                   press="Pressure for this size →", rim_h2="📏 Which tyre width for my rim?",
                   rim_lab="Inner rim width (mm):", rim_res="Typical tyre range: {a}–{b} mm ({ai}–{bi}\")",
                   rim_note="Rule of thumb (about 1.4–2.4 × inner width). The exact range comes from the rim maker – on hookless rims also check the minimum tyre width.",
                   warn559="Careful: \"26 inch\" covers several different rims. 26×2.1 (559), 26×1⅜ (590) and 26×1½ (584) are not interchangeable!",
                   warn622="28\", 29\" and 700c are the same 622 rim – only the tyre width differs.",
                   warn584="27.5\", 650b and 26×1½ are the same 584 rim.",
                   dec="."),
    }[lang]
    import json as _json
    js_data = _json.dumps(data, ensure_ascii=False)
    js_L = _json.dumps(L, ensure_ascii=False)
    return f"""
<div class="timer-box" style="text-align:left;">
    <h2 style="margin-top:0;">{L['b_h2']}</h2>
    <label for="bdD">{L['b_d']}</label>
    <select id="bdD" onchange="buildTyre()">{''.join(f'<option value="{b}"{" selected" if b == 622 else ""}>{b} – {n}</option>' for b, n, _u, _ue in ETRTO_BSD)}</select>
    <label for="bdW">{L['b_w']}</label>
    <div style="display:flex; gap:0.5rem; align-items:center; flex-wrap:wrap;">
        <input type="text" inputmode="decimal" id="bdW" value="40" oninput="buildTyre()" style="max-width:8rem; margin:0;">
        <select id="bdU" onchange="buildTyre()" style="max-width:8rem; margin:0;"><option value="mm">{L['b_mm']}</option><option value="in">{L['b_in']}</option></select>
    </div>
    <div class="table-wrap" style="margin-top:0.75rem;"><table id="bdT" aria-live="polite"></table></div>
    <p style="margin:0.25rem 0 0;"><a id="bdPress" href="#" style="display:none; color:var(--accent); font-weight:700;">{L['press']}</a></p>
</div>
<div class="timer-box" style="text-align:left;">
    <h2 style="margin-top:0;">{L['h2']}</h2>
    <label for="tyIn">{L['lab']}</label>
    <input type="text" id="tyIn" value="700x38c" placeholder="{L['ph']}" oninput="calcTyre()" autocomplete="off">
    <div id="tyBad" class="alert-box" style="display:none; margin-top:0.75rem;">{L['bad']}</div>
    <div id="tyRes" class="param-box" style="margin-top:0.75rem;" aria-live="polite">
        <div class="param-item"><div class="label">{L['etrto']}</div><div class="val" id="tyE">38-622</div></div>
        <div class="param-item"><div class="label">{L['inch']}</div><div class="val" id="tyI">1.50"</div></div>
        <div class="param-item"><div class="label">{L['diam']}</div><div class="val" id="tyD" style="font-size:1.1rem;">28" · 29" · 700c</div><div id="tyU" style="font-size:0.85rem; color:var(--muted);"></div></div>
    </div>
    <p id="tyNote" style="font-size:0.9rem; margin-bottom:0.25rem;"></p>
    <p id="tyWarn" style="font-size:0.9rem; font-weight:700; margin:0.25rem 0;"></p>
    <p style="margin:0.25rem 0 0;"><a id="tyPress" href="#" style="display:none; color:var(--accent); font-weight:700;">{L['press']}</a></p>
</div>
<div class="timer-box" style="text-align:left;">
    <h2 style="margin-top:0;">{L['rim_h2']}</h2>
    <label for="rimIn">{L['rim_lab']}</label>
    <input type="text" inputmode="decimal" id="rimIn" value="21" oninput="calcRim()" style="max-width:10rem;">
    <div class="param-box" style="margin-top:0.75rem;" aria-live="polite"><div class="param-item"><div class="val" id="rimRes" style="font-size:1.25rem;"></div></div></div>
    <p style="font-size:0.85rem; margin-bottom:0;">{L['rim_note']}</p>
</div>
<script>
const TY = {js_data};
const TYL = {js_L};
function tyInchFromMm(mm) {{
    let best = null;
    TY.inch.forEach(function (p) {{ if (p[1] === mm && (best === null || Math.abs(p[0] * 25.4 - mm) < Math.abs(best * 25.4 - mm))) best = p[0]; }});
    return best !== null ? best : Math.round(mm / 25.4 * 100) / 100;
}}
function tyMmFromInch(inch) {{
    for (const p of TY.inch) if (Math.abs(p[0] - inch) < 0.001) return p[1];
    return Math.round(inch * 25.4);
}}
function tyParse(raw) {{
    let s = raw.toLowerCase().replace(/[×*]/g, 'x').replace(/,/g, '.').replace(/\\s+/g, ' ').trim();
    s = s.replace(/½/g, ' 1/2').replace(/⅜/g, ' 3/8').replace(/⅛/g, ' 1/8').replace(/¼/g, ' 1/4').replace(/⅝/g, ' 5/8').replace(/¾/g, ' 3/4');
    s = s.replace(/(\\d)\\s+(\\d\\/\\d)/g, '$1 $2').replace(/\\s*x\\s*/g, 'x').replace(/\\s+/g, ' ');
    let m;
    if ((m = s.match(/(\\d{{2,3}})\\s*[-–]\\s*(\\d{{3}})/))) return [+m[1], +m[2]];
    if ((m = s.match(/(\\d{{3}})\\s*[-–]\\s*(\\d{{2,3}})/)) && TY.bsd[m[1]]) return [+m[2], +m[1]];
    const fk = s.replace(/c$/, '').replace(/"/g, '');
    for (const k in TY.frac) if (fk.indexOf(k) === 0) {{ const e = TY.frac[k].split('-'); return [+e[0], +e[1]]; }}
    if ((m = s.match(/(700|650)([abc])x(\\d{{2}})/))) m = [m[0], m[1], m[3], m[2]];
    else m = s.match(/(700|650)x?(\\d{{2}})\\s*([abc])?/);
    if (m) {{
        const letter = m[3] || (m[1] === '700' ? 'c' : 'b');
        const map = {{ '700c': 622, '700b': 635, '700a': 642, '650c': 571, '650b': 584, '650a': 590 }};
        const b = map[m[1] + letter]; if (b) return [+m[2], b];
    }}
    if ((m = s.match(/(\\d{{2}}(?:\\.5)?)"?x(\\d(?:\\.\\d{{1,2}})?)\\b/)) && TY.dec[m[1]]) return [tyMmFromInch(parseFloat(m[2])), TY.dec[m[1]]];
    return null;
}}
function calcTyre() {{
    const r = tyParse(document.getElementById('tyIn').value);
    const bad = document.getElementById('tyBad'), res = document.getElementById('tyRes');
    if (!r || r[0] < 12 || r[0] > 130) {{ bad.style.display = 'block'; res.style.opacity = 0.35; return; }}
    bad.style.display = 'none'; res.style.opacity = 1;
    const w = r[0], b = r[1], info = TY.bsd[String(b)];
    document.getElementById('tyE').textContent = w + '-' + b;
    document.getElementById('tyI').textContent = tyInchFromMm(w).toFixed(2).replace('.', TYL.dec) + '"';
    document.getElementById('tyD').textContent = info ? info[0] : b + ' mm';
    document.getElementById('tyU').textContent = info ? info[1] : '';
    document.getElementById('tyNote').textContent = TYL.same.replace('{{b}}', b);
    let warn = '';
    if (b === 559 || b === 590 || b === 584 && /26/.test(document.getElementById('tyIn').value)) warn = TYL.warn559;
    else if (b === 622) warn = TYL.warn622;
    else if (b === 584) warn = TYL.warn584;
    document.getElementById('tyWarn').textContent = warn;
    const pl = document.getElementById('tyPress'), url = TY.press[w + '-' + b];
    if (url) {{ pl.href = url; pl.style.display = 'inline'; }} else pl.style.display = 'none';
}}
function calcRim() {{
    const v = parseFloat((document.getElementById('rimIn').value || '').replace(',', '.'));
    const el = document.getElementById('rimRes');
    if (!(v >= 10 && v <= 100)) {{ el.textContent = '–'; return; }}
    const a = Math.round(v * 1.4), b = Math.round(v * 2.4);
    el.textContent = TYL.rim_res.replace('{{a}}', a).replace('{{b}}', b)
        .replace('{{ai}}', (a / 25.4).toFixed(2).replace('.', TYL.dec)).replace('{{bi}}', (b / 25.4).toFixed(2).replace('.', TYL.dec));
}}
function buildTyre() {{
    const b = parseInt(document.getElementById('bdD').value, 10);
    const raw = parseFloat((document.getElementById('bdW').value || '').replace(',', '.'));
    const t = document.getElementById('bdT'), pl = document.getElementById('bdPress');
    if (!(raw > 0)) {{ t.innerHTML = ''; pl.style.display = 'none'; return; }}
    const w = document.getElementById('bdU').value === 'in' ? tyMmFromInch(raw) : Math.round(raw);
    const inch = tyInchFromMm(w).toFixed(2), inchL = inch.replace('.', TYL.dec);
    const rows = [[TYL.n_etrto, w + '-' + b]];
    const dec = {{ 622: ['28', '29'], 584: ['27.5'], 559: ['26'], 507: ['24'], 406: ['20'], 305: ['16'], 203: ['12½'] }}[b];
    if (dec) rows.push([TYL.n_dec, dec.map(function (d) {{ return d.replace('.', TYL.dec) + '×' + inchL; }}).join(' · ')]);
    const fr = {{ 622: '700×' + w + 'c', 635: '700×' + w + 'B', 584: '650×' + w + 'b', 571: '650×' + w + 'c', 590: '650×' + w + 'A' }}[b];
    if (fr) rows.push([TYL.n_fr, fr]);
    const fracs = Object.keys(TY.frac).filter(function (k) {{ return TY.frac[k] === w + '-' + b; }});
    if (fracs.length) rows.push([TYL.n_frac, fracs.map(function (k) {{ return k.replace(/x/g, '×'); }}).join(' · ')]);
    const info = TY.bsd[String(b)];
    if (info) rows.push([TYL.use, info[1]]);
    t.innerHTML = '';
    rows.forEach(function (r) {{
        const tr = document.createElement('tr'), a = document.createElement('td'), c = document.createElement('td');
        a.textContent = r[0]; c.textContent = r[1]; c.style.fontWeight = '700'; tr.appendChild(a); tr.appendChild(c); t.appendChild(tr);
    }});
    const url = TY.press[w + '-' + b];
    if (url) {{ pl.href = url; pl.style.display = 'inline'; }} else pl.style.display = 'none';
}}
calcTyre(); calcRim(); buildTyre();
</script>
"""


def etrto_table(lang):
    pl = lang == "pl"
    head = ("<tr><th>ETRTO (BSD)</th><th>Nazwy potoczne</th><th>Zastosowanie</th></tr>" if pl
            else "<tr><th>ETRTO (BSD)</th><th>Common names</th><th>Used on</th></tr>")
    rows = "".join(f"<tr><td><strong>{b}</strong></td><td>{n}</td><td>{u if pl else ue}</td></tr>" for b, n, u, ue in ETRTO_BSD)
    head2 = ("<tr><th>Cale (zapis dziesiętny)</th><th>ETRTO szerokość</th></tr>" if pl
             else "<tr><th>Inches (decimal)</th><th>ETRTO width</th></tr>")
    rows2 = ""
    for i, mm in ETRTO_INCH_W:
        iv = f"{i:.2f}".replace(".", ",") if pl else f"{i:.2f}"
        rows2 += f"<tr><td>{iv}\"</td><td>{mm} mm</td></tr>"
    frac_rows = "".join(f"<tr><td>{k.replace('x', '×')}</td><td>{v}</td></tr>" for k, v in ETRTO_FRAC.items())
    head3 = ("<tr><th>Zapis ułamkowy</th><th>ETRTO</th></tr>" if pl else "<tr><th>Fractional size</th><th>ETRTO</th></tr>")
    t = lambda h, r: f'<div class="table-wrap"><table>{h}{r}</table></div>'
    if pl:
        return (f"<h2>Średnice obręczy: ETRTO i nazwy potoczne</h2>{t(head, rows)}"
                f"<h2>Szerokość opony: cale → milimetry</h2><p>Producenci zaokrąglają: 2.10\" to 54 mm, a nie 53,3 mm. Tabela podaje zapis z boku opony.</p>{t(head2, rows2)}"
                f"<h2>Stary zapis ułamkowy</h2><p>Ułamki i ułamki dziesiętne to <strong>różne rozmiary</strong>: 26×1.50 to 40-559, a 26×1½ to 40-584.</p>{t(head3, frac_rows)}")
    return (f"<h2>Rim diameters: ETRTO and common names</h2>{t(head, rows)}"
            f"<h2>Tyre width: inches → millimetres</h2><p>Makers round: 2.10\" is 54 mm, not 53.3 mm. The chart shows what is printed on the sidewall.</p>{t(head2, rows2)}"
            f"<h2>Old fractional sizes</h2><p>Fractions and decimals are <strong>different sizes</strong>: 26×1.50 is 40-559, but 26×1½ is 40-584.</p>{t(head3, frac_rows)}")


ETRTO_EXPLAIN = {
    "pl": """<h2>Czym jest ETRTO?</h2>
<p><strong>ETRTO</strong> (European Tyre and Rim Technical Organisation) to standard oznaczania opon i obręczy, przyjęty też jako norma <strong>ISO 5775</strong>. Zapis <strong>40-622</strong> oznacza oponę o szerokości <strong>40 mm</strong> na obręcz o średnicy osadzenia stopki <strong>622 mm</strong>. To jedyne oznaczenie, które jest jednoznaczne – druga liczba mówi, czy opona pasuje do obręczy.</p>
<ul>
<li><strong>Zapis calowy</strong> (np. 29×2.25) podaje przybliżoną średnicę zewnętrzną koła i szerokość w calach. Ta sama obręcz 622 nazywa się „28 cali” w trekkingu i „29 cali” w MTB.</li>
<li><strong>Zapis francuski</strong> (np. 700×38c) to historyczna średnica zewnętrzna w mm i litera wariantu (a, b, c). 700c = 622, 650b = 584.</li>
<li>Pierwsza liczba ETRTO (szerokość) może się różnić od rzeczywistej o kilka mm – zależy od szerokości obręczy.</li>
</ul>""",
    "en": """<h2>What is ETRTO?</h2>
<p><strong>ETRTO</strong> (European Tyre and Rim Technical Organisation) is the tyre and rim sizing standard also adopted as <strong>ISO 5775</strong>. <strong>40-622</strong> means a <strong>40 mm</strong> wide tyre for a rim with a <strong>622 mm</strong> bead seat diameter. It is the only unambiguous size – the second number tells you whether a tyre fits the rim.</p>
<ul>
<li><strong>Inch sizes</strong> (e.g. 29×2.25) give an approximate outer diameter and width in inches. The same 622 rim is called "28 inch" on touring bikes and "29 inch" on MTBs.</li>
<li><strong>French sizes</strong> (e.g. 700×38c) are a historical outer diameter in mm plus a variant letter (a, b, c). 700c = 622, 650b = 584.</li>
<li>The first ETRTO number (width) can differ from the real width by a few mm, depending on rim width.</li>
</ul>""",
}

SUBR = Counter(x[5] for x in ROWER_ITEMS)
KUCH_POZ = f"{N_KUCH} {pl_plural(N_KUCH, 'pozycja', 'pozycje', 'pozycji')}"
WARS_POZ = f"{N_WARS} {pl_plural(N_WARS, 'pozycja', 'pozycje', 'pozycji')}"
ROW_POZ = f"{N_ROW} {pl_plural(N_ROW, 'pozycja', 'pozycje', 'pozycji')}"
LIST_BADGE = f"{N_LIST} {pl_plural(N_LIST, 'interaktywna lista', 'interaktywne listy', 'interaktywnych list')}"
ALL_POZ = f"{N_ALL} {pl_plural(N_ALL, 'pozycja', 'pozycje', 'pozycji')}"

# 4b. Wersja angielska (My Toolbelt): treści w content_en.py, powiązania adresów PL <-> EN
import sys
sys.path.insert(0, SCRIPT_DIR)
from content_en import WORKSHOP_EN, CYCLING_EN, CALC_EN, KITCHEN_EN, LISTS_EN

assert set(WORKSHOP_EN) <= {x[0] for x in WARSZTAT_ITEMS}, "content_en: nieznany slug warsztatu"
assert set(CYCLING_EN) <= {x[0] for x in ROWER_ITEMS}, "content_en: nieznany slug rowerowy"
N_WARS_EN = len(WORKSHOP_EN) + len(CALC_EN) + 3
N_ROW_EN = len(CYCLING_EN) + 1  # + ETRTO converter
assert set(KITCHEN_EN) <= {x[0] for x in KUCHNIA_ITEMS}, "content_en: nieznany slug kuchni"
assert set(LISTS_EN) <= {x[0] for x in LISTY_ITEMS}, "content_en: nieznany slug listy"
N_KUCH_EN = len(KITCHEN_EN) + 2
N_LIST_EN = len(LISTS_EN)

def _pair(pl_rel, en_rel):
    ALT_PL2EN[pl_rel] = en_rel
    ALT_EN2PL[en_rel] = pl_rel

_pair("", "en/")
_pair("warsztat/", "en/workshop/")
_pair("rower/", "en/cycling/")
_pair("warsztat/kalkulator-plytek-fugi-kleju.html", "en/workshop/tile-grout-adhesive-calculator.html")
_pair("warsztat/kalkulator-paneli-podlogowych.html", "en/workshop/laminate-flooring-calculator.html")
_pair("warsztat/kalkulator-mieszanki-paliwowej-2t.html", "en/workshop/2-stroke-fuel-mix-calculator.html")
_pair("rower/przelicznik-rozmiaru-opon-etrto.html", "en/cycling/tyre-size-converter-etrto.html")
_pair("kuchnia/", "en/kitchen/")
_pair("kuchnia/przelicznik-piekarnik-airfryer.html", "en/kitchen/oven-to-air-fryer-converter.html")
_pair("kuchnia/przelicznik-miar-kuchennych.html", "en/kitchen/cups-to-grams-converter.html")
_pair("listy/", "en/checklists/")
for _slug, _v in KITCHEN_EN.items():
    _pair(f"kuchnia/{_slug}.html", f"en/kitchen/{_v[0]}.html")
for _slug, _v in LISTS_EN.items():
    _pair(f"listy/{_slug}.html", f"en/checklists/{_v[0]}.html")
for _pl_rel, _v in CALC_EN.items():
    _pair(_pl_rel, _v[0])
for _slug, _v in WORKSHOP_EN.items():
    _pair(f"warsztat/{_slug}.html", f"en/workshop/{_v[0]}.html")
for _slug, _v in CYCLING_EN.items():
    _pair(f"rower/{_slug}.html", f"en/cycling/{_v[0]}.html")

all_urls = [
    f"{DOMAIN}/",
    f"{DOMAIN}/kuchnia/",
    f"{DOMAIN}/warsztat/",
    f"{DOMAIN}/rower/",
    f"{DOMAIN}/listy/"
]

# 6. Generowanie podstron Kuchnia
kuchnia_cards = []
for slug, title, temp, mins, tip in KUCHNIA_ITEMS:
    rel_url = f"kuchnia/{slug}.html"
    all_urls.append(f"{DOMAIN}/{rel_url}")
    kuchnia_cards.append(f'<a href="/{rel_url}" class="card" data-sub="airfryer"><span class="badge">🍳 Airfryer</span><h3>{title}</h3><p class="card-val">🌡️ {temp}°C  |  ⏱️ ~{mins} min</p></a>')
    
    is_meat = any(k in slug for k in ["kurczak", "udka", "skrzydelka", "nuggetsy", "karkowka", "schabowy", "mielone", "stek", "burger", "losos", "dorsz"])
    safety_banner = ""
    if is_meat:
        safety_banner = """<div class="alert-box alert-danger"><strong>🌡️ Bezpieczeństwo żywności:</strong> Podany czas ma charakter wyłącznie orientacyjny i zależy od grubości porcji oraz temperatury początkowej mięsa. Dla drobiu zawsze weryfikuj gotowość termometrem kuchennym w najgrubszym miejscu – bezpieczna temperatura wewnętrzna to <strong>minimum 74°C</strong>.</div>"""

    related_html = related_table(
        [(f"/kuchnia/{x[0]}.html", x[1], f"{x[2]}°C · ~{x[3]} min") for x in KUCHNIA_ITEMS if _is_meat(x[0]) == _is_meat(slug)],
        f"/{rel_url}", "Mięso i ryby w Airfryerze – zestawienie" if _is_meat(slug) else "Warzywa, przekąski i inne – zestawienie", "Produkt", "Temp. · czas")
    body = f"""
    <div class="breadcrumbs"><a href="/">Start</a> » <a href="/kuchnia/">Kuchnia</a> » {title}</div>
    <h1>{title} – Orientacyjny Czas i Temperatura</h1>
    <p>Punkt wyjścia dla frytkownic beztłuszczowych (Airfryer). Dostosuj czas do wielkości porcji i mocy swojego urządzenia.</p>
    {safety_banner}
    <div class="param-box">
        <div class="param-item"><div class="label">Temperatura startowa</div><div class="val">{temp}°C</div></div>
        <div class="param-item"><div class="label">Czas orientacyjny</div><div class="val">~{mins} min</div></div>
    </div>
    <div class="timer-box">
        <div class="wakelock-status" id="wlStatus">ℹ️ Status blokady wygaszania ekranu (Wake Lock): nieaktywna (włączy się po starcie)</div>
        <div class="timer-display" id="timer" aria-live="polite">{mins:02d}:00</div>
        <div>
            <button id="startBtn" onclick="toggleTimer({mins*60})">▶ Start</button>
            <button class="btn-secondary" onclick="resetTimer({mins*60})">↺ Reset</button>
        </div>
    </div>
    <h2>💡 Warunki przygotowania i wskazówki</h2>
    <div class="info-box"><p>{tip}</p></div>
    <h2>Kryteria sprawdzenia gotowości</h2>
    <div class="info-box">
        <ul>
            <li><strong>Ułożenie w koszu:</strong> Czas zakłada pieczenie w pojedynczej warstwie z zachowaniem przepływu gorącego powietrza. Przy pełnym koszu wydłuż czas o 20–30% i przemieszaj zawartość.</li>
            <li><strong>Stan początkowy:</strong> Produkty wyjęte bezpośrednio z głębokiego mrożenia lub bardzo grube kawałki wymagają dłuższego dopiekania w środku.</li>
            <li><strong>Kontrola przed końcem:</strong> Zajrzyj do szuflady na 2–3 minuty przed upływem czasu, a w przypadku mięsa i drobiu użyj termometru szpilkowego.</li>
        </ul>
    </div>
    {related_html}
    <p style="margin-top:1.5rem;"><a href="/kuchnia/" class="btn">← Wróć do pełnej tabeli Airfryer</a></p>
    <script>
    let interval = null, wakeLock = null, timeLeft = {mins*60}, isRunning = false;
    const wlEl = document.getElementById('wlStatus');
    const timerEl = document.getElementById('timer');
    const startBtn = document.getElementById('startBtn');

    async function requestWakeLock() {{
        if (!('wakeLock' in navigator)) {{
            wlEl.textContent = "⚠️ Twoja przeglądarka nie wspiera blokady ekranu (Wake Lock) – ekran może zgasnąć.";
            return;
        }}
        try {{
            wakeLock = await navigator.wakeLock.request('screen');
            wlEl.textContent = "🔒 Blokada wygaszania ekranu (Wake Lock): AKTYWNA";
            wlEl.style.color = "#10b981";
            wakeLock.addEventListener('release', () => {{
                if (isRunning) {{
                    wlEl.textContent = "⚠️ Blokada ekranu została zwolniona (np. przez przełączenie karty).";
                    wlEl.style.color = "#f59e0b";
                }}
            }});
        }} catch (err) {{
            wlEl.textContent = "⚠️ Nie udało się zablokować wygaszania ekranu (" + err.name + ").";
            wlEl.style.color = "#f59e0b";
        }}
    }}

    function releaseWakeLock() {{
        if (wakeLock !== null) {{
            wakeLock.release().catch(() => {{}});
            wakeLock = null;
        }}
        wlEl.textContent = "ℹ️ Blokada wygaszania ekranu: wyłączona";
        wlEl.style.color = "";
    }}

    document.addEventListener('visibilitychange', () => {{
        if (wakeLock !== null && document.visibilityState === 'visible' && isRunning) {{
            requestWakeLock();
        }}
    }});

    function playBeep() {{
        try {{
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            [0, 0.3, 0.6].forEach(delay => {{
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = 'sine';
                osc.frequency.setValueAtTime(880, ctx.currentTime + delay);
                gain.gain.setValueAtTime(0.25, ctx.currentTime + delay);
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.start(ctx.currentTime + delay);
                osc.stop(ctx.currentTime + delay + 0.2);
            }});
        }} catch(e) {{}}
    }}

    function updateDisplay() {{
        const m = String(Math.floor(timeLeft / 60)).padStart(2, '0');
        const s = String(timeLeft % 60).padStart(2, '0');
        timerEl.textContent = m + ":" + s;
    }}

    function toggleTimer(defaultSec) {{
        if (isRunning) {{
            clearInterval(interval);
            isRunning = false;
            startBtn.textContent = "▶ Wznów";
            releaseWakeLock();
            return;
        }}
        if (timeLeft <= 0) timeLeft = defaultSec;
        isRunning = true;
        startBtn.textContent = "⏸ Pauza";
        requestWakeLock();
        interval = setInterval(() => {{
            timeLeft--;
            if (timeLeft <= 0) {{
                clearInterval(interval);
                isRunning = false;
                timerEl.textContent = "KONIEC! 🔔";
                startBtn.textContent = "▶ Start";
                releaseWakeLock();
                playBeep();
                return;
            }}
            updateDisplay();
        }}, 1000);
    }}

    function resetTimer(defaultSec) {{
        clearInterval(interval);
        isRunning = false;
        timeLeft = defaultSec;
        updateDisplay();
        startBtn.textContent = "▶ Start";
        releaseWakeLock();
    }}
    </script>
    """
    save_file(rel_url, wrap_html(title, f"{title}: orientacyjna temperatura ({temp}°C), czas (~{mins} min), warunki bezpieczeństwa i minutnik online.", body, rel_url))


# 6b. Przelicznik piekarnik -> Airfryer (PL i EN, wspólny skrypt)
# Reguła wyjściowa: świeże potrawy -20°C (-25°F) i czas -20–25%; wypieki -25°C (-50°F) i -20%;
# gotowe mrożonki w tej samej temperaturze i ok. -35–50% czasu. Górny limit 200°C (400°F).
def oven_widget(lang):
    if lang == "en":
        L = dict(h2="🔁 Oven to Air Fryer Converter", desc="Enter the temperature and time from an oven recipe or a packet – you'll get a starting point for the air fryer.",
                 unit="Unit:", temp="Oven temperature:", time="Oven time (minutes):", kind="Type of food:",
                 k1="Fresh food: meat, vegetables, potatoes, bakes", k2="Baking: cakes, muffins, cookies", k3="Ready-made frozen food (fries, nuggets, fish fingers)",
                 btn="Convert", r1="Air fryer temperature", r2="Air fryer time", note="Check at", noteb="min, shake or turn halfway through.", noteb_bake="min with a skewer; don\u2019t open the drawer in the first half.",
                 cap="Most air fryers max out at 200°C (400°F) – the result has been capped.", thermo="For meat and poultry, always check the internal temperature with a thermometer.",
                 deg_c="°C", deg_f="°F")
    else:
        L = dict(h2="🔁 Przelicznik: piekarnik → Airfryer", desc="Wpisz temperaturę i czas z przepisu albo opakowania (piekarnik) – dostaniesz punkt wyjścia dla Airfryera.",
                 unit="Jednostka:", temp="Temperatura w piekarniku:", time="Czas w piekarniku (minuty):", kind="Rodzaj potrawy:",
                 k1="Świeże: mięso, warzywa, ziemniaki, zapiekanki", k2="Wypieki: ciasta, muffiny, ciasteczka", k3="Gotowe mrożonki (frytki, nuggetsy, paluszki rybne)",
                 btn="Przelicz", r1="Temperatura w Airfryerze", r2="Czas w Airfryerze", note="Sprawdź po", noteb="min; w połowie przemieszaj lub obróć.", noteb_bake="min patyczkiem; nie otwieraj szuflady w pierwszej połowie pieczenia.",
                 cap="Większość Airfryerów ma maksymalnie 200°C – wynik ograniczono do tej wartości.", thermo="Przy mięsie i drobiu zawsze sprawdź temperaturę w środku termometrem.",
                 deg_c="°C", deg_f="°F")
    unit_row = ""
    if lang == "en":
        unit_row = f"""
        <div>
            <label for="ovUnit">{L['unit']}</label>
            <select id="ovUnit" onchange="ovUnitChange()">
                <option value="C">{L['deg_c']}</option>
                <option value="F">{L['deg_f']}</option>
            </select>
        </div>"""
    return f"""
<div class="timer-box" style="text-align:left;" id="ovenCalcBox">
    <h2 style="margin-top:0;">{L['h2']}</h2>
    <p style="font-size:0.9rem;">{L['desc']}</p>
    <div class="form-row">{unit_row}
        <div>
            <label for="ovTemp">{L['temp']}</label>
            <input type="number" id="ovTemp" value="200" min="50" max="300" step="5" oninput="calcOven()">
        </div>
        <div>
            <label for="ovTime">{L['time']}</label>
            <input type="number" id="ovTime" value="30" min="1" max="300" step="1" oninput="calcOven()">
        </div>
    </div>
    <label for="ovKind">{L['kind']}</label>
    <select id="ovKind" onchange="calcOven()">
        <option value="fresh">{L['k1']}</option>
        <option value="bake">{L['k2']}</option>
        <option value="frozen">{L['k3']}</option>
    </select>
    <button onclick="calcOven()">{L['btn']}</button>
    <div class="param-box" style="margin-top:1rem;" aria-live="polite">
        <div class="param-item"><div class="label">{L['r1']}</div><div class="val" id="ovResT">180°C</div></div>
        <div class="param-item"><div class="label">{L['r2']}</div><div class="val" id="ovResM">~23–24 min</div></div>
    </div>
    <p id="ovNote" style="font-size:0.9rem; margin-bottom:0.25rem;"></p>
    <p id="ovCap" class="alert-box" style="display:none;">{L['cap']}</p>
    <p style="font-size:0.82rem; margin-bottom:0;">{L['thermo']}</p>
</div>
<script>
function ovUnitChange() {{
    const u = document.getElementById('ovUnit');
    const t = document.getElementById('ovTemp');
    const v = parseFloat(t.value) || 0;
    t.value = u.value === 'F' ? Math.round((v * 9 / 5 + 32) / 5) * 5 : Math.round(((v - 32) * 5 / 9) / 5) * 5;
    t.max = u.value === 'F' ? 575 : 300;
    calcOven();
}}
function calcOven() {{
    const uEl = document.getElementById('ovUnit');
    const isF = !!(uEl && uEl.value === 'F');
    const deg = isF ? '°F' : '°C';
    const temp = parseFloat(document.getElementById('ovTemp').value) || 0;
    const mins = parseFloat(document.getElementById('ovTime').value) || 0;
    const kind = document.getElementById('ovKind').value;
    let drop, fLo, fHi;
    if (kind === 'bake') {{ drop = isF ? 50 : 25; fLo = 0.75; fHi = 0.8; }}
    else if (kind === 'frozen') {{ drop = 0; fLo = 0.5; fHi = 0.65; }}
    else {{ drop = isF ? 25 : 20; fLo = 0.75; fHi = 0.8; }}
    const maxT = isF ? 400 : 200, minT = isF ? 175 : 80;
    let t = Math.round((temp - drop) / 5) * 5;
    const capped = t > maxT;
    t = Math.min(maxT, Math.max(minT, t));
    const lo = Math.max(1, Math.round(mins * fLo)), hi = Math.max(1, Math.round(mins * fHi));
    document.getElementById('ovResT').textContent = t + deg;
    document.getElementById('ovResM').textContent = lo === hi ? ('~' + lo + ' min') : ('~' + lo + '–' + hi + ' min');
    document.getElementById('ovNote').textContent = '{L['note']} ' + Math.max(1, lo - 2) + ' ' + (kind === 'bake' ? '{L['noteb_bake']}' : '{L['noteb']}');
    document.getElementById('ovCap').style.display = capped ? 'block' : 'none';
}}
calcOven();
</script>
"""

oven_rel = "kuchnia/przelicznik-piekarnik-airfryer.html"
all_urls.append(f"{DOMAIN}/{oven_rel}")
kuchnia_cards.insert(0, f'<a href="/{oven_rel}" class="card" data-sub="airfryer"><span class="badge">🔁 Przelicznik</span><h3>Przelicznik: piekarnik → Airfryer (temperatura i czas)</h3><p class="card-val">−20°C  |  ok. −20–25% czasu</p></a>')
OVEN_BODY_PL = f"""
<div class="breadcrumbs"><a href="/">Start</a> » <a href="/kuchnia/">Kuchnia</a> » Przelicznik piekarnik → Airfryer</div>
<h1>Przelicznik z piekarnika na Airfryer – temperatura i czas</h1>
<p>Masz przepis albo instrukcję na opakowaniu tylko do piekarnika? Airfryer to mały piekarnik z mocnym termoobiegiem: grzeje intensywniej i szybciej, więc zwykle trzeba obniżyć temperaturę i skrócić czas.</p>
{oven_widget("pl")}
<h2>Zasady przeliczania</h2>
<div class="table-wrap"><table class="rel-table">
<thead><tr><th>Rodzaj potrawy</th><th>Temperatura · czas</th></tr></thead>
<tbody>
<tr><td>Świeże: mięso, warzywa, ziemniaki, zapiekanki</td><td>−20°C · −20–25%</td></tr>
<tr><td>Wypieki: ciasta, muffiny, ciasteczka</td><td>−25°C · −20–25%</td></tr>
<tr><td>Gotowe mrożonki (frytki, nuggetsy, paluszki)</td><td>ta sama · −35–50%</td></tr>
</tbody></table></div>
<h2>Na co uważać</h2>
<div class="info-box">
    <ul>
        <li><strong>To punkt wyjścia:</strong> Airfryery różnią się mocą i wielkością kosza. Przy pierwszym podejściu zajrzyj 2–3 minuty wcześniej.</li>
        <li><strong>Jedna warstwa:</strong> przeliczenie zakłada luźno ułożone jedzenie. Przy pełnym koszu czas się wydłuża – przemieszaj w połowie.</li>
        <li><strong>Przepis na termoobieg:</strong> jeśli temperatura w przepisie jest już podana dla termoobiegu, zacznij od mniejszej obniżki (ok. −10°C).</li>
        <li><strong>Mięso i drób:</strong> gotowość sprawdzaj termometrem – drób min. 74°C, mięso mielone min. 71°C w najgrubszym miejscu.</li>
        <li><strong>Ciasta:</strong> wysokie formy przypalają się z wierzchu, zanim środek się upiecze – przykryj folią w drugiej połowie pieczenia.</li>
    </ul>
</div>
<p style="margin-top:1.5rem;"><a href="/kuchnia/" class="btn">← Wróć do pełnej tabeli Airfryer</a></p>
"""
save_file(oven_rel, wrap_html("Przelicznik piekarnik → Airfryer: temperatura i czas", "Przelicz temperaturę i czas z przepisu na piekarnik na Airfryer: świeże potrawy, wypieki i mrożonki. Zasady, tabela i kalkulator.", OVEN_BODY_PL, oven_rel))


# 6c. Przelicznik miar kuchennych (szklanki/łyżki -> gramy), PL i EN
# Gęstości nasypowe [g/ml] – wartości przybliżone (zależą od sposobu nabierania, ±10%)
MEASURE_ITEMS = [
    # (id, nazwa PL, nazwa EN, gęstość g/ml)
    ("flour", "Mąka pszenna", "Plain / all-purpose flour (scooped)", 0.60),
    ("starch", "Mąka ziemniaczana", "Potato starch", 0.65),
    ("sugar", "Cukier biały", "White granulated sugar", 0.85),
    ("icing", "Cukier puder", "Icing / powdered sugar", 0.56),
    ("cocoa", "Kakao", "Cocoa powder", 0.40),
    ("oats", "Płatki owsiane", "Rolled oats", 0.41),
    ("rice", "Ryż (suchy)", "Rice (uncooked)", 0.85),
    ("semolina", "Kasza manna", "Semolina", 0.70),
    ("salt", "Sól", "Salt", 1.20),
    ("bp", "Proszek do pieczenia", "Baking powder", 0.80),
    ("butter", "Masło", "Butter", 0.91),
    ("oil", "Olej / oliwa", "Oil", 0.92),
    ("honey", "Miód", "Honey", 1.42),
    ("milk", "Mleko", "Milk", 1.03),
    ("water", "Woda", "Water", 1.00),
]

def measure_widget(lang):
    import json as _json
    dens = {i[0]: i[3] for i in MEASURE_ITEMS}
    if lang == "en":
        names = {i[0]: i[2] for i in MEASURE_ITEMS}
        units = [("uscup", "US cup (240 ml)", 240), ("cup", "Metric cup (250 ml)", 250), ("tbsp", "Tablespoon (15 ml)", 15), ("tsp", "Teaspoon (5 ml)", 5), ("ml", "Millilitres (ml)", 1)]
        L = dict(h2="⚖️ Cups and Spoons to Grams Converter", amount="Amount:", unit="Measure:", prod="Ingredient:", res="Weight", hint="Tip: 1/2 = 0.5, 1/3 = 0.33, 1/4 = 0.25.")
    else:
        names = {i[0]: i[1] for i in MEASURE_ITEMS}
        units = [("cup", "Szklanka (250 ml)", 250), ("tbsp", "Łyżka (15 ml)", 15), ("tsp", "Łyżeczka (5 ml)", 5), ("ml", "Mililitry (ml)", 1)]
        L = dict(h2="⚖️ Przelicznik: szklanki i łyżki na gramy", amount="Ilość:", unit="Miara:", prod="Produkt:", res="Waga", hint="Podpowiedź: pół szklanki = 0.5, ćwierć = 0.25.")
    opts_u = "".join(f'<option value="{ml}">{lbl}</option>' for _, lbl, ml in units)
    opts_p = "".join(f'<option value="{i[0]}">{names[i[0]]}</option>' for i in MEASURE_ITEMS)
    oz = "true" if lang == "en" else "false"
    dec = "'.'" if lang == "en" else "','"
    return f"""
<div class="timer-box" style="text-align:left;" id="measureBox">
    <h2 style="margin-top:0;">{L['h2']}</h2>
    <div class="form-row">
        <div>
            <label for="msAmount">{L['amount']}</label>
            <input type="text" inputmode="decimal" id="msAmount" value="1" oninput="calcMeasure()">
        </div>
        <div>
            <label for="msUnit">{L['unit']}</label>
            <select id="msUnit" onchange="calcMeasure()">{opts_u}</select>
        </div>
    </div>
    <label for="msProd">{L['prod']}</label>
    <select id="msProd" onchange="calcMeasure()">{opts_p}</select>
    <div class="param-box" style="margin-top:0.5rem;" aria-live="polite">
        <div class="param-item"><div class="label">{L['res']}</div><div class="val" id="msRes">150 g</div></div>
    </div>
    <p style="font-size:0.82rem; margin-bottom:0;">{L['hint']}</p>
</div>
<script>
const MS_DENS = {_json.dumps(dens)};
function calcMeasure() {{
    const raw = (document.getElementById('msAmount').value || '').replace(',', '.');
    const amount = parseFloat(raw) || 0;
    const ml = parseFloat(document.getElementById('msUnit').value) || 0;
    const d = MS_DENS[document.getElementById('msProd').value] || 1;
    const g = amount * ml * d;
    let txt = String(g >= 100 ? Math.round(g) : Math.round(g * 10) / 10).replace('.', {dec}) + ' g';
    if ({oz}) txt += ' (' + (g / 28.35).toFixed(1) + ' oz)';
    document.getElementById('msRes').textContent = txt;
}}
calcMeasure();
</script>
"""

def measure_table(lang):
    if lang == "en":
        head = "<tr><th>Ingredient</th><th>US cup 240 ml</th><th>Tbsp 15 ml</th><th>Tsp 5 ml</th></tr>"
        rows = "".join(f"<tr><td>{i[2]}</td><td>{round(240 * i[3])} g</td><td>{round(15 * i[3])} g</td><td>{round(5 * i[3], 1):g} g</td></tr>" for i in MEASURE_ITEMS)
    else:
        head = "<tr><th>Produkt</th><th>Szklanka 250 ml</th><th>Łyżka 15 ml</th><th>Łyżeczka 5 ml</th></tr>"
        rows = "".join(f"<tr><td>{i[1]}</td><td>{round(250 * i[3])} g</td><td>{round(15 * i[3])} g</td><td>{str(round(5 * i[3], 1)).rstrip('0').rstrip('.').replace('.', ',')} g</td></tr>" for i in MEASURE_ITEMS)
    return f'<div class="table-wrap"><table class="rel-table measure-table"><thead>{head}</thead><tbody>{rows}</tbody></table></div>'

measure_rel = "kuchnia/przelicznik-miar-kuchennych.html"
all_urls.append(f"{DOMAIN}/{measure_rel}")
kuchnia_cards.insert(1, f'<a href="/{measure_rel}" class="card" data-sub="airfryer"><span class="badge">⚖️ Przelicznik</span><h3>Przelicznik miar kuchennych: szklanki i łyżki na gramy</h3><p class="card-val">Szklanka mąki ≈ 150 g  |  cukru ≈ 212 g</p></a>')
MEASURE_BODY_PL = f"""
<div class="breadcrumbs"><a href="/">Start</a> » <a href="/kuchnia/">Kuchnia</a> » Przelicznik miar kuchennych</div>
<h1>Przelicznik miar kuchennych – ile gramów w szklance i łyżce?</h1>
<p>Szklanka w polskich przepisach to 250 ml, łyżka 15 ml, a łyżeczka 5 ml. Ile to gramów, zależy od produktu: szklanka mąki waży dużo mniej niż szklanka cukru czy miodu.</p>
{measure_widget("pl")}
<h2>Tabela: szklanka, łyżka, łyżeczka w gramach</h2>
{measure_table("pl")}
<h2>Na co uważać</h2>
<div class="info-box">
    <ul>
        <li><strong>To wartości przybliżone (±10%):</strong> mąka nabierana prosto z worka i ubijana waży więcej niż przesiana i nasypywana łyżką. Przy wypiekach najdokładniej jest ważyć.</li>
        <li><strong>Miary równe, bez czubka:</strong> tabela zakłada szklankę i łyżkę wypełnione do pełna i wyrównane nożem. Łyżka „z czubkiem” to nawet o 30–50% więcej.</li>
        <li><strong>Szklanka w starych przepisach:</strong> niektóre źródła przyjmują 200 lub 225 ml – jeśli przepis wychodzi „za suchy” albo „za rzadki”, to częsta przyczyna.</li>
        <li><strong>Przepisy amerykańskie:</strong> „cup” to ok. 240 ml, czyli trochę mniej niż polska szklanka.</li>
    </ul>
</div>
<p style="margin-top:1.5rem;"><a href="/kuchnia/" class="btn">← Wróć do działu Kuchnia</a></p>
"""
save_file(measure_rel, wrap_html("Przelicznik miar kuchennych: ile gramów w szklance i łyżce", "Ile gramów ma szklanka mąki, cukru, ryżu czy mleka? Przelicznik szklanek, łyżek i łyżeczek na gramy z tabelą dla popularnych produktów.", MEASURE_BODY_PL, measure_rel))

# 7. Generowanie podstron Warsztat + 2 nowe dedykowane podstrony kalkulatorów (Farba i Zaprawa/Beton)
warsztat_cards = []

paint_rel = "warsztat/kalkulator-farby.html"
all_urls.append(f"{DOMAIN}/{paint_rel}")
warsztat_cards.append(f'<a href="/{paint_rel}" class="card" data-sub="przeliczniki"><span class="badge">🎨 Remont i Budowa</span><h3>Kalkulator Farby na m² (Ile litrów na pokój / ściany?)</h3><p class="card-val">Odlicza okna/drzwi  |  +10% zapasu</p></a>')
paint_page_body = f"""
<div class="breadcrumbs"><a href="/">Start</a> » <a href="/warsztat/">Warsztat</a> » Kalkulator Farby</div>
<h1>Kalkulator Farby na m² – Ile litrów farby potrzebujesz na pokój?</h1>
{PAINT_HTML}{CALC_JS}
<p style="margin-top:1.5rem;"><a href="/warsztat/" class="btn">← Wróć do wszystkich tabel warsztatowych</a></p>
"""
save_file(paint_rel, wrap_html("Kalkulator Farby na m² – Ile litrów na pokój i ściany?", "Szybki kalkulator zużycia farby na m² z odliczeniem drzwi i okien oraz 10% zapasem.", paint_page_body, paint_rel))

mortar_rel = "warsztat/proporcje-zaprawy-i-betonu.html"
all_urls.append(f"{DOMAIN}/{mortar_rel}")
warsztat_cards.append(f'<a href="/{mortar_rel}" class="card" data-sub="przeliczniki"><span class="badge">🧱 Remont i Budowa</span><h3>Proporcje Zaprawy i Betonu (Przelicznik na wiadra 10L i worki)</h3><p class="card-val">Beton 1:2:3  |  Zaprawa 1:1:6 i 1:3</p></a>')
mortar_page_body = f"""
<div class="breadcrumbs"><a href="/">Start</a> » <a href="/warsztat/">Warsztat</a> » Proporcje Zaprawy i Betonu</div>
<h1>Proporcje Zaprawy Murarskiej i Betonu – Przelicznik na wiadra 10L</h1>
{MORTAR_HTML}{CALC_JS}
<p style="margin-top:1.5rem;"><a href="/warsztat/" class="btn">← Wróć do wszystkich tabel warsztatowych</a></p>
"""
save_file(mortar_rel, wrap_html("Proporcje Zaprawy i Betonu na Wiadra 10L i Worki 25kg", "Praktyczny kalkulator i tabela proporcji betonu (1:2:3) oraz zaprawy murarskiej (1:1:6, 1:3) przeliczona na wiadra budowlane.", mortar_page_body, mortar_rel))


# 7b. Kalkulatory remontowe: płytki (fuga, klej, paczki) i panele podłogowe – PL i EN
# Fuga: kg/m² = (A+B)/(A·B) · C · D · 1,6 (A,B wymiary płytki mm, C grubość mm, D szerokość spoiny mm)
# Klej: wg kart technicznych (np. Ceresit CM 11): bok ≤10 cm 2,0 · ≤15 cm 2,7 · ≤25 cm 3,4 · ≤33 cm 4,2 kg/m²,
#       większe formaty 4,5–6 kg/m² (paca 10–12 mm, często podwójne smarowanie)
# Zapas płytek (Murator): prosto 10/5/3 % (≤10 / 10–50 / >50 m²), karo 15/10/7 %, jodełka 15 %
# Zapas paneli: prosto 5 %, po skosie 10 %, jodełka 15 %; dylatacja 8–15 mm
RENO_TXT = {
    "pl": dict(
        t_h2="🧱 Kalkulator płytek: ile płytek, fugi i kleju?", area="Powierzchnia do wyłożenia (m²):", tl="Długość płytki (cm):", tw="Szerokość płytki (cm):",
        tt="Grubość płytki (mm):", tj="Szerokość fugi (mm):", lay="Sposób układania:", l1="Prosto", l2="Po skosie (karo)", l3="Jodełka",
        box="Płytek w paczce (m², z etykiety):", btn="Oblicz",
        r_tiles="Płytki do kupienia", r_box="Paczki", r_grout="Fuga", r_glue="Klej", pcs="szt.", pk="op.", pk2="op.", bag="worki 25 kg",
        t_note="Zapas na docinki:", trowel="Paca zębata ok.", dbl="+ podwójne smarowanie",
        p_h2="🪵 Kalkulator paneli podłogowych", rl="Długość pokoju (m):", rw="Szerokość pokoju (m):", pp="Paneli w paczce (m², z etykiety):",
        doors="Liczba drzwi (odejmuje ok. 0,9 m listwy):", sk="Długość listwy przypodłogowej (m):",
        r_area="Powierzchnia podłogi", r_pk="Paczki paneli", r_under="Podkład", r_sk="Listwy przypodłogowe", p_note="Zapas:", gap="Zostaw szczelinę dylatacyjną 8–15 mm przy ścianach."),
    "en": dict(
        t_h2="🧱 Tile Calculator: how many tiles, how much grout and adhesive?", area="Area to tile (m²):", tl="Tile length (cm):", tw="Tile width (cm):",
        tt="Tile thickness (mm):", tj="Grout joint width (mm):", lay="Layout:", l1="Straight", l2="Diagonal", l3="Herringbone",
        box="Tiles per box (m², from the label):", btn="Calculate",
        r_tiles="Tiles to buy", r_box="Boxes", r_grout="Grout", r_glue="Tile adhesive", pcs="pcs", pk="boxes", pk2="packs", bag="25 kg bags",
        t_note="Allowance for cuts:", trowel="Notched trowel approx.", dbl="+ back-buttering",
        p_h2="🪵 Laminate / Vinyl Flooring Calculator", rl="Room length (m):", rw="Room width (m):", pp="Flooring per pack (m², from the label):",
        doors="Number of doors (subtracts about 0.9 m of skirting):", sk="Skirting board length (m):",
        r_area="Floor area", r_pk="Packs of flooring", r_under="Underlay", r_sk="Skirting boards", p_note="Allowance:", gap="Leave an 8–15 mm expansion gap at the walls."),
}

def tiles_widget(lang):
    L = RENO_TXT[lang]
    return f"""
<div class="timer-box" style="text-align:left;" id="tileBox">
    <h2 style="margin-top:0;">{L['t_h2']}</h2>
    <div class="form-row">
        <div><label for="tA">{L['area']}</label><input type="text" inputmode="decimal" id="tA" value="12" oninput="calcTiles()"></div>
        <div><label for="tLay">{L['lay']}</label><select id="tLay" onchange="calcTiles()"><option value="s">{L['l1']}</option><option value="d">{L['l2']}</option><option value="h">{L['l3']}</option></select></div>
    </div>
    <div class="form-row">
        <div><label for="tL">{L['tl']}</label><input type="text" inputmode="decimal" id="tL" value="60" oninput="calcTiles()"></div>
        <div><label for="tW">{L['tw']}</label><input type="text" inputmode="decimal" id="tW" value="60" oninput="calcTiles()"></div>
    </div>
    <div class="form-row">
        <div><label for="tT">{L['tt']}</label><input type="text" inputmode="decimal" id="tT" value="9" oninput="calcTiles()"></div>
        <div><label for="tJ">{L['tj']}</label><input type="text" inputmode="decimal" id="tJ" value="2" oninput="calcTiles()"></div>
        <div><label for="tBox">{L['box']}</label><input type="text" inputmode="decimal" id="tBox" value="1.44" oninput="calcTiles()"></div>
    </div>
    <button onclick="calcTiles()">{L['btn']}</button>
    <div class="param-box" style="margin-top:1rem;" aria-live="polite">
        <div class="param-item"><div class="label">{L['r_tiles']}</div><div class="val" id="tRTiles">–</div></div>
        <div class="param-item"><div class="label">{L['r_box']}</div><div class="val" id="tRBox">–</div></div>
        <div class="param-item"><div class="label">{L['r_grout']}</div><div class="val" id="tRGrout">–</div></div>
        <div class="param-item"><div class="label">{L['r_glue']}</div><div class="val" id="tRGlue">–</div></div>
    </div>
    <p id="tNote" style="font-size:0.9rem; margin-bottom:0;"></p>
</div>
<script>
function _n(id) {{ return parseFloat((document.getElementById(id).value || '').replace(',', '.')) || 0; }}
function _f(x, d) {{ return (Math.round(x * Math.pow(10, d)) / Math.pow(10, d)).toString().replace('.', {"','" if lang == "pl" else "'.'"}); }}
function calcTiles() {{
    const area = _n('tA'), L = _n('tL') * 10, W = _n('tW') * 10, T = _n('tT') || 9, J = _n('tJ'), box = _n('tBox');
    const lay = document.getElementById('tLay').value;
    if (!area || !L || !W) return;
    let waste;
    if (lay === 'h') waste = 15;
    else if (lay === 'd') waste = area <= 10 ? 15 : (area <= 50 ? 10 : 7);
    else waste = area <= 10 ? 10 : (area <= 50 ? 5 : 3);
    const areaW = area * (1 + waste / 100);
    const tileM2 = ((L + J) * (W + J)) / 1e6;
    const pcs = Math.ceil(areaW / tileM2);
    const boxes = box > 0 ? Math.ceil(areaW / box) : 0;
    const groutKg = (L + W) / (L * W) * T * J * 1.6 * area * 1.1;
    const side = Math.max(L, W) / 10;
    let glue, trowel, dbl = false;
    if (side <= 10) {{ glue = 2.0; trowel = '4 mm'; }}
    else if (side <= 15) {{ glue = 2.7; trowel = '6 mm'; }}
    else if (side <= 25) {{ glue = 3.4; trowel = '8 mm'; }}
    else if (side <= 33.4) {{ glue = 4.2; trowel = '10 mm'; }}
    else if (side <= 60) {{ glue = 5.0; trowel = '10–12 mm'; }}
    else {{ glue = 6.0; trowel = '12 mm'; dbl = true; }}
    const glueKg = glue * area;
    document.getElementById('tRTiles').textContent = pcs + ' {L['pcs']}';
    document.getElementById('tRBox').textContent = boxes ? (boxes + ' {L['pk']}') : '–';
    document.getElementById('tRGrout').textContent = '~' + _f(groutKg, 1) + ' kg';
    document.getElementById('tRGlue').textContent = '~' + Math.ceil(glueKg) + ' kg (' + Math.ceil(glueKg / 25) + ' × 25 kg)';
    document.getElementById('tNote').textContent = '{L['t_note']} ' + waste + '% (' + _f(areaW, 2) + ' m²). {L['trowel']} ' + trowel + (dbl ? ' {L['dbl']}' : '') + '.';
}}
calcTiles();
</script>
"""

def floor_widget(lang):
    L = RENO_TXT[lang]
    return f"""
<div class="timer-box" style="text-align:left;" id="floorBox">
    <h2 style="margin-top:0;">{L['p_h2']}</h2>
    <div class="form-row">
        <div><label for="fL">{L['rl']}</label><input type="text" inputmode="decimal" id="fL" value="4.5" oninput="calcFloor()"></div>
        <div><label for="fW">{L['rw']}</label><input type="text" inputmode="decimal" id="fW" value="3.6" oninput="calcFloor()"></div>
    </div>
    <div class="form-row">
        <div><label for="fLay">{L['lay']}</label><select id="fLay" onchange="calcFloor()"><option value="5">{L['l1']}</option><option value="10">{L['l2']}</option><option value="15">{L['l3']}</option></select></div>
        <div><label for="fPk">{L['pp']}</label><input type="text" inputmode="decimal" id="fPk" value="2.13" oninput="calcFloor()"></div>
    </div>
    <div class="form-row">
        <div><label for="fD">{L['doors']}</label><input type="text" inputmode="decimal" id="fD" value="1" oninput="calcFloor()"></div>
        <div><label for="fSk">{L['sk']}</label><input type="text" inputmode="decimal" id="fSk" value="2.5" oninput="calcFloor()"></div>
    </div>
    <button onclick="calcFloor()">{L['btn']}</button>
    <div class="param-box" style="margin-top:1rem;" aria-live="polite">
        <div class="param-item"><div class="label">{L['r_area']}</div><div class="val" id="fRArea">–</div></div>
        <div class="param-item"><div class="label">{L['r_pk']}</div><div class="val" id="fRPk">–</div></div>
        <div class="param-item"><div class="label">{L['r_under']}</div><div class="val" id="fRUnder">–</div></div>
        <div class="param-item"><div class="label">{L['r_sk']}</div><div class="val" id="fRSk">–</div></div>
    </div>
    <p id="fNote" style="font-size:0.9rem; margin-bottom:0;"></p>
</div>
<script>
function _fn(id) {{ return parseFloat((document.getElementById(id).value || '').replace(',', '.')) || 0; }}
function _ff(x, d) {{ return (Math.round(x * Math.pow(10, d)) / Math.pow(10, d)).toString().replace('.', {"','" if lang == "pl" else "'.'"}); }}
function calcFloor() {{
    const l = _fn('fL'), w = _fn('fW'), pk = _fn('fPk'), doors = _fn('fD'), sk = _fn('fSk') || 2.5;
    const waste = parseFloat(document.getElementById('fLay').value) || 5;
    if (!l || !w) return;
    const area = l * w, areaW = area * (1 + waste / 100);
    const packs = pk > 0 ? Math.ceil(areaW / pk) : 0;
    const under = Math.ceil(area * 1.05);
    const perim = Math.max(0, 2 * (l + w) - doors * 0.9);
    const skN = Math.ceil(perim / sk) + 1;
    document.getElementById('fRArea').textContent = _ff(area, 2) + ' m²';
    document.getElementById('fRPk').textContent = packs ? (packs + ' {L['pk2']}') : '–';
    document.getElementById('fRUnder').textContent = under + ' m²';
    document.getElementById('fRSk').textContent = skN + ' × ' + _ff(sk, 2) + ' m';
    document.getElementById('fNote').textContent = '{L['p_note']} ' + waste + '% (' + _ff(areaW, 2) + ' m²). {L['gap']}';
}}
calcFloor();
</script>
"""

TILES_TIPS = {
    "pl": """
<h2>Jak liczy kalkulator</h2>
<div class="info-box">
    <ul>
        <li><strong>Zapas płytek:</strong> przy układaniu prosto 10% (do 10 m²), 5% (10–50 m²) lub 3% (powyżej 50 m²); po skosie (karo) 15/10/7%; jodełka 15%. Przy dużych formatach (60×120 cm i większych) lepiej rozplanować układ i policzyć płytki co do sztuki.</li>
        <li><strong>Fuga:</strong> wzór producentów (A+B)/(A·B) × grubość płytki × szerokość spoiny × 1,6 kg/dm³, plus 10% na straty. Zawsze porównaj z tabelą na opakowaniu swojej fugi.</li>
        <li><strong>Klej:</strong> orientacyjne zużycie wg kart technicznych klejów cienkowarstwowych przy równym podłożu – na nierównym będzie więcej. Przy dużych płytkach stosuje się podwójne smarowanie (klej na podłożu i na płytce).</li>
        <li><strong>Zostaw kilka płytek</strong> z tej samej partii na przyszłe naprawy – kolejna dostawa może mieć inny odcień.</li>
    </ul>
</div>""",
    "en": """
<h2>How the calculator works</h2>
<div class="info-box">
    <ul>
        <li><strong>Tile allowance:</strong> straight layout 10% (up to 10 m²), 5% (10–50 m²) or 3% (over 50 m²); diagonal 15/10/7%; herringbone 15%. For large formats (60×120 cm and up) it's better to plan the layout and count tiles one by one.</li>
        <li><strong>Grout:</strong> the manufacturers' formula (A+B)/(A·B) × tile thickness × joint width × 1.6 kg/dm³, plus 10% for waste. Always compare with the chart on your grout packaging.</li>
        <li><strong>Adhesive:</strong> approximate consumption from thin-bed adhesive data sheets on a flat substrate – an uneven floor needs more. Large tiles are usually back-buttered (adhesive on the floor and on the tile).</li>
        <li><strong>Keep a few spare tiles</strong> from the same batch for future repairs – a later delivery may differ in shade.</li>
    </ul>
</div>""",
}
FLOOR_TIPS = {
    "pl": """
<h2>Jak liczy kalkulator</h2>
<div class="info-box">
    <ul>
        <li><strong>Zapas paneli:</strong> 5% przy układaniu prosto, 10% po skosie, 15% w jodełkę (przy nieregularnych pokojach jeszcze więcej).</li>
        <li><strong>Podkład:</strong> powierzchnia podłogi + 5% na zakłady. Nie kupuj go, jeśli panele mają podkład zintegrowany.</li>
        <li><strong>Listwy:</strong> obwód pokoju minus ok. 0,9 m na każde drzwi, plus jedna listwa zapasu na docinki w narożnikach.</li>
        <li><strong>Szczelina dylatacyjna</strong> 8–15 mm przy ścianach, rurach i progach – podłoga pływająca musi mieć miejsce na pracę.</li>
        <li><strong>Pokój w kształcie litery L:</strong> policz go jako dwa prostokąty i dodaj wyniki.</li>
    </ul>
</div>""",
    "en": """
<h2>How the calculator works</h2>
<div class="info-box">
    <ul>
        <li><strong>Flooring allowance:</strong> 5% for a straight layout, 10% diagonal, 15% herringbone (more for irregular rooms).</li>
        <li><strong>Underlay:</strong> floor area + 5% for overlaps. Skip it if your flooring has a built-in underlay.</li>
        <li><strong>Skirting:</strong> room perimeter minus about 0.9 m per door, plus one spare board for corner cuts.</li>
        <li><strong>Expansion gap</strong> of 8–15 mm at walls, pipes and thresholds – a floating floor needs room to move.</li>
        <li><strong>L-shaped room:</strong> calculate it as two rectangles and add the results.</li>
    </ul>
</div>""",
}

tiles_rel = "warsztat/kalkulator-plytek-fugi-kleju.html"
floor_rel = "warsztat/kalkulator-paneli-podlogowych.html"
for _rel in (tiles_rel, floor_rel):
    all_urls.append(f"{DOMAIN}/{_rel}")
warsztat_cards.append(f'<a href="/{tiles_rel}" class="card" data-sub="przeliczniki"><span class="badge">🧱 Remont i Budowa</span><h3>Kalkulator płytek: ile płytek, fugi i kleju?</h3><p class="card-val">Paczki z zapasem  |  fuga i klej w kg</p></a>')
warsztat_cards.append(f'<a href="/{floor_rel}" class="card" data-sub="przeliczniki"><span class="badge">🪵 Remont i Budowa</span><h3>Kalkulator paneli podłogowych: paczki, podkład, listwy</h3><p class="card-val">Zapas 5–15%  |  listwy przypodłogowe</p></a>')
save_file(tiles_rel, wrap_html("Kalkulator płytek: ile płytek, fugi i kleju kupić?", "Oblicz, ile płytek, paczek, fugi i kleju potrzebujesz na podłogę lub ścianę – z zapasem na docinki zależnym od sposobu układania.", f"""
<div class="breadcrumbs"><a href="/">Start</a> » <a href="/warsztat/">Warsztat</a> » Kalkulator płytek</div>
<h1>Kalkulator płytek – ile płytek, fugi i kleju kupić?</h1>
<p>Podaj powierzchnię i wymiary płytki, a kalkulator policzy płytki z zapasem na docinki, liczbę paczek oraz orientacyjną ilość fugi i kleju.</p>
{tiles_widget("pl")}
{TILES_TIPS["pl"]}
<p style="margin-top:1.5rem;"><a href="/{floor_rel}" class="btn btn-secondary">🪵 Kalkulator paneli podłogowych</a> <a href="/warsztat/" class="btn">← Wróć do wszystkich tabel warsztatowych</a></p>
""", tiles_rel))
save_file(floor_rel, wrap_html("Kalkulator paneli podłogowych: ile paczek, podkładu i listew?", "Oblicz, ile paczek paneli, podkładu i listew przypodłogowych kupić do pokoju – z zapasem dla układania prosto, po skosie i w jodełkę.", f"""
<div class="breadcrumbs"><a href="/">Start</a> » <a href="/warsztat/">Warsztat</a> » Kalkulator paneli</div>
<h1>Kalkulator paneli podłogowych – paczki, podkład i listwy</h1>
<p>Podaj wymiary pokoju i ile metrów kwadratowych jest w paczce paneli – kalkulator policzy paczki z zapasem, podkład i listwy przypodłogowe.</p>
{floor_widget("pl")}
{FLOOR_TIPS["pl"]}
<p style="margin-top:1.5rem;"><a href="/{tiles_rel}" class="btn btn-secondary">🧱 Kalkulator płytek</a> <a href="/warsztat/" class="btn">← Wróć do wszystkich tabel warsztatowych</a></p>
""", floor_rel))


# 7c. Kalkulator mieszanki paliwowej 2T (PL i EN)
FUEL_RATIOS = [25, 32, 40, 50, 100]
FUEL_LITRES = [1, 2, 3, 5, 10, 20]

def fuel_table(lang):
    head = "<tr><th>" + ("Benzyna" if lang == "pl" else "Petrol") + "</th>" + "".join(f"<th>1:{r}</th>" for r in FUEL_RATIOS) + "</tr>"
    rows = "".join("<tr><td>" + f"{l} l" + "</td>" + "".join(f"<td>{round(l * 1000 / r):g} ml</td>" for r in FUEL_RATIOS) + "</tr>" for l in FUEL_LITRES)
    return f'<div class="table-wrap"><table class="rel-table fuel-table"><thead>{head}</thead><tbody>{rows}</tbody></table></div>'

def fuel_widget(lang, hl=None):
    """Wpisz ilość benzyny -> olej dla każdej proporcji naraz. hl = proporcja wyróżniona (np. 40)."""
    if lang == "en":
        L = dict(h2="⛽ How much 2-stroke oil?", litres="How much petrol do you have? (litres)", per="per 1 litre:",
                 note="Check the ratio in your engine manual or on the fuel cap.", lab="{r}:1")
    else:
        L = dict(h2="⛽ Ile oleju 2T wlać?", litres="Ile masz benzyny? (litry)", per="na 1 litr:",
                 note="Proporcję sprawdź w instrukcji silnika lub na korku zbiornika.", lab="1:{r}")
    sep = "','" if lang == "pl" else "'.'"
    items = ""
    for r in FUEL_RATIOS:
        mark = hl == r
        style = ' style="border:2px solid var(--accent); border-radius:10px; padding:0.4rem;"' if mark else ""
        pct = f"{100 / r:.3g}"
        if lang == "pl":
            pct = pct.replace(".", ",")
        items += (f'<div class="param-item"{style}><div class="label">{L["lab"].format(r=r)}'
                  f' ({pct}%)</div><div class="val" data-r="{r}">{5000 / r:g} ml</div>'
                  f'<div data-per="{r}" style="margin-top:0.2rem; font-size:0.8rem; color:var(--muted);"></div></div>')
    return f"""
<div class="timer-box" style="text-align:left;" id="fuelBox">
    <h2 style="margin-top:0;">{L['h2']}</h2>
    <label for="fuL">{L['litres']}</label>
    <input type="text" inputmode="decimal" id="fuL" value="5" oninput="calcFuel()" style="max-width:12rem;">
    <div class="param-box" style="margin-top:0.75rem; grid-template-columns:repeat(auto-fill, minmax(130px, 1fr));" aria-live="polite">{items}</div>
    <p style="font-size:0.9rem; margin-bottom:0;">{L['note']}</p>
</div>
<script>
function calcFuel() {{
    const l = parseFloat((document.getElementById('fuL').value || '').replace(',', '.')) || 0;
    const f = (x) => (Math.round(x * 10) / 10).toString().replace('.', {sep});
    document.querySelectorAll('#fuelBox [data-r]').forEach(function (el) {{
        const r = parseFloat(el.getAttribute('data-r'));
        el.textContent = f(l * 1000 / r) + ' ml';
        document.querySelector('#fuelBox [data-per="' + r + '"]').textContent = '{L['per']} ' + f(1000 / r) + ' ml';
    }});
}}
calcFuel();
</script>
"""

FUEL_TIPS = {
    "pl": """
<h2>Którą proporcję wybrać?</h2>
<div class="info-box">
    <ul>
        <li><strong>Zawsze decyduje instrukcja silnika</strong> – proporcja jest zwykle podana w instrukcji i na korku zbiornika.</li>
        <li><strong>1:50 (2%)</strong> – najczęściej nowoczesne pilarki, kosy i dmuchawy na markowym oleju syntetycznym lub półsyntetycznym.</li>
        <li><strong>1:40 (2,5%)</strong> – część urządzeń, docieranie silnika lub praca w upale, jeśli producent to dopuszcza.</li>
        <li><strong>1:25 (4%)</strong> – starsze konstrukcje i część tańszych kos oraz pilarek.</li>
        <li><strong>Mieszaj w kanistrze, nie w zbiorniku:</strong> najpierw olej, potem benzyna, i wstrząśnij. Mieszanka traci właściwości po kilku tygodniach – nie rób jej na zapas.</li>
    </ul>
</div>""",
    "en": """
<h2>Which ratio should you use?</h2>
<div class="info-box">
    <ul>
        <li><strong>Your engine manual always decides</strong> – the ratio is usually in the manual and on the fuel cap.</li>
        <li><strong>50:1 (2%)</strong> – most modern chainsaws, trimmers and blowers with quality synthetic or semi-synthetic oil.</li>
        <li><strong>40:1 (2.5%)</strong> – some machines, engine break-in or hard work in hot weather, if the manufacturer allows it.</li>
        <li><strong>25:1 (4%)</strong> – older designs and some budget trimmers and chainsaws.</li>
        <li><strong>Mix in a can, not in the tank:</strong> oil first, then petrol, and shake. Mixed fuel goes stale after a few weeks – don't make it far in advance.</li>
    </ul>
</div>""",
}

fuel_rel = "warsztat/kalkulator-mieszanki-paliwowej-2t.html"
all_urls.append(f"{DOMAIN}/{fuel_rel}")
warsztat_cards.append(f'<a href="/{fuel_rel}" class="card" data-sub="przeliczniki"><span class="badge">⛽ Przeliczniki</span><h3>Kalkulator mieszanki paliwowej 2T: ile oleju na litr benzyny?</h3><p class="card-val">1:25, 1:32, 1:40, 1:50, 1:100  |  tabela 1–20 l</p></a>')
save_file(fuel_rel, wrap_html("Ile oleju na 5 l benzyny? Kalkulator mieszanki 2T 1:25, 1:40, 1:50", "Ile oleju 2T dodać do benzyny? Kalkulator mieszanki 1:25, 1:32, 1:40, 1:50 i 1:100 oraz tabela dla 1–20 litrów (np. 1:50 = 100 ml na 5 l).", f"""
<div class="breadcrumbs"><a href="/">Start</a> » <a href="/warsztat/">Warsztat</a> » Kalkulator mieszanki 2T</div>
<h1>Kalkulator mieszanki paliwowej 2T – ile oleju na litr benzyny?</h1>
<p>Na 5 litrów benzyny: przy 1:50 dodajesz 100 ml oleju 2T, przy 1:40 – 125 ml, przy 1:25 – 200 ml. Dla innych ilości użyj kalkulatora albo tabeli.</p>
{fuel_widget("pl")}
<h2>Tabela: ile ml oleju na ile litrów benzyny</h2>
{fuel_table("pl")}
{FUEL_TIPS["pl"]}
<p style="margin-top:1.5rem;"><a href="/warsztat/" class="btn">← Wróć do wszystkich tabel warsztatowych</a></p>
""", fuel_rel))

SUB_LABELS_W = {
    "gwinty": "🔩 Gwinty",
    "stal": "🔥 Obróbka cieplna",
    "druk3d": "🖨️ Druk 3D",
    "elektryka": "⚡ Elektryka (Informacyjnie)",
    "przeliczniki": "📐 Przeliczniki i Budowa"
}

for slug, title, val1, val2, tip, sub_cat in WARSZTAT_ITEMS:
    rel_url = f"warsztat/{slug}.html"
    all_urls.append(f"{DOMAIN}/{rel_url}")
    badge_txt = SUB_LABELS_W.get(sub_cat, "🔧 Warsztat")
    warsztat_cards.append(f'<a href="/{rel_url}" class="card" data-sub="{sub_cat}"><span class="badge">{badge_txt}</span><h3>{title}</h3><p class="card-val">{val1}  |  {val2}</p></a>')

    extra_alert = ""
    conditions_html = ""
    if sub_cat == "elektryka":
        extra_alert = """<div class="alert-box alert-danger"><strong>⚡ Ostrzeżenie: Dobór zależy od konkretnej instalacji!</strong> Podane na tej stronie przekroje i zabezpieczenia nie są gotową receptą montażową. Każdy obwód wymaga weryfikacji przez uprawnionego elektryka (obliczenie spadku napięcia, dobór do sposobu ułożenia przewodu, sprawdzenie impedancji pętli zwarcia oraz wytycznych producenta urządzenia).</div>"""
        conditions_html = """
        <h2>Wymagane warunki do sprawdzenia przed montażem</h2>
        <div class="info-box">
            <ul>
                <li><strong>Długość trasy i spadek napięcia:</strong> Przy długich odcinkach przekrój żyły trzeba zwiększyć, aby utrzymać dopuszczalny spadek napięcia.</li>
                <li><strong>Sposób ułożenia:</strong> Przewód ułożony w rurze osłonowej w ścianie ocieplonej wełną lub styropianem ma znacznie niższą obciążalność prądową niż przewód bezpośrednio w tynku.</li>
                <li><strong>Ochrona przeciwporażeniowa:</strong> Zastosowanie odpowiedniego wyłącznika różnicowoprądowego (np. dla ładowarek EV ochrona przed składową stałą > 6 mA DC) oraz pomiary końcowe instalacji.</li>
            </ul>
        </div>"""
    elif sub_cat == "gwinty":
        conditions_html = """
        <h2>Zakres zastosowania i normy warsztatowe</h2>
        <div class="info-box">
            <ul>
                <li><strong>Typ gwintu:</strong> Wartość główna dotyczy metrycznego gwintu zwykłego (ISO DIN 13-1) wykonywanego przez gwintowanie skrawające (nacinanie).</li>
                <li><strong>Gwintowniki wygniatające (bezwiórowe):</strong> Wymagają większej średnicy otworu wstępnego niż gwintowniki skrawające – sprawdź tabelę producenta narzędzia.</li>
                <li><strong>Gwinty drobnozwojne:</strong> Przed wierceniem zawsze zmierz skok gwintu śruby grzebieniem pomiarowym (szczególnie przy średnicach od M8 wzwyż w motoryzacji i częściach rowerowych).</li>
            </ul>
        </div>"""
    elif slug.startswith("proporcje-mieszanki-paliwowej"):
        _m = re.search(r"1-(\d+)$", slug)
        extra_alert = fuel_widget("pl", int(_m.group(1)) if _m else None) + """<div class="alert-box">⛽ Tabela dla 1–20 litrów i wszystkich proporcji: <a href="/warsztat/kalkulator-mieszanki-paliwowej-2t.html" style="color:var(--accent); font-weight:700;">Kalkulator mieszanki 2T →</a></div>"""
    elif sub_cat == "stal":
        extra_alert = """<div class="alert-box"><strong>🔥 Uwaga technologiczna:</strong> Parametry obróbki cieplnej są orientacyjnymi zakresami katalogowymi. Przed hartowaniem zawsze zweryfikuj kartę materiałową (atest) od dostawcy danej partii stali.</div>"""
        conditions_html = """
        <h2>Warunki poprawnego procesu obróbki cieplnej</h2>
        <div class="info-box">
            <ul>
                <li><strong>Kontrola temperatury i czasu:</strong> Stale wysokostopowe (np. D2, 440C) wymagają stabilnego wygrzewania w piecu z regulatorem PID i zabezpieczenia przed odwęgleniem (folia hartownicza).</li>
                <li><strong>Medium chłodzące:</strong> Temperatura oleju hartowniczego (zwykle podgrzanego do 50–60°C) ma kluczowy wpływ na uniknięcie pęknięć hartowniczych.</li>
                <li><strong>Odpuszczanie:</strong> Wykonuj bezpośrednio po ostygnięciu detalu do ok. 50°C – pozostawienie zahartowanej stali bez odpuszczenia grozi jej samoistnym pęknięciem.</li>
            </ul>
        </div>"""
    elif sub_cat == "druk3d":
        conditions_html = """
        <h2>Warunki testowe i kalibracja</h2>
        <div class="info-box">
            <ul>
                <li><strong>Punkt startowy:</strong> Różni producenci filamentów oraz domieszki (Matte, Silk, CF, High-Speed) zmieniają temperaturę płynięcia nawet o 15–20°C.</li>
                <li><strong>Prędkość objętościowa (Volumetric Flow):</strong> Przy szybkim druku (np. >200 mm/s) konieczne jest podniesienie temperatury dyszy, aby rdzeń filamentu zdążył się stopić.</li>
            </ul>
        </div>"""
    else:
        conditions_html = """
        <h2>Dodatkowe informacje warsztatowe</h2>
        <div class="info-box">
            <p>Zawsze weryfikuj wymagania w instrukcji obsługi swojego urządzenia lub narzędzia przed zastosowaniem przeliczników w praktyce.</p>
        </div>"""

    related_html = related_table(
        [(f"/warsztat/{x[0]}.html", x[1], x[2]) for x in WARSZTAT_ITEMS if x[5] == sub_cat],
        f"/{rel_url}", f"Wszystkie pozycje: {SUB_LABELS_W.get(sub_cat, 'Warsztat')}", "Pozycja", "Wartość")
    body = f"""
    <div class="breadcrumbs"><a href="/">Start</a> » <a href="/warsztat/">Warsztat</a> » {title}</div>
    <h1>{title}</h1>
    <p>Szybka ściąga orientacyjna – zapoznaj się z warunkami zastosowania poniżej.</p>
    {extra_alert}
    <div class="param-box">
        <div class="param-item"><div class="label">Wartość orientacyjna</div><div class="val">{val1}</div></div>
        <div class="param-item"><div class="label">Szczegóły / Zakres</div><div class="val" style="font-size:1.35rem;">{val2}</div></div>
    </div>
    <h2>🛠️ Wskazówka praktyczna</h2>
    <div class="info-box"><p>{tip}</p></div>
    {conditions_html}
    {related_html}
    <p style="margin-top:1.5rem;"><a href="/warsztat/" class="btn">← Wróć do wszystkich tabel warsztatowych</a></p>
    """
    desc_pl = (f"{title.split(' – ')[0]}: {val1}. {val2}. Tabela i kalkulator mieszanki 2T." if slug.startswith("proporcje-mieszanki-paliwowej")
               else f"{title} – orientacyjny parametr ({val1}) wraz z warunkami zastosowania.")
    save_file(rel_url, wrap_html(title, desc_pl, body, rel_url))

# 8. Generowanie podstron Rower
rower_cards = []
SUB_LABELS_R = {
    "opony": "🛞 Opony i Ciśnienie",
    "serwis": "🔧 Montaż i Napęd",
    "dopasowanie": "📐 Dopasowanie i Trening"
}

for slug, title, val1, val2, tip, sub_cat in ROWER_ITEMS:
    rel_url = f"rower/{slug}.html"
    all_urls.append(f"{DOMAIN}/{rel_url}")
    badge_txt = SUB_LABELS_R.get(sub_cat, "🚲 Rower")
    rower_cards.append(f'<a href="/{rel_url}" class="card" data-sub="{sub_cat}"><span class="badge">{badge_txt}</span><h3>{title}</h3><p class="card-val">{val1}  |  {val2}</p></a>')

    extra_alert = ""
    if "cisnienie" in slug:
        extra_alert = """<div class="alert-box alert-danger"><strong>⚠️ Limity bezpieczeństwa (Obręcze Hookless i Opony):</strong> Podane wartości to <strong>ciśnienie startowe do dostrojenia</strong>, wyliczone dla <strong>masy całkowitej zestawu (kolarz + rower + ekwipunek)</strong>. Nigdy nie przekraczaj maksymalnego limitu wybitego na ściance bocznej opony ani limitu obręczy. Dla obręczy bezrantowych (<strong>Hookless</strong>) bezwzględny maksymalny limit wynosi zazwyczaj <strong>5.0 bar (72.5 PSI)</strong>!</div>"""
    elif "momenty" in slug:
        extra_alert = """<div class="alert-box"><strong>🔧 Ważne:</strong> Przykładowe wartości nie zastępują instrukcji konkretnego komponentu. Przed dokręceniem sprawdź oznaczenie momentu nadrukowane bezpośrednio na mostku, kierownicy lub sztycy.</div>"""

    intro_txt, tyre_html = "Orientacyjne zestawienie parametrów dla rowerów gravelowych, MTB i szosowych – sprawdź zakres i warunki poniżej.", ""
    if slug in TYRE_WIDTH:
        intro_txt, tyre_html = tyre_section(slug, "pl")
    related_html = related_table(
        [(f"/rower/{x[0]}.html", x[1], x[2]) for x in ROWER_ITEMS if x[5] == sub_cat],
        f"/{rel_url}", f"Wszystkie pozycje: {SUB_LABELS_R.get(sub_cat, 'Rower')}", "Pozycja", "Wartość")
    body = f"""
    <div class="breadcrumbs"><a href="/">Start</a> » <a href="/rower/">Rower</a> » {title}</div>
    <h1>{title}</h1>
    <p>{intro_txt}</p>
    {extra_alert}
    <div class="param-box">
        <div class="param-item"><div class="label">Punkt startowy / Parametr</div><div class="val">{val1}</div></div>
        <div class="param-item"><div class="label">Wariant / Szczegóły</div><div class="val" style="font-size:1.35rem;">{val2}</div></div>
    </div>
    {tyre_html}
    <h2>🚲 Wskazówka serwisowa i warunki</h2>
    <div class="info-box"><p>{tip}</p></div>
    {related_html}
    <p style="margin-top:1.5rem;"><a href="/rower/" class="btn">← Wróć do kalkulatora i tabel rowerowych</a></p>
    """
    save_file(rel_url, wrap_html(title, f"{title} – punkt startowy ({val1}), limity bezpieczeństwa i wskazówki serwisowe.", body, rel_url))

etrto_rel = "rower/przelicznik-rozmiaru-opon-etrto.html"
all_urls.append(f"{DOMAIN}/{etrto_rel}")
rower_cards.insert(0, f'<a href="/{etrto_rel}" class="card" data-sub="opony"><span class="badge">🛞 Opony i Mleczko</span><h3>Przelicznik rozmiaru opon ETRTO: cale, 700c, 622</h3><p class="card-val">40-622 = 700×40c = 28×1.50  |  szerokość opony do obręczy</p></a>')
save_file(etrto_rel, wrap_html("Przelicznik rozmiaru opon ETRTO: 28, 29, 700c, 27,5 – co pasuje?", "Przelicz rozmiar opony rowerowej: ETRTO (np. 40-622), cale (29×2.25, 28×1 5/8×1 3/8) i zapis francuski (700×38c). Czym jest ETRTO, jakie opony pasują do obręczy i jaka szerokość do felgi.", f"""
<div class="breadcrumbs"><a href="/">Start</a> » <a href="/rower/">Rower</a> » Przelicznik ETRTO</div>
<h1>Przelicznik rozmiaru opon rowerowych ETRTO</h1>
<p>Wpisz rozmiar z boku opony w dowolnym zapisie – przelicznik pokaże oznaczenie ETRTO, szerokość w calach i to, do jakich obręczy pasuje. 28", 29" i 700c to ta sama obręcz 622.</p>
{etrto_widget("pl")}
{ETRTO_EXPLAIN["pl"]}
{etrto_table("pl")}
<p style="margin-top:1.5rem;"><a href="/rower/" class="btn">← Wróć do kalkulatora i tabel rowerowych</a></p>
""", etrto_rel))

wosk_cross_card = '<a href="/warsztat/wosk-do-lancucha-proporcje-parafina-ptfe.html" class="card" data-sub="serwis"><span class="badge">🔧 Montaż i Napęd</span><h3>Domowy wosk do łańcucha rowerowego: Proporcje i temperatura</h3><p class="card-val">500 g parafiny + 5 g PTFE  |  Kąpiel: 75–85°C</p></a>'

# 9. Generowanie 12 interaktywnych podstron w dziale Listy i Niezbędniki (/listy/)
listy_cards = []
for slug, title, badge_cat, desc, groups in LISTY_ITEMS:
    rel_url = f"listy/{slug}.html"
    all_urls.append(f"{DOMAIN}/{rel_url}")
    total_items = sum(len(items) for _, items in groups)
    listy_cards.append(f'<a href="/{rel_url}" class="card" data-sub="checklista"><span class="badge">{badge_cat}</span><h3>{title}</h3><p class="card-val">☑️ {total_items} pozycji  |  🖨️ Druk A4 / PDF</p></a>')

    groups_html = ""
    item_idx = 0
    for g_title, g_items in groups:
        lis = ""
        for it in g_items:
            lis += f'<li class="item-row" data-idx="{item_idx}"><input type="checkbox"><span>{it}</span></li>\n'
            item_idx += 1
        groups_html += f"""
        <div class="checklist-group">
            <div class="group-title">{g_title}</div>
            <ul class="item-list">
                {lis}
            </ul>
        </div>"""

    related_html = related_table(
        [(f"/listy/{x[0]}.html", x[1], sum(len(i) for _, i in x[4])) for x in LISTY_ITEMS if _badge_group(x[2]) == _badge_group(badge_cat)],
        f"/{rel_url}", f"Podobne listy: {_badge_group(badge_cat)}", "Lista", "Pozycji")
    body = f"""
    <div class="breadcrumbs"><a href="/">Start</a> » <a href="/listy/">Listy i Niezbędniki</a> » {title}</div>
    <h1>{title}</h1>
    <p>{desc} Zaznaczaj spakowane rzeczy – lista zapisuje się automatycznie na Twoim urządzeniu. Możesz też dopisać własne pozycje, wydrukować czystą kartkę A4 lub przesłać aktualny stan linkiem do bliskich.</p>

    <div class="checklist-action-bar">
        <div style="flex: 1 1 200px;">
            <strong id="counter" style="color:var(--accent); font-size:1.05rem;">Gotowe: 0 / {total_items} (0%)</strong>
            <div class="progress-wrap"><div class="progress-bar" id="progBar"></div></div>
        </div>
        <div style="display:flex; gap:0.35rem; flex-wrap:wrap;">
            <button onclick="window.print()">🖨️ Drukuj / PDF</button>
            <button class="btn-secondary" onclick="shareUrl()" id="shareBtn">🔗 Udostępnij stan</button>
            <button class="btn-secondary" onclick="sendViaEmail()">✉️ Wyślij e-mail</button>
            <button class="btn-secondary" onclick="resetList()">↺ Wyczyść</button>
        </div>
    </div>

    {groups_html}

    <div class="checklist-group">
        <div class="group-title">➕ Twoje własne pozycje (Dopisane do listy)</div>
        <div class="add-custom-box">
            <input type="text" id="customInput" placeholder="Dopisz własną rzecz (np. ulubiona maskotka, ładowarka do zegarka)..." onkeydown="if(event.key==='Enter') addCustomItem()">
            <button onclick="addCustomItem()" style="white-space:nowrap;">+ Dodaj pozycję</button>
        </div>
        <ul class="item-list" id="customList"></ul>
    </div>

    {related_html}
    <p style="margin-top:2rem;"><a href="/listy/" class="btn">← Zobacz wszystkie Listy i Niezbędniki</a></p>

    <script>
    const STORAGE_KEY = "mn_list_{slug}_v1";

    function getStored() {{
        try {{
            return JSON.parse(localStorage.getItem(STORAGE_KEY)) || {{ checked: [], custom: [], customChecked: [] }};
        }} catch(e) {{
            return {{ checked: [], custom: [], customChecked: [] }};
        }}
    }}

    function saveStored(data) {{
        localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
    }}

    function updateStats() {{
        const allRows = document.querySelectorAll('.item-row');
        const checkedRows = document.querySelectorAll('.item-row.checked');
        const total = allRows.length;
        const done = checkedRows.length;
        const pct = total > 0 ? Math.round((done / total) * 100) : 0;
        document.getElementById('counter').textContent = `Spakowano / Gotowe: ${{done}} / ${{total}} (${{pct}}%)`;
        document.getElementById('progBar').style.width = pct + "%";
    }}

    function syncToStorage() {{
        const data = getStored();
        const checkedIdx = [];
        document.querySelectorAll('.item-row[data-idx]').forEach(row => {{
            if (row.classList.contains('checked')) {{
                checkedIdx.push(parseInt(row.getAttribute('data-idx'), 10));
            }}
        }});
        const customChecked = [];
        document.querySelectorAll('#customList .item-row').forEach(row => {{
            if (row.classList.contains('checked')) {{
                customChecked.push(row.getAttribute('data-custom'));
            }}
        }});
        data.checked = checkedIdx;
        data.customChecked = customChecked;
        saveStored(data);
        updateStats();
    }}

    function bindRowEvents(row) {{
        const cb = row.querySelector('input[type="checkbox"]');
        row.addEventListener('click', (e) => {{
            if (e.target.tagName === 'SMALL') return;
            if (e.target !== cb) cb.checked = !cb.checked;
            if (cb.checked) row.classList.add('checked');
            else row.classList.remove('checked');
            syncToStorage();
        }});
    }}

    function renderCustomItem(text, isChecked) {{
        const ul = document.getElementById('customList');
        const li = document.createElement('li');
        li.className = 'item-row' + (isChecked ? ' checked' : '');
        li.setAttribute('data-custom', text);
        const cb = document.createElement('input');
        cb.type = 'checkbox';
        cb.checked = isChecked;
        const span = document.createElement('span');
        span.textContent = text;
        const delBtn = document.createElement('small');
        delBtn.textContent = '✖ Usuń';
        delBtn.style.cssText = 'margin-left:auto; color:var(--danger); cursor:pointer; font-weight:700; padding:0.2rem 0.4rem;';
        delBtn.onclick = (e) => {{
            e.stopPropagation();
            const d = getStored();
            d.custom = (d.custom || []).filter(t => t !== text);
            d.customChecked = (d.customChecked || []).filter(t => t !== text);
            saveStored(d);
            li.remove();
            updateStats();
        }};
        li.appendChild(cb);
        li.appendChild(span);
        li.appendChild(delBtn);
        ul.appendChild(li);
        bindRowEvents(li);
    }}

    function addCustomItem() {{
        const inp = document.getElementById('customInput');
        const val = inp.value.trim();
        if (!val) return;
        const data = getStored();
        if (!data.custom) data.custom = [];
        if (!data.custom.includes(val)) {{
            data.custom.push(val);
            saveStored(data);
            renderCustomItem(val, false);
            inp.value = "";
            updateStats();
        }}
    }}

    function initChecklist() {{
        let data = getStored();
        const params = new URLSearchParams(window.location.search);
        if (params.has('c')) {{
            const fromUrl = params.get('c').split(',').map(x => parseInt(x, 10)).filter(x => !isNaN(x));
            data.checked = fromUrl;
            if (params.has('add')) {{
                const added = params.get('add').split('|').map(s => s.trim()).filter(Boolean);
                added.forEach(item => {{
                    if (!data.custom.includes(item)) data.custom.push(item);
                }});
            }}
            saveStored(data);
        }}

        document.querySelectorAll('.item-row[data-idx]').forEach(row => {{
            const idx = parseInt(row.getAttribute('data-idx'), 10);
            const cb = row.querySelector('input[type="checkbox"]');
            if ((data.checked || []).includes(idx)) {{
                cb.checked = true;
                row.classList.add('checked');
            }}
            bindRowEvents(row);
        }});

        (data.custom || []).forEach(txt => {{
            const isC = (data.customChecked || []).includes(txt);
            renderCustomItem(txt, isC);
        }});

        updateStats();
    }}

    function shareUrl() {{
        const data = getStored();
        const url = new URL(window.location.origin + window.location.pathname);
        if (data.checked && data.checked.length > 0) {{
            url.searchParams.set('c', data.checked.join(','));
        }}
        if (data.custom && data.custom.length > 0) {{
            url.searchParams.set('add', data.custom.join('|'));
        }}
        const shareLink = url.toString();
        if (navigator.clipboard) {{
            navigator.clipboard.writeText(shareLink).then(() => {{
                const btn = document.getElementById('shareBtn');
                btn.textContent = "✅ Skopiowano link!";
                setTimeout(() => {{ btn.textContent = "🔗 Udostępnij stan"; }}, 2500);
            }});
        }} else {{
            prompt("Skopiuj poniższy link ze stanem swojej listy:", shareLink);
        }}
    }}

    function sendViaEmail() {{
        let body = "{title} (MójNiezbędnik.pl):\\n\\n";
        document.querySelectorAll('.checklist-group').forEach(grp => {{
            const gTitle = grp.querySelector('.group-title').textContent.trim();
            const rows = grp.querySelectorAll('.item-row');
            if (rows.length > 0) {{
                body += "=== " + gTitle + " ===\\n";
                rows.forEach(r => {{
                    const mark = r.classList.contains('checked') ? "[X]" : "[ ]";
                    const txt = r.querySelector('span').textContent.trim();
                    body += `${{mark}} ${{txt}}\\n`;
                }});
                body += "\\n";
            }}
        }});
        body += "Link do interaktywnej listy: " + window.location.href;
        window.location.href = `mailto:?subject=${{encodeURIComponent("{title}")}}&body=${{encodeURIComponent(body)}}`;
    }}

    function resetList() {{
        if (confirm("Czy na pewno chcesz odznaczyć wszystkie pozycje na tej liście?")) {{
            const data = getStored();
            data.checked = [];
            data.customChecked = [];
            saveStored(data);
            document.querySelectorAll('.item-row').forEach(r => {{
                r.classList.remove('checked');
                r.querySelector('input[type="checkbox"]').checked = false;
            }});
            if (window.history.replaceState) {{
                window.history.replaceState(null, null, window.location.pathname);
            }}
            updateStats();
        }}
    }}

    initChecklist();
    </script>
    """
    save_file(rel_url, wrap_html(title, f"{title} – interaktywna lista kontrolna z zapisem stanu, drukowaniem A4/PDF i wysyłką na e-mail.", body, rel_url))

# 10. Strony zbiorcze kategorii
KUCHNIA_INDEX = f"""
<h1>🍳 Niezbędnik Kuchenny – Orientacyjne Czasy i Temperatury Airfryer</h1>
<p>Wpisz nazwę produktu poniżej, aby przefiltrować listę (obsługuje wyszukiwanie bez polskich znaków):</p>
<div class="alert-box"><strong>Wskazówka:</strong> Wszystkie czasy są orientacyjne dla pojedynczej warstwy w koszu. Przy pieczeniu drobiu zawsze sprawdzaj temperaturę wewnętrzną termometrem (min. 74°C).</div>
<label for="q">Wyszukaj produkt:</label>
<input type="text" id="q" placeholder="🔍 Szukaj np. frytki, piers, kurczak, losos, jajka..." oninput="filterCards()">
<div class="grid" id="cards">
{''.join(kuchnia_cards)}
</div>
<div id="noRes" class="no-results">Brak pasujących pozycji. Spróbuj wpisać inną frazę.</div>
<script>
function filterCards() {{
    const q = normStr(document.getElementById('q').value);
    let visible = 0;
    document.querySelectorAll('#cards .card').forEach(c => {{
        const match = normStr(c.textContent).includes(q);
        c.style.display = match ? 'flex' : 'none';
        if (match) visible++;
    }});
    document.getElementById('noRes').style.display = visible === 0 ? 'block' : 'none';
}}
</script>
"""
save_file("kuchnia/index.html", wrap_html("Tabela Czasów i Temperatur Airfryer", "Orientacyjna ściąga czasów i temperatur pieczenia w Airfryerze z wbudowanym minutnikiem i kryteriami gotowości.", KUCHNIA_INDEX, "kuchnia/"))

WARSZTAT_INDEX = f"""
<h1>🔧 Niezbędnik Warsztatowy i Remontowy – Gwinty, Stal, Druk 3D, Kalkulatory</h1>
<h2>🧮 Kalkulatory remontowe</h2>
<div class="grid" style="margin-top:0.5rem; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap:0.6rem;">
    <a href="/warsztat/kalkulator-farby.html" class="card"><h3>🎨 Farba</h3><p class="card-val">Ile litrów na pokój</p></a>
    <a href="/warsztat/proporcje-zaprawy-i-betonu.html" class="card"><h3>🧱 Beton i zaprawa</h3><p class="card-val">Wiadra 10 L i worki 25 kg</p></a>
    <a href="/warsztat/kalkulator-plytek-fugi-kleju.html" class="card"><h3>🔲 Płytki, fuga, klej</h3><p class="card-val">Paczki z zapasem</p></a>
    <a href="/warsztat/kalkulator-paneli-podlogowych.html" class="card"><h3>🪵 Panele podłogowe</h3><p class="card-val">Paczki, podkład, listwy</p></a>
</div>
<h2>Wszystkie tabele warsztatowe i budowlane</h2>
<p>Wybierz podkategorię poniżej lub wpisz szukany parametr (np. M8, farba, beton, 1.2842, PETG, 1:50):</p>
<div class="filter-bar" role="group" aria-label="Filtr podkategorii warsztatowych">
    <button class="filter-btn active" onclick="setSub('all', this)">Wszystkie ({N_WARS})</button>
    <button class="filter-btn" onclick="setSub('gwinty', this)">🔩 Gwinty ({SUBW['gwinty']})</button>
    <button class="filter-btn" onclick="setSub('stal', this)">🔥 Stal i Hartowanie ({SUBW['stal']})</button>
    <button class="filter-btn" onclick="setSub('druk3d', this)">🖨️ Druk 3D ({SUBW['druk3d']})</button>
    <button class="filter-btn" onclick="setSub('elektryka', this)">⚡ Elektryka ({SUBW['elektryka']})</button>
    <button class="filter-btn" onclick="setSub('przeliczniki', this)">📐 Budowa i Przeliczniki ({SUBW['przeliczniki'] + 5})</button>
</div>
<label for="q">Szukaj w warsztacie:</label>
<input type="text" id="q" placeholder="🔍 Wpisz np. farba, beton, m8, 440c, nmv, petg, wallbox..." oninput="filterCards()">
<div class="grid" id="cards">
{''.join(warsztat_cards)}
</div>
<div id="noRes" class="no-results">Brak pasujących pozycji dla wybranych kryteriów.</div>
<script>
let currentSub = 'all';
function setSub(sub, btn) {{
    currentSub = sub;
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    filterCards();
}}
function filterCards() {{
    const q = normStr(document.getElementById('q').value);
    let visible = 0;
    document.querySelectorAll('#cards .card').forEach(c => {{
        const matchSub = (currentSub === 'all' || c.getAttribute('data-sub') === currentSub);
        const matchText = normStr(c.textContent).includes(q);
        const show = matchSub && matchText;
        c.style.display = show ? 'flex' : 'none';
        if (show) visible++;
    }});
    document.getElementById('noRes').style.display = visible === 0 ? 'block' : 'none';
}}
</script>
"""
save_file("warsztat/index.html", wrap_html("Tabele Warsztatowe: Kalkulator Farby, Betonu, Wiertła pod gwinty, Hartowanie", "Szybkie kalkulatory i tabele warsztatowe: kalkulator farby i betonu, średnice wierteł pod gwinty M2-M20, hartowanie stali, druk 3D.", WARSZTAT_INDEX, "warsztat/"))

ROWER_INDEX = f"""
<h1>🚲 Niezbędnik Rowerowy – Kalkulator Ciśnienia Startowego i Tabele</h1>
<div class="timer-box" style="text-align:left;">
    <h2 style="margin-top:0;">Kalkulator ciśnienia startowego w oponach (Gravel / MTB / Szosa)</h2>
    <p style="font-size:0.9rem;">Oblicza orientacyjny punkt wyjścia na podstawie <strong>masy całkowitej zestawu</strong> oraz szerokości opony.</p>
    <label for="weight">Masa całkowita zestawu: kolarz + rower + ekwipunek (40 – 170 kg):</label>
    <input type="text" inputmode="decimal" id="weight" value="105">
    <label for="width">Rzeczywista szerokość opony (mm):</label>
    <select id="width">
        <option value="25">25 mm (Szosa 700×25c / 25-622)</option>
        <option value="28">28 mm (Szosa 700×28c / 28-622)</option>
        <option value="32">32 mm (Road Plus 700×32c / 32-622)</option>
        <option value="35">35 mm (Gravel 700×35c / 35-622)</option>
        <option value="40" selected>40 mm (Gravel 700×40c / 40-622)</option>
        <option value="45">45 mm (Gravel 700×45c / 45-622)</option>
        <option value="50">50 mm (Monstercross / MTB 29×2.0 / 50-622)</option>
        <option value="57">57 mm (MTB 29×2.25 / 57-622)</option>
    </select>
    <label for="setup">System montażu i typ obręczy:</label>
    <select id="setup">
        <option value="tube">Z dętką (obręcz standardowa Hooked)</option>
        <option value="tubeless_hooked">Tubeless z mleczkiem (obręcz z haczykiem Hooked)</option>
        <option value="tubeless_hookless">Tubeless na obręczy bezrantowej (HOOKLESS – limit 5.0 bar!)</option>
    </select>
    <button onclick="calcPressure()">Oblicz ciśnienie startowe</button>
    <div id="calcWarn" class="alert-box alert-danger" style="display:none; margin-top:1rem;"></div>
    <div id="res" class="param-box" style="margin-top:1rem;" aria-live="polite">
        <div class="param-item"><div class="label">Przód (Startowe)</div><div class="val" id="pFront">2.5 bar</div></div>
        <div class="param-item"><div class="label">Tył (Startowe)</div><div class="val" id="pRear">2.7 bar</div></div>
    </div>
    <p style="font-size:0.82rem; margin-top:0.5rem; margin-bottom:0;"><strong>Metoda i limity:</strong> Model skalibrowany do typowych zaleceń producentów opon i kół: przód ok. 8% niżej niż tył, tubeless ok. 10% niżej niż dętka. Te same wartości są w tabelach na podstronach ciśnienia. Dla systemu Hookless automatycznie wymusza górny limit bezpieczeństwa <strong>5.0 bar (72.5 PSI)</strong>. Zawsze sprawdź dopuszczalne ciśnienie na ściance opony i obręczy.</p>
</div>

<h2>Wszystkie ściągi i tabele rowerowe</h2>
<div class="filter-bar" role="group" aria-label="Filtr podkategorii rowerowych">
    <button class="filter-btn active" onclick="setSub('all', this)">Wszystkie ({N_ROW + 1})</button>
    <button class="filter-btn" onclick="setSub('opony', this)">🛞 Opony i Mleczko ({SUBR['opony'] + 1})</button>
    <button class="filter-btn" onclick="setSub('serwis', this)">🔧 Montaż i Napęd ({SUBR['serwis'] + 1})</button>
    <button class="filter-btn" onclick="setSub('dopasowanie', this)">📐 Dopasowanie i Trening ({SUBR['dopasowanie']})</button>
</div>
<label for="q">Szukaj w dziale rowerowym:</label>
<input type="text" id="q" placeholder="🔍 Szukaj np. 40c, 40-622, mleczko, wosk, momenty Nm..." oninput="filterCards()">
<div class="grid" id="cards">
{''.join(rower_cards) + wosk_cross_card}
</div>
<div id="noRes" class="no-results">Brak pasujących pozycji rowerowych.</div>
<script>
function calcPressure() {{
    const rawW = document.getElementById('weight').value.replace(',', '.');
    let w = parseFloat(rawW);
    const warnEl = document.getElementById('calcWarn');
    warnEl.style.display = 'none';

    if (isNaN(w) || w < 40 || w > 170) {{
        warnEl.textContent = "⚠️ Podaj prawidłową masę całkowitą zestawu (kolarz + rower + ekwipunek) w zakresie od 40 do 170 kg.";
        warnEl.style.display = 'block';
        w = Math.min(170, Math.max(40, isNaN(w) ? 95 : w));
        document.getElementById('weight').value = w;
    }}

    const width = parseFloat(document.getElementById('width').value) || 40;
    const setup = document.getElementById('setup').value;
    const isTl = setup.startsWith('tubeless');
    const isHookless = (setup === 'tubeless_hookless');

    // ten sam model co tabele na podstronach (TYRE_P90 w update_hub.py)
    const T = {TYRE_JS_TABLE};
    let p90 = T[T.length - 1][1];
    if (width <= T[0][0]) p90 = T[0][1];
    else for (let i = 1; i < T.length; i++) {{
        if (width <= T[i][0]) {{ p90 = T[i-1][1] + (T[i][1] - T[i-1][1]) * (width - T[i-1][0]) / (T[i][0] - T[i-1][0]); break; }}
    }}
    let rear = p90 * (0.3 + 0.7 * w / 90) * (isTl ? 0.9 : 1);
    let front = Math.max(1.0, rear * 0.92);
    rear = Math.max(1.1, rear);

    if (isHookless) {{
        if (width < 28) {{
            warnEl.innerHTML = "🚨 <strong>UWAGA (Hookless):</strong> Większość producentów obręczy bezrantowych (Hookless) zabrania montażu opon węższych niż 28 mm (700×28c)! Sprawdź tabelę kompatybilności producenta kół. Maksymalne ciśnienie ograniczono do 5.0 bar.";
            warnEl.style.display = 'block';
        }} else if (front > 5.0 || rear > 5.0) {{
            warnEl.innerHTML = "⚠️ <strong>Limit Hookless (5.0 bar):</strong> Wyliczone ciśnienie przekroczyło dopuszczalny limit dla obręczy bezrantowych. Wartość została ograniczona do maksymalnych 5.0 bar (72.5 PSI)!";
            warnEl.style.display = 'block';
        }}
        front = Math.min(5.0, front);
        rear = Math.min(5.0, rear);
    }}

    document.getElementById('pFront').textContent = front.toFixed(1) + " bar";
    document.getElementById('pRear').textContent = rear.toFixed(1) + " bar";
}}

let currentSub = 'all';
function setSub(sub, btn) {{
    currentSub = sub;
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    filterCards();
}}
function filterCards() {{
    const q = normStr(document.getElementById('q').value);
    let visible = 0;
    document.querySelectorAll('#cards .card').forEach(c => {{
        const matchSub = (currentSub === 'all' || c.getAttribute('data-sub') === currentSub);
        const matchText = normStr(c.textContent).includes(q);
        const show = matchSub && matchText;
        c.style.display = show ? 'flex' : 'none';
        if (show) visible++;
    }});
    document.getElementById('noRes').style.display = visible === 0 ? 'block' : 'none';
}}
calcPressure();
</script>
"""
save_file("rower/index.html", wrap_html("Kalkulator Ciśnienia w Oponach i Tabele Rowerowe", "Oblicz ciśnienie startowe w oponach gravelowych, MTB i szosowych z uwzględnieniem limitów Hookless i masy zestawu.", ROWER_INDEX, "rower/"))

LISTY_INDEX = f"""
<h1>🎒 Interaktywne Listy Pakowania i Niezbędniki (Do druku A4 / PDF)</h1>
<p>Wybierz sytuację poniżej, odhaczaj spakowane przedmioty bezpośrednio na telefonie, dopisuj własne rzeczy, drukuj czystą kartkę A4 lub prześlij odhaczoną listę linkiem do bliskich:</p>
<label for="q">Szukaj listy lub niezbędnika:</label>
<input type="text" id="q" placeholder="🔍 Szukaj np. obóz, kolonie, zimowisko, biwak, szpital, samolot, bikepacking, remont..." oninput="filterCards()">
<div class="grid" id="cards">
{''.join(listy_cards)}
</div>
<div id="noRes" class="no-results">Brak pasujących list pakowania.</div>
<script>
function filterCards() {{
    const q = normStr(document.getElementById('q').value);
    let visible = 0;
    document.querySelectorAll('#cards .card').forEach(c => {{
        const match = normStr(c.textContent).includes(q);
        c.style.display = match ? 'flex' : 'none';
        if (match) visible++;
    }});
    document.getElementById('noRes').style.display = visible === 0 ? 'block' : 'none';
}}
</script>
"""
save_file("listy/index.html", wrap_html("Listy Pakowania na Wyjazd, Obóz, Biwak i Niezbędniki Hobbystyczne", "Interaktywne checklisty do odhaczania na telefonie i druku A4/PDF: co zabrać na obóz, kolonie, zimowisko, biwak, do szpitala i na wyprawę rowerową.", LISTY_INDEX, "listy/"))

# 11. Strona główna mojniezbednik.pl (4 główne działy + wyszukiwarka wszystkich narzędzi)
all_cards = listy_cards + kuchnia_cards + warsztat_cards + rower_cards

HOME_BODY = f"""
<h1>⚡ MójNiezbędnik.pl – Praktyczne parametry, tabele i interaktywne listy</h1>
<p>Szybkie punkty wyjścia z podanymi warunkami oraz interaktywne checklisty do druku – bez zbędnych wstępów. Wybierz dział lub wyszukaj narzędzie poniżej:</p>
<div class="grid" style="margin-bottom:2rem;">
    <a href="/listy/" class="card cat-card" style="border-color:var(--accent);">
        <span class="badge">{LIST_BADGE}</span>
        <h3>{ICON['lists']}Listy i Niezbędniki</h3>
        <p class="card-val">Co zabrać na obóz, kolonie, zimowisko, biwak, bikepacking i do szpitala (Druk A4 / PDF)</p>
    </a>
    <a href="/kuchnia/" class="card cat-card" style="border-color:var(--accent);">
        <span class="badge">{KUCH_POZ}</span>
        <h3>{ICON['kitchen']}Kuchnia & Airfryer</h3>
        <p class="card-val">Orientacyjne czasy, kryteria temperatury (74°C dla drobiu) + minutnik z Wake Lock</p>
    </a>
    <a href="/warsztat/" class="card cat-card" style="border-color:var(--accent);">
        <span class="badge">{WARS_POZ} + Kalkulatory</span>
        <h3>{ICON['workshop']}Warsztat, Remont & DIY</h3>
        <p class="card-val">Kalkulator farby i betonu, wiertła pod gwinty M2–M20, obróbka cieplna stali, druk 3D</p>
    </a>
    <a href="/rower/" class="card cat-card" style="border-color:var(--accent);">
        <span class="badge">{ROW_POZ} + Kalkulator</span>
        <h3>{ICON['bike']}Rower & Serwis</h3>
        <p class="card-val">Kalkulator ciśnienia (Hooked / Hookless), dawki mleczka tubeless, momenty Nm</p>
    </a>
</div>

<h2>🔍 Wyszukiwarka wszystkich {N_ALL} narzędzi, kalkulatorów i list</h2>
<label for="q">Wpisz szukaną frazę (obsługuje zapytania bez polskich znaków i spacji, np. farba, beton, oboz, piers, m 8, 40-622):</label>
<input type="text" id="q" placeholder="Szukaj np. farba, beton, obóz, kurczak, M8, 1.2842, PETG, 40c..." oninput="filterHome()">
<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; margin-bottom:0.5rem;">
    <span id="viewStatus" style="font-size:0.9rem; color:var(--muted);">Wyświetlono: 20 wybranych narzędzi i list</span>
    <button class="btn-secondary" id="toggleAllBtn" onclick="showAllTools()" style="padding:0.45rem 0.9rem; font-size:0.85rem;">Pokaż wszystkie {ALL_POZ}</button>
</div>
<div class="grid" id="homeCards">
{''.join(all_cards)}
</div>
<div id="noRes" class="no-results">Nie znaleziono pasującego narzędzia. Sprawdź pisownię lub przejdź bezpośrednio do wybranego działu powyżej.</div>
<script>
let showingAll = false;
const cards = Array.from(document.querySelectorAll('#homeCards .card'));
const featuredIndices = new Set([0,1,2,3,4, 12,13,14,15,16, 50,51,52,53,54, 88,89,90,91,92]);

function applyHomeView() {{
    const q = normStr(document.getElementById('q').value);
    const isEn = (typeof currentLang !== 'undefined' && currentLang === 'en');
    let visible = 0;
    cards.forEach((c, idx) => {{
        if (q.length > 0) {{
            const match = normStr(c.textContent).includes(q);
            c.style.display = match ? 'flex' : 'none';
            if (match) visible++;
        }} else {{
            const show = showingAll || featuredIndices.has(idx);
            c.style.display = show ? 'flex' : 'none';
            if (show) visible++;
        }}
    }});
    document.getElementById('noRes').style.display = visible === 0 ? 'block' : 'none';
    const statusEl = document.getElementById('viewStatus');
    const btnEl = document.getElementById('toggleAllBtn');
    if (q.length > 0) {{
        statusEl.textContent = isEn ? ("Search results: found " + visible + " items") : ("Wyniki wyszukiwania: znaleziono " + visible + " pozycji");
        btnEl.style.display = "none";
    }} else {{
        btnEl.style.display = "inline-block";
        if (showingAll) {{
            statusEl.textContent = isEn ? "Showing full catalog: all {N_ALL} tools & lists" : "Wyświetlono pełny katalog: wszystkie {N_ALL} narzędzi i list";
            btnEl.textContent = isEn ? "Collapse to 20 featured" : "Zwiń do 20 wybranych";
        }} else {{
            statusEl.textContent = isEn ? "Showing: 20 featured tools across 4 categories" : "Wyświetlono: 20 wybranych pozycji z 4 działów";
            btnEl.textContent = isEn ? "Show all {N_ALL} items" : "Pokaż wszystkie {ALL_POZ}";
        }}
    }}
}}

function filterHome() {{ applyHomeView(); }}
function showAllTools() {{
    showingAll = !showingAll;
    applyHomeView();
}}
applyHomeView();
</script>
"""
save_file("index.html", wrap_html("Szybkie Kalkulatory, Listy Pakowania, Czasy Airfryer i Tabele Warsztatowe", "Praktyczny niezbędnik online: kalkulator farby i betonu, listy rzeczy na obóz i biwak, czasy pieczenia w Airfryerze, tabele wierteł pod gwinty i kalkulator ciśnienia w oponach.", HOME_BODY, ""))

# 11b. Wersja angielska (My Toolbelt) – /en/
EN_WIDGET = """
<div class="timer-box" style="text-align:left;" id="paintCalcBox">
    <h2 style="margin-top:0;">🎨 Paint Calculator (how many litres for a room?)</h2>
    <p style="font-size:0.9rem;">Enter the total area to paint, deduct doors and windows, and get the amount of paint you need including a 10% margin.</p>
    <div class="form-row">
        <div>
            <label for="pArea">Wall / ceiling area (m²):</label>
            <input type="number" id="pArea" value="45" min="1" step="1" oninput="calcPaint()">
        </div>
        <div>
            <label for="pOpenings">Number of doors and windows (deducts ~1.8 m² each):</label>
            <input type="number" id="pOpenings" value="3" min="0" step="1" oninput="calcPaint()">
        </div>
    </div>
    <div class="form-row">
        <div>
            <label for="pLayers">Number of coats:</label>
            <input type="number" id="pLayers" value="2" min="1" max="5" step="1" oninput="calcPaint()">
        </div>
        <div>
            <label for="pYield">Paint coverage from the tin (m²/L):</label>
            <input type="number" id="pYield" value="12" min="1" step="0.5" oninput="calcPaint()">
        </div>
    </div>
    <button onclick="calcPaint()">Calculate paint</button>
    <div class="param-box" style="margin-top:1rem;" aria-live="polite">
        <div class="param-item"><div class="label">Net area (1 coat)</div><div class="val" id="pNetVal">39.6 m²</div></div>
        <div class="param-item"><div class="label">Paint needed (+10% margin)</div><div class="val" id="pLitresVal">7.3 L</div></div>
    </div>
    <p style="font-size:0.82rem; margin:0.5rem 0 0;">Tip: 1 m² ≈ 10.76 sq ft, 1 litre ≈ 0.26 US gallons.</p>
</div>

<div class="timer-box" style="text-align:left;" id="mortarCalcBox">
    <h2 style="margin-top:0;">🧱 Concrete &amp; Mortar Mix Calculator (10 L buckets and 25 kg bags)</h2>
    <p style="font-size:0.9rem;">Practical volume ratios converted to standard 10-litre buckets and 25 kg cement bags (metric, as sold in Europe).</p>
    <div class="form-row">
        <div>
            <label for="mType">Choose the mix:</label>
            <select id="mType" onchange="calcMortar()">
                <option value="concrete">General-purpose concrete (approx. C12/15–C16/20) – post footings, slabs, foundations (1 : 2 : 3)</option>
                <option value="masonry">Cement-lime masonry / render mortar (1 : 1 : 6)</option>
                <option value="cement">Pure cement mortar – strong, bedding, repairs (1 : 3)</option>
            </select>
        </div>
        <div>
            <label for="mBatches">Number of batches (1 batch = one 25 kg cement bag / ~20 L):</label>
            <input type="number" id="mBatches" value="1" min="0.5" max="50" step="0.5" oninput="calcMortar()">
        </div>
    </div>
    <div id="mortarResBox" class="info-box" style="border-color:var(--accent); margin-top:0.5rem;"></div>
</div>
"""
EN_PAINT_HTML, EN_MORTAR_HTML, _ = _split_calc(EN_WIDGET + CALC_JS)

workshop_cards_en = []
cycling_cards_en = []

# Kalkulatory
for _pl_rel, (en_rel, c_title, c_desc, c_h1, c_crumb) in CALC_EN.items():
    all_urls.append(f"{DOMAIN}/{en_rel}")
    if "paint" in en_rel:
        workshop_cards_en.append(f'<a href="/{en_rel}" class="card" data-sub="przeliczniki"><span class="badge">🎨 Renovation &amp; Building</span><h3>Paint Calculator per m² (how many litres for a room?)</h3><p class="card-val">Deducts doors/windows  |  +10% margin</p></a>')
    else:
        workshop_cards_en.append(f'<a href="/{en_rel}" class="card" data-sub="przeliczniki"><span class="badge">🧱 Renovation &amp; Building</span><h3>Concrete &amp; Mortar Mix Ratios (10 L buckets and bags)</h3><p class="card-val">Concrete 1:2:3  |  Mortar 1:1:6 and 1:3</p></a>')
    calc_body = f"""
<div class="breadcrumbs"><a href="/en/">Home</a> » <a href="/en/workshop/">Workshop</a> » {c_crumb}</div>
<h1>{c_h1}</h1>
{(EN_PAINT_HTML if "paint" in en_rel else EN_MORTAR_HTML)}{CALC_JS}
<p style="margin-top:1.5rem;"><a href="/en/workshop/" class="btn">← Back to all workshop tables</a></p>
"""
    save_file(en_rel, wrap_html(c_title, c_desc, calc_body, en_rel, lang="en"))


tiles_rel_en = "en/workshop/tile-grout-adhesive-calculator.html"
floor_rel_en = "en/workshop/laminate-flooring-calculator.html"
for _rel in (tiles_rel_en, floor_rel_en):
    all_urls.append(f"{DOMAIN}/{_rel}")
workshop_cards_en.append(f'<a href="/{tiles_rel_en}" class="card" data-sub="przeliczniki"><span class="badge">🧱 Renovation &amp; Building</span><h3>Tile Calculator: tiles, grout and adhesive</h3><p class="card-val">Boxes with allowance  |  grout and adhesive in kg</p></a>')
workshop_cards_en.append(f'<a href="/{floor_rel_en}" class="card" data-sub="przeliczniki"><span class="badge">🪵 Renovation &amp; Building</span><h3>Flooring Calculator: packs, underlay and skirting</h3><p class="card-val">Allowance 5–15%  |  skirting boards</p></a>')
save_file(tiles_rel_en, wrap_html("Tile Calculator: How Many Tiles, How Much Grout and Adhesive?", "Work out how many tiles, boxes, grout and tile adhesive you need for a floor or wall, with a cutting allowance based on the layout.", f"""
<div class="breadcrumbs"><a href="/en/">Home</a> » <a href="/en/workshop/">Workshop</a> » Tile Calculator</div>
<h1>Tile Calculator – How Many Tiles, How Much Grout and Adhesive?</h1>
<p>Enter the area and tile size – the calculator works out tiles with a cutting allowance, the number of boxes, and approximate grout and adhesive. Metric units (1 m² ≈ 10.76 sq ft).</p>
{tiles_widget("en")}
{TILES_TIPS["en"]}
<p style="margin-top:1.5rem;"><a href="/{floor_rel_en}" class="btn btn-secondary">🪵 Flooring calculator</a> <a href="/en/workshop/" class="btn">← Back to all workshop tables</a></p>
""", tiles_rel_en, lang="en"))
save_file(floor_rel_en, wrap_html("Laminate and Vinyl Flooring Calculator: Packs, Underlay and Skirting", "Work out how many packs of laminate or vinyl flooring, underlay and skirting boards you need, with an allowance for straight, diagonal and herringbone layouts.", f"""
<div class="breadcrumbs"><a href="/en/">Home</a> » <a href="/en/workshop/">Workshop</a> » Flooring Calculator</div>
<h1>Laminate &amp; Vinyl Flooring Calculator – Packs, Underlay and Skirting</h1>
<p>Enter the room size and the m² per pack – the calculator works out packs with an allowance, underlay and skirting boards. Metric units (1 m ≈ 3.28 ft).</p>
{floor_widget("en")}
{FLOOR_TIPS["en"]}
<p style="margin-top:1.5rem;"><a href="/{tiles_rel_en}" class="btn btn-secondary">🧱 Tile calculator</a> <a href="/en/workshop/" class="btn">← Back to all workshop tables</a></p>
""", floor_rel_en, lang="en"))


fuel_rel_en = "en/workshop/2-stroke-fuel-mix-calculator.html"
all_urls.append(f"{DOMAIN}/{fuel_rel_en}")
workshop_cards_en.append(f'<a href="/{fuel_rel_en}" class="card" data-sub="przeliczniki"><span class="badge">⛽ Conversions</span><h3>2-Stroke Fuel Mix Calculator: how much oil per litre?</h3><p class="card-val">25:1, 32:1, 40:1, 50:1, 100:1  |  chart 1–20 L</p></a>')
save_file(fuel_rel_en, wrap_html("2-Stroke Fuel Mix Calculator: How Much Oil for 5 Litres? (25:1, 40:1, 50:1)", "How much 2-stroke oil to add to petrol? Calculator for 25:1, 32:1, 40:1, 50:1 and 100:1 plus a chart for 1–20 litres (e.g. 50:1 = 100 ml per 5 L).", f"""
<div class="breadcrumbs"><a href="/en/">Home</a> » <a href="/en/workshop/">Workshop</a> » 2-Stroke Fuel Mix Calculator</div>
<h1>2-Stroke Fuel Mix Calculator – How Much Oil per Litre of Petrol?</h1>
<p>For 5 litres of petrol: at 50:1 add 100 ml of 2-stroke oil, at 40:1 – 125 ml, at 25:1 – 200 ml. For other amounts use the calculator or the chart (1 US gallon ≈ 3.79 L).</p>
{fuel_widget("en")}
<h2>Chart: ml of oil per litres of petrol</h2>
{fuel_table("en")}
{FUEL_TIPS["en"]}
<p style="margin-top:1.5rem;"><a href="/en/workshop/" class="btn">← Back to all workshop tables</a></p>
""", fuel_rel_en, lang="en"))

SUB_LABELS_W_EN = {
    "gwinty": "🔩 Threads",
    "stal": "🔥 Heat treatment",
    "druk3d": "🖨️ 3D printing",
    "przeliczniki": "📐 Conversions &amp; building",
}
COND_W_EN = {
    "gwinty": """
        <h2>Scope and workshop standards</h2>
        <div class="info-box">
            <ul>
                <li><strong>Thread type:</strong> the main value is for ISO metric coarse threads (ISO 261 / DIN 13-1) made with a cutting tap.</li>
                <li><strong>Forming (fluteless) taps:</strong> need a larger pilot hole than cutting taps – check the tool maker's chart.</li>
                <li><strong>Fine threads:</strong> always measure the bolt's pitch with a thread gauge before drilling (especially from M8 up, on cars and bicycle parts).</li>
            </ul>
        </div>""",
    "stal": """
        <h2>Conditions for a correct heat treatment</h2>
        <div class="info-box">
            <ul>
                <li><strong>Temperature and time control:</strong> high-alloy steels (e.g. D2, 440C) need a stable soak in a PID-controlled kiln and protection from decarburisation (heat-treat foil).</li>
                <li><strong>Quench medium:</strong> the temperature of the quench oil (usually warmed to 50–60°C) is key to avoiding quench cracks.</li>
                <li><strong>Tempering:</strong> temper right after the part cools to about 50°C – hardened steel left untempered can crack on its own.</li>
            </ul>
        </div>""",
    "druk3d": """
        <h2>Test conditions and calibration</h2>
        <div class="info-box">
            <ul>
                <li><strong>Starting point:</strong> different filament brands and blends (matte, silk, CF, high-speed) shift the melt temperature by as much as 15–20°C.</li>
                <li><strong>Volumetric flow:</strong> when printing fast (e.g. &gt;200 mm/s) raise the nozzle temperature so the core of the filament has time to melt.</li>
            </ul>
        </div>""",
}
COND_W_EN_DEFAULT = """
        <h2>Additional workshop notes</h2>
        <div class="info-box">
            <p>Always check the requirements in the manual for your device or tool before using conversion values in practice.</p>
        </div>"""

for slug, title_pl, val1_pl, val2_pl, tip_pl, sub_cat in WARSZTAT_ITEMS:
    if slug not in WORKSHOP_EN:
        continue
    en_slug, title, val1, val2, tip = WORKSHOP_EN[slug]
    rel_url = f"en/workshop/{en_slug}.html"
    all_urls.append(f"{DOMAIN}/{rel_url}")
    badge_txt = SUB_LABELS_W_EN.get(sub_cat, "🔧 Workshop")
    workshop_cards_en.append(f'<a href="/{rel_url}" class="card" data-sub="{sub_cat}"><span class="badge">{badge_txt}</span><h3>{title}</h3><p class="card-val">{val1}  |  {val2}</p></a>')
    extra_alert = ""
    if slug.startswith("proporcje-mieszanki-paliwowej"):
        _m = re.search(r"1-(\d+)$", slug)
        extra_alert = fuel_widget("en", int(_m.group(1)) if _m else None) + """<div class="alert-box">⛽ Chart for 1–20 litres and every ratio: <a href="/en/workshop/2-stroke-fuel-mix-calculator.html" style="color:var(--accent); font-weight:700;">2-stroke fuel mix calculator →</a></div>"""
    if sub_cat == "stal":
        extra_alert = """<div class="alert-box"><strong>🔥 Technical note:</strong> heat-treatment parameters are typical catalogue ranges. Before hardening, always check the material data sheet (certificate) from the supplier of your batch of steel.</div>"""
    related_html = related_table(
        [(f"/en/workshop/{WORKSHOP_EN[x[0]][0]}.html", WORKSHOP_EN[x[0]][1], WORKSHOP_EN[x[0]][2]) for x in WARSZTAT_ITEMS if x[5] == sub_cat and x[0] in WORKSHOP_EN],
        f"/{rel_url}", f"All items: {SUB_LABELS_W_EN.get(sub_cat, 'Workshop')}", "Item", "Value")
    body = f"""
    <div class="breadcrumbs"><a href="/en/">Home</a> » <a href="/en/workshop/">Workshop</a> » {title}</div>
    <h1>{title}</h1>
    <p>Quick reference value – check the conditions of use below.</p>
    {extra_alert}
    <div class="param-box">
        <div class="param-item"><div class="label">Reference value</div><div class="val">{val1}</div></div>
        <div class="param-item"><div class="label">Details / range</div><div class="val" style="font-size:1.35rem;">{val2}</div></div>
    </div>
    <h2>🛠️ Practical tip</h2>
    <div class="info-box"><p>{tip}</p></div>
    {COND_W_EN.get(sub_cat, COND_W_EN_DEFAULT)}
    {related_html}
    <p style="margin-top:1.5rem;"><a href="/en/workshop/" class="btn">← Back to all workshop tables</a></p>
    """
    save_file(rel_url, wrap_html(title, f"{title} – reference value ({val1}) with conditions of use.", body, rel_url, lang="en"))

SUB_LABELS_R_EN = {
    "opony": "🛞 Tyres &amp; pressure",
    "serwis": "🔧 Assembly &amp; drivetrain",
    "dopasowanie": "📐 Bike fit &amp; training",
}
for slug, title_pl, val1_pl, val2_pl, tip_pl, sub_cat in ROWER_ITEMS:
    if slug not in CYCLING_EN:
        continue
    en_slug, title, val1, val2, tip = CYCLING_EN[slug]
    rel_url = f"en/cycling/{en_slug}.html"
    all_urls.append(f"{DOMAIN}/{rel_url}")
    badge_txt = SUB_LABELS_R_EN.get(sub_cat, "🚲 Cycling")
    cycling_cards_en.append(f'<a href="/{rel_url}" class="card" data-sub="{sub_cat}"><span class="badge">{badge_txt}</span><h3>{title}</h3><p class="card-val">{val1}  |  {val2}</p></a>')
    extra_alert = ""
    if "cisnienie" in slug:
        extra_alert = """<div class="alert-box alert-danger"><strong>⚠️ Safety limits (hookless rims and tyres):</strong> these are <strong>starting pressures to fine-tune</strong>, calculated for the <strong>total system weight (rider + bike + gear)</strong>. Never exceed the maximum printed on the tyre sidewall or the rim limit. For hookless rims the absolute maximum is usually <strong>5.0 bar (72.5 PSI)</strong>!</div>"""
    elif "momenty" in slug:
        extra_alert = """<div class="alert-box"><strong>🔧 Important:</strong> typical values do not replace the instructions for your specific component. Before tightening, check the torque marking printed on the stem, handlebar or seatpost.</div>"""
    intro_txt, tyre_html = "Reference values for gravel, MTB and road bikes – check the range and conditions below.", ""
    if slug in TYRE_WIDTH:
        intro_txt, tyre_html = tyre_section(slug, "en")
    related_html = related_table(
        [(f"/en/cycling/{CYCLING_EN[x[0]][0]}.html", CYCLING_EN[x[0]][1], CYCLING_EN[x[0]][2]) for x in ROWER_ITEMS if x[5] == sub_cat and x[0] in CYCLING_EN],
        f"/{rel_url}", f"All items: {SUB_LABELS_R_EN.get(sub_cat, 'Cycling')}", "Item", "Value")
    body = f"""
    <div class="breadcrumbs"><a href="/en/">Home</a> » <a href="/en/cycling/">Cycling</a> » {title}</div>
    <h1>{title}</h1>
    <p>{intro_txt}</p>
    {extra_alert}
    <div class="param-box">
        <div class="param-item"><div class="label">Starting point / value</div><div class="val">{val1}</div></div>
        <div class="param-item"><div class="label">Variant / details</div><div class="val" style="font-size:1.35rem;">{val2}</div></div>
    </div>
    {tyre_html}
    <h2>🚲 Service tip and conditions</h2>
    <div class="info-box"><p>{tip}</p></div>
    {related_html}
    <p style="margin-top:1.5rem;"><a href="/en/cycling/" class="btn">← Back to the calculator and cycling tables</a></p>
    """
    save_file(rel_url, wrap_html(title, f"{title} – starting point ({val1}), safety limits and service tips.", body, rel_url, lang="en"))

etrto_rel_en = "en/cycling/tyre-size-converter-etrto.html"
all_urls.append(f"{DOMAIN}/{etrto_rel_en}")
cycling_cards_en.insert(0, f'<a href="/{etrto_rel_en}" class="card" data-sub="opony"><span class="badge">🛞 Tyres &amp; sealant</span><h3>ETRTO Tyre Size Converter: inches, 700c, 622</h3><p class="card-val">40-622 = 700×40c = 28×1.50  |  tyre width for your rim</p></a>')
save_file(etrto_rel_en, wrap_html("ETRTO Tyre Size Converter: 28, 29, 700c, 27.5 – What Fits?", "Convert bicycle tyre sizes: ETRTO (e.g. 40-622), inches (29×2.25, 28×1 5/8×1 3/8) and French (700×38c). What ETRTO means, which tyres fit your rim and what width suits it.", f"""
<div class="breadcrumbs"><a href="/en/">Home</a> » <a href="/en/cycling/">Cycling</a> » ETRTO converter</div>
<h1>ETRTO Bicycle Tyre Size Converter</h1>
<p>Type the size from the tyre sidewall in any format – the converter shows the ETRTO size, the width in inches and which rims it fits. 28", 29" and 700c are the same 622 rim.</p>
{etrto_widget("en")}
{ETRTO_EXPLAIN["en"]}
{etrto_table("en")}
<p style="margin-top:1.5rem;"><a href="/en/cycling/" class="btn">← Back to the calculator and cycling tables</a></p>
""", etrto_rel_en, lang="en"))

wax_en = WORKSHOP_EN.get("wosk-do-lancucha-proporcje-parafina-ptfe")
wax_cross_card_en = ""
if wax_en:
    wax_cross_card_en = f'<a href="/en/workshop/{wax_en[0]}.html" class="card" data-sub="serwis"><span class="badge">🔧 Assembly &amp; drivetrain</span><h3>{wax_en[1]}</h3><p class="card-val">500 g paraffin + 5 g PTFE  |  Bath: 75–85°C</p></a>'

FILTER_JS_EN = """
<script>
let currentSub = 'all';
function setSub(sub, btn) {
    currentSub = sub;
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    filterCards();
}
function filterCards() {
    const q = normStr(document.getElementById('q').value);
    let visible = 0;
    document.querySelectorAll('#cards .card').forEach(c => {
        const matchSub = (currentSub === 'all' || c.getAttribute('data-sub') === currentSub);
        const matchText = normStr(c.textContent).includes(q);
        const show = matchSub && matchText;
        c.style.display = show ? 'flex' : 'none';
        if (show) visible++;
    });
    document.getElementById('noRes').style.display = visible === 0 ? 'block' : 'none';
}
</script>
"""

SUBW_EN = Counter(x[5] for x in WARSZTAT_ITEMS if x[0] in WORKSHOP_EN)
SUBR_EN = Counter(x[5] for x in ROWER_ITEMS if x[0] in CYCLING_EN)

workshop_filters_en = [f"""<button class="filter-btn active" onclick="setSub('all', this)">All ({N_WARS_EN})</button>"""]
for _sub, _label in SUB_LABELS_W_EN.items():
    _n = SUBW_EN.get(_sub, 0) + (len(CALC_EN) + 3 if _sub == "przeliczniki" else 0)
    if _n:
        workshop_filters_en.append(f"""<button class="filter-btn" onclick="setSub('{_sub}', this)">{_label} ({_n})</button>""")

WORKSHOP_INDEX_EN = f"""
<h1>🔧 Workshop &amp; DIY Reference – Threads, Steel, 3D Printing, Calculators</h1>
<h2>🧮 Renovation calculators</h2>
<div class="grid" style="margin-top:0.5rem; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap:0.6rem;">
    <a href="/en/workshop/paint-calculator.html" class="card"><h3>🎨 Paint</h3><p class="card-val">Litres for a room</p></a>
    <a href="/en/workshop/concrete-mortar-mix-ratios.html" class="card"><h3>🧱 Concrete &amp; mortar</h3><p class="card-val">10 L buckets and 25 kg bags</p></a>
    <a href="/en/workshop/tile-grout-adhesive-calculator.html" class="card"><h3>🔲 Tiles, grout, adhesive</h3><p class="card-val">Boxes with allowance</p></a>
    <a href="/en/workshop/laminate-flooring-calculator.html" class="card"><h3>🪵 Flooring</h3><p class="card-val">Packs, underlay, skirting</p></a>
</div>
<h2>All workshop and building tables</h2>
<p>Pick a sub-category below or type what you're looking for (e.g. M8, paint, concrete, D2, PETG, 50:1):</p>
<div class="filter-bar" role="group" aria-label="Workshop sub-category filter">
    {chr(10).join(workshop_filters_en)}
</div>
<label for="q">Search the workshop:</label>
<input type="text" id="q" placeholder="🔍 e.g. paint, concrete, m8, 440c, o2, petg, 2-stroke..." oninput="filterCards()">
<div class="grid" id="cards">
{''.join(workshop_cards_en)}
</div>
<div id="noRes" class="no-results">No matching items for the selected criteria.</div>
<p style="font-size:0.85rem;">Electrical wiring tables are available only in the Polish version, because cable sizing rules differ between countries.</p>
{FILTER_JS_EN}
"""
save_file("en/workshop/index.html", wrap_html("Workshop Tables: Paint & Concrete Calculators, Tap Drill Sizes, Heat Treating", "Quick workshop calculators and tables: paint and concrete calculators, tap drill sizes M2–M20, steel heat treatment, 3D printing temperatures.", WORKSHOP_INDEX_EN, "en/workshop/", lang="en"))

cycling_filters_en = [f"""<button class="filter-btn active" onclick="setSub('all', this)">All ({N_ROW_EN + (1 if wax_cross_card_en else 0)})</button>"""]
for _sub, _label in SUB_LABELS_R_EN.items():
    _n = SUBR_EN.get(_sub, 0) + (1 if (_sub == "serwis" and wax_cross_card_en) else 0) + (1 if _sub == "opony" else 0)
    if _n:
        cycling_filters_en.append(f"""<button class="filter-btn" onclick="setSub('{_sub}', this)">{_label} ({_n})</button>""")

CYCLING_INDEX_EN = f"""
<h1>🚲 Cycling Reference – Tyre Pressure Calculator and Tables</h1>
<div class="timer-box" style="text-align:left;">
    <h2 style="margin-top:0;">Starting tyre pressure calculator (gravel / MTB / road)</h2>
    <p style="font-size:0.9rem;">Gives an approximate starting point based on the <strong>total system weight</strong> and the tyre width.</p>
    <label for="weight">Total system weight: rider + bike + gear (40 – 170 kg):</label>
    <input type="text" inputmode="decimal" id="weight" value="105">
    <label for="width">Actual tyre width (mm):</label>
    <select id="width">
        <option value="25">25 mm (Road 700×25c / 25-622)</option>
        <option value="28">28 mm (Road 700×28c / 28-622)</option>
        <option value="32">32 mm (Road Plus 700×32c / 32-622)</option>
        <option value="35">35 mm (Gravel 700×35c / 35-622)</option>
        <option value="40" selected>40 mm (Gravel 700×40c / 40-622)</option>
        <option value="45">45 mm (Gravel 700×45c / 45-622)</option>
        <option value="50">50 mm (Monstercross / MTB 29×2.0 / 50-622)</option>
        <option value="57">57 mm (MTB 29×2.25 / 57-622)</option>
    </select>
    <label for="setup">Setup and rim type:</label>
    <select id="setup">
        <option value="tube">Inner tube (standard hooked rim)</option>
        <option value="tubeless_hooked">Tubeless with sealant (hooked rim)</option>
        <option value="tubeless_hookless">Tubeless on a hookless rim (HOOKLESS – 5.0 bar limit!)</option>
    </select>
    <button onclick="calcPressure()">Calculate starting pressure</button>
    <div id="calcWarn" class="alert-box alert-danger" style="display:none; margin-top:1rem;"></div>
    <div id="res" class="param-box" style="margin-top:1rem;" aria-live="polite">
        <div class="param-item"><div class="label">Front (starting)</div><div class="val" id="pFront">2.5 bar</div></div>
        <div class="param-item"><div class="label">Rear (starting)</div><div class="val" id="pRear">2.7 bar</div></div>
    </div>
    <p style="font-size:0.82rem; margin-top:0.5rem; margin-bottom:0;"><strong>Method and limits:</strong> the model is calibrated to typical tyre and wheel makers' recommendations: front about 8% lower than rear, tubeless about 10% lower than inner tubes. The same values are in the charts on each tyre-pressure page. For hookless rims it automatically caps the result at <strong>5.0 bar (72.5 PSI)</strong>. Always check the allowed pressure on the tyre sidewall and the rim.</p>
</div>

<h2>All cycling tables and tips</h2>
<div class="filter-bar" role="group" aria-label="Cycling sub-category filter">
    {chr(10).join(cycling_filters_en)}
</div>
<label for="q">Search cycling:</label>
<input type="text" id="q" placeholder="🔍 e.g. 40c, 40-622, sealant, wax, torque Nm..." oninput="filterCards()">
<div class="grid" id="cards">
{''.join(cycling_cards_en) + wax_cross_card_en}
</div>
<div id="noRes" class="no-results">No matching cycling items.</div>
<script>
function calcPressure() {{
    const rawW = document.getElementById('weight').value.replace(',', '.');
    let w = parseFloat(rawW);
    const warnEl = document.getElementById('calcWarn');
    warnEl.style.display = 'none';

    if (isNaN(w) || w < 40 || w > 170) {{
        warnEl.textContent = "⚠️ Enter a valid total system weight (rider + bike + gear) between 40 and 170 kg.";
        warnEl.style.display = 'block';
        w = Math.min(170, Math.max(40, isNaN(w) ? 95 : w));
        document.getElementById('weight').value = w;
    }}

    const width = parseFloat(document.getElementById('width').value) || 40;
    const setup = document.getElementById('setup').value;
    const isTl = setup.startsWith('tubeless');
    const isHookless = (setup === 'tubeless_hookless');

    // ten sam model co tabele na podstronach (TYRE_P90 w update_hub.py)
    const T = {TYRE_JS_TABLE};
    let p90 = T[T.length - 1][1];
    if (width <= T[0][0]) p90 = T[0][1];
    else for (let i = 1; i < T.length; i++) {{
        if (width <= T[i][0]) {{ p90 = T[i-1][1] + (T[i][1] - T[i-1][1]) * (width - T[i-1][0]) / (T[i][0] - T[i-1][0]); break; }}
    }}
    let rear = p90 * (0.3 + 0.7 * w / 90) * (isTl ? 0.9 : 1);
    let front = Math.max(1.0, rear * 0.92);
    rear = Math.max(1.1, rear);

    if (isHookless) {{
        if (width < 28) {{
            warnEl.innerHTML = "🚨 <strong>WARNING (hookless):</strong> most hookless rim makers do not allow tyres narrower than 28 mm (700×28c)! Check your wheel maker's compatibility chart. Maximum pressure has been capped at 5.0 bar.";
            warnEl.style.display = 'block';
        }} else if (front > 5.0 || rear > 5.0) {{
            warnEl.innerHTML = "⚠️ <strong>Hookless limit (5.0 bar):</strong> the calculated pressure exceeded the limit for hookless rims. The value has been capped at 5.0 bar (72.5 PSI)!";
            warnEl.style.display = 'block';
        }}
        front = Math.min(5.0, front);
        rear = Math.min(5.0, rear);
    }}

    const psi = (b) => Math.round(b * 14.5038);
    document.getElementById('pFront').textContent = front.toFixed(1) + " bar (" + psi(front) + " PSI)";
    document.getElementById('pRear').textContent = rear.toFixed(1) + " bar (" + psi(rear) + " PSI)";
}}
calcPressure();
</script>
{FILTER_JS_EN}
"""
save_file("en/cycling/index.html", wrap_html("Tyre Pressure Calculator and Cycling Tables", "Calculate starting tyre pressure for gravel, MTB and road tyres, with hookless limits and total system weight.", CYCLING_INDEX_EN, "en/cycling/", lang="en"))

# 11c. Kitchen (EN) – kopia sekcji 6 z angielskimi tekstami
kitchen_cards_en = []
for slug, _title_pl, temp, mins, _tip_pl in KUCHNIA_ITEMS:
    if slug not in KITCHEN_EN:
        continue
    en_slug, title, tip = KITCHEN_EN[slug]
    rel_url = f"en/kitchen/{en_slug}.html"
    all_urls.append(f"{DOMAIN}/{rel_url}")
    kitchen_cards_en.append(f'<a href="/{rel_url}" class="card" data-sub="airfryer"><span class="badge">🍳 Air fryer</span><h3>{title}</h3><p class="card-val">🌡️ {temp}°C  |  ⏱️ ~{mins} min</p></a>')
    
    is_meat = any(k in slug for k in ["kurczak", "udka", "skrzydelka", "nuggetsy", "karkowka", "schabowy", "mielone", "stek", "burger", "losos", "dorsz"])
    safety_banner = ""
    if is_meat:
        safety_banner = """<div class="alert-box alert-danger"><strong>🌡️ Food safety:</strong> the time is only approximate and depends on the thickness of the portion and the starting temperature of the meat. For poultry always check doneness with a kitchen thermometer in the thickest part – the safe internal temperature is <strong>at least 74°C (165°F)</strong>.</div>"""

    related_html = related_table(
        [(f"/en/kitchen/{KITCHEN_EN[x[0]][0]}.html", KITCHEN_EN[x[0]][1], f"{x[2]}°C · ~{x[3]} min") for x in KUCHNIA_ITEMS if x[0] in KITCHEN_EN and _is_meat(x[0]) == _is_meat(slug)],
        f"/{rel_url}", "Meat and fish in the air fryer – overview" if _is_meat(slug) else "Vegetables, snacks and more – overview", "Food", "Temp · time")
    body = f"""
    <div class="breadcrumbs"><a href="/en/">Home</a> » <a href="/en/kitchen/">Kitchen</a> » {title}</div>
    <h1>{title} – Time and Temperature</h1>
    <p>A starting point for air fryers. Adjust the time to the portion size and the power of your appliance.</p>
    {safety_banner}
    <div class="param-box">
        <div class="param-item"><div class="label">Starting temperature</div><div class="val">{temp}°C <small style="font-size:0.55em; color:var(--muted);">({round(temp * 9 / 5 + 32)}°F)</small></div></div>
        <div class="param-item"><div class="label">Approximate time</div><div class="val">~{mins} min</div></div>
    </div>
    <div class="timer-box">
        <div class="wakelock-status" id="wlStatus">ℹ️ Screen wake lock: off (turns on when you press Start)</div>
        <div class="timer-display" id="timer" aria-live="polite">{mins:02d}:00</div>
        <div>
            <button id="startBtn" onclick="toggleTimer({mins*60})">▶ Start</button>
            <button class="btn-secondary" onclick="resetTimer({mins*60})">↺ Reset</button>
        </div>
    </div>
    <h2>💡 Preparation and tips</h2>
    <div class="info-box"><p>{tip}</p></div>
    <h2>How to check doneness</h2>
    <div class="info-box">
        <ul>
            <li><strong>Basket loading:</strong> the time assumes a single layer with hot air flowing freely. With a full basket add 20–30% to the time and shake the contents.</li>
            <li><strong>Starting state:</strong> food straight from the freezer or very thick pieces need longer to cook through.</li>
            <li><strong>Check before the end:</strong> look into the drawer 2–3 minutes before the time is up, and use a probe thermometer for meat and poultry.</li>
        </ul>
    </div>
    {related_html}
    <p style="margin-top:1.5rem;"><a href="/en/kitchen/" class="btn">← Back to the full air fryer table</a></p>
    <script>
    let interval = null, wakeLock = null, timeLeft = {mins*60}, isRunning = false;
    const wlEl = document.getElementById('wlStatus');
    const timerEl = document.getElementById('timer');
    const startBtn = document.getElementById('startBtn');

    async function requestWakeLock() {{
        if (!('wakeLock' in navigator)) {{
            wlEl.textContent = "⚠️ Your browser doesn't support screen wake lock – the screen may turn off.";
            return;
        }}
        try {{
            wakeLock = await navigator.wakeLock.request('screen');
            wlEl.textContent = "🔒 Screen wake lock: ON";
            wlEl.style.color = "#10b981";
            wakeLock.addEventListener('release', () => {{
                if (isRunning) {{
                    wlEl.textContent = "⚠️ Screen wake lock was released (e.g. you switched tabs).";
                    wlEl.style.color = "#f59e0b";
                }}
            }});
        }} catch (err) {{
            wlEl.textContent = "⚠️ Couldn't keep the screen on (" + err.name + ").";
            wlEl.style.color = "#f59e0b";
        }}
    }}

    function releaseWakeLock() {{
        if (wakeLock !== null) {{
            wakeLock.release().catch(() => {{}});
            wakeLock = null;
        }}
        wlEl.textContent = "ℹ️ Screen wake lock: off";
        wlEl.style.color = "";
    }}

    document.addEventListener('visibilitychange', () => {{
        if (wakeLock !== null && document.visibilityState === 'visible' && isRunning) {{
            requestWakeLock();
        }}
    }});

    function playBeep() {{
        try {{
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            [0, 0.3, 0.6].forEach(delay => {{
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = 'sine';
                osc.frequency.setValueAtTime(880, ctx.currentTime + delay);
                gain.gain.setValueAtTime(0.25, ctx.currentTime + delay);
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.start(ctx.currentTime + delay);
                osc.stop(ctx.currentTime + delay + 0.2);
            }});
        }} catch(e) {{}}
    }}

    function updateDisplay() {{
        const m = String(Math.floor(timeLeft / 60)).padStart(2, '0');
        const s = String(timeLeft % 60).padStart(2, '0');
        timerEl.textContent = m + ":" + s;
    }}

    function toggleTimer(defaultSec) {{
        if (isRunning) {{
            clearInterval(interval);
            isRunning = false;
            startBtn.textContent = "▶ Resume";
            releaseWakeLock();
            return;
        }}
        if (timeLeft <= 0) timeLeft = defaultSec;
        isRunning = true;
        startBtn.textContent = "⏸ Pause";
        requestWakeLock();
        interval = setInterval(() => {{
            timeLeft--;
            if (timeLeft <= 0) {{
                clearInterval(interval);
                isRunning = false;
                timerEl.textContent = "DONE! 🔔";
                startBtn.textContent = "▶ Start";
                releaseWakeLock();
                playBeep();
                return;
            }}
            updateDisplay();
        }}, 1000);
    }}

    function resetTimer(defaultSec) {{
        clearInterval(interval);
        isRunning = false;
        timeLeft = defaultSec;
        updateDisplay();
        startBtn.textContent = "▶ Start";
        releaseWakeLock();
    }}
    </script>
    """
    save_file(rel_url, wrap_html(title, f"{title}: approximate temperature ({temp}°C / {round(temp * 9 / 5 + 32)}°F), time (~{mins} min), safety tips and an online timer.", body, rel_url, lang="en"))



oven_rel_en = "en/kitchen/oven-to-air-fryer-converter.html"
all_urls.append(f"{DOMAIN}/{oven_rel_en}")
kitchen_cards_en.insert(0, f'<a href="/{oven_rel_en}" class="card" data-sub="airfryer"><span class="badge">🔁 Converter</span><h3>Oven to Air Fryer Converter (temperature and time)</h3><p class="card-val">−20°C / −25°F  |  about −20–25% time</p></a>')
OVEN_BODY_EN = f"""
<div class="breadcrumbs"><a href="/en/">Home</a> » <a href="/en/kitchen/">Kitchen</a> » Oven to Air Fryer Converter</div>
<h1>Oven to Air Fryer Conversion – Temperature and Time</h1>
<p>Got a recipe or packet instructions for the oven only? An air fryer is a small, powerful convection oven: it heats more intensely and cooks faster, so you usually lower the temperature and shorten the time.</p>
{oven_widget("en")}
<h2>Conversion rules</h2>
<div class="table-wrap"><table class="rel-table">
<thead><tr><th>Type of food</th><th>Temperature · time</th></tr></thead>
<tbody>
<tr><td>Fresh: meat, vegetables, potatoes, bakes</td><td>−20°C / −25°F · −20–25%</td></tr>
<tr><td>Baking: cakes, muffins, cookies</td><td>−25°C / −50°F · −20–25%</td></tr>
<tr><td>Ready-made frozen food (fries, nuggets, fish fingers)</td><td>same · −35–50%</td></tr>
</tbody></table></div>
<h2>Things to watch</h2>
<div class="info-box">
    <ul>
        <li><strong>It's a starting point:</strong> air fryers differ in power and basket size. The first time, check 2–3 minutes early.</li>
        <li><strong>Single layer:</strong> the conversion assumes food spread out loosely. A full basket takes longer – shake halfway through.</li>
        <li><strong>Fan-oven recipes:</strong> if the recipe temperature is already for a fan oven, start with a smaller drop (about −10°C / −15°F).</li>
        <li><strong>Meat and poultry:</strong> check doneness with a thermometer – poultry at least 74°C (165°F), minced meat at least 71°C (160°F) in the thickest part.</li>
        <li><strong>Cakes:</strong> tall tins burn on top before the middle is done – cover with foil for the second half.</li>
    </ul>
</div>
<p style="margin-top:1.5rem;"><a href="/en/kitchen/" class="btn">← Back to the full air fryer table</a></p>
"""
save_file(oven_rel_en, wrap_html("Oven to Air Fryer Converter: Temperature and Time", "Convert oven temperature and time to the air fryer: fresh food, baking and frozen food. Rules, table and calculator in °C and °F.", OVEN_BODY_EN, oven_rel_en, lang="en"))


measure_rel_en = "en/kitchen/cups-to-grams-converter.html"
all_urls.append(f"{DOMAIN}/{measure_rel_en}")
kitchen_cards_en.insert(1, f'<a href="/{measure_rel_en}" class="card" data-sub="airfryer"><span class="badge">⚖️ Converter</span><h3>Cups and Spoons to Grams Converter</h3><p class="card-val">US cup of flour ≈ 144 g  |  sugar ≈ 204 g</p></a>')
MEASURE_BODY_EN = f"""
<div class="breadcrumbs"><a href="/en/">Home</a> » <a href="/en/kitchen/">Kitchen</a> » Cups to Grams Converter</div>
<h1>Cups to Grams Converter – Flour, Sugar, Butter and More</h1>
<p>A US cup is about 240 ml, a metric cup (UK, Australia, Canada) 250 ml, a tablespoon 15 ml and a teaspoon 5 ml. How many grams that is depends on the ingredient: a cup of flour weighs much less than a cup of sugar or honey.</p>
{measure_widget("en")}
<h2>Chart: cup, tablespoon and teaspoon in grams</h2>
{measure_table("en")}
<h2>Things to watch</h2>
<div class="info-box">
    <ul>
        <li><strong>Values are approximate (±10%):</strong> flour scooped straight from the bag weighs more than flour spooned into the cup and levelled – many US bakeries use about 120 g per cup for spooned flour. For baking, a scale is the most accurate.</li>
        <li><strong>Level measures:</strong> the chart assumes cups and spoons filled and levelled with a knife. A heaped spoon can be 30–50% more.</li>
        <li><strong>Polish and European recipes:</strong> a "glass" (szklanka) is usually 250 ml – a little more than a US cup.</li>
    </ul>
</div>
<p style="margin-top:1.5rem;"><a href="/en/kitchen/" class="btn">← Back to Kitchen</a></p>
"""
save_file(measure_rel_en, wrap_html("Cups to Grams Converter: Flour, Sugar, Butter and More", "How many grams in a cup of flour, sugar, rice or butter? Convert US and metric cups, tablespoons and teaspoons to grams, with a chart for common ingredients.", MEASURE_BODY_EN, measure_rel_en, lang="en"))

# 11d. Checklists (EN) – kopia sekcji 9 z angielskimi tekstami
lists_cards_en = []
for slug, *_pl in LISTY_ITEMS:
    if slug not in LISTS_EN:
        continue
    en_slug, title, badge_cat, desc, groups = LISTS_EN[slug]
    rel_url = f"en/checklists/{en_slug}.html"
    all_urls.append(f"{DOMAIN}/{rel_url}")
    total_items = sum(len(items) for _, items in groups)
    lists_cards_en.append(f'<a href="/{rel_url}" class="card" data-sub="checklista"><span class="badge">{badge_cat}</span><h3>{title}</h3><p class="card-val">☑️ {total_items} items  |  🖨️ Print A4 / PDF</p></a>')

    groups_html = ""
    item_idx = 0
    for g_title, g_items in groups:
        lis = ""
        for it in g_items:
            lis += f'<li class="item-row" data-idx="{item_idx}"><input type="checkbox"><span>{it}</span></li>\n'
            item_idx += 1
        groups_html += f"""
        <div class="checklist-group">
            <div class="group-title">{g_title}</div>
            <ul class="item-list">
                {lis}
            </ul>
        </div>"""

    related_html = related_table(
        [(f"/en/checklists/{v[0]}.html", v[1], sum(len(i) for _, i in v[4])) for v in LISTS_EN.values() if _badge_group(v[2]) == _badge_group(badge_cat)],
        f"/{rel_url}", f"Similar checklists: {_badge_group(badge_cat)}", "List", "Items")
    body = f"""
    <div class="breadcrumbs"><a href="/en/">Home</a> » <a href="/en/checklists/">Checklists</a> » {title}</div>
    <h1>{title}</h1>
    <p>{desc} Tick things off as you pack – the list is saved automatically on your device. You can also add your own items, print a clean A4 sheet or send the current state to family as a link.</p>

    <div class="checklist-action-bar">
        <div style="flex: 1 1 200px;">
            <strong id="counter" style="color:var(--accent); font-size:1.05rem;">Done: 0 / {total_items} (0%)</strong>
            <div class="progress-wrap"><div class="progress-bar" id="progBar"></div></div>
        </div>
        <div style="display:flex; gap:0.35rem; flex-wrap:wrap;">
            <button onclick="window.print()">🖨️ Print / PDF</button>
            <button class="btn-secondary" onclick="shareUrl()" id="shareBtn">🔗 Share progress</button>
            <button class="btn-secondary" onclick="sendViaEmail()">✉️ Send by email</button>
            <button class="btn-secondary" onclick="resetList()">↺ Clear</button>
        </div>
    </div>

    {groups_html}

    <div class="checklist-group">
        <div class="group-title">➕ Your own items (added to the list)</div>
        <div class="add-custom-box">
            <input type="text" id="customInput" placeholder="Add your own item (e.g. favourite teddy, watch charger)..." onkeydown="if(event.key==='Enter') addCustomItem()">
            <button onclick="addCustomItem()" style="white-space:nowrap;">+ Add item</button>
        </div>
        <ul class="item-list" id="customList"></ul>
    </div>

    {related_html}
    <p style="margin-top:2rem;"><a href="/en/checklists/" class="btn">← See all checklists</a></p>

    <script>
    const STORAGE_KEY = "mn_list_en_{en_slug}_v1";

    function getStored() {{
        try {{
            return JSON.parse(localStorage.getItem(STORAGE_KEY)) || {{ checked: [], custom: [], customChecked: [] }};
        }} catch(e) {{
            return {{ checked: [], custom: [], customChecked: [] }};
        }}
    }}

    function saveStored(data) {{
        localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
    }}

    function updateStats() {{
        const allRows = document.querySelectorAll('.item-row');
        const checkedRows = document.querySelectorAll('.item-row.checked');
        const total = allRows.length;
        const done = checkedRows.length;
        const pct = total > 0 ? Math.round((done / total) * 100) : 0;
        document.getElementById('counter').textContent = `Packed / done: ${{done}} / ${{total}} (${{pct}}%)`;
        document.getElementById('progBar').style.width = pct + "%";
    }}

    function syncToStorage() {{
        const data = getStored();
        const checkedIdx = [];
        document.querySelectorAll('.item-row[data-idx]').forEach(row => {{
            if (row.classList.contains('checked')) {{
                checkedIdx.push(parseInt(row.getAttribute('data-idx'), 10));
            }}
        }});
        const customChecked = [];
        document.querySelectorAll('#customList .item-row').forEach(row => {{
            if (row.classList.contains('checked')) {{
                customChecked.push(row.getAttribute('data-custom'));
            }}
        }});
        data.checked = checkedIdx;
        data.customChecked = customChecked;
        saveStored(data);
        updateStats();
    }}

    function bindRowEvents(row) {{
        const cb = row.querySelector('input[type="checkbox"]');
        row.addEventListener('click', (e) => {{
            if (e.target.tagName === 'SMALL') return;
            if (e.target !== cb) cb.checked = !cb.checked;
            if (cb.checked) row.classList.add('checked');
            else row.classList.remove('checked');
            syncToStorage();
        }});
    }}

    function renderCustomItem(text, isChecked) {{
        const ul = document.getElementById('customList');
        const li = document.createElement('li');
        li.className = 'item-row' + (isChecked ? ' checked' : '');
        li.setAttribute('data-custom', text);
        const cb = document.createElement('input');
        cb.type = 'checkbox';
        cb.checked = isChecked;
        const span = document.createElement('span');
        span.textContent = text;
        const delBtn = document.createElement('small');
        delBtn.textContent = '✖ Remove';
        delBtn.style.cssText = 'margin-left:auto; color:var(--danger); cursor:pointer; font-weight:700; padding:0.2rem 0.4rem;';
        delBtn.onclick = (e) => {{
            e.stopPropagation();
            const d = getStored();
            d.custom = (d.custom || []).filter(t => t !== text);
            d.customChecked = (d.customChecked || []).filter(t => t !== text);
            saveStored(d);
            li.remove();
            updateStats();
        }};
        li.appendChild(cb);
        li.appendChild(span);
        li.appendChild(delBtn);
        ul.appendChild(li);
        bindRowEvents(li);
    }}

    function addCustomItem() {{
        const inp = document.getElementById('customInput');
        const val = inp.value.trim();
        if (!val) return;
        const data = getStored();
        if (!data.custom) data.custom = [];
        if (!data.custom.includes(val)) {{
            data.custom.push(val);
            saveStored(data);
            renderCustomItem(val, false);
            inp.value = "";
            updateStats();
        }}
    }}

    function initChecklist() {{
        let data = getStored();
        const params = new URLSearchParams(window.location.search);
        if (params.has('c')) {{
            const fromUrl = params.get('c').split(',').map(x => parseInt(x, 10)).filter(x => !isNaN(x));
            data.checked = fromUrl;
            if (params.has('add')) {{
                const added = params.get('add').split('|').map(s => s.trim()).filter(Boolean);
                added.forEach(item => {{
                    if (!data.custom.includes(item)) data.custom.push(item);
                }});
            }}
            saveStored(data);
        }}

        document.querySelectorAll('.item-row[data-idx]').forEach(row => {{
            const idx = parseInt(row.getAttribute('data-idx'), 10);
            const cb = row.querySelector('input[type="checkbox"]');
            if ((data.checked || []).includes(idx)) {{
                cb.checked = true;
                row.classList.add('checked');
            }}
            bindRowEvents(row);
        }});

        (data.custom || []).forEach(txt => {{
            const isC = (data.customChecked || []).includes(txt);
            renderCustomItem(txt, isC);
        }});

        updateStats();
    }}

    function shareUrl() {{
        const data = getStored();
        const url = new URL(window.location.origin + window.location.pathname);
        if (data.checked && data.checked.length > 0) {{
            url.searchParams.set('c', data.checked.join(','));
        }}
        if (data.custom && data.custom.length > 0) {{
            url.searchParams.set('add', data.custom.join('|'));
        }}
        const shareLink = url.toString();
        if (navigator.clipboard) {{
            navigator.clipboard.writeText(shareLink).then(() => {{
                const btn = document.getElementById('shareBtn');
                btn.textContent = "✅ Link copied!";
                setTimeout(() => {{ btn.textContent = "🔗 Share progress"; }}, 2500);
            }});
        }} else {{
            prompt("Copy this link with the state of your list:", shareLink);
        }}
    }}

    function sendViaEmail() {{
        let body = "{title} (My Toolbelt – mojniezbednik.pl):\\n\\n";
        document.querySelectorAll('.checklist-group').forEach(grp => {{
            const gTitle = grp.querySelector('.group-title').textContent.trim();
            const rows = grp.querySelectorAll('.item-row');
            if (rows.length > 0) {{
                body += "=== " + gTitle + " ===\\n";
                rows.forEach(r => {{
                    const mark = r.classList.contains('checked') ? "[X]" : "[ ]";
                    const txt = r.querySelector('span').textContent.trim();
                    body += `${{mark}} ${{txt}}\\n`;
                }});
                body += "\\n";
            }}
        }});
        body += "Link to the interactive list: " + window.location.href;
        window.location.href = `mailto:?subject=${{encodeURIComponent("{title}")}}&body=${{encodeURIComponent(body)}}`;
    }}

    function resetList() {{
        if (confirm("Are you sure you want to untick all items on this list?")) {{
            const data = getStored();
            data.checked = [];
            data.customChecked = [];
            saveStored(data);
            document.querySelectorAll('.item-row').forEach(r => {{
                r.classList.remove('checked');
                r.querySelector('input[type="checkbox"]').checked = false;
            }});
            if (window.history.replaceState) {{
                window.history.replaceState(null, null, window.location.pathname);
            }}
            updateStats();
        }}
    }}

    initChecklist();
    </script>
    """
    save_file(rel_url, wrap_html(title, f"{title} – interactive checklist that saves your progress, prints on A4/PDF and can be sent by email.", body, rel_url, lang="en"))



KITCHEN_INDEX_EN = f"""
<h1>🍳 Kitchen Reference – Air Fryer Times and Temperatures</h1>
<p>Type a food below to filter the list:</p>
<div class="alert-box"><strong>Tip:</strong> all times are approximate for a single layer in the basket. When cooking poultry, always check the internal temperature with a thermometer (at least 74°C / 165°F).</div>
<label for="q">Search for a food:</label>
<input type="text" id="q" placeholder="🔍 e.g. fries, chicken, salmon, eggs..." oninput="filterCards()">
<div class="grid" id="cards">
{''.join(kitchen_cards_en)}
</div>
<div id="noRes" class="no-results">No matching items. Try a different word.</div>
{FILTER_JS_EN}
"""
all_urls.append(f"{DOMAIN}/en/kitchen/")
save_file("en/kitchen/index.html", wrap_html("Air Fryer Cooking Times and Temperatures Chart", "Approximate air fryer cooking times and temperatures with a built-in timer and doneness checks.", KITCHEN_INDEX_EN, "en/kitchen/", lang="en"))

CHECKLISTS_INDEX_EN = f"""
<h1>🎒 Packing Lists and Checklists – Printable and Interactive</h1>
<p>Tick items off on your phone (your progress is saved on the device), add your own items, print on A4 or send the list by email. Type below to filter:</p>
<label for="q">Search the lists:</label>
<input type="text" id="q" placeholder="🔍 e.g. camp, ski, camping, carry-on, hospital, bikepacking..." oninput="filterCards()">
<div class="grid" id="cards">
{''.join(lists_cards_en)}
</div>
<div id="noRes" class="no-results">No matching checklist.</div>
{FILTER_JS_EN}
"""
all_urls.append(f"{DOMAIN}/en/checklists/")
save_file("en/checklists/index.html", wrap_html("Packing Lists for Trips, Camping and Hobbies – Printable Checklists", "Interactive checklists to tick off on your phone and print on A4/PDF: summer camp, ski trip, camping, carry-on luggage, hospital bag, bikepacking and more.", CHECKLISTS_INDEX_EN, "en/checklists/", lang="en"))

HOME_BODY_EN = f"""
<h1>⚡ My Toolbelt – No-Fluff Calculators, Tables and Checklists</h1>
<p>Quick reference tables and starting parameters with their conditions of use – without endless introductions. Choose a section or search below:</p>
<div class="grid" style="margin-bottom:2rem;">
    <a href="/en/checklists/" class="card cat-card" style="border-color:var(--accent);">
        <span class="badge">{N_LIST_EN} interactive checklists</span>
        <h3>{ICON['lists']}Packing Lists &amp; Checklists</h3>
        <p>Summer camp, ski trip, camping, carry-on, bikepacking, hospital bag (print A4 / PDF)</p>
    </a>
    <a href="/en/kitchen/" class="card cat-card">
        <span class="badge">{N_KUCH_EN} items</span>
        <h3>{ICON['kitchen']}Kitchen &amp; Air Fryer</h3>
        <p>Approximate times, food-safety temperatures (74°C / 165°F for poultry) + a timer that keeps the screen on</p>
    </a>
    <a href="/en/workshop/" class="card cat-card">
        <span class="badge">{N_WARS_EN} items + calculators</span>
        <h3>{ICON['workshop']}Workshop, Renovation &amp; DIY</h3>
        <p>Paint and concrete calculators, tap drill sizes M2–M20, steel heat treatment, 3D printing temperatures</p>
    </a>
    <a href="/en/cycling/" class="card cat-card">
        <span class="badge">{N_ROW_EN} items + calculator</span>
        <h3>{ICON['bike']}Cycling &amp; Bike Service</h3>
        <p>Tyre pressure calculator (hooked / hookless), tubeless sealant amounts, torque specs</p>
    </a>
</div>

<h2>🔍 Search all {N_LIST_EN + N_KUCH_EN + N_WARS_EN + N_ROW_EN} tools, tables and lists</h2>
<label for="q">Type what you're looking for (e.g. paint, concrete, m8, fries, chicken, camping, 40c):</label>
<input type="text" id="q" placeholder="Search e.g. paint, M8, fries, camping, 40c..." oninput="filterCards()">
<div class="grid" id="cards">
{''.join(lists_cards_en + kitchen_cards_en + workshop_cards_en + cycling_cards_en)}
</div>
<div id="noRes" class="no-results">No matching tool found. Check the spelling or go straight to a section above.</div>
<script>
function filterCards() {{
    const q = normStr(document.getElementById('q').value);
    let visible = 0;
    document.querySelectorAll('#cards .card').forEach(c => {{
        const show = normStr(c.textContent).includes(q);
        c.style.display = show ? 'flex' : 'none';
        if (show) visible++;
    }});
    document.getElementById('noRes').style.display = visible === 0 ? 'block' : 'none';
}}
</script>
"""
all_urls.append(f"{DOMAIN}/en/")
all_urls.append(f"{DOMAIN}/en/workshop/")
all_urls.append(f"{DOMAIN}/en/cycling/")
save_file("en/index.html", wrap_html("Quick Calculators, Packing Lists, Air Fryer Times and Workshop Tables", "No-fluff toolbelt: packing checklists for camp and travel, air fryer times, paint and concrete calculators, tap drill sizes and a bike tyre pressure calculator.", HOME_BODY_EN, "en/", lang="en"))

# 12. Strona 404, sitemap.xml (z prawdziwymi datami zmian) oraz robots.txt
NOT_FOUND_BODY = f"""
<h1>404 – Nie ma takiej strony</h1>
<p>Ten adres nie istnieje albo został zmieniony. Wybierz dział lub skorzystaj z wyszukiwarki na stronie głównej.</p>
<div class="grid" style="margin-top:1.5rem;">
    <a href="/" class="card"><h3>⚡ Strona główna i wyszukiwarka</h3></a>
    <a href="/listy/" class="card cat-card"><h3>{ICON['lists']}Listy i Niezbędniki</h3></a>
    <a href="/kuchnia/" class="card cat-card"><h3>{ICON['kitchen']}Kuchnia & Airfryer</h3></a>
    <a href="/warsztat/" class="card cat-card"><h3>{ICON['workshop']}Warsztat, Remont & DIY</h3></a>
    <a href="/rower/" class="card cat-card"><h3>{ICON['bike']}Rower & Serwis</h3></a>
</div>
"""
save_file("404.html", wrap_html("Nie znaleziono strony (404)", "Ta strona nie istnieje. Przejdź do działów MójNiezbędnik.pl.", NOT_FOUND_BODY, noindex=True))

def _lastmod_for(url):
    rel = url[len(DOMAIN):].lstrip("/")
    file_rel = rel + "index.html" if (rel == "" or rel.endswith("/")) else rel
    return BUILD_STATE.get(file_rel, {}).get("lastmod", TODAY)

sitemap_entries = "\n".join([f"  <url><loc>{u}</loc><lastmod>{_lastmod_for(u)}</lastmod></url>" for u in all_urls])
SITEMAP_XML = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{sitemap_entries}
</urlset>"""
save_file("sitemap.xml", SITEMAP_XML)

ROBOTS_TXT = f"""# Wyszukiwarki i asystenci AI (cytują stronę i podają link) - mile widziani
User-agent: *
Allow: /
Disallow: /hit

# Boty zbierające treści wyłącznie do trenowania modeli AI
User-agent: GPTBot
Disallow: /

User-agent: ClaudeBot
Disallow: /

User-agent: CCBot
Disallow: /

User-agent: Google-Extended
Disallow: /

User-agent: Bytespider
Disallow: /

User-agent: Meta-ExternalAgent
Disallow: /

Sitemap: {DOMAIN}/sitemap.xml
"""
save_file("robots.txt", ROBOTS_TXT)
# Pusty plik dla licznika odwiedzin (zapytania /hit trafiają do logu nginx)
with open(os.path.join(BASE_DIR, "hit"), "w") as _f:
    _f.write("")

# 13. Pliki statyczne z repozytorium: favicon, ikona na ekran główny, obrazek do udostępniania
STATIC_DIR = os.path.join(SCRIPT_DIR, "static")
if os.path.isdir(STATIC_DIR):
    for name in sorted(os.listdir(STATIC_DIR)):
        src = os.path.join(STATIC_DIR, name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(BASE_DIR, name))

# 14. Zapis stanu (daty zmian stron) na następne uruchomienie
try:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(BUILD_STATE, f, ensure_ascii=False, indent=0, sort_keys=True)
except OSError as e:
    print(f"Uwaga: nie zapisano {STATE_FILE}: {e}")

print(f"✅ GOTOWE! Wygenerowano łącznie {len(all_urls)} adresów URL w {BASE_DIR}")
