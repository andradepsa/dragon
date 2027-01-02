#!/usr/bin/env python3
"""Teste cadastro automatico: vigia-aprovados -> novos/ + chunk + indice.
Novo entra com identifier real, barrado nao entra (mesmo infiltrado nos
aprovados), repetido nao duplica, atualizado substitui mantendo codigo,
colisao de codigo barra, historico assinado, idempotente. Sem rede.
Roda: python3 build/test_adicionar_novos.py"""
import json, pathlib, re, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import adicionar_novos as A
import vigia_mactutor as V

def item(src, titulo, n=400):
    return {"title": titulo, "source_path": src,
            "body": [" ".join(["matematica"] * n)], "links": [], "images": []}

def main():
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        indice = [{"id": "DH-BIOGRAPHIES-EULER", "src": "Biographies/Euler/index.html",
                   "section": "Biographies", "type": "biography",
                   "chunk": "dados/Biographies-001.json", "code": "Dragonfly-vs2s5VJ4qnmq"}]
        chunk = [V.autocorrigir(item("Biographies/JaNovo/index.html", "Ja Novo"), [])]
        chunk[0]["code"] = "Dragonfly-AAAAAAAAAAAA"
        indice.append({"id": chunk[0]["id"], "src": chunk[0]["source_path"],
                       "section": "Biographies", "type": "biography",
                       "chunk": "dados/Novos-001.json", "code": "Dragonfly-AAAAAAAAAAAA"})
        codigos = {"items": {chunk[0]["id"]: "Dragonfly-AAAAAAAAAAAA"}, "pages": {}}
        cand = [item("Biographies/NovoUm/index.html", "Novo Um"),          # novo
                item("HistTopics/TemaNovo/index.html", "Tema Novo"),       # novo outra secao
                {"title": "", "body": [], "links": [], "images": []},      # barrado infiltrado
                item("Biographies/Euler/index.html", "Euler"),             # repetido arquivo
                item("Biographies/JaNovo/index.html", "Ja Novo Mudou", 500),# atualizado chunk
                item("Biographies/NovoUm/index.html", "Novo Um")]          # duplicado no lote
        hist = td / "h.jsonl"
        resumo, chunk2, indice2, cod2 = A.cadastrar(cand, indice, chunk, codigos, hist)
        ids = [i["id"] for i in indice2]
        assert len(ids) == len(set(ids)) == 4, ids                     # euler+janovo+2 novos
        assert "DH-BIOGRAPHIES-NOVOUM" in ids and "DH-HISTTOPICS-TEMANOVO" in ids
        assert len(resumo["barrados"]) == 1 and len(resumo["repetidos"]) >= 1, resumo
        novo = next(i for i in chunk2 if i["id"] == "DH-BIOGRAPHIES-NOVOUM")
        assert re.fullmatch(r"Dragonfly-[A-Za-z0-9]{12}", novo["code"]), novo["code"]
        assert novo["code"] == A.code_for_alias("DH-BIOGRAPHIES-NOVOUM")
        janovo = next(i for i in chunk2 if i["id"] == chunk[0]["id"])
        assert janovo["title"] == "Ja Novo Mudou" and janovo["code"] == "Dragonfly-AAAAAAAAAAAA"
        assert set(resumo["pendente_registro"]) == {"DH-BIOGRAPHIES-NOVOUM", "DH-HISTTOPICS-TEMANOVO"}
        # segunda rodada identica = nada novo, nada duplicado
        resumo2, chunk3, indice3, _ = A.cadastrar(cand, indice2, chunk2, cod2, hist)
        assert not resumo2["cadastrados"] and len(indice3) == 4, resumo2
        # colisao: codigo deterministico ja pertence a outro alias -> barrado
        cod_col = {"items": {"DH-OUTRO": A.code_for_alias("DH-BIOGRAPHIES-COLIDE")}, "pages": {}}
        r3, _, ind4, _ = A.cadastrar([item("Biographies/Colide/index.html", "Colide")],
                                     indice, [], cod_col, hist)
        assert r3["barrados"] and not r3["cadastrados"] and len(ind4) == len(indice), r3
        # --registrar com resolvedor falso: codigo real gravado no mapa
        r4, ch4, _, cod4 = A.cadastrar([item("Curves/CurvaNova/index.html", "Curva Nova")],
                                       indice, [], {"items": {}, "pages": {}}, hist,
                                       registrar=True,
                                       registrar_fn=lambda alias: "Dragonfly-ZZZZZZZZZZZZ")
        assert cod4["items"]["DH-CURVES-CURVANOVA"] == "Dragonfly-ZZZZZZZZZZZZ" and not r4["pendente_registro"]
        # historico assinado com cadastro + barrado + resumo
        eventos = [json.loads(l) for l in hist.read_text().splitlines()]
        assert all(e["responsavel"] == "andradepsageral@gmail.com" for e in eventos)
        assert {"cadastro", "cadastro_barrado", "cadastro_resumo"} <= {e["evento"] for e in eventos}
        # CLI ponta a ponta: vigia-aprovados.json -> novos/ + chunk + indice
        prod = td / "producao"; (prod / "dados").mkdir(parents=True)
        (prod / "indice.json").write_text(json.dumps({"items": indice}))
        vigia = td / "vigia-aprovados.json"
        vigia.write_text(json.dumps({"aprovados": [item("Miller/SeloNovo/index.html", "Selo Novo")],
                                     "atualizados": [], "assets_novos": []}))
        cmd = [sys.executable, str(pathlib.Path(__file__).parent / "adicionar_novos.py"),
               "--vigia", str(vigia), "--novos-dir", str(td / "novos"),
               "--indice", str(prod / "indice.json"), "--codigos", str(td / "codigos.json"),
               "--historico", str(td / "h2.jsonl")]
        r = subprocess.run(cmd, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        assert (td / "novos/dh-miller-selonovo.json").exists()
        ind = json.loads((prod / "indice.json").read_text())["items"]
        ch = json.loads((prod / "dados/Novos-001.json").read_text())["items"]
        assert len(ind) == 3 and len(ch) == 1 and ch[0]["code"] == ind[-1]["code"]
        r = subprocess.run(cmd, capture_output=True, text=True)  # idempotente
        assert json.loads(r.stdout)["cadastrados"] == [], r.stdout
        assert len(json.loads((prod / "indice.json").read_text())["items"]) == 3
    print("test_adicionar_novos: OK (novo identifier real/barrado fora/repetido/"
          "atualizado/colisao/registrar/historico/CLI idempotente)")

if __name__ == "__main__":
    main()
