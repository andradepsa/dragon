#!/usr/bin/env python3
"""PDFs historicos (574): prepara manifesto + upload p/ GitHub Release, sem publicar sozinho.
Estrategia: Pages ~1GB e site ~662MB nao comporta +672MB. Release: asset <2GB (maior 84,7MB),
nome achatado unico caminho__arquivo.pdf (11 colisoes de basename evitadas), URL estavel:
https://github.com/andradepsa/dragon/releases/download/pdfs-historicos-v1/<asset>
Uso: python3 preparar_pdfs_historicos.py            # gera build/pdfs-manifest.json + verifica links
     GITHUB_TOKEN=... python3 preparar_pdfs_historicos.py --upload  # sobe (retomavel, pula existentes)
Historico: build/pdfs-historico.jsonl. Token so por env/cofre, nunca no codigo/chat."""
import zipfile,hashlib,json,os,sys,glob,posixpath,urllib.request,datetime
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIP=os.path.join(ROOT,'..','MacTutor 2025.zip'); TAG='pdfs-historicos-v1'
BASE=f'https://github.com/andradepsa/dragon/releases/download/{TAG}/'
def asset(p): return p.replace('/','__')
def manifest():
    z=zipfile.ZipFile(ZIP); out=[]
    for i in z.infolist():
        if not i.filename.lower().endswith('.pdf'): continue
        rel=i.filename.split('/',1)[1]  # tira "MacTutor 2025/"
        h=hashlib.sha256()
        with z.open(i) as f:
            for c in iter(lambda:f.read(1<<20),b''): h.update(c)
        out.append({'path':rel,'asset':asset(rel),'bytes':i.file_size,'sha256':h.hexdigest(),'url':BASE+asset(rel)})
    assert len(out)==574 and len({x['asset'] for x in out})==574, len(out)
    assert max(x['bytes'] for x in out)<2_000_000_000
    json.dump({'tag':TAG,'total':len(out),'bytes':sum(x['bytes'] for x in out),'pdfs':out},
              open(os.path.join(ROOT,'build','pdfs-manifest.json'),'w'),ensure_ascii=False,indent=1)
    return out
def verify(pdfs):
    have={p['path'].lower() for p in pdfs}; ok=miss=0; ex=[]
    for f in glob.glob(os.path.join(ROOT,'..','producao','dados','*.json')):
        d=json.load(open(f)); items=d if isinstance(d,list) else d.get('items',[])
        for it in items:
            for l in it.get('links',[]):
                href=(l.get('href') or '').split('#')[0]
                if '.pdf' not in href.lower() or href.startswith('http'): continue
                src=posixpath.dirname(it.get('source_path',''))
                path=posixpath.normpath(posixpath.join(src,href)).lstrip('/')
                while path.startswith('../'): path=path[3:]
                if path.lower() in have: ok+=1
                else: miss+=1; ex.append(path) if len(ex)<5 else None
    print(f'links PDF internos resolvidos no manifesto: {ok} | sem PDF correspondente: {miss} | ex faltando: {ex}')
    return ok,miss
def hist(ev,**kw):
    with open(os.path.join(ROOT,'build','pdfs-historico.jsonl'),'a') as f:
        f.write(json.dumps({'ts':datetime.datetime.now(datetime.timezone.utc).isoformat(),'ev':ev,**kw})+'\n')
def upload(pdfs):
    tok=os.environ.get('GITHUB_TOKEN'); assert tok,'GITHUB_TOKEN ausente (cofre/env)'
    hdr={'Authorization':f'Bearer {tok}','Accept':'application/vnd.github+json'}
    def req(url,data=None,method=None,ctype='application/json'):
        r=urllib.request.Request(url,data=data,method=method,headers={**hdr,'Content-Type':ctype})
        return json.load(urllib.request.urlopen(r))
    try: rel=req(f'https://api.github.com/repos/andradepsa/dragon/releases/tags/{TAG}')
    except Exception:
        rel=req('https://api.github.com/repos/andradepsa/dragon/releases',
                json.dumps({'tag_name':TAG,'name':'Dragon History - historical PDFs','body':'574 historical PDFs (CC BY-SA 4.0 source).'}).encode(),'POST')
    done={a['name'] for a in rel.get('assets',[])}; z=zipfile.ZipFile(ZIP)
    for p in pdfs:
        if p['asset'] in done: continue
        data=z.read('MacTutor 2025/'+p['path'])
        assert hashlib.sha256(data).hexdigest()==p['sha256']
        req(f"https://uploads.github.com/repos/andradepsa/dragon/releases/{rel['id']}/assets?name={p['asset']}",data,'POST','application/pdf')
        hist('upload',asset=p['asset'],bytes=p['bytes']); print('up',p['asset'])
    hist('upload_fim',total=len(pdfs))
if __name__=='__main__':
    pdfs=manifest(); print(f"manifesto: {len(pdfs)} PDFs, {sum(p['bytes'] for p in pdfs)} bytes, maior {max(p['bytes'] for p in pdfs)}")
    verify(pdfs); hist('manifesto',total=len(pdfs))
    if '--upload' in sys.argv: upload(pdfs)
    else: print('sem --upload: nada publicado.')
