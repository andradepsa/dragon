#!/usr/bin/env python3
"""Dragonfly identifier, same pattern as https://dgfly.pages.dev/.

Display form: Dragonfly-<12 chars>, alphabet A-Z a-z 0-9.
Codes are REGISTERED in the dgfly resolver (build/registrar_codigos.py,
map in build/codigos.json) so the same code resolves at dgfly.pages.dev
and inside Dragon History. Hash below is only a fallback shape.
The old DH-... slug stays only as an internal alias / accepted search input.
"""
import hashlib, re

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
BASE = "https://andradepsa.github.io/dragon/"

def code_for_url(url):
    return "Dragonfly-" + "".join(ALPHABET[b % 62] for b in hashlib.sha256(url.encode()).digest()[:12])

def code_for_alias(alias):
    """Code for one of the 22,216 archive pages (canonical central URL)."""
    return code_for_url(BASE + "central.html#" + alias)

def code_for_page(page):
    """Code for a main page; home canonical URL is the site root."""
    return code_for_url(BASE if page in ("", "index.html") else BASE + page)

MAIN_PAGES = {
    "index.html": "DH-HOME", "biographies.html": "DH-BIOGRAPHIES",
    "topics.html": "DH-HISTORY-TOPICS", "curves.html": "DH-CURVES",
    "search.html": "DH-SEARCH", "sitemap.html": "DH-SITEMAP",
    "central.html": "DH-CENTRAL", "contador.html": "DH-CONTADOR",
    "biography.html": "DH-BIOGRAPHIES-EULER",
    "names.html": "DH-NAMES",
}
MAIN_CODES = {code_for_page(p): p for p in MAIN_PAGES}
# biography.html is Euler's page: its identifier is Euler's archive code.
MAIN_CODES[code_for_alias("DH-BIOGRAPHIES-EULER")] = "biography.html"

def bare(v):
    """Accept Dragonfly-/DRAGONFLY_/DRA./GON~/FLY- variants or bare 12."""
    s = str(v or "").strip()
    m = re.fullmatch(r"(?:dragonfly|dra|gon|fly)[\-_.~]([A-Za-z0-9]{12})", s, re.I)
    if m:
        return m.group(1)
    return s if re.fullmatch(r"[A-Za-z0-9]{12}", s) else ""

def annotate_indice(path):
    """Add the correct Dragonfly code to every indice.json item (22,216).
    DH-... stays as internal alias id. Returns count; asserts uniqueness."""
    import json, pathlib
    path=pathlib.Path(path); d=json.loads(path.read_text(encoding="utf-8"))
    items=d["items"]
    mapa=json.loads((pathlib.Path(__file__).parent/"codigos.json").read_text(encoding="utf-8"))["items"]
    for it in items:
        if it["id"] not in mapa:
            print("AVISO identifier ainda nao registrado pelo vigia, pulando sem travar:", it["id"], flush=True)
            continue
        it["code"]=mapa[it["id"]]
    items[:]=[it for it in items if "code" in it]
    codes=[it["code"] for it in items]
    assert len(codes)==len(set(codes)), "codigos duplicados"
    assert all(re.fullmatch(r"Dragonfly-[A-Za-z0-9]{12}",c) for c in codes)
    path.write_text(json.dumps(d,ensure_ascii=False),encoding="utf-8")
    return len(items)
