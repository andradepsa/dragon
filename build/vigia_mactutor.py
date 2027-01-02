#!/usr/bin/env python3
"""Vigia MacTutor -> Dragon History (Paulo, 2026-12-31).

Ordem: TODAS as novidades, de TODAS as categorias/secoes, tudo que tem no
site; robusto, redundante e autocorretivo (se der pau, ele mesmo corrige o
erro dele); qualidade tipo papers antes de publicar (barrado nao entra);
trava anti-repeticao; historico de tudo; Vigia Central verifica se funciona.

Responsavel: andradepsageral@gmail.com. Ganho R$ 0.
Sem chave/token aqui. Publicar e etapa separada (so aprovado, apos correcoes
atuais): este programa decide aprovado/atualizado/barrado/repetido e registra.

Uso:
  --check novos.json --indice producao/indice.json     (legado, compativel)
  --scan-zip "MacTutor 2025.zip" --indice ... --saida aprovados.json
  --scan-dir pasta/ --indice ... --saida aprovados.json
  --sitemap URL --url-base URL --indice ... --saida aprovados.json
  --health [--status vigia-status.json]   autoteste p/ Vigia Central
  --auditoria --indice ...                auditoria ponta a ponta local
"""
import argparse, collections, copy, datetime, hashlib, html as htmlmod
import json, os, pathlib, re, sys, tempfile, time, urllib.request, zipfile

for _d in (pathlib.Path(__file__).parent, pathlib.Path.cwd() / "build", pathlib.Path.cwd()):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

SECOES = ["Astronomy", "BMC", "Biographies", "Bookpages", "Chronology",
          "Countries", "Curves", "Darcy", "Davis", "Diagrams", "EMS",
          "Education", "Extras", "Gaz", "Glossary", "Groups", "HMTM",
          "HistTopics", "Home", "Honours", "ICM", "Information", "Ledermann",
          "Map", "Miller", "Miscellaneous", "Obituaries", "OfTheDay",
          "OtherIndexes", "Parismaps", "Posters", "Projects", "Search",
          "Societies", "Strick", "Tait", "Timelines", "TimesObituaries",
          "Wallace", "contactus", "license"]  # 41 secoes atuais; secao NOVA entra tambem
TYPE = {"Biographies": "biography", "HistTopics": "topic", "Curves": "curve",
        "Societies": "society", "Obituaries": "obituary", "TimesObituaries": "obituary"}
MAX_TENTATIVAS = 3

def agora():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def _hash_obj(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def hash_conteudo(it):
    """Hash do conteudo que importa (detecta pagina ATUALIZADA, nao so nova)."""
    return _hash_obj({k: it.get(k) for k in
                      ("title", "subtitle", "meta", "body", "links", "images", "image_links", "categories")})

def registrar(hist_path, evento):
    evento = {"quando": agora(), "responsavel": "andradepsageral@gmail.com", **evento}
    p = pathlib.Path(hist_path); p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(evento, ensure_ascii=False) + "\n"); f.flush(); os.fsync(f.fileno())
    return evento

