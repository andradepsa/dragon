#!/usr/bin/env python3
"""Contador Dragon History: etapas, quanto subiu, quanto falta.

Uso no workflow (cada etapa imprime 1 linha + tabela no Step Summary):
  python3 build/contador.py etapa <n> <total_etapas> "<nome>" <feito> <total> <unidade>
Ex.: python3 build/contador.py etapa 2 7 "Download ZIP" 1224395985 1224395985 bytes

Uso no site (chamado por montar_site.py): gerar(site_dir, dados) grava
contador.json + contador.html dentro do _site, com totais, % e o que falta.
Site estatico nao ve o upload ao vivo: durante a subida quem mostra e o
log/Summary do Actions; depois de publicado, contador.html mostra o final.
"""
import html, json, os, pathlib, sys, datetime

TOTAL_ZIP_BYTES = 1224395985
TOTAL_ITEMS = 22216

def pct(feito, total):
    return round(100.0 * feito / total, 2) if total else 100.0

def fmt(n):
    return f"{int(n):,}"

def etapa(n, total_etapas, nome, feito, total, unidade):
    falta = max(total - feito, 0)
    linha = (f"[contador] etapa {n}/{total_etapas} {nome}: "
             f"{fmt(feito)}/{fmt(total)} {unidade} ({pct(feito,total)}%) | falta {fmt(falta)} {unidade}")
    print(linha, flush=True)
    resumo = os.environ.get("GITHUB_STEP_SUMMARY")
    if resumo:
        with open(resumo, "a", encoding="utf-8") as f:
            f.write(f"| {n}/{total_etapas} | {nome} | {fmt(feito)}/{fmt(total)} {unidade} "
                    f"| {pct(feito,total)}% | falta {fmt(falta)} |\n")
    return linha

def gerar(site_dir, dados):
    """dados: files, bytes, pdfs_missing, pdf_bytes_missing, items, words,
    image_refs, unique_images (o que houver; resto usa o total conhecido)."""
    site = pathlib.Path(site_dir)
    files = int(dados.get("files", 0)); pdfs = int(dados.get("pdfs_missing", 0))
    items = int(dados.get("items", TOTAL_ITEMS))
    c = {
        "project": "Dragon History", "id": "DH-CONTADOR",
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "stages": [
            {"n": 1, "name": "Checkout", "status": "done"},
            {"n": 2, "name": "Download ZIP (Archive.org)", "status": "done",
             "done": TOTAL_ZIP_BYTES, "total": TOTAL_ZIP_BYTES, "unit": "bytes"},
            {"n": 3, "name": "Extract full text to JSON", "status": "done",
             "done": items, "total": TOTAL_ITEMS, "unit": "pages"},
            {"n": 4, "name": "Build site + counter", "status": "done",
             "done": files, "total": files + pdfs, "unit": "files"},
            {"n": 5, "name": "Configure Pages", "status": "done"},
            {"n": 6, "name": "Upload Pages artifact", "status": "done"},
            {"n": 7, "name": "Deploy Pages", "status": "done"},
        ],
        "uploaded": {"files": files, "bytes": int(dados.get("bytes", 0)),
                     "pages": items, "words": int(dados.get("words", 0)),
                     "image_refs": int(dados.get("image_refs", 0)),
                     "unique_images": int(dados.get("unique_images", 0))},
        "missing": {"pdf_files": pdfs, "pdf_bytes": int(dados.get("pdf_bytes_missing", 0)),
                    "pages": max(TOTAL_ITEMS - items, 0),
                    "note": "PDFs deferred to next volume (Pages 1 GB limit)"},
        "percent": {"pages": pct(items, TOTAL_ITEMS),
                    "files": pct(files, files + pdfs)},
    }
    (site / "contador.json").write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
    linhas = "".join(
        f"<tr><td>{s['n']}/7</td><td>{html.escape(s['name'])}</td><td>{html.escape(str(s['status']))}</td>"
        f"<td>{fmt(s['done']) + '/' + fmt(s['total']) + ' ' + s['unit'] if 'done' in s else '-'}</td></tr>"
        for s in c["stages"])
    # mesma formatacao das paginas principais: CSS lido do modelo (home)
    import re as _re
    _css = ""
    for _cand in (pathlib.Path.cwd() / "modelo/index.html",
                  pathlib.Path(__file__).resolve().parent.parent / "modelo/index.html"):
        if _cand.exists():
            _m = _re.search(r"<style>(.*?)</style>", _cand.read_text(encoding="utf-8"), _re.S)
            if _m:
                _css = _m.group(1); break
    assert _css, "CSS do modelo nao encontrado p/ contador"
    pagina = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Upload counter — Dragon History | Dragonfly</title>
