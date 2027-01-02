#!/usr/bin/env python3
"""Cadastro automatico Dragon History (Paulo, 2026-12-31).

Caminho ligado: vigia-aprovados.json (build/vigia_mactutor.py, so aprovado
na qualidade tipo papers) -> novos/<id>.json (fonte no repo) -> chunk
dados/Novos-001.json + indice.json, com identifier REAL Dragonfly-<12>
(build/identificador.py; registrado no resolvedor dgfly com --registrar,
mapa em build/codigos.json). Barrado NAO entra (revalidado aqui, mesmo se
vier dentro do arquivo de aprovados), repetido nao duplica, atualizado
substitui no lugar mantendo o codigo. Historico JSONL assinado de tudo.

Uso:
  python3 build/adicionar_novos.py --vigia vigia-aprovados.json \
      --indice indice-publicado.json --historico vigia-historico.jsonl
  python3 build/adicionar_novos.py            # manual: novos/*.json
  --check = so valida, nao grava nada. --registrar = cadastra codigo novo
  no resolvedor dgfly (rede; sem ele o codigo deterministico fica marcado
  pendente_registro no historico e NAO deve publicar antes de registrar).

Responsavel: andradepsageral@gmail.com. Ganho R$ 0.
"""
import argparse, copy, json, pathlib, re, sys, time, urllib.error, urllib.request

for _d in (pathlib.Path(__file__).parent, pathlib.Path.cwd() / "build", pathlib.Path.cwd()):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))
import vigia_mactutor as V
from identificador import code_for_alias

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESOLVER = "https://dragonfly-resolver.andradepsa-633.workers.dev/api/register"
SITE = "https://andradepsa.github.io/dragon/"
CODE_RE = re.compile(r"Dragonfly-[A-Za-z0-9]{12}$")


def _ler(path, padrao):
    p = pathlib.Path(path)
    if not p.exists():
        return copy.deepcopy(padrao)
    return json.loads(p.read_text(encoding="utf-8"))


def registrar_codigo(alias, tentativas=7, dormir=time.sleep):
    """Codigo real no resolvedor dgfly (idempotente por URL canonica).

    Paulo 2027-01-02: HTTP 429 NAO e barrado definitivo (9 posteres da
    primeira rodada se perderam assim). Retry com espera crescente,
    respeitando Retry-After; so desiste apos todas as tentativas e ai
    vira pendente_registro, nunca barrado."""
    ultimo = None
    for t in range(1, tentativas + 1):
        try:
            req = urllib.request.Request(
                RESOLVER, data=json.dumps({"url": SITE + "central.html#" + alias}).encode(),
                headers={"content-type": "application/json", "User-Agent": "Mozilla/5.0"})
            d = json.load(urllib.request.urlopen(req, timeout=60))
            if not CODE_RE.fullmatch(str(d.get("code", ""))):
                raise RuntimeError(f"resolvedor sem codigo valido p/ {alias}: {d}")
            return d["code"]
        except urllib.error.HTTPError as e:
            ultimo = e
            if e.code not in (429, 500, 502, 503, 504) or t == tentativas:
                raise
            espera = e.headers.get("Retry-After") if e.headers else None
            dormir(min(float(espera), 120) if espera and str(espera).isdigit()
                   else min(5 * 2 ** (t - 1), 120))
        except Exception as e:
            ultimo = e
            if t == tentativas:
                raise
            dormir(min(5 * 2 ** (t - 1), 120))
    raise ultimo


def candidatos_manual(novos_dir):
    out = []
    for f in sorted(pathlib.Path(novos_dir).glob("*.json")):
        if f.name == "modelo.json":
            continue
        d = _ler(f, {})
        if isinstance(d, dict) and not d.get("source_path"):
            d["source_path"] = "Novos/" + f.stem + ".html"
            if not d.get("id"):
                slug = re.sub(r"[^A-Za-z0-9]+", "-", f.stem).strip("-").upper()
                d["id"] = d["identifier"] = "DH-NOVOS-" + slug
        out.append(d)
    return out


