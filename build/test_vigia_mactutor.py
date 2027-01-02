#!/usr/bin/env python3
"""Testes ponta a ponta do vigia MacTutor (Paulo 2026-12-31): todas
categorias, autocorrecao, repetido/atualizado/barrado, scan pasta, crawl
local, CLI legado, aprovado entrando em indice+chunk e auditoria.
Roda sem rede externa: python3 build/test_vigia_mactutor.py"""
import functools, http.server, json, pathlib, subprocess, sys, tempfile, threading
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import vigia_mactutor as V

def pagina(titulo, extra=""):
    return (f"<html><body><main><h1>{titulo}</h1><p>"
            + " ".join(["matematica"] * 400) + f" {extra}</p></main></body></html>")

def main():
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        # fixture: bio nova, categoria nova, asset PDF/imagem, pagina quebrada
        (td / "Biographies/Novo").mkdir(parents=True)
        (td / "Biographies/Novo/index.html").write_text(pagina("Novo Matematico"))
        (td / "CategoriaNova/Tema").mkdir(parents=True)
        (td / "CategoriaNova/Tema/index.html").write_text(pagina("Tema Novo"))
        (td / "Miller").mkdir(); (td / "Miller/novo.pdf").write_bytes(b"%PDF-teste")
        (td / "Miller/selo.jpg").write_bytes(b"\xff\xd8teste")
        cand, assets = V.scan_dir(td)
        assert len(cand) == 2 and len(assets) == 2, (cand, assets)
        indice = [{"id": "DH-BIOGRAPHIES-EULER", "src": "Biographies/Euler/index.html",
                   "section": "Biographies", "code": "Dragonfly-vs2s5VJ4qnmq"}]
        ap, at, ba, re_ = V.avaliar(cand, indice)
        assert len(ap) == 2 and not ba and not re_, (ap, ba, re_)
        assert {i["section"] for i in ap} == {"Biographies", "CategoriaNova"}
        # segunda passada = tudo repetido (trava anti-duplicado)
        indice2 = indice + [{"id": i["id"], "src": i["source_path"]} for i in ap]
        hashes = {i["source_path"]: i["_vigia"]["hash"] for i in ap}
        ap2, at2, ba2, re2 = V.avaliar(cand, indice2, hashes)
        assert not ap2 and not at2 and len(re2) == 2, (ap2, at2, re2)
        # conteudo mudou = atualizado, nao repetido nem duplicado
        cand[0] = dict(cand[0], body=[" ".join(["mudou"] * 500)])
        ap3, at3, ba3, re3 = V.avaliar(cand[:1], indice2, hashes)
        assert len(at3) == 1 and not ap3, (ap3, at3)
        # aprovado entra em chunk+indice e auditoria enxerga (ponta a ponta)
        prod = td / "producao"; (prod / "dados").mkdir(parents=True)
        (prod / "dados/Novos-001.json").write_text(json.dumps({"items": ap}))
        itens = indice + [{"id": i["id"], "src": i["source_path"], "section": i["section"],
                           "chunk": "dados/Novos-001.json",
                           "code": "Dragonfly-" + "A" * 12} for i in ap[:1]]
        (prod / "indice.json").write_text(json.dumps({"items": itens}))
        assert V.hashes_do_indice(prod / "indice.json")
        # crawl local: semente de secao lista pagina nova
        raiz = td / "site"; (raiz / "Biographies").mkdir(parents=True)
        (raiz / "Biographies/index.html").write_text(
            '<main><h1>Biographies</h1><a href="Novo/index.html">Novo</a>'
            '<a href="Euler/index.html">Euler</a></main>')
        (raiz / "Biographies/Novo").mkdir()
        (raiz / "Biographies/Novo/index.html").write_text(pagina("Novo"))
        srv = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler,
                                                directory=str(raiz)))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            cand_c, _ = V.scan_crawl(f"http://127.0.0.1:{srv.server_port}", indice)
        finally:
            srv.shutdown()
        assert [c["source_path"] for c in cand_c] == ["Biographies/Novo/index.html"], cand_c
        # CLI legado --check compativel
        novos = td / "novos.json"; novos.write_text(json.dumps([V._item_teste("Curves", 7)]))
        idx = td / "indice.json"; idx.write_text(json.dumps({"items": indice}))
        r = subprocess.run([sys.executable, str(pathlib.Path(__file__).parent / "vigia_mactutor.py"),
                            "--check", str(novos), "--indice", str(idx),
                            "--historico", str(td / "h.jsonl"), "--estado", str(td / "e.json"),
                            "--alerta", str(td / "a.json"), "--saida", str(td / "s.json")],
                           capture_output=True, text=True)
        assert r.returncode == 0 and json.loads(r.stdout)["aprovados"] == 1, r.stdout + r.stderr
        assert (td / "h.jsonl").exists() and (td / "s.json").exists()
    saude = V.health()
    assert saude["ok"], saude
    print("test_vigia_mactutor: OK (scan/crawl/autocorrecao/repetido/atualizado/"
          "categoria-nova/assets/CLI/indice/health)")

if __name__ == "__main__":
    main()
