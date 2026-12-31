#!/usr/bin/env python3
"""Dragon History producao completa local (Paulo 2026-12-31: terminar tudo, depois subir).
Extrai TODAS paginas HTML do ZIP para JSON texto completo + fotos + identificador,
manifesto, indice leve e volumes locais prontos. Nao sobe nada."""
import zipfile, re, json, collections, pathlib, shutil, posixpath, hashlib, time, sys
# robusto: roda da raiz (workflow copia p/ .) ou de build/; acha modulos irmaos
for _d in (pathlib.Path(__file__).parent, pathlib.Path.cwd()/"build", pathlib.Path.cwd()):
    if str(_d) not in sys.path: sys.path.insert(0,str(_d))
import extrair_json as E

BASE = pathlib.Path.cwd()
ZIP = BASE / "MacTutor 2025.zip"
OUT = BASE / "producao"
ROOT = "MacTutor 2025/"
TYPE = {"Biographies":"biography","HistTopics":"topic","Curves":"curve",
        "Societies":"society","Obituaries":"obituary","TimesObituaries":"obituary"}
SKIP_FILES = {"static/img/logo.png","static/img/st-andrews-logo.png@h=e46f195e",
              "static/img/favicon.gif","static/img/background.png@h=b58372c5",
              "static/img/background-faded.png"}
CHUNK_BYTES = 15_000_000
VOL_BYTES = 800_000_000
VOL_FILES = 18_000

def resolve(base_path, ref):
    ref = ref.split("#")[0].split("?")[0]
    if not ref or ref.startswith(("http://","https://","//","data:","mailto:")):
        return None
    p = posixpath.normpath(posixpath.join(posixpath.dirname(base_path), ref))
    return p if not p.startswith("..") else None

