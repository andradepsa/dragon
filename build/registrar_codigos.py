#!/usr/bin/env python3
"""Cadastra TODAS as paginas Dragon History no resolvedor dgfly
(Worker dragonfly-resolver) e guarda o mapa alias->codigo em
build/codigos.json. Retomavel: pula ja cadastrados. Sequencial com
retry (concorrencia derruba a conexao)."""
import json, pathlib, time, urllib.request, urllib.error
BASE=pathlib.Path(__file__).resolve().parent.parent
MAP=BASE/"build/codigos.json"
API="https://dragonfly-resolver.andradepsa-633.workers.dev/api/register"
SITE="https://andradepsa.github.io/dragon/"
MAIN={"index.html":"","biographies.html":"biographies.html","topics.html":"topics.html",
"curves.html":"curves.html","sitemap.html":"sitemap.html","search.html":"search.html",
"contador.html":"contador.html","central.html":"central.html","biography.html":"biography.html"}
def reg(url):
    for k in range(6):
        try:
            req=urllib.request.Request(API,data=json.dumps({"url":url}).encode(),
                headers={"content-type":"application/json","User-Agent":"Mozilla/5.0"})
            d=json.load(urllib.request.urlopen(req,timeout=60))
            if d.get("code"): return d["code"]
        except Exception as e:
            print("retry",k,url,e,flush=True); time.sleep(2*(k+1))
    raise RuntimeError(url)
def main():
    m=json.loads(MAP.read_text()) if MAP.exists() else {"pages":{},"items":{}}
    for page,rel in MAIN.items():
        if page not in m["pages"]:
            m["pages"][page]=reg(SITE+rel); print(page,m["pages"][page],flush=True)
    indice=json.loads((pathlib.Path.home()/"workspace/mactutor/producao/indice.json").read_text())["items"]
    done=0
    for it in indice:
        if it["id"] in m["items"]: continue
        m["items"][it["id"]]=reg(SITE+"central.html#"+it["id"]); done+=1
        if done%200==0:
            MAP.write_text(json.dumps(m,ensure_ascii=False,sort_keys=True))
            print("cadastrados",len(m["items"]),"/",len(indice),flush=True)
    MAP.write_text(json.dumps(m,ensure_ascii=False,sort_keys=True))
    codes=list(m["items"].values())
    assert len(codes)==len(indice)==len(set(codes)), (len(codes),len(set(codes)))
    print("OK",len(codes),"unicos; Euler",m["items"].get("DH-BIOGRAPHIES-EULER"))
if __name__=="__main__": main()
