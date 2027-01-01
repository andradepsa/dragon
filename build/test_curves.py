import json,glob,re,posixpath,collections,os,sys,pathlib
# portatil (Paulo 2027-01-01): base producao/ do CI ou local
_BASE=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else os.environ.get('DH_PRODUCAO') or ('producao' if pathlib.Path('producao/dados').is_dir() else pathlib.Path.home()/'workspace/mactutor/producao'))
items={};order=[]
for f in sorted(glob.glob(str(_BASE/'dados/*.json'))):
 d=json.load(open(f))
 for it in d.get('items',[]): items[it['id']]=it;order.append(it)
by_src={}
for it in order:
 sp=it.get('source_path','')
 if sp: by_src[sp]=it;by_src[sp.rsplit('/',1)[0]]=it
def resolve(it,href):
 raw=(href or '').split('#')[0].strip()
 if not raw or raw.startswith(('http','mailto:','javascript:')): return None
 p=posixpath.normpath(posixpath.join(posixpath.dirname(it.get('source_path','')),raw))
 for c in [p,p+'/index.html',p.rstrip('/')]:
  if c in by_src: return by_src[c]
 return None
html=open('modelo/curves.html' if pathlib.Path('modelo/curves.html').exists() else pathlib.Path.home()/'workspace/mactutor/dragon-repo/modelo/curves.html').read()
cards=re.findall(r'<h3>(.*?)</h3>.*?<a href="central\.html#(DH-CURVES(?:-[A-Z0-9]+)?)">',html,re.S)
other=re.findall(r'<li><a href="central\.html#(DH-CURVES-[A-Z0-9]+)">(.*?)</a>',html)
entries=[(n,i) for n,i in cards]+[(n,i) for i,n in other]
def pat(it):
 txt='\n'.join(it.get('body') or []) or it.get('full_text','')
 sub=(it.get('subtitle') or '').replace('…','').strip()
 first=next((x for x in (it.get('body') or []) if not x.startswith('## ')),'')
 return {'dup_intro':bool(sub and first.startswith(sub[:60])),'THIS_LINK':txt.count('THIS LINK'),
 'latex':len(re.findall(r'\$[^$\n]{1,80}\$',txt)),'source_archive':len(re.findall(r'the source archive',txt,re.I)),
 'glued':len(re.findall(r'[a-z]\.[A-Z]',txt)),'space_punct':len(re.findall(r'\s[.,;:]',txt)),
 'https_broken':txt.count('https:///'),'dh_history':txt.count('Dragon History History'),
 'alpha_broken':len(re.findall(r'A - B - C',txt)),'quotes_s':len(re.findall(r"'s[A-Z]",txt)),
 'show_picture_txt':txt.count('Show the picture'),'empty':(it.get('word_count') or 0)<10,
 'no_title':not (it.get('title') or '').strip(),'img_no_alt':sum(1 for im in it.get('images',[]) if not (isinstance(im,dict) and (im.get('alt') or '').strip()))}
tot=collections.Counter();cardtot=collections.Counter();dests=[];unres_tot=0;ext_tot=0
for name,cid in entries:
 it=items.get(cid)
 if not it: print('MISSING',name,cid);continue
 p=pat(it)
 for k,v in p.items(): cardtot[k]+=(1 if v is True else v if isinstance(v,int) else 0)
 resolved=[];unres=0;ext=0
 for l in it.get('links',[]):
  href=l.get('href') or ''
  if href.startswith('http'): ext+=1;continue
  r=resolve(it,href)
  if r: resolved.append(((l.get('title') or '').strip(),r))
  else: unres+=1
 unres_tot+=unres;ext_tot+=ext
 seen=set();ded=[]
 for t,r in resolved:
  if r['id'] in seen: continue
  seen.add(r['id']);ded.append((t,r))
 print(f"\n== {name} [{cid}] {it.get('word_count')}w links {len(it.get('links',[]))} resolvidos {len(resolved)} unicos {len(ded)} sem_destino {unres} externos {ext} padroes_card { {k:v for k,v in p.items() if v} }")
 for i,(t,r) in enumerate(ded[:3],1):
  pp=pat(r);dests.append(r['id'])
  for k,v in pp.items(): tot[k]+=(1 if v is True else v if isinstance(v,int) else 0)
  print(f" {i}. link '{t}' -> {r['title']} [{r['id']}] {r.get('word_count')}w { {k:v for k,v in pp.items() if v} }")
print(f"\nCARDS {len(cards)} OTHER {len(other)} entradas {len(entries)} destinos1-3 {len(dests)} unicos {len(set(dests))} sem_destino_total {unres_tot} externos_total {ext_tot}")
print('PADROES cards',dict(cardtot));print('PADROES destinos',dict(tot))
main=[i for i in order if i['section']=='Curves' and not i['id'].endswith('-CURVESAPPLET') and i['id']!='DH-CURVES']
cardids={i for _,i in entries}
orphan=[i['title'] for i in main if i['id'] not in cardids]
print(f"Curves principais {len(main)} sem card {len(orphan)}: {orphan}")
print('applets',sum(1 for i in order if i['id'].endswith('-CURVESAPPLET')))
