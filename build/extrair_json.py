#!/usr/bin/env python3
"""Dragon History: UMA pagina central carrega JSON de todos os tipos (Paulo, 2026-12-31 09:55).
Schema generico de item: {id, section, type, title, subtitle, meta{}, body[], links[], images[], source_path}
type: biography | topic | curve | society | obituary | generic (fallback p/ qualquer secao padrao).
Amostra real extraida do ZIP; producao = mesmo extrator por secao/volume, JSON por secao.
Sem resquicio da fonte no JSON (credito CC BY-SA fica so no rodape da central).
REGRA (Paulo, 2026-12-31 09:58): TEXTO COMPLETO da pagina, tudo que tem,
nada pela metade/resumo: todos os paragrafos, referencias, recursos
adicionais, honrarias e cross-references entram no body, na ordem da fonte.
So saem header/footer/nav/toggles e a duplicacao visual do KaTeX (fica o TeX).
"""
import zipfile, re, html, json, collections, pathlib
from html.parser import HTMLParser

ZIP = pathlib.Path.home() / "workspace/mactutor/MacTutor 2025.zip"
OUT = pathlib.Path.home() / "workspace/mactutor/modelo/dados.json"
ROOT = "MacTutor 2025/"

def clean(s):
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<br\s*/?>", " ", s, flags=re.I)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    s = re.sub(r"\s+", " ", s).strip()
    # Euler 2027-01-01: spans inline viravam "( Calculus )", "8 th",
    # "1707-1783 :" e titulo do link nao casava com o corpo (sem link).
    s = re.sub(r"\(\s+", "(", s); s = re.sub(r"\s+\)", ")", s)
    s = re.sub(r"\s+([.,;:!?%])", r"\1", s)
    s = re.sub(r"\b(\d)\s+(st|nd|rd|th)\b", r"\1\2", s)
    s = re.sub(r"([a-z0-9])\.([A-Z])", r"\1. \2", s)  # frase colada 1923.The
    s = s.replace(chr(92)+chr(39), chr(39)).replace(chr(92)+chr(34), chr(34))
    # apostrofo quebrado da fonte (Miller P): 'sWORD's = 'WORD'; d's/qu's = d'/qu'
    s = re.sub(r"(?<![A-Za-z])'s([a-z][^'.\s]{0,60}?)'s(?=[\s.,;:!?)]|$)", r"'\1'", s)  # sem espaco: citacao legitima nao e apostrofo quebrado
    s = re.sub(r"(?<![A-Za-z])'s([A-Z][A-Za-z]+)'s(?=[\s.,;:!?)]|$)", r"'\1'", s)
    s = re.sub(r"\b(d|qu|l)'s(?=[aeiouàâéèêîôû])", r"\1'", s, flags=re.I)
    # 2027-01-01 (Paulo: paginas erradas): "St Andrews" e lugar/universidade,
    # NUNCA trocar (virava "the source archive", 3.372 ocorrencias); URL/e-mail/
    # arquivo intactos (apagar o dominio quebrava 8.279 URLs p/ https:///).
    # So a marca em prosa vira Dragon History, sem duplicar "History".
    s = re.sub(r"https?:///(?=[A-Za-z])", "/", s)  # URL sem dominio -> caminho interno (trava RESIDUO)
    s = s.replace("University of the source archive", "University of St Andrews")
    s = s.replace("the source archive", "St Andrews")
    parts = re.split(r"(https?://\S+|www\.\S+|\S+@\S+|\S*MacTutor\.zip)", s)
    for k in range(0, len(parts), 2):
        parts[k] = (parts[k].replace("MacTutor History of Mathematics", "Dragon History")
                            .replace("MacTutor History", "Dragon History")
                            .replace("MacTutor", "Dragon History"))
    return "".join(parts)

def main_html(z, path):
    s = z.read(ROOT + path).decode("utf-8", "ignore")
    i = s.find("<main")
    j = s.rfind("</main>")
    return s[i:j] if i >= 0 and j > i else (s[i:] if i >= 0 else s)

# --- DOM minimo (stdlib) para extrair a pagina COMPLETA, bloco a bloco ---
VOID = {"br", "img", "hr", "meta", "link", "input", "col", "wbr"}
BLOCK = {"main", "div", "p", "li", "blockquote", "h1", "h2", "h3", "h4", "h5", "h6",
         "dt", "dd", "tr", "figcaption", "pre", "section", "article", "td", "th",
         "ol", "ul", "dl", "table"}
