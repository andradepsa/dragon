import json,glob,re,posixpath,collections,os,sys,pathlib
# portatil (Paulo 2027-01-01): base producao/ do CI ou local
_BASE=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else os.environ.get('DH_PRODUCAO') or ('producao' if pathlib.Path('producao/dados').is_dir() else pathlib.Path.home()/'workspace/mactutor/producao'))
items={}; order=[]
for f in sorted(glob.glob(str(_BASE/'dados/*.json'))):
    d=json.load(open(f))
    for it in d.get('items',[]):
        items[it['id']]=it; order.append(it)
by_src={}
for it in order:
    sp=it.get('source_path','')
    if sp: by_src[sp]=it; by_src[sp.rsplit('/',1)[0]]=it
def resolve(it,href):
    raw=(href or '').split('#')[0].strip()
    if not raw or raw.startswith(('http','mailto:','javascript:')): return None
    base=posixpath.dirname(it.get('source_path',''))
    p=posixpath.normpath(posixpath.join(base,raw))
    for cand in [p,p+'/index.html',p.rstrip('/')]:
        if cand in by_src: return by_src[cand]
    return None
cards=[("African mathematicians","DH-HISTTOPICS-CATEGORY-AFRICAN"),("American mathematics","DH-HISTTOPICS-CATEGORY-AMERICANS"),
("Ancient Babylonian mathematics","DH-HISTTOPICS-CATEGORY-BABYLONIANS"),("Ancient Egyptian mathematics","DH-HISTTOPICS-CATEGORY-EGYPTIANS"),
("Ancient Greek mathematics","DH-HISTTOPICS-CATEGORY-GREEKS"),("Ancient Islamic mathematics","DH-HISTTOPICS-CATEGORY-ARABS"),
("Ancient Chinese mathematics","DH-HISTTOPICS-CATEGORY-CHINESE"),("Ancient Indian mathematics","DH-HISTTOPICS-CATEGORY-INDIANS"),
("Mathematics in Scotland","DH-HISTTOPICS-CATEGORY-SCOTS"),("Overview of the history of mathematics","DH-HISTTOPICS-HISTORY-OVERVIEW"),
("Algebra","DH-HISTTOPICS-CATEGORY-ALGEBRA"),("Analysis","DH-HISTTOPICS-CATEGORY-ANALYSIS"),
("Numbers and Number Theory","DH-HISTTOPICS-CATEGORY-NUMBER-THEORY"),("Geometry Topology","DH-HISTTOPICS-CATEGORY-GEOMETRY-TOPOLOGY"),
("Mathematical Physics","DH-HISTTOPICS-CATEGORY-MATH-PHYSICS"),("Mathematical astronomy","DH-HISTTOPICS-CATEGORY-ASTRONOMY"),
("Mathematical education","SECTION:Education"),("African-American mathematicians","DH-HISTTOPICS-CATEGORY-AFRICAN-AMERICAN"),("Other topics","DH-HISTTOPICS-CATEGORY-OTHER"),("Mathematical Outings","DH-HISTTOPICS-CATEGORY-OUTINGS")]  # hubs 2027-01-01
def patterns(it):
    txt='\n'.join(it.get('body') or []) or it.get('full_text','')
    sub=(it.get('subtitle') or '').replace('…','').strip()
    first=next((x for x in (it.get('body') or []) if not x.startswith('## ')),'')
    return {
     'dup_intro': bool(sub and first.startswith(sub[:60])),
     'THIS_LINK': txt.count('THIS LINK'),
     'latex': len(re.findall(r'\$[^$\n]{1,80}\$',txt)),
     'source_archive': len(re.findall(r'the source archive',txt,re.I)),
     'glued': len(re.findall(r'[a-z]\.[A-Z]',txt)),
     'space_punct': len(re.findall(r'\s[.,;:]',txt)),
     'https_broken': txt.count('https:///'),
     'dh_history': txt.count('Dragon History History'),
     'alpha_broken': len(re.findall(r'A - B - C',txt)),
     'year_entries': len(re.findall(r'\bYear:',txt)),
     'empty': (it.get('word_count') or 0)<10,
     'no_title': not (it.get('title') or '').strip(),
     'quotes_s': len(re.findall(r"'s[A-Z]",txt)),
    }
tot=collections.Counter(); dests=[]
for name,cid in cards:
    if cid.startswith('SECTION:'):
        lst=[i for i in order if i['section']=='Education']; first3=lst[:3]; total=len(lst); raw=len(lst); unresolved=0; dup=0; cattitle='Education (section)'
    elif cid=='DH-HISTTOPICS-HISTORY-OVERVIEW':
        it=items[cid]; cattitle=it['title']; total=1
        seen=[]; 
        for l in it.get('links',[]):
            r=resolve(it,l.get('href'))
            if r and r['id'] not in [x['id'] for x in seen]: seen.append(r)
        first3=seen[:3]; raw=len(it.get('links',[])); unresolved=raw-len(seen); dup=0
    else:
        it=items[cid]; cattitle=it['title']; raw=len(it.get('links',[]))
        resolved=[]; unresolved=0
        for l in it.get('links',[]):
            r=resolve(it,l.get('href'))
            if r: resolved.append(((l.get('title') or '').strip(),r))
            else: unresolved+=1
        seen=set(); ded=[]
        for t,r in resolved:
            if '-CATEGORY-' in r['id'] or r['section'] not in ('HistTopics',): continue
            if r['id'] in seen: continue
            seen.add(r['id']); ded.append((t,r))
        dup=len(resolved)-len(ded); total=len(ded)
        first3=[r for t,r in ded[:3]]
    print(f"\n== {name} | destino card: {cattitle} | lista {total} (raw {raw}, dup {dup}, sem destino {unresolved})")
    for i,r in enumerate(first3,1):
        p=patterns(r); dests.append(r['id'])
        for k,v in p.items(): tot[k]+= (1 if v is True else v if isinstance(v,int) else 0)
        print(f" {i}. {r['title']} [{r['id']}] {r.get('word_count')}w { {k:v for k,v in p.items() if v} }")
print("\nTOTAL destinos testados",len(dests),"únicos",len(set(dests)))
print("PADROES soma ocorrências/páginas:",dict(tot))
# categorias sem card
allcat=[i['id'] for i in order if i['id'].startswith('DH-HISTTOPICS-CATEGORY-')]
cardids={c for _,c in cards}
print("categorias HistTopics",len(allcat),"sem card",[c for c in allcat if c not in cardids])
