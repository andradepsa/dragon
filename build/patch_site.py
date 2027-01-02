#!/usr/bin/env python3
"""Atualizacao rapida: aplica paginas alteradas sobre _site ja publicado
(artefato da rodada anterior), sem rebaixar o ZIP inteiro.
Copia modelo/*.html, regenera central.html (letras/secao) e contador."""
import json, pathlib, shutil, subprocess, sys
BASE = pathlib.Path.cwd()
site = BASE / "_site"
assert (site / "index.html").exists(), "_site nao encontrado"
for f in sorted((BASE / "modelo").glob("*.html")):
    if f.name in ("central.html", "cadastro.html", "projects.html"):  # central antiga fora: All Projects separado
        continue
    shutil.copy2(f, site / f.name)
(BASE / "producao/volumes/vol-01").mkdir(parents=True, exist_ok=True)
subprocess.run([sys.executable, "build/gerar_central.py"], check=True)
shutil.copy2(BASE / "producao/central.html", site / "central.html")
shutil.copy2(BASE / "modelo/dragon-pdf.js", site / "dragon-pdf.js")
shutil.copy2(BASE / "modelo/all-projects.js", site / "all-projects.js")
(site / "cadastro.html").unlink(missing_ok=True)
(site / "projects.html").unlink(missing_ok=True)
_cad = BASE / "cadastro/index.html"
if _cad.exists():
    (site / "cadastro").mkdir(exist_ok=True); shutil.copy2(_cad, site / "cadastro/index.html")
# fotos das paginas novas: novos-img/ -> _site/ (mesmo caminho do JSON)
_ni=BASE/"novos-img"
if _ni.exists():
    for _f in _ni.rglob("*"):
        if _f.is_file():
            _d=site/_f.relative_to(_ni); _d.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(_f,_d)
# aprovados do vigia (novos/*.json) entram tambem no quick patch:
# cadastro direto no indice/chunk do _site publicado (dedup por id/src)
import subprocess as _spn
if (site / "indice.json").exists() and (BASE / "build/adicionar_novos.py").exists():
    _r = _spn.run([sys.executable, "build/adicionar_novos.py",
                   "--indice", str(site / "indice.json")],
                  capture_output=True, text=True)
    print("adicionar_novos(patch):", _r.stdout.strip()[:500], _r.stderr.strip()[:300])
    assert _r.returncode in (0, 1), _r.returncode
# identificador correto padrao dgfly em TODAS as 22.216 (Paulo 2026-12-31):
# Dragonfly-<12> no indice; DH-... fica so apelido interno/busca
sys.path.insert(0, str(BASE / "build"))
from identificador import annotate_indice as _annotate
_n_id = _annotate(site / "indice.json")
assert _n_id >= 22216, _n_id

sys.path.insert(0, str(BASE / "build"))
from contador import gerar as gerar_contador
files = [p for p in site.rglob("*") if p.is_file()]
man = {}
try:
    man = json.loads((site / "manifesto.json").read_text(encoding="utf-8")).get("totals", {})
except Exception:
    pass
gerar_contador(site, {"files": len(files) + 2,
                      "bytes": sum(p.stat().st_size for p in files),
                      "pdfs_missing": 574, "pdf_bytes_missing": 672195488,
                      "items": man.get("items", 22216),
                      "words": man.get("words", 15053327),
                      "image_refs": man.get("image_refs", 30382),
                      "unique_images": man.get("unique_image_files", 16464)})
# prova minima: letras linkadas + central le letra
for nome in ("biographies.html",):
    t = (site / nome).read_text(encoding="utf-8")
    assert t.count("data-letter=") == 26 and 'id="letter-list"' in t, nome
    # Biographies (Paulo 2027-01-01): resultado da letra logo abaixo do
    # alfabeto (clique nao parece pagina vazia), delta mesclado (pagina
    # nova entra na lista) e navegacao fora da lista de pessoas
    assert t.index('id="letter-list"') < t.index("Featured biography"), nome
    assert "delta/indice.json" in t and "navegacao nao e pessoa" in t, nome
    assert "No biographies under" in t, nome
central = (site / "central.html").read_text(encoding="utf-8")
assert "URLSearchParams" in central
# trava anti-regressao 2026-12-31: JS com declaracao duplicada morre inteiro
# (central travada em "Loading index..."). Nunca publicar script invalido.
import re as _re, subprocess as _sp, tempfile as _tf
for _f in sorted(site.glob("*.html")):
    for _js in _re.findall(r"<script>(.*?)</script>", _f.read_text(encoding="utf-8"), _re.S):
        # let repetido em escopos separados (for) e valido; quem julga
        # duplicacao real no mesmo escopo e o node --check abaixo.
        with _tf.NamedTemporaryFile("w", suffix=".js", delete=False) as _t:
            _t.write(_js); _tmp = _t.name
        _r = _sp.run(["node", "--check", _tmp], capture_output=True, text=True)
        if _r.returncode != 0 and "node" not in _r.stderr.lower()[:20]:
            raise AssertionError((_f.name, _r.stderr[:400]))