SKIP_TAGS = {"script", "style", "nav", "header", "footer", "noscript", "svg", "form", "button"}
SKIP_CLASS = ("project-navigation", "nonoscript", "katex-html", "katex-mathml",
              "biography-thumbnail-container", "nav-bar", "site-footer", "site-header")

class Node:
    __slots__ = ("tag", "attrs", "children", "parent")
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent = tag, dict(attrs), parent
        self.children = []  # Node | str

class DOM(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root", [], None); self.stack = [self.root]
    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.stack[-1]); self.stack[-1].children.append(n)
        if tag not in VOID:
            self.stack.append(n)
    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Node(tag, attrs, self.stack[-1]))
    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]; return
    def handle_data(self, data):
        self.stack[-1].children.append(data)

def skipped(n):
    cls = n.attrs.get("class", "")
    return n.tag in SKIP_TAGS or any(c in cls for c in SKIP_CLASS)

def node_text(n):
    """Texto de um bloco; formula KaTeX vira o TeX da annotation (sem duplicar)."""
    if isinstance(n, str):
        return n
    cls = n.attrs.get("class", "")
    if "katex" in cls.split():
        for d in walk(n):
            if isinstance(d, Node) and d.tag == "annotation":
                return " $" + "".join(c for c in d.children if isinstance(c, str)).strip() + "$ "
        return " "
    if n.tag == "img":
        # exemplo/formula em imagem inline (Glossary matrix Diagrams/matrix.gif)
        if "diagram" in cls:
            return " [[IMG:%s|%s]] " % (n.attrs.get("src", ""), n.attrs.get("alt", "diagram"))
        return " "
    if skipped(n):
        return " "
    if n.tag == "br":
        return "\n"
    return "".join(node_text(c) for c in n.children)

def walk(n):
    yield n
    for c in n.children:
        if isinstance(c, Node):
            yield from walk(c)

def has_block_child(n):
    # descendente bloco/lista: container nao pode virar um bloco gigante
    return any(isinstance(d, Node) and d is not n and not skipped(d)
               and d.tag in BLOCK | {"ol", "ul", "dl", "table"}
               for d in walk(n))

def full_body(s, title):
    """Todos os blocos de texto do <main>, na ordem: paragrafos, citacoes,
    listas (referencias/recursos/honrarias/xrefs), quick-info, titulos de secao.
    Titulo de secao sai com prefixo '## ', item de lista ordenada numerado."""
    dom = DOM(); dom.feed(s)
    blocks, counters = [], {}

    def emit(n, prefix=""):
        raw = node_text(n) if isinstance(n, Node) else n
        # paragrafos da fonte separados por <br><br> viram paragrafos no JSON
        for part in re.split(r"\n\s*\n", raw):
            t = clean(part)
            t = re.sub(r"\(\s*show\s*\)$", "", t).strip()
            if t and t != title:
                blocks.append(prefix + t)
                prefix = ""

    def visit(n):
        if isinstance(n, str) or skipped(n):
            return
        if n.tag in ("h2", "h3", "h4", "h5", "h6"):
            emit(n, "## "); return
        if n.tag == "li":
            parent = n.parent
            if parent is not None and parent.tag == "ol":
                counters[id(parent)] = counters.get(id(parent), 0) + 1
                emit(n, f"{counters[id(parent)]}. ")
            else:
                emit(n, "• ")
            return
        if n.tag == "tr":
            cells = [clean(node_text(c)) for c in n.children
                     if isinstance(c, Node) and c.tag in ("td", "th")]
            cells = [c for c in cells if c]
            # Gibbs: cabecalho 4 celulas, dados 5 (numero+4) = comprimido
            if cells and blocks and " | " in blocks[-1]:
                _prev = blocks[-1].count(" | ") + 1
                if len(cells) == _prev + 1 and cells[0].isdigit():
                    blocks[-1] = "# | " + blocks[-1]
            if cells: blocks.append(" | ".join(cells))
            return
        if n.tag in BLOCK and not has_block_child(n):
            emit(n); return
        # container: junta a sequencia inline (texto+links+formulas) num
        # paragrafo so; bloco filho fecha a sequencia. Nada se perde.
        buf = []
        def flush():
            if buf:
                emit("".join(buf)); buf.clear()
        for c in n.children:
            if isinstance(c, str):
                buf.append(c)
            elif skipped(c):
                continue
            elif c.tag in BLOCK or c.tag in ("ol", "ul", "dl", "table", "hr"):
                flush(); visit(c)
            elif has_block_child(c):
                # ex. Glossary: <a name="termo"><h3>termo</h3></a> — sem isto
                # o titulo do verbete virava paragrafo comum (sem '## ')
                flush(); visit(c)
            else:
                buf.append(node_text(c))
        flush()

    visit(dom.root)
    # remove duplicados consecutivos (ex.: titulo repetido em h1/h3)
    out = []
    for b in blocks:
        if not out or out[-1] != b:
            out.append(b)
    return out

