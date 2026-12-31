#!/usr/bin/env python3
"""Vigia MacTutor -> Dragon History (Paulo 2026-12-31).
Trava novidade: so entra id/src/hash que nao existe no indice atual.
Qualidade tipo papers: barrado nao publica. Historico: JSONL de tudo.
Uso: python3 build/vigia_mactutor.py --check novos.json --indice producao/indice.json
Sem rede, sem chave, sem publicar: so decide aprovado/barrado e registra."""
import argparse, hashlib, json, pathlib, re, datetime

def _hash(it):
    return hashlib.sha256(json.dumps(it, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def qualidade(it):
    erros = []
    if not str(it.get("title", "")).strip(): erros.append("sem titulo")
    corpo = " ".join(it.get("body") or []) if isinstance(it.get("body"), list) else str(it.get("body", ""))
    if len(corpo.split()) < 20: erros.append("texto curto/vazio")
    for mau in ("THIS LINK", "MacTutor", "st-andrews", "�"):
        if mau in corpo: erros.append(f"residuo {mau}")
    if not re.fullmatch(r"DH-[A-Z0-9-]+", str(it.get("identifier") or it.get("id") or "")):
        erros.append("identifier fora do padrao DH-")
    if not it.get("section"): erros.append("sem secao")
    for l in it.get("links") or []:
        if not str(l.get("href", "")).strip(): erros.append("link vazio")
    return erros

def avaliar(candidatos, indice):
    ids = {i["id"] for i in indice}; srcs = {i.get("src") for i in indice}
    hashes = set(); aprovados, barrados, repetidos = [], [], []
    for it in candidatos:
        h = _hash(it); ident = it.get("identifier") or it.get("id")
        if ident in ids or (it.get("source_path") and it["source_path"] in srcs) or h in hashes:
            repetidos.append(ident); continue
        hashes.add(h)
        erros = qualidade(it)
        (barrados if erros else aprovados).append({"id": ident, "erros": erros} if erros else it)
    return aprovados, barrados, repetidos

def registrar(hist_path, evento):
    evento = {"quando": datetime.datetime.now(datetime.timezone.utc).isoformat(), **evento}
    with open(hist_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(evento, ensure_ascii=False) + "\n")
    return evento

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--check", required=True)
    ap.add_argument("--indice", default="producao/indice.json")
    ap.add_argument("--historico", default="vigia-historico.jsonl"); a = ap.parse_args()
    cand = json.loads(pathlib.Path(a.check).read_text(encoding="utf-8"))
    cand = cand if isinstance(cand, list) else cand.get("items", [cand])
    indice = json.loads(pathlib.Path(a.indice).read_text(encoding="utf-8"))["items"]
    ap_, ba, re_ = avaliar(cand, indice)
    registrar(a.historico, {"candidatos": len(cand), "aprovados": len(ap_),
                            "barrados": ba, "repetidos": re_})
    print(json.dumps({"aprovados": len(ap_), "barrados": ba, "repetidos": re_}, ensure_ascii=False))
    raise SystemExit(1 if ba else 0)
