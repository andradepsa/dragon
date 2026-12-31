#!/usr/bin/env python3
"""Monta _site (GitHub Pages) a partir de producao/volumes.
Inclui paginas, central, indice, manifesto, todos os JSON e todos os
arquivos nao-PDF dos volumes (fotos etc.). PDFs (672 MB) ficam para o
volume seguinte: somados passariam do limite de 1 GB do Pages."""
import pathlib, shutil, json
BASE = pathlib.Path.cwd()
site = BASE / "_site"
if site.exists():
    shutil.rmtree(site)
site.mkdir()
n = total = pdfs = 0
for vol in sorted((BASE / "producao/volumes").glob("vol-*")):
    for p in vol.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(vol)
        if p.suffix.lower() == ".pdf":
            pdfs += 1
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
print(json.dumps({"files": n, "bytes": total, "pdfs_deferred": pdfs}))
assert (site / "index.html").exists() and (site / "central.html").exists()
assert "DH-HOME" in (site / "index.html").read_text(encoding="utf-8")