def _meta_years(z,path):
    try: s=main_html(z,path)
    except Exception: return None,None
    out=[]
    for k in ("Born","Died"):
        m=re.search(k+r"\s*</dt>\s*<dd[^>]*>(.*?)</dd>",s,re.S|re.I)
        y=re.search(r"(\d{3,4})",clean(m.group(1))) if m else None
        out.append(int(y.group(1)) if y else None)
    return out[0],out[1]

def fix_chronological(z,path,paras,links):
    # Chronological (Paulo 2027-01-01 clicando): Bogdan sem datas fora de
    # lugar (1931-2018 entre antigos) + datas abertas "(1931 - )" de mortos.
    # Padrao site inteiro: lista cronologica de bullets com datas; enriquece
    # pela biografia ligada (meta Born/Died), vivo vira "(born YYYY)",
    # reordena por nascimento dentro da secao ## ano certa.
    dated=[p for p in paras if re.match(r"• \(\d+ (BC )?-",p)]
    if len(dated)<50: return paras
    import posixpath as pp
    by_title={}
    for l in links:
        href=(l.get("href") or "").split("#")[0]
        if href and not href.startswith(("http","mailto:")):
            by_title.setdefault(l["title"].strip(),pp.normpath(pp.join(pp.dirname(path),href)))
    def parse(p):
        m=re.match(r"• \((\d+) (BC )?-\s*(\d*)\) (.+)$",p)
        if m: return (-int(m.group(1)) if m.group(2) else int(m.group(1))), (int(m.group(3)) if m.group(3) else None), m.group(4).strip(), bool(m.group(2))
        m=re.match(r"• (.+)$",p)
        return None,None,(m.group(1).strip() if m else p),False
    entries=[]
    for p in paras:
        if not p.startswith("• "): continue
        born,died,name,bc=parse(p)
        if not bc and (born is None or died is None) and name in by_title:
            b,d=_meta_years(z,by_title[name])
            born=born if born is not None else b
            died=died if died is not None else d
        if born is None: txt=p
        elif bc: txt=f"• ({-born} BC - {died} BC) {name}" if died else f"• ({-born} BC - ) {name}"
        elif died: txt=f"• ({born} - {died}) {name}"
        else: txt=f"• (born {born}) {name}"
        entries.append((born if born is not None else 10**9,name.lower(),txt))
    heads=[p for p in paras if re.match(r"## \d+ \(Back to top\)$",p)]
    years=[int(re.match(r"## (\d+)",h).group(1)) for h in heads]
    def section_of(born):
        sec=-1
        for i,y in enumerate(years):
            if born>=y: sec=i
        return sec
    buckets={i:[] for i in range(-1,len(heads))}
    for e in entries: buckets[section_of(e[0])].append(e)
    out=[]; inserted=False
    for p in paras:
        if p.startswith("• "):
            if not inserted:
                out += [t for _,_,t in sorted(buckets[-1])]; inserted=True
            continue
        out.append(p)
        m=re.match(r"## (\d+) \(Back to top\)$",p)
        if m:
            i=years.index(int(m.group(1)))
            out += [t for _,_,t in sorted(buckets[i])]
    return out

