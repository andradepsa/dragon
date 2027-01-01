#!/usr/bin/env python3
"""Foto das paginas novas (Paulo 2026-12-31): novos/*.json sem images ->
busca pagina fonte, extrai foto, baixa arquivo p/ novos-img/<caminho>
(patch_site copia p/ _site). Idempotente. andradepsageral@gmail.com"""
import json, pathlib, sys, urllib.request
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import extrair_json as E
ROOT=pathlib.Path(__file__).resolve().parent.parent
BASE="https://mathshistory.st-andrews.ac.uk/"
def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"DragonHistory-Vigia/1.0"})
    return urllib.request.urlopen(req,timeout=60).read()
def main():
    feitos=0
    for f in sorted((ROOT/"novos").glob("*.json")):
        if f.name=="modelo.json": continue
        d=json.loads(f.read_text(encoding="utf-8")); src=d.get("source_path") or ""
        if not src.endswith("index.html"): continue
        # Amostra 2026-12-31: JSON novo ja vem com images, mas arquivo nao
        # baixado (Diagrams/EMS 404). Baixar faltantes mesmo com images.
        if d.get("images"):
            baixou=False
            for rel in d["images"]:
                dst=ROOT/"novos-img"/rel
                if dst.exists(): continue
                try:
                    dst.parent.mkdir(parents=True,exist_ok=True); dst.write_bytes(fetch(BASE+rel)); baixou=True; print(f.name,rel)
                except Exception as e: print(rel,"erro",repr(e)[:120])
            if baixou: feitos+=1
            continue
        try:
            html=fetch(BASE+src[:-len("index.html")]).decode("utf-8","ignore")
            class Z:
                def read(self,_p): return html.encode()
            E.ROOT=""; it=E.item(Z(),d.get("section",""),d.get("type","generic"),src)
        except Exception as e:
            print(f.name,"erro",repr(e)[:120]); continue
        imgs=[]
        for rel in it.get("images") or []:
            dst=ROOT/"novos-img"/rel
            try:
                if not dst.exists():
                    dst.parent.mkdir(parents=True,exist_ok=True); dst.write_bytes(fetch(BASE+rel))
                imgs.append(rel)
            except Exception as e: print(rel,"erro",repr(e)[:120])
        if imgs:
            d["images"]=imgs; d["image_links"]=it.get("image_links") or []
            f.write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding="utf-8"); feitos+=1
            print(f.name,imgs)
    print("com foto:",feitos)
if __name__=="__main__": main()
