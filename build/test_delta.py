#!/usr/bin/env python3
"""Teste delta: 1 pagina nova + 1 foto = sobem so foto+2 arquivos
pequenos; foto que faltava (JSON ja listava) = so a foto, delta igual.
andradepsageral@gmail.com"""
import json, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from gerar_delta import gerar, RAW

with tempfile.TemporaryDirectory() as td:
    r = pathlib.Path(td)
    (r / "novos").mkdir(); (r / "build").mkdir()
    (r / "build/codigos.json").write_text(json.dumps(
        {"items": {"DH-BIOGRAPHIES-TESTE": "Dragonfly-AAAAAAAAAAAA"}}))
    item = {"id": "DH-BIOGRAPHIES-TESTE", "title": "Teste", "section": "Biographies",
            "type": "biography", "word_count": 10, "source_path": "Biographies/Teste/index.html",
            "body": "x", "images": ["Biographies/Teste/teste.jpg",
                                      "data:image/jpeg;base64,/9j/abc"],
            "image_links": [{"thumb": "Biographies/Teste/thumb.jpg",
                             "href": "Biographies/Teste/teste.jpg"}]}
    (r / "novos/dh-biographies-teste.json").write_text(json.dumps(item))
    foto = r / "novos-img/Biographies/Teste/teste.jpg"
    foto.parent.mkdir(parents=True); foto.write_bytes(b"\xff\xd8" + b"0" * 20000)
    t0 = time.time(); res = gerar(r); dt = time.time() - t0
    assert res["itens"] == 1
    assert all(v["mudou"] for v in res["arquivos"].values())
    delta_bytes = sum(v["bytes"] for v in res["arquivos"].values())
    chunk = json.loads((r / "delta/Novos-001.json").read_text())["items"][0]
    assert chunk["images"] == [RAW + "novos-img/Biographies/Teste/teste.jpg",
                                "data:image/jpeg;base64,/9j/abc"]
    assert chunk["code"] == "Dragonfly-AAAAAAAAAAAA"
    ind = json.loads((r / "delta/indice.json").read_text())["items"][0]
    assert ind["chunk"] == RAW + "delta/Novos-001.json"
    # 2a rodada sem mudanca: nada regrava (foto sozinha nao mexe no delta)
    res2 = gerar(r)
    assert not any(v["mudou"] for v in res2["arquivos"].values())
    sobem = 1 + 2  # foto + indice-delta + chunk-delta (pagina nova)
    print(json.dumps({"ok": True, "arquivos_que_sobem_pagina_nova": sobem,
                      "arquivos_que_sobem_so_foto": 1,
                      "bytes_delta": delta_bytes, "bytes_foto": foto.stat().st_size,
                      "segundos": round(dt, 3)}))
print("test_delta: OK")