assert central.count("let view=") == 1 and "view='all'" not in central
# trava 2027-01-01 Chronological: p=p.replace dentro de for(const p) lancava
# TypeError, renderItem morria e a central mostrava "Could not load chunk"
# (commit 97928a3, revertido). Nunca atribuir a variavel const do loop.
assert "p=p.replace" not in central and 'class="jumpyears"' in central and "SEM-JUMP-YEAR" not in central, "Chronological anos juntos numa linha igual original, sem quebrar carregamento"
assert "DH-BMC-SPEAKERS-ALL" in central and "DH-BMC-SPEAKERS-SPECIAL" in central and "DH-BMC-SPEAKERS-MORNING" in central and "DH-BMC-SPEAKERS-PLENARY" in central and "Jump to section:" in central, "BMC pagina por pagina jump+anos juntos (Paulo 2027-01-01)"
assert "chron-side" in central and "Other Indexes" in central and "Dragonfly-M8nVvF45DRxt" in central, "Chronological disposicao original barra lateral com links (Paulo aprovou)"
# Names pacote de uma vez (Paulo aprovou 2027-01-01): inicial Jump to letter
# + tabelinha sem Alphabetical Index/cards; letras com barra lateral e Jump
# junto; link Names na frente do A so no Alphabetical index da pagina
# inicial Biographies (Paulo 2027-01-01, fora de Other indexes e do
# Site Map; letras das outras paginas sem alterar; A-Z como estava,
# sem Ordering Index em nenhuma pagina deste pacote)
_names=(site/"names.html").read_text(encoding="utf-8")
assert _names.count("Jump to letter")==1 and "Alphabetical Index" not in _names and "Ordering Index" not in _names, "Names inicial aprovada"
assert all(f"central.html#" in _names and f'">{_L}</a>' in _names for _L in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"), "Names tabelinha A-Z"
_bio=(site/"biographies.html").read_text(encoding="utf-8")
assert '<div class="alpha"><a class="names-link" href="names.html">Names</a> <a href="#letter-A" data-letter="A">A</a>' in _bio and ".alpha a.names-link{display:inline-block;color:var(--teal);border:1px solid var(--teal);border-radius:999px" in _bio and ".alpha{white-space:nowrap;overflow-x:auto}" in _bio and _bio.count('href="names.html"')==1 and "Ordering Index" not in _bio and _bio.count("data-letter=")==26, "Names na frente do A so no Alphabetical index da biographies inicial, fora de Other indexes/Site Map, outras letras intactas"
assert "DH-BIOGRAPHIES-LETTER-[A-Z]" in central and "chronSide(true)" in central and "Bojarski, Bogdan (1931 - 2018)" in central, "Names letras barra lateral/jump/alias"
assert "Ordering Index" not in central, "sem Ordering Index no pacote Names"
assert (site / "contador.html").exists()
assert len(files) + 2 > 21000, f"counter arquivos {len(files)+2} <= 21000: site incompleto"  # >21000, nunca <21000 invertido
print(json.dumps({"patched": True, "files": len(files) + 2}))

# auditoria 2026-12-31: nada de MODEL, links mortos ou busca generica nos cards
for _f in sorted(site.glob("*.html")):
    _t=_f.read_text(encoding="utf-8")
    assert "MODEL" not in _t, (_f.name,"MODEL")
    assert "section=HistTopics&q=" not in _t and "section=Curves&q=" not in _t, _f.name
assert "DH-HISTTOPICS-CATEGORY-AFRICAN" in (site/"topics.html").read_text(encoding="utf-8")
assert "DH-CURVES-ASTROID" in (site/"curves.html").read_text(encoding="utf-8")
# hubs 3 niveis (Paulo 2027-01-01): toda categoria com card, sem duplicado
_top=(site/"topics.html").read_text(encoding="utf-8"); _cur=(site/"curves.html").read_text(encoding="utf-8")
for _m in ("CATEGORY-AFRICAN-AMERICAN","CATEGORY-OTHER","CATEGORY-OUTINGS"): assert _m in _top,_m
assert "CATEGORY-AFRICAN-AMERICAN" in (site/"biographies.html").read_text(encoding="utf-8")
assert _cur.count("DH-CURVES-DEFINITIONS\"")==1 and "63 named curves" in _cur
assert "<b>41</b><span>Sections</span>" in (site/"index.html").read_text(encoding="utf-8")
assert 'class="card" href="central.html#' in central and "hub sem derivado/applet/letra vazia" in central
assert "applet/navegacao nao e Related" in central
assert "titulo vazio: legivel do id" in central  # hubs 50: 142 titulos vazios sem codigo cru
# cadastro: secoes REGENERADAS do indice publicado, nunca da fonte copiada
# (run 53162768424, commit 918c9f6d: cadastro/index.html no repo estava
# velho, 14 <option>, e a trava das 41 derrubou o deploy inteiro; o local
# tinha 47 options mas nao foi pushado junto). Programa corrige sozinho:
# fonte velha nao derruba mais, e secao nova do vigia entra automatico.
_cad_pub=site/"cadastro/index.html"
if _cad_pub.exists() and (site/"indice.json").exists():
    import html as _html
    _secs=sorted({i.get("section") for i in json.loads((site/"indice.json").read_text(encoding="utf-8"))["items"] if i.get("section")})
    _opts="".join(f"<option>{_html.escape(s)}</option>" for s in _secs)
    _ct,_nsub=_re.subn(r'(<select id="section">).*?(</select>)',lambda m:m.group(1)+_opts+m.group(2),_cad_pub.read_text(encoding="utf-8"),flags=_re.S)
    assert _nsub==1,"cadastro publicado sem select#section"
    _ct=_re.sub(r"Section \(\d+ sections",f"Section ({len(_secs)} sections",_ct)
    _cad_pub.write_text(_ct,encoding="utf-8")
    print(json.dumps({"cadastro_secoes_do_indice":len(_secs)}))
assert _cad_pub.exists() and _cad_pub.read_text(encoding="utf-8").count("<option>")>=41, f"cadastro publicado sem as 41 secoes: {_cad_pub.read_text(encoding='utf-8').count('<option>') if _cad_pub.exists() else 'ausente'} options"  # hubs 50: trava no arquivo que publica, nao no cadastro.html apagado
assert "linkHref" in central and "IDSET" in central and 'id="more"' in central
# autor limpo 2026-12-31: isolado, sem hero/busca/abas/cartoes, Related so interno
assert "function isolate(on)" in central and "isolate(true)" in central and 'id="sectitle"' in central
assert "target=\"_blank\"" not in central and "## Quick Info" in central and "class=\"related\"" in central
assert "if(h)openItem(h);else show();" in central  # nao monta grade antes do autor
# limpo 2026-12-31 (Paulo): sem abas/botoes topo, sem badge/hero, menu so 5 links, cada pagina so o seu
for _f in sorted(site.glob("*.html")):
    _t=_f.read_text(encoding="utf-8")
    for _bad in ('id="tabs"','function tabs','class="badge"','One central page','FULL ARCHIVE'):
        assert _bad not in _t, (_f.name,_bad)
    assert _t.count("<nav")<=1, (_f.name,"nav duplicada")
assert "Search Dragon History" in central and "let view=PARAMS.get('section')||''" in central
# menu topo exato (Paulo 2026-12-31): Home Biographies History Topics Curves Site Map (sem Search, sem Upload counter)
for _f in sorted(site.glob("*.html")):
    _t=_f.read_text(encoding="utf-8")
    for _l in ("Home","Biographies","History Topics","Curves","Site Map"):
        assert f">{_l}</a>" in _t, (_f.name,_l)
# menu superior sem Search (Paulo 2026-12-31)
for _f in sorted(site.glob("*.html")):
    for _nav in _re.findall(r"<nav[^>]*>.*?</nav>",_f.read_text(encoding="utf-8"),_re.S):
        assert ">Search</a>" not in _nav and ">Upload counter</a>" not in _nav, (_f.name,"Search/Upload counter no menu")
_sm=(site/"sitemap.html").read_text(encoding="utf-8")
assert _sm.count("central.html?section=")==41 and "Dragonfly-5ocodAEyzrQd" in _sm
# Names fora do Site Map (Paulo cancelou 2027-01-01: faz parte de Biographies)
assert "names.html" not in _sm, "Names nao entra no Site Map"
# Dragon History rodape/Site Map (Paulo 2026-12-31): oficial/perene GitHub, fly10 so endereco facil
for _f in sorted(site.glob("*.html")):
    assert "https://andradepsa.github.io/dragon/" in _f.read_text(encoding="utf-8") and "https://fly10.pages.dev/" in _f.read_text(encoding="utf-8"), (_f.name,"Dragon History oficial/facil fora do rodape")

# rodape limpo/organizado 2026-12-31 (Paulo: feio, organizar): links curtos
# com nome, sem URL longa escrita, fly10 so endereco facil discreto
for _f in sorted(site.glob("*.html")):
    _t=_f.read_text(encoding="utf-8")
    assert 'class="foot-brand"' in _t and 'class="foot-links"' in _t and 'class="foot-easy"' in _t, (_f.name,"rodape limpo")
    assert ">0009-0007-6299-2008</a>" not in _t and "Dragon History: andradepsa" not in _t, (_f.name,"URL longa no rodape")
    assert _t.count("<nav")<=1, (_f.name,"nav duplicada rodape")
assert "text-align:justify" in central and "const linkify=" in central
# formatacao paginas principais 2026-12-31: CSS unico, menu em abas igual,
# contador no mesmo padrao (header/nav/main/footer), responsivo, foco visivel
_main=("index.html","biographies.html","topics.html","curves.html","search.html","sitemap.html","biography.html")
_css={_re.search(r"<style>(.*?)</style>",(site/_n).read_text(encoding="utf-8"),_re.S).group(1) for _n in _main}
assert len(_css)==1, "CSS das paginas principais divergiu"
for _n in _main+("contador.html",):
    _t=(site/_n).read_text(encoding="utf-8")
    assert _t.count('aria-current="page"')==(0 if _n in ("search.html","contador.html") else 1), (_n,"aria-current")
    assert "<header>" in _t and "<main>" in _t and "<footer>" in _t, (_n,"estrutura")
    assert "@media(max-width:760px)" in _t and "a:focus-visible" in _t, (_n,"responsivo/foco")
_cont=(site/"contador.html").read_text(encoding="utf-8")
assert 'class="tablewrap"' in _cont and "Page ID: Dragonfly-L8UQJ94CQXlH" in _cont
assert "nav a{color:#fff;padding:11px 16px" in central and "ul.cols{columns:2" in central
assert 'class="portrait-img"' in (site/"biography.html").read_text(encoding="utf-8")
assert "on african mathematics" not in (site/"topics.html").read_text(encoding="utf-8")
assert "on astroid" not in (site/"curves.html").read_text(encoding="utf-8")
# home Paulo 2026-12-31: sem hero grande, so titulo+menu, destaques aleatorios
_home=(site/"index.html").read_text(encoding="utf-8")
assert 'class="hero"' not in _home and "built mathematics" not in _home and _home.count("central.html#DH-BIOGRAPHIES-")>=6
for _n in _main[1:]:
    assert 'class="hero"' not in (site/_n).read_text(encoding="utf-8"), (_n,"hero fora da home")
# home retangulo fechado 2026-12-31: grade completa sem buraco ultima linha
for _must in (".grid.doors{grid-template-columns:repeat(4,1fr)}",
              ".people{grid-template-columns:repeat(6,1fr)}",
              "@media(max-width:1020px){.grid.doors{grid-template-columns:repeat(2,1fr)}.people{grid-template-columns:repeat(3,1fr)}"):
    assert _must in _home, ("home grade",_must)
assert _home.count('class="card"')==4 and _home.count('class="person"')==6
# home sem A-Z repetido + destaques aleatorios diferentes a cada abertura
assert "data-letter=" not in _home and "Biographies A–Z" not in _home
for _must in ("PEOPLE_POOL","dh-people-last","Math.random()",'id="people"'):
    assert _must in _home, ("home aleatorio",_must)
print(json.dumps({"audit_asserts": True}))
# OfTheDay limpo 2026-12-31: sem slug, sem 'Ⓟ' solto, Born/Died em lista,
# poster linkado, navegacao dia anterior/seguinte, sem Related deslocado
for _must in ("const ofdBody=it=>","Mathematicians of the Day",'class="daylist"',"posterlink","Whole year","Quotation of the day"):
    assert _must in central, ("OfTheDay",_must)
assert "t.startsWith('Ⓟ')" in central and "it.section==='OfTheDay')return ''" in central

# Glossary leve 2026-12-31 (Paulo: abriu e travou): por letra, busca de
# verbete, link direto ao termo, sem renderizar 458 verbetes de uma vez
for _must in ("function glossaryBody(it)","function initGlossary(anchor)",'class="glossnav"','id="glossq"',"DH-GLOSSARY-'","content-visibility:auto"):
    assert _must in central, ("Glossary",_must)
assert "it.section==='Glossary'" in central

# identificador CORRETO padrao dgfly (Paulo 2026-12-31): Dragonfly-<12>,
# selo no topo abaixo do titulo + Page ID no rodape; DH- so apelido de busca
for _f in sorted(site.glob("*.html")):
    _t=_f.read_text(encoding="utf-8")
    assert _re.search(r'class="foot-id">Page ID: Dragonfly-[A-Za-z0-9]{12}<',_t), (_f.name,"Page ID Dragonfly")
    assert "Page ID: DH-" not in _t, (_f.name,"Page ID DH antigo")
for _n in _main+("contador.html",):
    _t=(site/_n).read_text(encoding="utf-8")
    assert _re.search(r'Identifier: <code>Dragonfly-[A-Za-z0-9]{12}</code>',_t), (_n,"selo topo")
assert 'id="idsearch"' in _home and 'id="idq"' in _home and "Dragonfly-vs2s5VJ4qnmq" in _home and "Identifier not found" in _home
assert "permanent identifier" in _home and "shown at the top" in _home
assert central.count('class="idline">Identifier:')>=2  # abaixo do titulo do item + fim
assert "x.code==='Dragonfly-'" in central and "it._code=ix.code" in central
_ind=json.loads((site/"indice.json").read_text(encoding="utf-8"))["items"]
assert len(_ind)>=22216 and len({i["code"] for i in _ind})==len(_ind)
_by={i["id"]:i["code"] for i in _ind}
assert _by["DH-BIOGRAPHIES-EULER"]=="Dragonfly-vs2s5VJ4qnmq"
assert _by["DH-BIOGRAPHIES-ABELLANAS"].startswith("Dragonfly-")

# rodape-fonte unico: toda pagina com rodape igual a build/rodape.py
sys.path.insert(0, str(BASE / "build"))
from rodape import rodape as _rodape_unico
for _f in sorted(site.glob("*.html")):
    _t=_f.read_text(encoding="utf-8")
    _dh=_re.search(r'Page ID: (Dragonfly-[A-Za-z0-9]{12})',_t).group(1)
    assert _rodape_unico(_dh) in _t, (_f.name,"rodape fora da fonte unica")

# Paulo 2026-12-31: categorias entram, link abaixo identificador, botao PDF
assert "openCategory" in central and "CATCODE" in central and "Dragonfly-EtEI89PGGJgl" in central
assert central.count('class="idlink"')>=2 and "attachButton" in central and (site/"dragon-pdf.js").exists()
for _f in sorted(site.glob("*.html")):
    assert 'class="idlink"><a href="https://dgfly.pages.dev/">' in _f.read_text(encoding="utf-8"), (_f.name,"link abaixo identificador")
print(json.dumps({"categories_pdf_link": True}))
# THIS LINK + selos Miller 2026-12-31: fila na ordem, destino externo/interno/
# arquivo, miniatura clicavel; sem isso volta texto morto/selo sem imagem
for _must in ("resolveThisUrl","thisQueue","image_links","imgTag","t==='THIS LINK'"):
    assert _must in central, ("THIS LINK/selos",_must)
print(json.dumps({"this_link_selos": True}))

assert "pdfs-historicos-v1" in central, "PDF historico sem Release"
print(json.dumps({"pdf_release_link": True}))

# Correcao permanente no build/patch (Paulo 2027-01-01): verificar_paginas
# roda sobre o _site inteiro antes de publicar; trava reprova o deploy.
# (No Vigia diario a mesma trava roda nos novos via gerar_delta.)
if (site / "dados").is_dir() and (BASE / "build/verificar_paginas.py").exists():
    _rv = subprocess.run([sys.executable, "build/verificar_paginas.py", str(site)],
                         capture_output=True, text=True)
    print(_rv.stdout)  # inteiro: corte escondia APOSTROFO/LINK do resumo
    assert _rv.returncode == 0, "verificar_paginas TRAVA FALHOU no _site: nao publica"
    print(json.dumps({"verificar_paginas_site": "TRAVA OK"}))
# Auditoria permanente no build completo (producao/ existe no pages.yml;
# no patch rapido nao): auditar + curves + topics imprimem padroes p/
# historico do run; quem trava publicacao e o verificar_paginas acima.
if (BASE / "producao/dados").is_dir():
    for _prog in ("auditar.py", "test_curves.py", "test_topics_17.py", "test_hubs_50.py"):
        _ra = subprocess.run([sys.executable, f"build/{_prog}", "producao"],
                             capture_output=True, text=True)
        print(_prog, "exit", _ra.returncode)
        print((_ra.stdout or "")[-1500:])
        if _ra.returncode != 0:
            print(_prog, "ERRO auditoria (nao trava):", (_ra.stderr or "")[-500:])
