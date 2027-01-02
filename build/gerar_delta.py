#!/usr/bin/env python3
"""Delta Dragon History (Paulo 2026-12-31 22:38): subir SO a foto/pagina
nova, sem republicar o site inteiro (21 mil arquivos/662 MB).

Rota: novos/*.json + novos-img/ ja sao commitados pelo vigia na main
[skip ci]. Este programa gera delta/indice.json + delta/Novos-001.json
(pequenos) no mesmo commit; a central/home mesclam esse indice servido
por raw.githubusercontent.com (CORS *) e as fotos vem de novos-img/
pelo mesmo raw. Publicar = o commit do vigia; NENHUM patch/Pages.
1 foto que faltava (JSON ja listava) = commit de 1 arquivo, delta nao
muda. Consolidacao no site (patch/pages) vira ocasional, nao diaria.
So grava arquivo se o conteudo mudou. andradepsageral@gmail.com
"""
import copy, json, pathlib, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent

def _trava_verificador(root, chunk):
    """Correcao permanente junto do Vigia (Paulo 2027-01-01): todo item
    novo do delta passa pelo verificar_paginas antes do commit do vigia;
    trava (residuo/categoria pobre/formula duplicada/apostrofo/tabela)
    reprova e nada publica. Sem indice-publicado.json (teste local
    isolado) nao ha base de comparacao: pula, sem inventar."""
    indice = root / "indice-publicado.json"
    if not chunk or not indice.exists():
        return {"verificador": "sem base/chunk, pulado"}
    with tempfile.TemporaryDirectory() as td:
        base = pathlib.Path(td)
        (base / "dados").mkdir()
        (base / "indice.json").write_text(indice.read_text(encoding="utf-8"), encoding="utf-8")
        (base / "dados" / "novos.json").write_text(
            json.dumps({"items": chunk}, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, str(root / "build/verificar_paginas.py"), str(base)],
                           capture_output=True, text=True)
        print(r.stdout[-2000:])
        if r.returncode != 0:
            raise SystemExit("verificar_paginas TRAVA FALHOU nos novos: delta nao publica")
    return {"verificador": "TRAVA OK", "itens": len(chunk)}
RAW = "https://raw.githubusercontent.com/andradepsa/dragon/main/"
CHUNK_URL = RAW + "delta/Novos-001.json"

def _abs(rel):
    # data: ja e a foto embutida; prefixar RAW quebra a imagem (Paulo 2027-01-02)
    return rel if rel.startswith(("http://", "https://", "data:")) else RAW + "novos-img/" + rel.lstrip("/")

def gerar(root=ROOT):
    root = pathlib.Path(root)
    # Correcao permanente junto do Vigia (Paulo 2027-01-02): antes do
    # delta, detecta pagina sem conteudo/curta em novos/ e completa o
    # que der (citacao Kenneth O May Prize). Falha aqui nao derruba o
    # delta: fica no relatorio impresso, pagina curta nao some calada.
    try:
        sys.path.insert(0, str(root / "build"))
        import completar_sem_conteudo as C
        rel = C.completar_novos(root / "novos",
                                historico=root / "vigia-historico.jsonl")
        print(json.dumps({"sem_conteudo": {
            "detectadas": len(rel["detectadas"]),
            "completadas": [c["id"] for c in rel["completadas"]],
            "restantes": [r.get("id") for r in rel["restantes"]]}},
            ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"sem_conteudo_erro": repr(e)[:200]}, ensure_ascii=False))
    codigos = {}
    cf = root / "build/codigos.json"
    if cf.exists():
        codigos = json.loads(cf.read_text(encoding="utf-8")).get("items", {})
    chunk, indice = [], []
    for f in sorted((root / "novos").glob("*.json")):
        if f.name == "modelo.json":
            continue
        it = json.loads(f.read_text(encoding="utf-8"))
        alias = it.get("id") or it.get("identifier")
        if not alias or not it.get("title"):
            continue
        it = copy.deepcopy(it)
        it["id"] = it["identifier"] = alias
        it["code"] = it.get("code") or codigos.get(alias, "")
        it["images"] = [_abs(r) for r in it.get("images") or []]
        for p in it.get("image_links") or []:
            for k in ("thumb", "href"):
                if p.get(k) and not p[k].startswith(("http", "#", "data:")) and "." in p[k].rsplit("/", 1)[-1]:
                    p[k] = _abs(p[k])
        chunk.append(it)
        indice.append({"id": alias, "code": it["code"], "title": it["title"],
                       "section": it.get("section", "Novos"),
                       "type": it.get("type", "generic"), "chunk": CHUNK_URL,
                       "words": it.get("word_count", 0),
                       "images": len(it["images"]),
                       "src": it.get("source_path", ""),
                       "categories": it.get("categories") or []})
    chunk.sort(key=lambda i: i["id"]); indice.sort(key=lambda i: i["id"])
    trava = _trava_verificador(root, chunk)
    out = {}
    for nome, doc in (("indice.json", {"items": indice}),
                      ("Novos-001.json", {"items": chunk})):
        texto = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
        p = root / "delta" / nome
        mudou = not p.exists() or p.read_text(encoding="utf-8") != texto
        if mudou:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(texto, encoding="utf-8")
        out[nome] = {"bytes": len(texto.encode()), "mudou": mudou}
    return {"itens": len(indice), "arquivos": out, "trava": trava}

if __name__ == "__main__":
    print(json.dumps(gerar(), ensure_ascii=False))
