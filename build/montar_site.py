#!/usr/bin/env python3
"""Monta _site (GitHub Pages) a partir de producao/volumes.
Inclui paginas, central, indice, manifesto, todos os JSON e todos os
arquivos nao-PDF dos volumes (fotos etc.). PDFs (672 MB) ficam para o
volume seguinte: somados passariam do limite de 1 GB do Pages."""
import pathlib, shutil, json, sys
for _d in (pathlib.Path(__file__).parent, pathlib.Path.cwd()/"build", pathlib.Path.cwd()):
    if str(_d) not in sys.path: sys.path.insert(0, str(_d))
from contador import gerar as gerar_contador, etapa
BASE = pathlib.Path.cwd()
# aprovados do vigia (novos/*.json) entram no site: cadastro no indice/chunk
# do volume ANTES da copia (barrado nao entra e nao bloqueia o resto)
import subprocess as _sp0
_ind_vol = BASE / "producao/volumes/vol-01/indice.json"
if _ind_vol.exists() and (BASE / "build/adicionar_novos.py").exists():
    _r = _sp0.run([sys.executable, "build/adicionar_novos.py",
                   "--indice", str(_ind_vol)], capture_output=True, text=True)
    print("adicionar_novos(montar):", _r.stdout.strip()[:500], _r.stderr.strip()[:300])
    assert _r.returncode in (0, 1), _r.returncode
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
        if str(rel)=="cadastro.html": continue  # telinha: cadastro/index.html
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
# telinha de cadastro na pastinha propria (Paulo: facil de achar)
_cad=BASE/"cadastro/index.html"
if _cad.exists():
    (site/"cadastro").mkdir(exist_ok=True); shutil.copy2(_cad,site/"cadastro/index.html")
# botao Download PDF: sem isto attachButton quebra no build completo
shutil.copy2(BASE / "modelo/dragon-pdf.js", site / "dragon-pdf.js")
shutil.copy2(BASE / "modelo/all-projects.js", site / "all-projects.js")
# contador: quanto subiu / quanto falta (contador.html + contador.json)
man={}
try: man=json.loads((site/"manifesto.json").read_text(encoding="utf-8")).get("totals",{})
except Exception: pass
gerar_contador(site, {"files": n+2, "bytes": total, "pdfs_missing": pdfs,
  "pdf_bytes_missing": pdf_bytes, "items": man.get("items",22216),
  "words": man.get("words",15053327), "image_refs": man.get("image_refs",30382),
  "unique_images": man.get("unique_image_files",16464)})
# trava counter na direcao certa: site completo tem >21.000 arquivos
# (21071 = 97.35% com 574 PDFs fora); <21000 e erro invertido, nao trava
assert n > 21000, f"counter arquivos {n} <= 21000: site incompleto"
etapa(4,7,"Build site + counter",n,n+pdfs,"files")
print(json.dumps({"files": n, "bytes": total, "pdfs_deferred": pdfs, "pdf_bytes_deferred": pdf_bytes}))
assert (site / "index.html").exists() and (site / "central.html").exists()
from identificador import annotate_indice as _ann
assert _ann(site / "indice.json") >= 22216
assert "Dragonfly-yNVBB9TYVoQF" in (site / "index.html").read_text(encoding="utf-8")

# verificacao pre-publicacao no build completo tambem (Paulo: so sobe aprovado):
# patch_site aplica modelo atual + todas as travas anti-regressao sobre _site
import subprocess as _sp
_sp.run([sys.executable, "build/patch_site.py"], check=True)