def main():
    t0=time.time()
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT/"dados").mkdir(parents=True)
    z = zipfile.ZipFile(ZIP)
    names = {i.filename[len(ROOT):]: i for i in z.infolist()
             if i.filename.startswith(ROOT) and not i.filename.endswith("/")}
    html_paths = sorted(p for p in names if p.lower().endswith((".html",".htm")))
    print("html", len(html_paths), "files", len(names), flush=True)

    sections = collections.defaultdict(lambda: {"html":0,"items":0,"words":0,"blocks":0,
        "image_refs":0,"items_with_images":0,"links":0,"errors":[]})
    indice, seen_ids, image_files = [], {}, set()
    chunks_meta = []
    cur, cur_section, cur_bytes, chunk_no = [], None, 0, collections.Counter()

    def flush():
        nonlocal cur, cur_bytes
        if not cur: return
        chunk_no[cur_section]+=1
        name=f"{cur_section}-{chunk_no[cur_section]:03d}.json"
        data={"project":"Dragon History","part_of":"Dragonfly","section":cur_section,
              "chunk":chunk_no[cur_section],"items":cur}
        p=OUT/"dados"/name
        p.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
        chunks_meta.append({"file":f"dados/{name}","section":cur_section,
                            "items":len(cur),"bytes":p.stat().st_size})
        for it in cur:
            from identificador import code_for_alias as _code
            indice.append({"id":it["identifier"],"code":_code(it["identifier"]),"title":it["title"],"section":it["section"],
                           "type":it["type"],"chunk":f"dados/{name}","words":it["word_count"],
                           "images":len(it["images"]),"src":it["source_path"]})
        cur,cur_bytes=[],0

    for n,path in enumerate(html_paths,1):
        section = path.split("/")[0] if "/" in path else "Home"
        st=sections[section]; st["html"]+=1
        if cur_section is not None and section!=cur_section:
            flush()
        cur_section=section
        try:
            it=E.item(z,section,TYPE.get(section,"generic"),path)
            s=E.main_html(z,path)
            imgs=[]
            for _q,_u in re.findall(r"<img[^>]+src=(?:[\"']([^\"']+)[\"']|([^\s>]+))",s,re.I):
                r=resolve(path,_q or _u)
                if r and r in names and r not in SKIP_FILES and r not in imgs:
                    imgs.append(r); image_files.add(r)
            it["images"]=imgs
            # selos: miniatura clicavel p/ imagem grande (aspas simples no original)
            image_links=[]
            for _hq,_hu,_sq,_su in re.findall(
                    r"<a[^>]+href=(?:[\"']([^\"']+)[\"']|([^\s>]+))[^>]*>\s*<img[^>]+src=(?:[\"']([^\"']+)[\"']|([^\s>]+))",
                    s,re.I):
                thumb=resolve(path,_sq or _su); big=resolve(path,_hq or _hu)
                if thumb and big and thumb in names and big in names:
                    if thumb not in imgs: imgs.append(thumb); image_files.add(thumb)
                    image_files.add(big)
                    pair={"thumb":thumb,"href":big}
                    if pair not in image_links: image_links.append(pair)
            it["image_links"]=image_links
            # links: sem resquicio fonte; externo da fonte vira caminho interno se der
            links=[]
            for l in it["links"]:
                import html as _html
                href=_html.unescape(l["href"]).strip()
                m=re.search(r'mathshistory\.st-andrews\.ac\.uk/(.+)',href)
                if m: href="/"+m.group(1)
                if "st-andrews" in href: continue
                links.append({"title":l["title"],"href":href})
            it["links"]=links
            base_id=it["identifier"]; cand=base_id; k=1
            while cand in seen_ids:
                k+=1; cand=f"{base_id}-{k}"
            seen_ids[cand]=1; it["identifier"]=it["id"]=cand
            cur.append(it); cur_bytes+=len(json.dumps(it,ensure_ascii=False))
            st["items"]+=1; st["words"]+=it["word_count"]; st["blocks"]+=len(it["body"])
            st["image_refs"]+=len(imgs); st["items_with_images"]+=bool(imgs); st["links"]+=len(links)
            if cur_bytes>=CHUNK_BYTES: flush()
        except Exception as e:
            st["errors"].append({"path":path,"error":repr(e)[:200]})
        if n%2000==0: print(n,"/",len(html_paths),round(time.time()-t0),"s",flush=True)
    flush()

    # volumes: site+JSON no vol-01; demais arquivos (fotos/PDF/etc) repartidos
    vol_root=OUT/"volumes"; vol_root.mkdir()
    volumes=[]; vol_no=1; vol_bytes=0; vol_files=0
    def vol_dir():
        d=vol_root/f"vol-{vol_no:02d}"; d.mkdir(exist_ok=True); return d
    def account(size):
        nonlocal vol_no,vol_bytes,vol_files
        if vol_files and (vol_bytes+size>VOL_BYTES or vol_files>=VOL_FILES):
            volumes.append({"volume":f"vol-{vol_no:02d}","files":vol_files,"bytes":vol_bytes})
            vol_no+=1; vol_bytes=0; vol_files=0
        vol_bytes+=size; vol_files+=1
    # modelo (paginas principais+central) na raiz do vol-01
    for f in sorted((BASE/"modelo").glob("*.html")):
        if f.name=="cadastro.html": continue  # telinha vive em cadastro/, nao na raiz
        account(f.stat().st_size); shutil.copy2(f,vol_dir()/f.name)
    for c in chunks_meta:
        src=OUT/c["file"]; account(src.stat().st_size)
        dst=vol_dir()/c["file"]; dst.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,dst)
    file_map={}
    skipped=[]
    for path in sorted(names):
        if path.lower().endswith((".html",".htm")): continue
        if path in SKIP_FILES: skipped.append(path); continue
        info=names[path]; account(info.file_size)
        dst=vol_dir()/path; dst.parent.mkdir(parents=True,exist_ok=True)
        with z.open(ROOT+path) as src, open(dst,"wb") as out:
            shutil.copyfileobj(src,out,1024*1024)
        file_map[path]=f"vol-{vol_no:02d}"
    volumes.append({"volume":f"vol-{vol_no:02d}","files":vol_files,"bytes":vol_bytes})

    manifesto={
      "project":"Dragon History","part_of":"Dragonfly","generated":"2026-12-31",
      "rule":"full text, photos, identifier on every page; finish everything locally before uploading (Paulo)",
      "source_zip":{"bytes":ZIP.stat().st_size,"files":len(names),"html":len(html_paths)},
      "totals":{"items":sum(s["items"] for s in sections.values()),
                "words":sum(s["words"] for s in sections.values()),
                "image_refs":sum(s["image_refs"] for s in sections.values()),
                "unique_image_files":len(image_files),
                "errors":sum(len(s["errors"]) for s in sections.values()),
                "chunks":len(chunks_meta),"volumes":len(volumes)},
      "sections":{k:dict(v) for k,v in sorted(sections.items())},
      "chunks":chunks_meta,"volumes":volumes,"skipped_branding_files":skipped,
      "file_volume_map":file_map,
      "seconds":round(time.time()-t0,1)}
    (OUT/"manifesto.json").write_text(json.dumps(manifesto,ensure_ascii=False,indent=1),encoding="utf-8")
    (OUT/"indice.json").write_text(json.dumps({"project":"Dragon History","items":indice},
        ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    # manifesto+indice tambem no vol-01
    for f in ("manifesto.json","indice.json"):
        shutil.copy2(OUT/f,vol_root/"vol-01"/f)
    print(json.dumps(manifesto["totals"],indent=1))
    print("volumes",volumes)
    print("seconds",manifesto["seconds"])

if __name__=="__main__":
    main()
