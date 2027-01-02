#!/usr/bin/env python3
"""Auditoria site inteiro: pagina sem conteudo/curta (Paulo 2027-01-02).

Varre o indice publicado (todas as secoes) e classifica pelo mesmo
criterio do Vigia (vigia_mactutor.sem_conteudo): biografia principal
<300 palavras, generica <150, poster/quotations/pictdisplay/subpagina
curtos por desenho isentos. Nao inventa correcao: quem completa e
build/completar_sem_conteudo.py; aqui sai o numero e a lista do que
resta e por que (fonte curta por desenho x sem fonte p/ completar).

Uso: python3 build/auditar_sem_conteudo.py --indice indice-publicado.json
     [--delta-indice delta/indice.json] [--saida relatorio.json]
Responsavel: andradepsageral@gmail.com. Ganho R$ 0.
"""
import argparse, collections, json, pathlib, sys

for _d in (pathlib.Path(__file__).parent, pathlib.Path.cwd() / "build", pathlib.Path.cwd()):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))
import vigia_mactutor as V

# secoes de verbete curto por desenho (selo, sociedade, gazetteer, indice):
# detectadas e contadas, mas nao sao erro de download
CURTA_POR_DESENHO = {"Miller", "EMS", "Gaz", "Societies", "Miscellaneous",
                     "Parismaps", "Diagrams", "OfTheDay", "TimesObituaries",
                     "OtherIndexes", "Map", "Search", "contactus", "license"}


def auditar(items):
    detectadas, por_desenho, isentas = [], [], 0
    for x in items:
        it = {"section": x.get("section"), "source_path": x.get("src", ""),
              "identifier": x.get("id"),
              "body": [" ".join(["p"] * int(x.get("words") or 0))],
              "links": [{"href": "/Biographies/X/"}] if V._poster(
                  {"source_path": x.get("src", ""), "identifier": x.get("id")}) else []}
        erros = V.sem_conteudo(it)
        if not erros:
            if (x.get("words") or 0) < 300:
                isentas += 1
            continue
        reg = {"id": x.get("id"), "code": x.get("code"), "title": x.get("title"),
               "section": x.get("section"), "words": x.get("words"),
               "src": x.get("src"), "erros": erros}
        (por_desenho if x.get("section") in CURTA_POR_DESENHO
         else detectadas).append(reg)
    return {"total_varrido": len(items),
            "detectadas": detectadas,
            "curtas_por_desenho": por_desenho,
            "isentas_curtas_por_desenho": isentas,
            "por_secao_detectadas": dict(collections.Counter(
                d["section"] for d in detectadas)),
            "por_secao_desenho": dict(collections.Counter(
                d["section"] for d in por_desenho))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--indice", required=True)
    ap.add_argument("--saida")
    a = ap.parse_args()
    items = json.loads(pathlib.Path(a.indice).read_text(encoding="utf-8"))["items"]
    r = auditar(items)
    resumo = {k: (len(v) if isinstance(v, list) else v) for k, v in r.items()}
    print(json.dumps(resumo, ensure_ascii=False))
    if a.saida:
        pathlib.Path(a.saida).write_text(json.dumps(r, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