def cadastrar(candidatos, indice_items, chunk_items, codigos, historico=None,
              registrar=False, registrar_fn=registrar_codigo):
    """Nucleo puro/testavel. Retorna (resumo, chunk_items, indice_items, codigos).

    Revalida qualidade (barrado nao entra), dedup por id/src/hash contra o
    indice e dentro do lote, atualizado substitui no chunk mantendo codigo.
    """
    hashes = {}
    for it in chunk_items:
        h = V.hash_conteudo(V.autocorrigir(it, []))
        hashes[it.get("source_path")] = h
        hashes[it.get("identifier") or it.get("id")] = h
    aprovados, atualizados, barrados, repetidos = V.avaliar(
        candidatos, indice_items, hashes, historico)
    # atualizado de pagina do arquivo (fora do chunk Novos) nao entra aqui:
    # quem atualiza pagina existente e a republicacao completa, sem duplicar.
    ids_chunk = {i.get("id") for i in chunk_items}
    entrar, fora = [], []
    for it in aprovados:
        entrar.append(("novo", it))
    for it in atualizados:
        (entrar if it["id"] in ids_chunk else fora).append(
            ("atualizado", it) if it["id"] in ids_chunk else it["id"])
    codigos = copy.deepcopy(codigos)
    mapa = codigos.setdefault("items", {})
    usados = {c: a for a, c in mapa.items()}
    usados.update({i["code"]: i["id"] for i in indice_items if i.get("code")})
    chunk = {i["id"]: i for i in chunk_items}
    indice = {i["id"]: i for i in indice_items}
    cadastrados, pendentes, pendentes_retry = [], [], []
    for tipo, it in entrar:
        alias = it["id"]
        code = mapa.get(alias) or (indice.get(alias) or {}).get("code")
        registrado = alias in mapa
        if not code:
            if registrar:
                try:
                    code = registrar_fn(alias)
                    mapa[alias] = code
                    registrado = True
                except Exception as e:  # sem codigo real nao entra AGORA,
                    # mas 429/rede nao e barrado definitivo: pendente p/
                    # proxima rodada tentar de novo (Paulo 2027-01-02)
                    pendentes_retry.append({"id": alias,
                                            "erro": f"registro dgfly pendente: {e}"})
                    if historico:
                        V.registrar(historico, {"evento": "registro_pendente",
                                                "id": alias, "erro": str(e)[:200]})
                    continue
            else:
                code = code_for_alias(alias)
        if usados.get(code) not in (None, alias):
            barrados.append({"id": alias, "erros": [f"codigo {code} ja e de {usados[code]}"]})
            continue
        usados[code] = alias
        it = {k: v for k, v in it.items() if k != "_vigia"}
        it["code"] = code
        chunk[alias] = it
        indice[alias] = {"id": alias, "code": code, "title": it["title"],
                         "section": it["section"], "type": it.get("type", "generic"),
                         "chunk": "dados/Novos-001.json", "words": it["word_count"],
                         "images": len(it.get("images") or []), "src": it["source_path"],
                         "categories": it.get("categories") or []}
        cadastrados.append(alias)
        if not registrado:
            pendentes.append(alias)
        if historico:
            V.registrar(historico, {"evento": "cadastro", "tipo": tipo, "id": alias,
                                    "code": code, "registrado_dgfly": registrado,
                                    "pendente_registro": not registrado})
    for b in barrados:
        if historico:
            V.registrar(historico, {"evento": "cadastro_barrado", **b})
    resumo = {"candidatos": len(candidatos), "cadastrados": cadastrados,
              "atualizados_fora_do_chunk": fora, "barrados": barrados,
              "repetidos": repetidos, "pendente_registro": pendentes,
              "pendente_registro_retry": pendentes_retry,
              "chunk_total": len(chunk), "indice_total": len(indice)}
    if historico:
        V.registrar(historico, {"evento": "cadastro_resumo",
                                **{k: (len(v) if isinstance(v, list) else v)
                                   for k, v in resumo.items()}})
    return resumo, list(chunk.values()), list(indice.values()), codigos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vigia", help="vigia-aprovados.json do vigia_mactutor")
    ap.add_argument("--novos-dir", default=str(ROOT / "novos"))
    ap.add_argument("--indice", help="indice.json (chunk dados/Novos-001.json ao lado)")
    ap.add_argument("--codigos", default=str(ROOT / "build/codigos.json"))
    ap.add_argument("--historico", default=str(ROOT / "vigia-historico.jsonl"))
    ap.add_argument("--registrar", action="store_true",
                    help="cadastra codigo novo no resolvedor dgfly (rede)")
    ap.add_argument("--check", action="store_true", help="so valida, nao grava")
    a = ap.parse_args()

    if a.vigia:
        d = _ler(a.vigia, {})
        candidatos = list(d.get("aprovados") or []) + list(d.get("atualizados") or [])
        # barrados do vigia nunca sao candidatos; ficam so no historico/alerta
    else:
        candidatos = candidatos_manual(a.novos_dir)

    indice_path = pathlib.Path(a.indice) if a.indice else None
    indice_doc = _ler(indice_path, {"items": []}) if indice_path else {"items": []}
    chunk_path = (indice_path.parent / "dados/Novos-001.json") if indice_path else None
    chunk_items = _ler(chunk_path, {"items": []}).get("items", []) if chunk_path else []
    codigos = _ler(a.codigos, {"items": {}, "pages": {}})

    resumo, chunk, indice, codigos = cadastrar(
        candidatos, indice_doc.get("items", []), chunk_items, codigos,
        historico=None if a.check else a.historico, registrar=a.registrar)
    print(json.dumps(resumo, ensure_ascii=False))
    if a.check:
        return 1 if resumo["barrados"] else 0

    # fonte no repo: novos/<id>.json de cada cadastrado (commitavel, auditavel)
    novos_dir = pathlib.Path(a.novos_dir); novos_dir.mkdir(parents=True, exist_ok=True)
    by_id = {i["id"]: i for i in chunk}
    for alias in resumo["cadastrados"]:
        f = novos_dir / (alias.lower() + ".json")
        texto = json.dumps(by_id[alias], ensure_ascii=False, indent=1)
        if not f.exists() or f.read_text(encoding="utf-8") != texto:
            V.gravar_atomico(f, texto)
    if a.registrar:
        V.gravar_atomico(a.codigos, json.dumps(codigos, ensure_ascii=False, sort_keys=True))
    if indice_path:
        V.gravar_atomico(chunk_path, json.dumps({"items": chunk}, ensure_ascii=False))
        indice_doc["items"] = indice
        V.gravar_atomico(indice_path, json.dumps(indice_doc, ensure_ascii=False))
    # barrado fica fora e no historico/resumo, mas nao derruba o build
    # completo (pages.yml): 40 novos antigos com residuo travavam tudo.
    # Sinal de barrado continua no --check (exit 1).
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