def item(z, section, typ, path, subtitle=""):
    """Extrai qualquer pagina padrao para o schema generico."""
    s = main_html(z, path)
    m = re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S)
    title = clean(m.group(1)) if m else path.split("/")[-2].replace("_", " ")
    if title.lower() in ("curves", "biographies", "history topics"):
        m2 = re.search(r"<h[23][^>]*>(.*?)</h[23]>", s, re.S)
        if m2:
            title = clean(m2.group(1))
    meta = {}
    _dom = DOM(); _dom.feed(s)
    for _n in walk(_dom.root):
        if isinstance(_n, Node) and _n.tag == "dt":
            _sib = _n.parent.children[_n.parent.children.index(_n)+1:] if _n.parent else []
            _dd = next((c for c in _sib if isinstance(c, Node) and c.tag == "dd"), None)
            if _dd is not None:
                k, v = clean(node_text(_n)), clean(node_text(_dd))
                if k and v: meta[k] = v
    # TEXTO COMPLETO (regra Paulo 2026-12-31): sem teto de paragrafos,
    # sem cortar References/Additional/Honours/Cross-references.
    paras = full_body(s, title)
    links, seen = [], set()
    # selos Miller 2026-12-31: <a href='grande'><img src='mini'></a> tem titulo
    # vazio e era descartado; THIS LINK repetido tambem se perdia no dedup e
    # desalinhava corpo x destino. Link so-imagem entra como "View image"
    # (ou alt), THIS LINK entra TODA ocorrencia, na ordem do corpo.
    # Euler 2027-01-01: regex de <a> casava com <a> dentro de data-popup
    # (atributo) e o titulo virava texto gigante ate o proximo </a>:
    # Map/Quotations/Poster sem link, 2.296 titulos >80 na amostra.
    # DOM: atributo nao e filho, ancora e so a ancora de verdade.
    for _a in walk(_dom.root):
        if not isinstance(_a, Node) or _a.tag != "a":
            continue
        href = html.unescape(_a.attrs.get("href") or "").strip().replace(" ", "%20")
        if not href or re.search(r"[<>]", href):
            continue  # ancora de destino (name/id) ou href quebrado na fonte
        t = clean(node_text(_a))
        if not t:
            _img = next((d for d in walk(_a) if isinstance(d, Node) and d.tag == "img"), None)
            t = clean(_img.attrs.get("alt") or "") if _img is not None else ""
            t = t or ("View image" if _img is not None else "")
        if (t and t.lower() != "show" and not href.startswith(("#", "javascript:"))
                and (t == "THIS LINK" or (href, t) not in seen)):
            seen.add((href, t)); links.append({"title": t, "href": href})
    # foto (Paulo 2026-12-31): vigia nao extraia imagem -> pagina nova sem foto.
    # Extrai <img> do main resolvido p/ caminho do site + miniatura->grande.
    import posixpath as _pp
    def _res(ref):
        ref=html.unescape(ref).split('#')[0].split('?')[0].strip()
        if not ref or ref.startswith(('http://','https://','//','data:')): return None
        r=_pp.normpath(_pp.join(_pp.dirname(path),ref)) if not ref.startswith('/') else ref.lstrip('/')
        return None if r.startswith('..') or r.startswith('static/') else r
    images=[]
    for _q,_u in re.findall(r"<img[^>]+src=(?:[\"']([^\"']+)[\"']|([^\s>]+))",s,re.I):
        r=_res(_q or _u)
        if r and r not in images: images.append(r)
    image_links=[]
    for _hq,_hu,_sq,_su in re.findall(r"<a[^>]+href=(?:[\"']([^\"']+)[\"']|([^\s>]+))[^>]*>\s*<img[^>]+src=(?:[\"']([^\"']+)[\"']|([^\s>]+))",s,re.I):
        thumb,big=_res(_sq or _su),_res(_hq or _hu)
        if thumb and big:
            if thumb not in images: images.append(thumb)
            pair={"thumb":thumb,"href":big}
            if pair not in image_links: image_links.append(pair)
    images = SAMPLE_IMAGES.get(path, images)
    paras = fix_chronological(z, path, paras, links)
    if not subtitle:
        first = next((p for p in paras if not p.startswith(("##", "•"))
                      and not re.match(r"\d+\. ", p) and len(p) > 30 and "$" not in p and not p.endswith(":")), "")
        subtitle = meta.get("Summary", "") or (first[:160] + "…" if first else "")
    # identificador proprio estavel Dragon History (Paulo, 2026-12-31):
    # DH-<SECAO>-<slug do caminho>, deterministico, nao muda entre geracoes.
    slug = re.sub(r"/index\.html$", "", path)
    slug = re.sub(r"\.html$", "", slug)
    identifier = "DH-" + re.sub(r"[^A-Za-z0-9]+", "-", slug).strip("-").upper()
    return {
        "id": identifier, "identifier": identifier,
        "section": section, "type": typ, "title": title,
        "subtitle": subtitle, "meta": meta, "body": paras,
        "full_text": True,
        "word_count": sum(len(p.split()) for p in paras),
        "links": links, "images": images, "image_links": image_links, "source_path": path,
    }

# fotos reais ja extraidas do ZIP para modelo/img/ (2026-12-31, cobranca Paulo);
# producao: imagem segue arquivo em volume, JSON guarda o caminho.
SAMPLE_IMAGES = {
    "Biographies/Euler/index.html": ["img/euler.jpg"],
    "Biographies/Gauss/index.html": ["img/gauss.jpg"],
    "Biographies/Noether_Emmy/index.html": ["img/noether.jpg"],
    "HistTopics/Abstract_groups/index.html": ["img/group_definitions.gif"],
    "Curves/Astroid/index.html": ["img/astroid.gif"],
    "Curves/Cardioid/index.html": ["img/cardioid.gif"],
}

