#!/usr/bin/env python3
"""Testa uma por uma as 50 paginas centrais (hubs) do Dragon History.
Metodo Paulo: 1o/2o/3o link, tres niveis, voltando e repetindo (nos dados/templates).
Uso: python3 build/test_hubs_50.py [base_producao]  (default ../../producao ou producao/)
Saida: uma linha por hub OK/ERRO; exit 1 se erro real."""
import json,os,re,sys,collections
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE=sys.argv[1] if len(sys.argv)>1 else next((p for p in [os.path.join(ROOT,'producao'),os.path.join(ROOT,'..','producao')] if os.path.exists(os.path.join(p,'indice.json'))),os.path.join(ROOT,'producao'))
items=json.load(open(os.path.join(BASE,'indice.json')))['items']
by={i['id']:i for i in items}; secs=sorted({i['section'] for i in items})
chunks={}
def full(i):
    c=i['chunk']
    if c not in chunks:
        p=os.path.join(BASE,c)
        if not os.path.exists(p): p=os.path.join(BASE,re.sub(r'p\d+\.json$','.json',c))  # dados locais sem split pNN
        chunks[c]={x['id']:x for x in json.load(open(p))['items']} if os.path.exists(p) else {}
    return chunks[c].get(i['id'],{})
def resolve(href):
    # href fonte ../../Secao/Nome/index.html -> id DH-SECAO-NOME (aprox. do extrator)
    m=re.search(r'(?:\.\./)+([^/]+)/([^/]+)/',href or '')
    if not m: return None
    cand='DH-'+re.sub(r'[^A-Z0-9]+','-',(m.group(1)+'-'+m.group(2)).upper()).strip('-')
    return cand if cand in by else None
def links3(i):
    out=[]
    for l in full(i).get('links',[]):
        r=resolve(l.get('href',''))
        if r and r!=i['id'] and r not in out: out.append(r)
        if len(out)==3: break
    return out
errs=[]
def check(name,first3):
    e=[]; n2=n3=n4=0
    if not first3: e.append('sem cards/links')
    for n,cid in enumerate(first3,1):
        it=by.get(cid)
        if not it: e.append(f'L1 link{n} sem destino {cid}'); continue
        if not (it.get('title') or '').strip() and 'idTitle' not in open(os.path.join(ROOT,'modelo/central.html')).read(): e.append(f'L1 link{n} titulo vazio {cid}')
        for m,l2 in enumerate(links3(it),1):
            n2+=1
            it2=by.get(l2)
            if not it2: e.append(f'L2 {cid} link{m} sem destino'); continue
            for k,l3 in enumerate(links3(it2),1):
                n3+=1
                if l3 not in by: e.append(f'L3 {l2} link{k} sem destino'); continue
                for l4 in links3(by[l3]):
                    n4+=1
                    if l4 not in by: e.append(f'L4 {l3} sem destino {l4}')
    print(('ERRO ' if e else 'OK   ')+name+f' L1={len(first3)} L2={n2} L3={n3} L4clicado={n4} primeiros={first3}'+((' | '+'; '.join(e)) if e else ''))
    errs.extend(name+': '+x for x in e)
# 9 hubs nomeados: links estaticos do template (cards), 1o/2o/3o repetidos 2 voltas
named=[('Home','index.html'),('Biographies','biographies.html'),('Topics','topics.html'),('Curves','curves.html'),('Site Map','sitemap.html'),('Search','search.html'),('Biography','biography.html'),('Programas','programas.html'),('Cadastro','cadastro.html')]
for name,fn in named:
    p=os.path.join(ROOT,'modelo',fn); s=open(p).read() if os.path.exists(p) else ''
    ids=[]
    for h in re.findall(r'href="central\.html#([A-Z0-9\-]+)"',s):
        if h not in ids: ids.append(h)
    bad=[h for h in ids if h not in by]
    if bad: print(f'ERRO {name} links sem destino {bad}'); errs.append(name+str(bad))
    if 'Explore →' in s or '>Explore<' in s: print(f'ERRO {name} Explore generico'); errs.append(name+' explore')
    # cards = links apos nav (5 primeiros sao menu); usa ids de conteudo
    if name=='Site Map': ids=[by[[i for i in items if i['section']==x][0]['id']]['id'] for x in re.findall(r'central\.html\?section=([A-Za-z]+)',s)[:3]]
    if name=='Programas':
        miss=[h for h in re.findall(r'github\.com/andradepsa/dragon/blob/main/([^"]+)',s) if not os.path.exists(os.path.join(ROOT,h))]
        if miss: print(f'ERRO Programas arquivos fora {miss}'); errs.append('Programas '+str(miss))
        ids=['DH-BIOGRAPHIES-EULER','DH-CURVES-ASTROID','DH-HISTTOPICS-CATEGORY-GREEKS']
    if name=='Cadastro':
        n=s.count('<option>'); pub=open(os.path.join(ROOT,'cadastro/index.html')).read().count('<option>'); print(f'Cadastro opcoes secao={n} publicado={pub}')
        if pub<41: errs.append(f'Cadastro publicado so {pub} opcoes')
        if n<41: errs.append(f'Cadastro so {n} opcoes')
        ids=['DH-BIOGRAPHIES-EULER','DH-CURVES-ASTROID','DH-HISTTOPICS-CATEGORY-GREEKS']
    check(name,ids[:3])
# 41 secoes da central, uma por uma, mesma filtragem do gerar_central
for sec in secs:
    lst=[i for i in items if i['section']==sec]
    if len(lst)>1: lst=[i for i in lst if i['id']!='DH-'+sec.upper() and not re.search(r'-(POSTER|PICTDISPLAY|QUOTATIONS|CURVESAPPLET)(-|$)',i['id']) and not re.search(r'-LETTER-[A-Z]$',i['id'])]
    lst.sort(key=lambda i:(i.get('title') or i['id']).lower())
    check(f'central?section={sec} ({len(lst)} cards)',[i['id'] for i in lst[:3]])
print(f'TOTAL hubs={len(named)+len(secs)} erros={len(errs)}')
sys.exit(1 if errs else 0)
