#!/usr/bin/env python3
"""Completar pagina sem conteudo (Paulo 2027-01-02, caso David Rowe).

Programa de correcao PERMANENTE, roda junto com o Vigia (chamado por
build/gerar_delta.py antes de gerar o delta): varre novos/*.json, detecta
pagina sem conteudo/curta (vigia_mactutor.sem_conteudo) e completa o que
der pelo mesmo metodo, sem inventar texto e sem mudar padrao/CSS:

- Biografia so de encaminhamento p/ citacoes do Kenneth O May Prize
  ("Details for this mathematician are given in the citations..."):
  o texto da citacao ja esta no site, na pagina do premio
  (DH-HONOURS-MAY-PRIZE, Dragonfly-wUOTUC1HLCMU). O segmento da pessoa
  entra na secao Biography, mantendo identifier/code/foto.
- Outra pagina curta detectada: nao inventa; fica no relatorio/historico
  como restante sem correcao (fonte curta por desenho ou sem fonte).

Uso: python3 build/completar_sem_conteudo.py [--novos-dir novos]
     [--may-json arquivo] [--check] [--historico vigia-historico.jsonl]
Responsavel: andradepsageral@gmail.com. Ganho R$ 0.
"""
import argparse, copy, json, pathlib, re, sys, urllib.request

for _d in (pathlib.Path(__file__).parent, pathlib.Path.cwd() / "build", pathlib.Path.cwd()):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))
import vigia_mactutor as V

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAY_CHUNK_URL = "https://andradepsa.github.io/dragon/dados/Novos-001.json"
DATA_RE = re.compile(r"^(\d{1,2} \w+ \d{4}|\d{4})$")


def carregar_may(may_json=None):
    """Item da pagina do premio: arquivo local (teste) ou chunk publicado."""
    if may_json:
        d = json.loads(pathlib.Path(may_json).read_text(encoding="utf-8"))
        items = d.get("items", [d]) if isinstance(d, dict) else d
    else:
        req = urllib.request.Request(MAY_CHUNK_URL,
                                     headers={"User-Agent": "DragonHistory-Vigia/1.0"})
        items = json.load(urllib.request.urlopen(req, timeout=60)).get("items", [])
    for it in items:
        if it.get("id") == "DH-HONOURS-MAY-PRIZE":
            return it
    raise ValueError("DH-HONOURS-MAY-PRIZE nao achado na fonte das citacoes")


def _cabecalhos(body):
    """Indices dos nomes de ganhadores: paragrafo curto seguido de data."""
    out = []
    for i, p in enumerate(body[:-1]):
        # nome vem depois de ano/intro; lugar vem depois de data (excluir,
        # senao Bos/Brentjes/Gupta/Proust segmentavam vazios)
        if i and DATA_RE.match(body[i - 1].strip()):
            continue
        if len(p.split()) <= 6 and not p.endswith(".") and DATA_RE.match(body[i + 1].strip()):
            out.append(i)
    return out


def segmento_citacao(may, nomes):
    """Paragrafos da citacao da pessoa na pagina do premio (sem nome/datas)."""
    body = may.get("body") or []
    cab = _cabecalhos(body)
    alvo = None
    for i in cab:
        if body[i].strip() in nomes:
            alvo = i
            break
    if alvo is None:  # sobrenome unico como ultimo recurso
        for i in cab:
            if any(body[i].strip().split()[-1] == n.split()[-1] for n in nomes):
                alvo = i
                break
    if alvo is None:
        return None
    fim = next((i for i in cab if i > alvo), len(body))
    # ano/intro do proximo premio fica fora: corta no paragrafo-ano
    for i in range(alvo + 1, fim):
        # ano do proximo premio vem depois de texto longo; ano de
        # nascimento (Brentjes 1951, Proust 1953) vem logo apos o nome
        if re.fullmatch(r"\d{4}", body[i].strip()) and len(body[i - 1].split()) > 20:
            fim = i
            break
    seg = body[alvo + 1:fim]
    while seg and len(seg[0].split()) <= 6:  # nascimento/morte/lugar
        seg = seg[1:]
    return [p for p in seg if p.strip()]


def completar_item(it, may):
    """Retorna (item_completado, palavras_antes, palavras_depois) ou None."""
    body = it.get("body") or []
    if not any(f in " ".join(body) for f in V.ENCAMINHAMENTO):
        return None
    titulo = str(it.get("title", "")).strip()
    nomes = {titulo, re.sub(r"\b[A-Z]\b\s*", "", titulo).strip()}
    seg = segmento_citacao(may, nomes)
    if not seg or sum(len(p.split()) for p in seg) < 100:
        return None
    antes = sum(len(p.split()) for p in body)
    novo = copy.deepcopy(it)
    out, inserido = [], False
    for p in body:
        if any(f in p for f in V.ENCAMINHAMENTO) or p.strip() == "To see them press THIS LINK.":
            if not inserido:
                out.extend(seg)
                inserido = True
            continue
        out.append(p)
    if not inserido:
        return None
    novo["body"] = out
    if not any("THIS LINK" in p for p in out):
        novo["links"] = [l for l in novo.get("links") or []
                         if l.get("title") != "THIS LINK"]
    novo["word_count"] = sum(len(p.split()) for p in out)
    return novo, antes, novo["word_count"]


def completar_novos(novos_dir, may=None, historico=None, gravar=True):
    """Varre novos/*.json: detecta, completa o que der, relata o resto."""
    detectadas, completadas, restantes = [], [], []
    for f in sorted(pathlib.Path(novos_dir).glob("*.json")):
        if f.name == "modelo.json":
            continue
        try:
            it = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:
            restantes.append({"arquivo": f.name, "motivo": f"ilegivel: {e}"[:160]})
            continue
        if not isinstance(it, dict) or not it.get("id"):
            continue
        erros = V.sem_conteudo(V.autocorrigir(it, []))
        if not erros:
            continue
        detectadas.append(it["id"])
        feito = None
        if any("encaminhamento" in e for e in erros):
            if may is None:
                may = carregar_may()
            feito = completar_item(it, may)
        if feito:
            novo, antes, depois = feito
            if gravar:
                V.gravar_atomico(f, json.dumps(novo, ensure_ascii=False, indent=1))
            completadas.append({"id": it["id"], "code": it.get("code"),
                                "palavras_antes": antes, "palavras_depois": depois})
            if historico:
                V.registrar(historico, {"evento": "sem_conteudo_completada",
                                        **completadas[-1]})
        else:
            restantes.append({"id": it["id"], "erros": erros,
                              "palavras": it.get("word_count")})
            if historico:
                V.registrar(historico, {"evento": "sem_conteudo_restante",
                                        "id": it["id"], "erros": erros})
    return {"detectadas": detectadas, "completadas": completadas,
            "restantes": restantes}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--novos-dir", default=str(ROOT / "novos"))
    ap.add_argument("--may-json")
    ap.add_argument("--historico", default=str(ROOT / "vigia-historico.jsonl"))
    ap.add_argument("--check", action="store_true", help="so detecta, nao grava")
    a = ap.parse_args()
    may = carregar_may(a.may_json) if a.may_json else None
    r = completar_novos(a.novos_dir, may=may,
                        historico=None if a.check else a.historico,
                        gravar=not a.check)
    print(json.dumps({"detectadas": len(r["detectadas"]),
                      "completadas": r["completadas"],
                      "restantes": r["restantes"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
