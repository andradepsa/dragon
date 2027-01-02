#!/usr/bin/env python3
"""Teste completar sem conteudo (Paulo 2027-01-02): biografia so de
encaminhamento p/ citacao Kenneth O May Prize e detectada e completada
com o texto que ja esta na pagina do premio, mantendo code/id; poster
curto com link nao e detectado; generica curta fica restante.
Sem rede: python3 build/test_completar_sem_conteudo.py"""
import json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import completar_sem_conteudo as C
import vigia_mactutor as V

MAY = {"id": "DH-HONOURS-MAY-PRIZE", "title": "The Kenneth O May Prize",
       "body": ["2025", "Intro do premio.",
                "David Rowe", "11 August 1950", "U.S.A.",
                " ".join(["carreira"] * 160),
                "Citation for the 2025 Kenneth O May Prize and Medal.",
                " ".join(["citacao"] * 160)]}
ROWE = {"id": "DH-BIOGRAPHIES-ROWE-DAVID", "identifier": "DH-BIOGRAPHIES-ROWE-DAVID",
        "section": "Biographies", "type": "biography", "title": "David E Rowe",
        "code": "Dragonfly-VGx4yWfaanqh",
        "source_path": "Biographies/Rowe_David/index.html",
        "body": ["## Quick Info", "Born", "11 August 1950 USA", "## Biography",
                 "Details for this mathematician are given in the citations "
                 "for the Kenneth O May Prize.",
                 "To see them press THIS LINK.", "## Honours",
                 "1. The Kenneth O May Prize 2025"],
        "links": [{"title": "THIS LINK", "href": "../../Honours/May_Prize/#Rowe_David"}],
        "images": ["Biographies/Rowe_David/rowe_david.jpg"], "word_count": 30}

with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td)
    (td / "dh-biographies-rowe-david.json").write_text(json.dumps(ROWE))
    poster = dict(ROWE, id="DH-BIOGRAPHIES-ROWE-DAVID-POSTER-LIVED",
                  source_path="Biographies/Rowe_David/poster/lived/index.html",
                  body=["Poster of David Rowe was born in 1950. "
                        "Find out more in the full biography of David E Rowe."],
                  links=[{"title": "full biography", "href": "/Biographies/Rowe_David/"}])
    (td / "poster.json").write_text(json.dumps(poster))
    curta = {"id": "DH-EXTRAS-CURTA", "section": "Extras", "title": "Curta",
             "source_path": "Extras/Curta/index.html",
             "body": [" ".join(["x"] * 50)], "links": [], "images": [],
             "word_count": 50}
    (td / "curta.json").write_text(json.dumps(curta))
    assert V.sem_conteudo(V.autocorrigir(ROWE, []))
    r = C.completar_novos(td, may=MAY)
    assert set(r["detectadas"]) == {"DH-BIOGRAPHIES-ROWE-DAVID", "DH-EXTRAS-CURTA"}, r
    assert len(r["completadas"]) == 1, r
    c = r["completadas"][0]
    assert c["palavras_depois"] > c["palavras_antes"] + 150, c
    feito = json.loads((td / "dh-biographies-rowe-david.json").read_text())
    assert feito["code"] == "Dragonfly-VGx4yWfaanqh"
    assert not any("THIS LINK" in p for p in feito["body"])
    assert not V.sem_conteudo(V.autocorrigir(feito, [])), feito["word_count"]
    assert [x["id"] for x in r["restantes"]] == ["DH-EXTRAS-CURTA"], r
    r2 = C.completar_novos(td, may=MAY)  # idempotente
    assert not r2["completadas"], r2
print("test_completar_sem_conteudo: OK (detecta/completa/mantem code/"
      "poster isento/restante/idempotente)")
