#!/usr/bin/env python3
"""Verificador robusto Dragon History (Paulo 2027-01-01): pagina vazia /
so coisinhas tipo Topologists (categoria renderizava 1 de 151), residuo da
troca de marca, THIS LINK desalinhado e padrao data-traco-nome, ano-unico-nome e lista numerada sem link.

Uso: python3 build/verificar_paginas.py <dir-com-indice-e-dados> [--json saida]
Saida 1 se houver CATEGORIA_POBRE ou RESIDUO (trava p/ publicar).
Poster/quotations/pictdisplay com imagem e pagina legitima, nao vazia.
Nome em lista data-nome sem biografia no indice NAO e erro inventavel:
conta separado (sem_pagina); ligavel unico que nao linka e erro.
Assinado: andradepsageral@gmail.com. Ganho R$ 0.
"""
import json, glob, re, sys, collections, pathlib, posixpath

RESIDUOS = ("the source archive", "https:///", "http:///", "Dragon History History", "�")

def id_of(p):
    p = re.sub(r"/index\.html?$", "", p); p = re.sub(r"\.html?$", "", p)
    return "DH-" + re.sub(r"[^A-Za-z0-9]+", "-", p).strip("-").upper()

def resolve(it, href, ids, srcs):
    """Espelha linkHref da central (incl. @Glossary e pagina-pai)."""
    raw = href.replace("&amp;", "&").replace("&#39;", "'")
    frag = raw.split("#")[1] if "#" in raw else ""
    lh = raw.split("#")[0].strip()
    if not lh: return "self"
    if "@../" in lh: lh = "/" + lh.split("@../").pop()
    if re.match(r"(https?://|mailto:)", lh, re.I): return "externo"
    if re.match(r"javascript:", lh, re.I): return ""
    base = posixpath.dirname(it.get("source_path") or "")
    p = lh[1:] if lh.startswith("/") else posixpath.join(base, lh)
    path = posixpath.normpath(p).strip("/")
    if re.search(r"\.(pdf|jpe?g|png|gif|webp|svg|txt)$", path, re.I): return "arquivo"
    for cand in (id_of(path), id_of(path) + "-HTM", id_of(path) + "-HTML", id_of(path + "/index.html")):
        if cand in ids: return cand
    if re.search(r"(^|/)@Glossary$", path): return "DH-GLOSSARY"
    if path in srcs or path + "/index.html" in srcs: return srcs.get(path) or srcs[path + "/index.html"]
    pp = path
    while "/" in pp:
        pp = pp.rsplit("/", 1)[0]
        if id_of(pp) in ids: return id_of(pp)
    return ""