# amostras reais do ZIP: pelo menos 5 tipos (6 aqui)
SAMPLES = [
    ("Biographies", "biography", "Biographies/Euler/index.html"),
    ("Biographies", "biography", "Biographies/Gauss/index.html"),
    ("Biographies", "biography", "Biographies/Noether_Emmy/index.html"),
    ("HistTopics", "topic", "HistTopics/Abstract_groups/index.html"),
    ("HistTopics", "topic", "HistTopics/Abstract_linear_spaces/index.html"),
    ("Curves", "curve", "Curves/Astroid/index.html"),
    ("Curves", "curve", "Curves/Cardioid/index.html"),
    ("Societies", "society", "Societies/AMS/index.html"),
    ("Societies", "society", "Societies/Academia_Europaea/index.html"),
    ("Obituaries", "obituary", "Obituaries/Airey_RAS_Obituary/index.html"),
    ("Honours", "generic", "Honours/AbelPrize/index.html"),
    ("Gaz", "generic", "Gaz/Aberdeen/index.html"),
]

SECTION_PLAN = [
    ("Biographies", "Biographies", "biography", "full-json"),
    ("HistTopics", "History Topics", "topic", "full-json"),
    ("Curves", "Famous Curves", "curve", "full-json"),
    ("Societies", "Mathematical Societies", "society", "full-json"),
    ("Obituaries", "Obituaries", "obituary", "full-json"),
    ("Honours", "Honours and Prizes", "generic", "full-json"),
    ("Gaz", "Mathematical Gazetteer", "generic", "full-json"),
    ("Chronology", "Chronology", "generic", "full-json"),
    ("OfTheDay", "Mathematicians of the Day", "generic", "full-json"),
    ("Miscellaneous", "Miscellaneous", "generic", "full-json"),
    ("Projects", "Projects", "generic", "full-json"),
    ("Education", "Education", "generic", "full-json"),
    ("Astronomy", "Astronomy", "generic", "full-json"),
    ("Glossary", "Glossary", "generic", "full-json"),
    ("TimesObituaries", "Times Obituaries", "obituary", "full-json (rights check)"),
    ("Groups", "Groups", "generic", "index-json"),
    ("Countries", "Mathematicians by Country", "generic", "index-json"),
    ("Extras", "Extras", "generic", "index-json (separate rights)"),
    ("Miller", "Miller (earliest uses)", "generic", "index-json"),
    ("EMS", "EMS", "generic", "index-json"),
    ("BMC", "BMC", "generic", "index-json"),
    ("Diagrams", "Diagrams", "generic", "files-only manifest"),
    ("Publications", "Publications", "generic", "files-only manifest"),
    ("Posters", "Posters", "generic", "files-only manifest"),
]

def main():
    z = zipfile.ZipFile(ZIP)
    files, htmls, sizes = collections.Counter(), collections.Counter(), collections.Counter()
    for i in z.infolist():
        if not i.filename.startswith(ROOT) or i.filename.endswith("/"):
            continue
        rest = i.filename[len(ROOT):]
        top = rest.split("/")[0] if "/" in rest else "(root)"
        files[top] += 1; sizes[top] += i.file_size
        if rest.lower().endswith((".html", ".htm")):
            htmls[top] += 1
    sections = [{"folder": f, "label": label, "type": typ, "mode": mode,
                 "files": files[f], "html": htmls[f], "mb": round(sizes[f] / 1e6, 1)}
                for f, label, typ, mode in SECTION_PLAN]
    items = [item(z, sec, typ, path) for sec, typ, path in SAMPLES]
    data = {
        "project": "Dragon History", "part_of": "Dragonfly", "sample": True,
        "architecture": "ONE central page renders every section type from JSON; "
                        "production loads one JSON per section/volume on demand",
        "schema": {"item": ["id", "section", "type", "title", "subtitle",
                            "meta", "body", "full_text", "word_count", "identifier", "links", "images", "source_path"],
                   "types": ["biography", "topic", "curve", "society", "obituary", "generic"]},
        "items": items, "sections": sections,
        "totals": {"zip_entries": len(z.namelist()), "html_files": sum(htmls.values())},
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(OUT, OUT.stat().st_size, "items", len(items),
          "types", sorted({i['type'] for i in items}))
    for i in items:
        print(i["type"], "|", i["title"], "| meta", list(i["meta"]), "| blocks", len(i["body"]), "| words", i["word_count"],
              "| links", len(i["links"]), "| images", len(i["images"]))

if __name__ == "__main__":
    main()