def gravar_atomico(path, texto):
    """Redundante: escreve tmp + fsync + rename; guarda .bak da versao anterior."""
    p = pathlib.Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        try: pathlib.Path(str(p) + ".bak").write_bytes(p.read_bytes())
        except OSError: pass
    fd, tmp = tempfile.mkstemp(dir=str(p.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def ler_json_redundante(path, historico=None):
    """Autocorrecao: arquivo corrompido -> tenta .bak; sem .bak, erro claro."""
    p = pathlib.Path(path)
    for cand in (p, pathlib.Path(str(p) + ".bak")):
        try:
            return json.loads(cand.read_text(encoding="utf-8")), cand
        except Exception as e:
            if historico:
                registrar(historico, {"evento": "autocorrecao_leitura", "arquivo": str(cand),
                                      "erro": repr(e)[:200]})
    raise ValueError(f"JSON ilegivel (nem .bak): {path}")

def carregar_estado(path, historico=None):
    if not path or not pathlib.Path(path).exists():
        return {"versao": 1, "paginas": {}, "arquivos": {}, "semeado": False}
    try:
        d, _ = ler_json_redundante(path, historico)
        d.setdefault("paginas", {}); d.setdefault("arquivos", {})
        return d
    except Exception:
        if historico:
            registrar(historico, {"evento": "autocorrecao_estado",
                                  "acao": "estado corrompido sem .bak; recomeca do indice"})
        return {"versao": 1, "paginas": {}, "arquivos": {}, "semeado": False, "recuperado": True}

def salvar_estado(path, estado):
    if path:
        estado["atualizado"] = agora()
        gravar_atomico(path, json.dumps(estado, ensure_ascii=False))

def alerta(path, nivel, mensagens, historico=None):
    if not path: return
    gravar_atomico(path, json.dumps({"quando": agora(), "nivel": nivel,
                                     "mensagens": mensagens,
                                     "responsavel": "andradepsageral@gmail.com"},
                                    ensure_ascii=False, indent=1))
    if historico:
        registrar(historico, {"evento": "alerta", "nivel": nivel, "mensagens": mensagens})

# ---------------- autocorrecao + qualidade (tipo papers) ----------------

def _limpar_texto(s, correcoes):
    antes = s
    s = s.replace("�", "")
    # idem extrair_json.clean: novo do vigia nao passa pelo extrator do ZIP;
    # sem isto titulo de link "( III )"/"8 th" entrava e a trava
    # LINK_TITULO_GIGANTE do verificar_paginas derrubava o deploy (runs
    # 53152597759/53156446009: 9 links assim). Corpo e titulo juntos p/
    # o link continuar casando com o texto renderizado.
    # residuo de URL sem dominio (novos poster/lived: "Find out more at:
    # https:///Biographies/Alexits/") e marca trocada antiga: caminho
    # interno e St Andrews restaurado; sem isto 25 aprovados entravam no
    # chunk e a trava RESIDUO do verificar_paginas derrubava o deploy
    # inteiro (run 53175936569, counter 21071/97.35% antes da trava).
    s = re.sub(r"https?:///(?=[A-Za-z])", "/", s)
    s = s.replace("University of the source archive", "University of St Andrews")
    s = s.replace("the source archive", "St Andrews")
    s = re.sub(r"\(\s+", "(", s); s = re.sub(r"\s+\)", ")", s)
    s = re.sub(r"\s+([.,;:!?%])", r"\1", s)
    s = re.sub(r"\b(\d)\s+(st|nd|rd|th)\b", r"\1\2", s)
    # apostrofo quebrado da fonte, sem espaco no meio: com espaco casava
    # citacao legitima ('scholarship-mechanics ... that's, Littlewood RAS)
    s = re.sub(r"(?<![A-Za-z])'s([a-z][^'.\s]{0,60}?)'s(?=[\s.,;:!?)]|$)", r"'\1'", s)
    s = re.sub(r"(?<![A-Za-z])'s([A-Z][A-Za-z]+)'s(?=[\s.,;:!?)]|$)", r"'\1'", s)
    s = re.sub(r"\b(d|qu|l)'s(?=[aeiouàâéèêîôû])", r"\1'", s, flags=re.I)
    # idem extrair_json.clean 2027-01-01: St Andrews/URL intactos, so marca em prosa
    _parts = re.split(r"(https?://\S+|www\.\S+|\S+@\S+|\S*MacTutor\.zip)", s)
    for _k in range(0, len(_parts), 2):
        _parts[_k] = (_parts[_k].replace("MacTutor History of Mathematics", "Dragon History")
                                .replace("MacTutor History", "Dragon History")
                                .replace("MacTutor", "Dragon History"))
    s = "".join(_parts)
    if s != antes: correcoes.append("residuo da fonte limpo")
    return s

def id_derivado(src):
    slug = re.sub(r"/index\.html?$", "", src); slug = re.sub(r"\.html?$", "", slug)
    return "DH-" + re.sub(r"[^A-Za-z0-9]+", "-", slug).strip("-").upper()

def autocorrigir(it, correcoes):
    """Corrige o proprio erro: deriva o que falta, limpa residuo, realinha
    THIS LINK corpo x links, dedup. Nao inventa conteudo: sem titulo E sem
    caminho, ou sem texto E sem imagem/link, continua barrado."""
    it = copy.deepcopy(it)
    src = str(it.get("source_path") or it.get("src") or "").strip().lstrip("/")
    if src: it["source_path"] = src
    if not it.get("section") and src:
        it["section"] = src.split("/")[0] if "/" in src else "Home"
        correcoes.append("secao derivada do caminho")
    if it.get("section") and not it.get("type"):
        it["type"] = TYPE.get(it["section"], "generic"); correcoes.append("type derivado")
    ident = str(it.get("identifier") or it.get("id") or "")
    if not re.fullmatch(r"DH-[A-Z0-9-]+", ident) and src:
        ident = id_derivado(src)
        correcoes.append("identifier derivado do caminho")
    if ident: it["id"] = it["identifier"] = ident
    if not str(it.get("title", "")).strip() and src:
        parte = [p for p in src.split("/") if p and p.lower() not in ("index.html", "index.htm")]
        it["title"] = (parte[-1].replace("_", " ").replace("-", " ").title() if parte else "")
        if it["title"]: correcoes.append("titulo derivado do caminho")
    body = it.get("body") or []
    if isinstance(body, str):
        body = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        correcoes.append("body texto -> paragrafos")
    body = [_limpar_texto(str(p).strip(), correcoes) for p in body]
    dedup = []
    for p in body:
        if p and (not dedup or dedup[-1] != p): dedup.append(p)
    if dedup != body: correcoes.append("paragrafos vazios/duplicados removidos")
    it["body"] = dedup
    links, vistos = [], set()
    for l in it.get("links") or []:
        if not isinstance(l, dict): continue
        href = htmlmod.unescape(str(l.get("href", ""))).strip()
        titulo = _limpar_texto(str(l.get("title", "")).strip(), correcoes)
        if not href or href.startswith(("javascript:", "#")): 
            correcoes.append("link vazio/invalido removido"); continue
        m = re.search(r"mathshistory\.st-andrews\.ac\.uk/(.+)", href)
        if m: href = "/" + m.group(1); correcoes.append("link da fonte -> caminho interno")
        if "st-andrews" in href:
            correcoes.append("link residuo removido"); continue
        if titulo != "THIS LINK" and (href, titulo) in vistos: continue  # Dantzig: mesmo href, titulo diferente fica
        vistos.add((href, titulo)); links.append({"title": titulo or href, "href": href})
    # THIS LINK: corpo e fila de links tem que alinhar (render troca na ordem)
    n_corpo = sum(p.count("THIS LINK") for p in it["body"])
    n_links = sum(1 for l in links if l["title"] == "THIS LINK")
    if n_corpo > n_links:  # excesso sem destino vira texto comum, nao placeholder morto
        falta = n_corpo - n_links
        for i in range(len(it["body"]) - 1, -1, -1):
            while falta and "THIS LINK" in it["body"][i]:
                it["body"][i] = it["body"][i].replace("THIS LINK", "this link", 1); falta -= 1
        correcoes.append("THIS LINK sem destino -> texto")
    elif n_links > n_corpo:
        sobra = n_links - n_corpo; novos = []
        for l in reversed(links):
            if sobra and l["title"] == "THIS LINK": sobra -= 1; continue
            novos.append(l)
        links = list(reversed(novos)); correcoes.append("THIS LINK link sobrando removido")
    # poster lived: fonte traz "Find out more at: https://.../Biographies/X/"
    # sem link estruturado; vira frase + link interno p/ biografia completa
    # (padrao dos 49 posteres corrigidos; sem isto o poster e detectado
    # sem conteudo/sem link e nao entra)
    if "/poster/" in src:
        for i, p in enumerate(it["body"]):
            m = re.search(r"https?://\S*?(/Biographies/[^/\s]+/)", p)
            if m and not any("/Biographies/" in str(l.get("href", ""))
                             and "/poster/" not in str(l.get("href", ""))
                             for l in links):
                nome = str(it.get("title", "")).strip()
                it["body"][i] = f"Find out more in the full biography of {nome}."
                links.append({"title": f"full biography of {nome}",
                              "href": m.group(1)})
                correcoes.append("poster: link p/ biografia completa derivado")
    it["links"] = links
    imgs = []
    for im in it.get("images") or []:
        im = str(im).strip()
        if im and im not in imgs: imgs.append(im)
    it["images"] = imgs
    cats = it.get("categories") or []
    if isinstance(cats, str): cats = [cats]
    it["categories"] = sorted({str(c).strip() for c in cats if str(c).strip()})
    it.setdefault("meta", {}); it.setdefault("subtitle", ""); it["full_text"] = True
    it["word_count"] = sum(len(p.split()) for p in it["body"])
    return it

ENCAMINHAMENTO = ("Details for this mathematician are given in the citations",
                  "Details are given in the citations")

def _poster(it):
    src = str(it.get("source_path") or "")
    return "/poster/" in src or str(it.get("identifier") or "").endswith("POSTER-LIVED")

def _subpagina_bio(it):
    # quotations/pictdisplay/poster e subpaginas (Plancherel/Societies):
    # curtas por desenho, nao sao a biografia principal
    src = str(it.get("source_path") or "")
    partes = [p for p in src.split("/") if p and p != "index.html"]
    return it.get("section") == "Biographies" and len(partes) != 2

def sem_conteudo(it):
    """Paulo 2027-01-02: programa DETECTA pagina sem conteudo/curta e nao
    aceita baixar/publicar assim. Retorna lista de erros (vazia = ok).
    Biografia principal <300 palavras ou so encaminhamento = erro;
    generica <150 = erro; poster curto isento SE tiver link p/ biografia;
    quotations/pictdisplay/subpagina curtos por desenho, isentos."""
    erros = []
    palavras = sum(len(p.split()) for p in it.get("body") or [])
    corpo = " ".join(it.get("body") or [])
    if _poster(it):
        tem_link_bio = any("/Biographies/" in str(l.get("href", ""))
                           and "/poster/" not in str(l.get("href", ""))
                           for l in it.get("links") or [])
        if palavras < 10 or not tem_link_bio:
            erros.append(f"sem conteudo: poster {palavras} palavras"
                         + ("" if tem_link_bio else " sem link para a biografia"))
        return erros
    if _subpagina_bio(it):
        return erros
    if any(f in corpo for f in ENCAMINHAMENTO):
        erros.append("sem conteudo: pagina so de encaminhamento "
                     "(detalhes nas citacoes, sem texto proprio)")
    if it.get("section") == "Biographies" and palavras < 300:
        erros.append(f"sem conteudo: biografia principal curta "
                     f"({palavras} palavras, minimo 300)")
    elif it.get("section") != "Biographies" and palavras < 150:
        erros.append(f"sem conteudo: pagina curta "
                     f"({palavras} palavras, minimo 150)")
    return erros

def qualidade(it):
    erros, avisos = [], []
    if not str(it.get("title", "")).strip(): erros.append("sem titulo")
    palavras = sum(len(p.split()) for p in it.get("body") or [])
    erros += sem_conteudo(it)
    if palavras < 20 and not erros:
        if it.get("images") or it.get("links"):
            avisos.append("texto curto com imagem/link (poster/indice)")
        else:
            erros.append("texto curto/vazio sem imagem/link")
    corpo = " ".join(it.get("body") or [])
    # residuo de URL quebrada barra ANTES de remover URLs legitimas:
    # remover primeiro escondia https:/// e o aprovado derrubava o build
    for mau in ("https:///", "http:///"):
        if mau in corpo: erros.append(f"residuo {mau}")
    corpo = re.sub(r"https?://\S+|www\.\S+|\S+@\S+|\S*MacTutor\.zip", " ", corpo)  # URL/arquivo legitimo nao barra
    for mau in ("MacTutor", "the source archive", "Dragon History History", "�"):
        if mau in corpo: erros.append(f"residuo {mau}")
    if sum(p.count("THIS LINK") for p in it.get("body") or []) != \
       sum(1 for l in it.get("links") or [] if l.get("title") == "THIS LINK"):
        erros.append("THIS LINK desalinhado corpo x links")
    if not re.fullmatch(r"DH-[A-Z0-9-]+", str(it.get("identifier") or "")):
        erros.append("identifier fora do padrao DH-")
    if not it.get("section"): erros.append("sem secao")
    elif it["section"] not in SECOES: avisos.append(f"secao nova: {it['section']}")
    for l in it.get("links") or []:
        if not str(l.get("href", "")).strip(): erros.append("link vazio")
        # mesma trava LINK_TITULO_GIGANTE do verificar_paginas: o que a
        # autocorrecao nao conserta barra aqui, nao derruba o build inteiro
        _t = str(l.get("title", "")).strip(); _h = str(l.get("href", ""))
        if (len(_t) > 80 and not _t.startswith("http")
                and re.search(r"\bDied\b.*\bSummary\b", _t)) \
                or re.search(r"[<>]", _h) \
                or re.search(r"\(\s|\s\)|\b\d\s+(?:st|nd|rd|th)\b", _t):
            erros.append(f"link titulo gigante/quebrado: {_t[:60]}")
    return erros, avisos

def avaliar(candidatos, indice, hashes_existentes=None, historico=None):
    """Novo / atualizado (mesmo src, conteudo mudou) / repetido / barrado.
    Autocorrecao com ate 3 tentativas por candidato; historico de cada uma."""
    ids = {i["id"] for i in indice}
    srcs = {i.get("src") for i in indice if i.get("src")}
    hashes_existentes = hashes_existentes or {}
    aprovados, atualizados, barrados, repetidos = [], [], [], []
    vistos_hash, vistos_id = set(), set()
    for bruto in candidatos:
        if not isinstance(bruto, dict):
            barrados.append({"id": None, "erros": ["candidato nao e objeto JSON"]}); continue
        correcoes, it, erros, avisos = [], bruto, ["nao avaliado"], []
        for tentativa in range(1, MAX_TENTATIVAS + 1):
            novas = []
            it = autocorrigir(it, novas); correcoes += [c for c in novas if c not in correcoes]
            erros, avisos = qualidade(it)
            if historico and (novas or erros):
                registrar(historico, {"evento": "tentativa", "id": it.get("identifier"),
                                      "tentativa": tentativa, "correcoes": novas, "erros": erros})
            if not erros: break
        ident, src = it.get("identifier"), it.get("source_path")
        if erros and all(e.startswith("sem conteudo") for e in erros) \
                and (ident in ids or (src and src in srcs)):
            # ja publicado e INALTERADO: nao re-barra o legado a cada rodada
            # (quem completa e build/completar_sem_conteudo.py); se a fonte
            # MUDOU para versao curta, barra abaixo normalmente
            antigo = hashes_existentes.get(src) or hashes_existentes.get(ident)
            if not antigo or antigo == hash_conteudo(it):
                repetidos.append(ident); continue
        if erros:
            barrados.append({"id": ident, "src": src, "erros": erros, "correcoes": correcoes}); continue
        h = hash_conteudo(it)
        if h in vistos_hash:
            repetidos.append(ident); continue
        vistos_hash.add(h)
        if ident in vistos_id:  # colisao no lote: sufixo, nao perde a pagina
            k = 2
            while f"{ident}-{k}" in vistos_id or f"{ident}-{k}" in ids: k += 1
            it["id"] = it["identifier"] = ident = f"{ident}-{k}"
            correcoes.append("id colidido no lote -> sufixo")
        vistos_id.add(ident)
        it["_vigia"] = {"hash": h, "correcoes": correcoes, "avisos": avisos}
        if src and src in srcs or ident in ids:
            antigo = hashes_existentes.get(src) or hashes_existentes.get(ident)
            if antigo and antigo != h:
                atualizados.append(it)
            else:
                repetidos.append(ident)
        else:
            aprovados.append(it)
    return aprovados, atualizados, barrados, repetidos

def hashes_do_indice(indice_path, historico=None):
    """Hash do conteudo atual a partir dos chunks (detecta atualizacao)."""
    base = pathlib.Path(indice_path).parent; out = {}
    try:
        indice = ler_json_redundante(indice_path, historico)[0]["items"]
    except Exception:
        return out
    for chunk in sorted({i.get("chunk") for i in indice if i.get("chunk")}):
        p = base / chunk
        if not p.exists(): continue
        try:
            for it in ler_json_redundante(p, historico)[0].get("items", []):
                out[it.get("source_path")] = hash_conteudo(autocorrigir(it, []))
                out[it.get("identifier")] = out[it.get("source_path")]
        except Exception as e:
            if historico: registrar(historico, {"evento": "chunk_ilegivel", "chunk": chunk, "erro": repr(e)[:200]})
    return out

# ---------------- fontes: ZIP / pasta / sitemap (tudo, todas categorias) ----

def extrair_html(s, path):
    import extrair_json as E
    i = s.find("<main"); j = s.rfind("</main>")
    main = s[i:j] if i >= 0 and j > i else s
    section = path.split("/")[0] if "/" in path else "Home"
    class _Z:  # reaproveita o extrator oficial sem duplicar logica
        def read(self, _p): return s.encode()
    E.ROOT = ""
    return E.item(_Z(), section, TYPE.get(section, "generic"), path)

def _inventario_zip(zpath):
    z = zipfile.ZipFile(zpath); nomes = z.namelist()
    raiz = "MacTutor 2025/" if any(n.startswith("MacTutor 2025/") for n in nomes) else ""
    arquivos = {n[len(raiz):]: n for n in nomes if n.startswith(raiz) and not n.endswith("/")}
    return z, arquivos

def scan_zip(zpath, historico=None):
    z, arquivos = _inventario_zip(zpath); candidatos, assets = [], []
    for path in sorted(arquivos):
        dados = z.read(arquivos[path])
        if path.lower().endswith((".html", ".htm")):
            try: candidatos.append(extrair_html(dados.decode("utf-8", "ignore"), path))
            except Exception as e:
                if historico: registrar(historico, {"evento": "extracao_falhou", "path": path, "erro": repr(e)[:200]})
        else:
            assets.append({"path": path, "bytes": len(dados),
                           "sha256": hashlib.sha256(dados).hexdigest(),
                           "secao": path.split("/")[0] if "/" in path else "Home"})
    return candidatos, assets

def scan_dir(pasta, historico=None):
    base = pathlib.Path(pasta); candidatos, assets = [], []
    for p in sorted(base.rglob("*")):
        if not p.is_file(): continue
        path = p.relative_to(base).as_posix(); dados = p.read_bytes()
        if path.lower().endswith((".html", ".htm")):
            try: candidatos.append(extrair_html(dados.decode("utf-8", "ignore"), path))
            except Exception as e:
                if historico: registrar(historico, {"evento": "extracao_falhou", "path": path, "erro": repr(e)[:200]})
        else:
            assets.append({"path": path, "bytes": len(dados),
                           "sha256": hashlib.sha256(dados).hexdigest(),
                           "secao": path.split("/")[0] if "/" in path else "Home"})
    return candidatos, assets

def fetch_retry(url, tentativas=3, espera=1.0, historico=None):
    ultimo = None
    for t in range(1, tentativas + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "DragonHistory-Vigia/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code == 404: raise  # secao sem index: nao repetir
            ultimo = e
            if historico: registrar(historico, {"evento": "fetch_retry", "url": url, "tentativa": t, "erro": repr(e)[:200]})
            if t < tentativas: time.sleep(espera * t)
        except Exception as e:
            ultimo = e
            if historico: registrar(historico, {"evento": "fetch_retry", "url": url, "tentativa": t, "erro": repr(e)[:200]})
            if t < tentativas: time.sleep(espera * t)
    raise ultimo

def scan_sitemap(sitemap_url, url_base, indice, max_fetch=200, historico=None):
    """Ao vivo: sitemap lista TUDO; so baixa pagina nova (sequencial, sem
    sobrecarregar). Atualizacao de pagina velha: scan-zip/snapshot ou
    --max-fetch maior com hashes (estado guarda ETag/Last-Modified)."""
    dados, _ = fetch_retry(sitemap_url, historico=historico)
    urls = re.findall(r"<loc>\s*([^<]+?)\s*</loc>", dados.decode("utf-8", "ignore"))
    srcs = {i.get("src") for i in indice}
    candidatos, pulados = [], 0
    for url in urls:
        path = url[len(url_base):].lstrip("/") if url.startswith(url_base) else url
        if not path.lower().endswith((".html", ".htm", "/")): continue
        if path.endswith("/"): path += "index.html"
        if path in srcs: pulados += 1; continue
        if len(candidatos) >= max_fetch: break
        try:
            corpo, _h = fetch_retry(url, historico=historico)
            candidatos.append(extrair_html(corpo.decode("utf-8", "ignore"), path))
            time.sleep(0.2)
        except Exception as e:
            if historico: registrar(historico, {"evento": "fetch_falhou", "url": url, "erro": repr(e)[:200]})
    if historico:
        registrar(historico, {"evento": "sitemap", "urls": len(urls), "ja_tem": pulados,
                              "novos_baixados": len(candidatos)})
    return candidatos, []

def assets_novos(assets, estado, conhecidos=None):
    conhecidos = conhecidos or {}
    novos, mudados = [], []
    for a in assets:
        antigo = estado["arquivos"].get(a["path"]) or conhecidos.get(a["path"])
        if antigo is None: novos.append(a)
        elif antigo != a["sha256"]: mudados.append(a)
        estado["arquivos"][a["path"]] = a["sha256"]
    return novos, mudados


def scan_crawl(url_base, indice, max_fetch=200, historico=None):
    """Sementes: home + Recent/Previous changes (novidades 2026) + indice de
    TODAS as secoes. Links root-relativos/absolutos da mesma origem entram
    (bug 2026-12-31: /Biographies/X/ virava Biographies/Biographies/X -> 404
    -> 0 candidatos). Baixa so pagina NOVA; conhecido pula por id compacto."""
    import posixpath, urllib.parse
    ids={re.sub(r"[^A-Z0-9]","",i.get("id","")) for i in indice if i.get("id")}
    secoes=set(SECOES)|{i.get("section") for i in indice if i.get("section")}
    sementes=sorted({s+"/index.html" for s in secoes if s and s!="Home"}|
      {"index.html","Miscellaneous/recent_changes/index.html",
       "Miscellaneous/Previous-changes/index.html"})
    prioritarias=["Miscellaneous/recent_changes/index.html",
      "Miscellaneous/Previous-changes/index.html","index.html"]
    fila=prioritarias+[x for x in sementes if x not in prioritarias]
    vistos=set(fila); candidatos=[]; conhecidos=0; buscados=0
    host=urllib.parse.urlparse(url_base).netloc
    while fila and len(candidatos)<max_fetch and buscados<max_fetch*4+len(sementes):
        path=fila.pop(0); buscados+=1
        fetch_path=path[:-len("index.html")] if path.endswith("/index.html") else path
        try: corpo,_=fetch_retry(url_base.rstrip("/")+"/"+fetch_path,historico=historico)
        except Exception as e:
            if historico: registrar(historico,{"evento":"crawl_falhou","path":path,"erro":repr(e)[:200]})
            continue
        texto=corpo.decode("utf-8","ignore")
        for href in re.findall(r"<a[^>]+href=(?:[\"']([^\"']+)[\"']|([^\s>]+))",texto,re.I):
            href=htmlmod.unescape(href[0] or href[1]).split("#")[0].split("?")[0]
            if not href or href.startswith(("mailto:","javascript:")): continue
            u=urllib.parse.urlparse(href)
            if u.netloc and u.netloc!=host: continue
            alvo=u.path.lstrip("/") if (u.netloc or href.startswith("/")) else \
                posixpath.normpath(posixpath.join(posixpath.dirname(path),href))
            if alvo.startswith("..") or alvo.startswith("static/"): continue
            if not alvo or alvo.endswith("/"): alvo+="index.html"
            elif not alvo.lower().endswith((".html",".htm")):
                if "." in alvo.rsplit("/",1)[-1]: continue
                alvo+="/index.html"
            if alvo in vistos: continue
            vistos.add(alvo)
            if re.sub(r"[^A-Z0-9]","",id_derivado(alvo)) in ids: conhecidos+=1; continue
            (fila.insert(0,alvo) if path in prioritarias else fila.append(alvo))
        if path not in sementes:
            try: candidatos.append(extrair_html(texto,path))
            except Exception as e:
                if historico: registrar(historico,{"evento":"extracao_falhou","path":path,"erro":repr(e)[:200]})
        time.sleep(0.1)
    if historico: registrar(historico,{"evento":"crawl","sementes":len(sementes),
                                       "vistos":len(vistos),"conhecidos_pulados":conhecidos,
                                       "novos":len(candidatos),"buscados":buscados})
    return candidatos,[]

# ---------------- health / auditoria (Vigia Central verifica) ----------------

def _item_teste(secao, n=1, **kw):
    it = {"title": f"Teste {secao} {n}", "section": secao,
          "source_path": f"{secao}/Teste{n}/index.html",
          "body": [" ".join(["palavra"] * 400)], "links": [], "images": []}
    it.update(kw); return it

def health(historico=None):
    """Autoteste ponta a ponta sem rede: todas secoes, categoria nova,
    autocorrecao, repetido, atualizado, barrado, estado corrompido."""
    testes = {}
    indice = [{"id": "DH-BIOGRAPHIES-TESTE1", "src": "Biographies/Teste1/index.html"}]
    hashes = {"Biographies/Teste1/index.html": hash_conteudo(autocorrigir(_item_teste("Biographies"), []))}
    cand = [_item_teste(s, 99) for s in SECOES]                       # 41 secoes
    cand.append(_item_teste("CategoriaNovaXYZ", 1))                   # categoria nova
    cand.append(_item_teste("Biographies", 1))                        # repetido
    cand.append(_item_teste("Biographies", 1, body=[" ".join(["novo"] * 500)]))  # atualizado
    cand.append({"source_path": "Curves/SemTitulo/index.html",         # autocorrigivel
                 "body": "MacTutor THIS LINK " + " ".join(["x"] * 200),
                 "links": [{"title": "THIS LINK", "href": "https://example.org/"}]})
    cand.append({"title": "", "body": [], "links": [], "images": []})  # barrado
    ap, at, ba, re_ = avaliar(cand, indice, hashes, historico)
    testes["todas_41_secoes"] = len({i["section"] for i in ap} & set(SECOES)) == 41
    testes["categoria_nova_entra"] = any(i["section"] == "CategoriaNovaXYZ" for i in ap)
    testes["repetido_barrado"] = len(re_) == 1
    testes["atualizado_detectado"] = len(at) == 1
    testes["autocorrecao"] = any(i["section"] == "Curves" for i in ap)
    testes["barrado_nao_entra"] = len(ba) == 1
    curta = autocorrigir({"title": "Curta", "section": "Biographies",
        "source_path": "Biographies/Curta/index.html",
        "body": ["Details for this mathematician are given in the citations "
                 "for the Kenneth O May Prize. To see them press THIS LINK."],
        "links": [{"title": "THIS LINK", "href": "../../Honours/May_Prize/#Curta"}],
        "images": ["x.jpg"]}, [])
    testes["sem_conteudo_detectado"] = bool(sem_conteudo(curta)) and bool(qualidade(curta)[0])
    poster = autocorrigir({"title": "Poster", "section": "Biographies",
        "source_path": "Biographies/Curta/poster/lived/index.html",
        "body": ["Poster of Curta was born in 1950. Find out more in the full biography."],
        "links": [{"title": "full biography", "href": "/Biographies/Curta/"}],
        "images": ["x.jpg"]}, [])
    testes["poster_curto_isento"] = not sem_conteudo(poster)
    with tempfile.TemporaryDirectory() as td:
        est = pathlib.Path(td) / "estado.json"
        salvar_estado(est, {"versao": 1, "paginas": {"a": "1"}, "arquivos": {}})
        salvar_estado(est, {"versao": 1, "paginas": {"a": "2"}, "arquivos": {}})
        est.write_text("{corrompido")
        recuperado = carregar_estado(est, historico)
        testes["estado_corrompido_recupera_bak"] = recuperado["paginas"].get("a") == "1"
        hist = pathlib.Path(td) / "h.jsonl"; registrar(hist, {"evento": "teste"})
        testes["historico_grava"] = hist.exists() and "teste" in hist.read_text()
    ok = all(testes.values())
    return {"ok": ok, "testes": testes, "aprovados": len(ap), "atualizados": len(at),
            "barrados": len(ba), "repetidos": len(re_), "secoes": len(SECOES)}

def auditoria(indice_path, historico=None):
    """Auditoria completa local: indice, secoes, codigos, categorias, vigia."""
    problemas, avisos = [], []
    indice = ler_json_redundante(indice_path, historico)[0]["items"]
    secoes = collections.Counter(i.get("section") for i in indice)
    faltando = [s for s in SECOES if not secoes.get(s)]
    if faltando: problemas.append(f"secoes sem itens: {faltando}")
    for campo in ("id", "src", "code"):
        vals = [i.get(campo) for i in indice if i.get(campo)]
        if len(vals) != len(set(vals)): problemas.append(f"{campo} duplicado no indice")
        if len(vals) < len(indice): avisos.append(f"{campo} faltando em {len(indice)-len(vals)} itens")
    codigos_ruins = [i["id"] for i in indice if i.get("code") and
                     not re.fullmatch(r"Dragonfly-[A-Za-z0-9]{12}", i["code"])]
    if codigos_ruins: problemas.append(f"codigo fora do padrao: {codigos_ruins[:5]}")
    gc = pathlib.Path(__file__).parent / "gerar_central.py"
    categorias = len(set(re.findall(r"DH-(?:HISTTOPICS|BIOGRAPHIES)-CATEGORY-[A-Z-]+",
                                    gc.read_text(encoding="utf-8")))) if gc.exists() else 0
    if categorias < 27: problemas.append(f"categorias na central: {categorias} (<27)")
    saude = health(None)  # teste nao grava no historico real
    if not saude["ok"]: problemas.append(f"health falhou: {saude['testes']}")
    return {"ok": not problemas, "itens": len(indice), "secoes": dict(sorted(secoes.items())),
            "categorias_central": categorias, "health": saude,
            "problemas": problemas, "avisos": avisos}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check"); ap.add_argument("--scan-zip"); ap.add_argument("--scan-dir")
    ap.add_argument("--sitemap"); ap.add_argument("--crawl", action="store_true"); ap.add_argument("--url-base", default="")
    ap.add_argument("--max-fetch", type=int, default=200)
    ap.add_argument("--indice", default="producao/indice.json")
    ap.add_argument("--historico", default="vigia-historico.jsonl")
    ap.add_argument("--estado", default="vigia-estado.json")
    ap.add_argument("--alerta", default="vigia-alerta.json")
    ap.add_argument("--saida"); ap.add_argument("--health", action="store_true")
    ap.add_argument("--auditoria", action="store_true"); ap.add_argument("--status")
    a = ap.parse_args()
    try:
        if a.health or a.auditoria:
            r = auditoria(a.indice, a.historico) if a.auditoria else health(a.historico)
            r = {"quando": agora(), "vigia_mactutor": "ok" if r["ok"] else "ALERTA", **r}
            registrar(a.historico, {"evento": "auditoria" if a.auditoria else "health", "ok": r["ok"]})
            if a.status: gravar_atomico(a.status, json.dumps(r, ensure_ascii=False, indent=1))
            if not r["ok"]: alerta(a.alerta, "erro", [str(r.get("problemas") or r.get("testes"))], a.historico)
            print(json.dumps(r, ensure_ascii=False)); return 0 if r["ok"] else 2
        indice = ler_json_redundante(a.indice, a.historico)[0]["items"]
        estado = carregar_estado(a.estado, a.historico)
        assets = []
        if a.check:
            cand = ler_json_redundante(a.check, a.historico)[0]
            cand = cand if isinstance(cand, list) else cand.get("items", [cand])
        elif a.scan_zip: cand, assets = scan_zip(a.scan_zip, a.historico)
        elif a.scan_dir: cand, assets = scan_dir(a.scan_dir, a.historico)
        elif a.sitemap: cand, assets = scan_sitemap(a.sitemap, a.url_base, indice, a.max_fetch, a.historico)
        elif a.crawl: cand, assets = scan_crawl(a.url_base, indice, a.max_fetch, a.historico)
        else: ap.error("use --check/--scan-zip/--scan-dir/--sitemap/--health/--auditoria")
        hashes = hashes_do_indice(a.indice, a.historico)
        hashes.update(estado.get("paginas") or {})
        aprovados, atualizados, barrados, repetidos = avaliar(cand, indice, hashes, a.historico)
        for it in aprovados + atualizados:
            estado["paginas"][it["source_path"]] = it["_vigia"]["hash"]
        novos_assets, mudados_assets = assets_novos(assets, estado)
        salvar_estado(a.estado, estado)
        resumo = {"candidatos": len(cand), "aprovados": len(aprovados),
                  "atualizados": len(atualizados), "barrados": barrados,
                  "repetidos": len(repetidos),
                  "secoes_aprovadas": dict(collections.Counter(i["section"] for i in aprovados + atualizados)),
                  "assets_novos": len(novos_assets), "assets_mudados": len(mudados_assets)}
        registrar(a.historico, {"evento": "varredura", **{k: v for k, v in resumo.items() if k != "barrados"},
                                "barrados": len(barrados)})
        if barrados: alerta(a.alerta, "aviso", [f"{len(barrados)} barrado(s) nao entraram"], a.historico)
        if a.saida:
            gravar_atomico(a.saida, json.dumps(
                {"aprovados": aprovados, "atualizados": atualizados,
                 "assets_novos": novos_assets, "assets_mudados": mudados_assets},
                ensure_ascii=False))
        print(json.dumps(resumo, ensure_ascii=False))
        return 1 if barrados else 0
    except Exception as e:
        registrar(a.historico, {"evento": "erro", "erro": repr(e)[:300]})
        alerta(a.alerta, "erro", [repr(e)[:300]], a.historico)
        print(json.dumps({"erro": repr(e)}, ensure_ascii=False)); return 3

if __name__ == "__main__":
    raise SystemExit(main())
