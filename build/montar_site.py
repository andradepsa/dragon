#!/usr/bin/env python3
"""Monta _site (GitHub Pages) a partir de producao/volumes.
Inclui paginas, central, indice, manifesto, todos os JSON e todos os
arquivos nao-PDF dos volumes (fotos etc.). PDFs (672 MB) ficam para o
volume seguinte: somados passariam do limite de 1 GB do Pages."""
import pathlib, shutil, json, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from contador import gerar as gerar_contador, etapa
BASE = pathlib.Path.cwd()
site = BASE / "_site"
if site.exists():
    shutil.rmtree(site)
site.mkdir()
n = total = pdfs = pdf_bytes = 0
for vol in sorted((BASE / "producao/volumes").glob("vol-*")):
    for p in vol.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(vol)
        if p.suffix.lower() == ".pdf":
            pdfs += 1; pdf_bytes += p.stat().st_size
            continue
        dst = site / rel
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)
        n += 1
        total += p.stat().st_size
# central de producao (gerar_central) por cima da do modelo
shutil.copy2(BASE / "producao/central.html", site / "central.html")
# contador: quanto subiu / quanto falta (contador.html + contador.json)
man={}
try: man=json.loads((site/"manifesto.json").read_text(encoding="utf-8")).get("totals",{})
except Exception: pass
gerar_contador(site, {"files": n+2, "bytes": total, "pdfs_missing": pdfs,
  "pdf_bytes_missing": pdf_bytes, "items": man.get("items",22216),
  "words": man.get("words",15053327), "image_refs": man.get("image_refs",30382),
  "unique_images": man.get("unique_image_files",16464)})
for nome in ("index.html","central.html"):
    f=site/nome; t=f.read_text(encoding="utf-8")
    if "contador.html" not in t:
        f.write_text(t.replace("</footer>",' <a href="contador.html">Upload counter</a></footer>',1)
                     if "</footer>" in t else t.replace("</body>",'<p><a href="contador.html">Upload counter</a></p></body>',1),
                     encoding="utf-8")
etapa(4,7,"Build site + counter",n,n+pdfs,"files")
print(json.dumps({"files": n, "bytes": total, "pdfs_deferred": pdfs, "pdf_bytes_deferred": pdf_bytes}))
assert (site / "index.html").exists() and (site / "central.html").exists()
assert "DH-HOME" in (site / "index.html").read_text(encoding="utf-8")