<meta name="dragon-history-id" content="DH-CONTADOR">
<meta name="description" content="Dragon History upload counter: files, pages, words and images published, and what is still missing.">
<style>{_css}
.bar i{{width:{c['percent']['files']}%}}</style></head>
<body data-dragon-history-id="DH-CONTADOR">
<header><div class="top"><div class="logo">DH</div><div class="brand">
<h1>Dragon History</h1><p>HISTORY OF MATHEMATICS &nbsp;·&nbsp; PART OF THE DRAGONFLY PROJECT</p></div></div>
<nav><a class="" href="index.html">Home</a><a class="" href="biographies.html">Biographies</a><a class="" href="topics.html">History Topics</a><a class="" href="curves.html">Curves</a><a class="" href="sitemap.html">Site Map</a></nav></header>
<main>
<div class="crumb"><a href="index.html">Home</a> › Upload counter</div>
<section class="pagehead"><h2>Upload counter</h2>
<p><strong>{fmt(files)} files uploaded</strong> ({fmt(c['uploaded']['bytes'])} bytes) ·
<strong>{fmt(items)}/{fmt(TOTAL_ITEMS)} pages</strong> ({c['percent']['pages']}%) ·
{fmt(c['uploaded']['words'])} words · {fmt(c['uploaded']['unique_images'])} images</p></section>
<div class="bar"><i></i></div><p>{c['percent']['files']}% of files</p>
<p><strong>Still missing:</strong> {fmt(pdfs)} PDF files ({fmt(c['missing']['pdf_bytes'])} bytes),
deferred to the next volume (Pages 1 GB limit). Missing pages: {fmt(c['missing']['pages'])}.</p>
<div class="tablewrap"><table><tr><th>Stage</th><th>Name</th><th>Status</th><th>Done / total</th></tr>{linhas}</table></div>
<p>During an upload, live progress is in the GitHub Actions log and step summary;
this page shows the final count of the published site. Data: <a href="contador.json">contador.json</a></p>
</main>
<footer><strong style="color:#fff">Dragon History</strong> — History of Mathematics, part of the Dragonfly project<br>
ORCID <a href="https://orcid.org/0009-0007-6299-2008">0009-0007-6299-2008</a> · <a href="https://andradepsa.github.io/MATEMATICO10/">Matematico 10</a> · <a href="https://andradepsa.github.io/fly/stats.html">Dragonfly Statistics</a> · <a href="https://busca-cv-lattes.cnpq.br/curriculo/7286865766488458">Lattes</a> · <a href="https://andradepsa.github.io/dragon/">Dragon History</a> (easy address: <a href="https://fly10.pages.dev/">fly10.pages.dev</a>)<br>
<span style="opacity:.75">Source text adapted from the MacTutor History of Mathematics Archive (J. J. O'Connor &amp; E. F. Robertson), licensed under <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. Images and Extras pages may carry separate rights.</span></footer>
</body></html>"""
    (site / "contador.html").write_text(pagina, encoding="utf-8")
    print(f"[contador] site: {fmt(files)} arquivos, {fmt(items)}/{fmt(TOTAL_ITEMS)} paginas "
          f"({c['percent']['pages']}%), falta {fmt(pdfs)} PDFs", flush=True)
    return c

if __name__ == "__main__":
    if len(sys.argv) == 8 and sys.argv[1] == "etapa":
        etapa(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4],
              int(sys.argv[5]), int(sys.argv[6]), sys.argv[7])
    else:
        print(__doc__); sys.exit(2)