def main():
    base = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "producao")
    idx = json.load(open(base / "indice.json"))["items"]
    ids = {x["id"] for x in idx}; srcs = {x["src"]: x["id"] for x in idx if x.get("src")}
    items = []
    for f in sorted(glob.glob(str(base / "dados" / "*.json"))):
        items += json.load(open(f))["items"]
    # biografia primeiro+ultimo unico (mesma regra da central)
    bio = collections.defaultdict(list)
    for x in idx:
        if x["section"] != "Biographies" or re.search(r"-(POSTER|PICTDISPLAY|QUOTATIONS)", x["id"]): continue
        tk = [w for w in re.sub(r"[^A-Za-zÀ-ÖØ-öø-ÿ' -]", "", x["title"] or "").split() if len(w) > 1]
        if len(tk) >= 2: bio[(tk[0] + " " + tk[-1]).lower()].append(x["id"])
    achados = collections.defaultdict(list)
    for it in items:
        body = it.get("body") or []; texto = " ".join(body)
        words = it.get("word_count") or len(texto.split())
        links = it.get("links") or []
        resolvidos = [resolve(it, l.get("href") or "", ids, srcs) for l in links]
        internos = sum(1 for r in resolvidos if r and r not in ("externo", "arquivo", "self"))
        imagens = len(it.get("images") or [])
        legitima = bool(re.search(r"-(POSTER|QUOTATIONS|PICTDISPLAY)", it["id"])) and imagens > 0
        if "CATEGORY" in it["id"]:
            if internos < 10: achados["CATEGORIA_POBRE"].append([it["id"], internos, len(links)])
        elif words == 0 and not links and not imagens:
            achados["VAZIA_FONTE_CENTRAL_FALLBACK"].append([it["id"], it["section"]])
        elif not legitima and words < 20 and internos < 3 and imagens == 0:
            achados["QUASE_VAZIA"].append([it["id"], it["section"], words, internos])
        if not (it.get("title") or "").strip():
            achados["SEM_TITULO"].append([it["id"], it["section"], words])
        for r in RESIDUOS:
            if r in texto: achados["RESIDUO"].append([it["id"], r, texto.count(r)])
        # restantes provados clicando 2027-01-01: meta formula triplicada,
        # apostrofo quebrado, tabela cabecalho menor que dados, categoria
        # com navegacao misturada, lead duplicado no corpo
        for _k,_v in (it.get("meta") or {}).items():
            if str(_v).count("^{") and len(str(_v))>40 and str(_v).split("^{")[0].strip()[-1:] in "xyra":
                _tex=re.findall(r"\$?([A-Za-z][^$]{2,80}\^\{[^}]+\}[^$]{0,80})",str(_v))
                if len(_tex)>1 or re.search(r"[a-z] \d / \d.*\^\{",str(_v)):
                    achados["META_FORMULA_DUPLICADA"].append([it["id"],_k,str(_v)[:80]])
        _ap=len(re.findall(r"(?<![A-Za-z])'s[a-z][^'.\s]{0,60}?'s(?=[\s.,;:!?)]|$)|(?<![A-Za-z])'s[A-Z][A-Za-z]+'s(?=[\s.,;:!?)]|$)|\b(d|qu|l)'s(?=[aeiou])",texto))  # sem espaco: 'scholarship...that's e citacao, nao erro
        if _ap: achados["APOSTROFO_QUEBRADO"].append([it["id"],_ap])
        _rows=[p.split(" | ") for p in body if " | " in p]
        if len(_rows)>=10:
            _w=collections.Counter(len(r) for r in _rows).most_common(1)[0][0]
            if len(_rows[0])==_w-1 and _rows[1][0].strip().isdigit():
                achados["TABELA_CELULAS_DESALINHADAS"].append([it["id"],[len(r) for r in _rows[:3]]])
        if "CATEGORY" in it["id"]:
            _nav=[l for l in links if re.search(r"category-|OtherIndexes|Miscellaneous/recent|Projects/|Education/index",l.get("href") or "")]
            if _nav: achados["CATEGORIA_NAVEGACAO_MISTURADA"].append([it["id"],len(_nav)])
        # Jump to year/section (Paulo 2027-01-01): data/letra clicada ia
        # p/ pagina vazia (hash #jump-* virava item). Alvo tem que existir
        # como cabecalho "## X (Back to top)"; central nao pode usar href="#jump-.
        _heads={p[3:].split(" (Back to top)")[0].strip() for p in body if p.startswith("## ") and "(Back to top)" in p}
        for l in links:
            _jm=re.search(r"#jump-([A-Za-z0-9]+)$",l.get("href") or "")
            if _jm and _jm.group(1) not in _heads:
                achados["JUMP_SEM_DESTINO"].append([it["id"],_jm.group(1)])
        b_this = texto.count("THIS LINK")
        l_this = sum(1 for l in links if (l.get("title") or "").strip() == "THIS LINK")
        if b_this != l_this: achados["THIS_LINK_DESALINHADO"].append([it["id"], b_this, l_this])
        # Euler 2027-01-01: <a> dentro de data-popup virava titulo gigante
        # (Map/Quotations/Poster sem link); extrator DOM, trava aqui.
        for l in links:
            _lt = (l.get("title") or "").strip()
            if (len(_lt) > 80 and not _lt.startswith("http")
                    and re.search(r"\bDied\b.*\bSummary\b", _lt)) \
                    or not (l.get("href") or "").strip() \
                    or re.search(r"[<>]", l.get("href") or "") \
                    or re.search(r"\(\s|\s\)|\b\d\s+(?:st|nd|rd|th)\b", _lt):
                achados["LINK_TITULO_GIGANTE"].append([it["id"], len(_lt), _lt[:80]])
        # outros padroes lista (Paulo: procurar nao vistos) - inventario, sem trava
        for _k, _rx in (("PADRAO_BULLET_CURTO", r"^•\s+[^.,;]{3,70}$"),
                        ("PADRAO_ROTULO_DOIS_PONTOS", r"^[A-Z][A-Za-z ]{2,30}:\s+[^.,;]{3,60}$"),
                        ("PADRAO_LETRA_PARENTESES", r"^\([a-z]\)\s+[^.,;]{3,70}$"),
                        ("PADRAO_ROMANO", r"^(I|II|III|IV|V|VI|VII|VIII|IX|X)\.\s+[^.,;]{3,70}$"),
                        ("PADRAO_ANO_DOIS_PONTOS", r"^\d{4}:\s+[^.,;]{3,70}$"),
                        ("PADRAO_NOME_ANO_PARENTESES", r"^[A-Z][^.,;]{3,50}\s*\(\d{4}\)$"),
                        ("PADRAO_URL_SOLTA", r"^https?://\S+$")):
            for _p in body:
                if re.match(_rx, _p.strip()): achados[_k].append([it["id"], _p.strip()[:80]])
        # titulo duplicado destino diferente (Cardioid Show picture/Evolute)
        _dup = collections.defaultdict(set)
        for l in links: _dup[(l.get("title") or "").strip()].add(l.get("href") or "")
        for _t, _hs in _dup.items():
            if _t and len(_hs) > 1: achados["PADRAO_TITULO_DUPLICADO"].append([it["id"], _t, len(_hs)])
        # formulas (Paulo: site reconhece matematica) inventario + quebrada
        for _k, _rx in (("FORMULA_DOLAR", r"\$[^$\n]{1,200}\$"), ("FORMULA_FRAC", r"\\frac"),
                        ("FORMULA_SQRT_TEX", r"\\sqrt"), ("FORMULA_MATHBB", r"\\mathbb"),
                        ("FORMULA_IMG_DIAGRAM", r"\[\[IMG:")):
            _n = len(re.findall(_rx, texto))
            if _n: achados[_k].append([it["id"], _n])
        if texto.count("$") % 2: achados["FORMULA_DOLAR_IMPAR"].append([it["id"], texto.count("$")])
        if len(re.findall(r"[a-z]\.[A-Z]", texto)): achados["FRASE_COLADA"].append([it["id"], len(re.findall(r"[a-z]\.[A-Z]", texto))])
        if sum(1 for p in body if " | " in p) >= 3: achados["TABELA_LINHAS"].append([it["id"], sum(1 for p in body if " | " in p)])
        for l in links:
            _t = (l.get("title") or "").strip()
            if _t and _t[0].islower() and " " in _t: achados["TITULO_LINK_FRAGMENTO"].append([it["id"], _t])
        for _p in body:
            if re.match(r"\s*A - B - C", _p):
                _letras = { (l.get("title") or "").strip() for l in links if re.match(r"^[A-Z]$", (l.get("title") or "").strip()) }
                achados["ALFABETO_AZ"].append([it["id"], len(_letras), "".join(sorted(set("ABCDEFGHIJKLMNOPQRSTUVWXYZ") - _letras))])
        titulos_link = {(l.get("title") or "").strip() for l in links}
        sec = ""
        for p in body:
            if p.startswith("## "): sec = p[3:].strip(); continue
            m = re.match(r"\s*(?:•\s*)?\d{4}\s*[-–]\s*\d{4}\s+(.+)$", p)
            tipo = "DATA_NOME"
            if not m:
                # Paulo 2027-01-01: so um ano na frente, depois nome sem link
                m = re.match(r"\s*(?:•\s*)?\d{4}\s*[-–:]?\s+([A-Z][^.,;]{2,59})$", p)
                tipo = "ANO_NOME"
            if not m:
                m = re.match(r"\s*\d+\.\s+(.+)$", p); tipo = "NUMERADA"
            if not m: continue
            nome = m.group(1).strip()
            if tipo == "NUMERADA":
                # lista numerada tem que ter link (Paulo): titulo de link no
                # texto = com link; nome ligavel unico = central linka;
                # resto sem destino no indice, nao inventar.
                if any(t and t in nome for t in titulos_link): continue
                tk0 = [w for w in re.sub(r"[^A-Za-zÀ-ÖØ-öø-ÿ' -]", "", nome).split() if len(w) > 1]
                hit0 = bio.get((tk0[0] + " " + tk0[-1]).lower(), []) if 2 <= len(tk0) <= 5 else []
                if len(hit0) == 1 and hit0[0] != it["id"]:
                    achados["NUMERADA_LIGAVEL_CENTRAL_LINKA"].append([it["id"], nome, hit0[0]])
                else:
                    achados["NUMERADA_BIBLIOGRAFIA" if sec.startswith("References") else "NUMERADA_SEM_DESTINO"].append([it["id"], nome[:80]])
                continue
            if nome in titulos_link or any(t and t in nome for t in titulos_link): continue
            tk = [w for w in re.sub(r"[^A-Za-zÀ-ÖØ-öø-ÿ' -]", "", nome).split() if len(w) > 1]
            hit = bio.get((tk[0] + " " + tk[-1]).lower(), []) if len(tk) >= 2 else []
            if len(hit) == 1 and hit[0] != it["id"]:
                achados[tipo + "_LIGAVEL_CENTRAL_LINKA"].append([it["id"], nome, hit[0]])
            elif len(hit) > 1:
                achados[tipo + "_AMBIGUO"].append([it["id"], nome, len(hit)])
            else:
                achados[tipo + "_SEM_PAGINA"].append([it["id"], nome])
    resumo = {k: len(v) for k, v in sorted(achados.items())}
    print(json.dumps({"itens": len(items), "indice": len(idx), "resumo": resumo}, ensure_ascii=False, indent=1))
    for k in ("VAZIA_FONTE_CENTRAL_FALLBACK", "CATEGORIA_POBRE", "RESIDUO", "QUASE_VAZIA", "SEM_TITULO"):
        if achados.get(k): print(k, achados[k][:10])
    if "--json" in sys.argv:
        out = sys.argv[sys.argv.index("--json") + 1]
        pathlib.Path(out).write_text(json.dumps({"resumo": resumo, "achados": dict(achados)},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")
        print("json", out)
    # vazia na fonte renderiza fallback com links na central: conta, nao trava
    _central=base/"central.html"
    if _central.exists():
        _cs=_central.read_text(encoding="utf-8",errors="ignore")
        if 'href="#jump-' in _cs or "data-jump" not in _cs:
            achados["JUMP_HASH_PAGINA_VAZIA"].append([str(_central)])
        # Countries (Paulo 2027-01-01): cauda de navegacao da secao no corpo
        # e Related repetindo paises nao podem voltar a renderizar
        if "cauda de navegacao da secao" not in _cs or "Related sem repetir" not in _cs:
            achados["NAVEGACAO_SECAO_RENDERIZADA"].append([str(_central)])
    trava = sum(len(achados.get(k, [])) for k in ("CATEGORIA_POBRE","RESIDUO","META_FORMULA_DUPLICADA","APOSTROFO_QUEBRADO","TABELA_CELULAS_DESALINHADAS","JUMP_SEM_DESTINO","JUMP_HASH_PAGINA_VAZIA","LINK_TITULO_GIGANTE","NAVEGACAO_SECAO_RENDERIZADA"))
    print("TRAVA", "FALHOU" if trava else "OK", trava)
    return 1 if trava else 0

if __name__ == "__main__":
    sys.exit(main())
