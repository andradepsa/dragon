import json,glob,re,collections,pathlib,os,sys
# portatil (Paulo 2027-01-01): roda no build (producao/ do CI) e local
base=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else os.environ.get('DH_PRODUCAO') or ('producao' if pathlib.Path('producao/indice.json').exists() else pathlib.Path.home()/'workspace/mactutor/producao'))
idx=json.load(open(base/'indice.json'))['items']
ids={x['id'] for x in idx}; codes=[x.get('code') for x in idx]
print('indice',len(idx),'ids unicos',len(ids),'codes unicos',len(set(codes)),'sem code',sum(not c for c in codes),'sem src',sum(not x.get('src') for x in idx))
print('secoes',collections.Counter(x['section'] for x in idx).most_common())
print('categories no indice',sum(1 for x in idx if x.get('categories')))
items=[]
for f in sorted(glob.glob(str(base/'dados/*.json'))):
 d=json.load(open(f)); items+=d['items']
print('itens chunks',len(items),'ids unicos',len({i['id'] for i in items}))
def body(i): return ' '.join(i.get('body') or [])
for pat in ['the source archive','The source archive','MacTutor','st-andrews','St Andrews','THIS LINK','this link','�','&amp;','&lt;','click here','Hopgood','seconf']:
 n=sum(body(i).count(pat) for i in items); p=sum(pat in body(i) for i in items)
 print(repr(pat),'ocorr',n,'paginas',p)
# THIS LINK body vs links
diff=[]
for i in items:
 b=body(i).count('THIS LINK'); l=sum(1 for x in i.get('links') or [] if (x.get('title') or '').strip()=='THIS LINK')
 if b!=l: diff.append((i['id'],b,l))
print('THIS LINK divergentes',len(diff),'soma corpo-links',sum(b-l for _,b,l in diff),diff[:10])
print('sem titulo',sum(1 for i in items if not (i.get('title') or '').strip()))
print('titulo slug',sum(1 for i in items if re.fullmatch(r'[a-z0-9-]+',i.get('title') or '')))
for w in [0,10,50,100]:
 print(f'words<={w}',sum(1 for i in items if (i.get('word_count') or 0)<=w))
print('body vazio',sum(1 for i in items if not i.get('body')))
print('sem imagem',sum(1 for i in items if not i.get('images')))
print('sem links',sum(1 for i in items if not i.get('links')))
print('texto longo >500 sem links',sum(1 for i in items if (i.get('word_count') or 0)>500 and not i.get('links')))
# links internos quebrados (href relativo -> id)
def idof(p): return 'DH-'+re.sub(r'[^A-Za-z0-9]+','-',re.sub(r'\.html?$','',re.sub(r'/index\.html?$','',p))).strip('-').upper()
broken=collections.Counter(); tot=0; ext=0; pdf=0; img=0
for i in items:
 srcdir='/'.join((i.get('source_path') or '').split('/')[:-1])
 for l in i.get('links') or []:
  h=(l.get('href') or '').split('#')[0].strip()
  if not h: continue
  if re.match(r'https?://',h): ext+=1; continue
  if h.lower().endswith('.pdf'): pdf+=1; continue
  if re.search(r'\.(jpe?g|png|gif|webp|svg|txt)$',h,re.I): img+=1; continue
  tot+=1
  p=h[1:] if h.startswith('/') else (srcdir+'/'+h if srcdir else h)
  out=[]
  for s in p.split('/'):
   if s=='..':
    if out: out.pop()
   elif s and s!='.': out.append(s)
  path='/'.join(out).rstrip('/')
  cands=[idof(path),idof(path)+'-HTM',idof(path)+'-HTML',idof(path+'/index.html')]
  if not any(c in ids for c in cands): broken[path]+=1
print('links internos',tot,'externos',ext,'pdf',pdf,'imagem',img,'internos sem destino',sum(broken.values()),'caminhos unicos',len(broken))
print('top quebrados',broken.most_common(15))
# categorias heuristica atual
cats="AFRICAN AFRICAN-AMERICAN ARABS ASTRONOMY GREEKS GROUP-THEORISTS INDIANS TOPOLOGISTS WOMEN ALGEBRA AMERICANS ANALYSIS BABYLONIANS CHINESE EGYPTIANS GEOMETRY-TOPOLOGY MATH-PHYSICS NUMBER-THEORY OTHER OUTINGS SCOTS".split()
kw={'AMERICANS':'american','ARABS':'arab','BABYLONIANS':'babylon','EGYPTIANS':'egypt','GREEKS':'greek','SCOTS':'scot','NUMBER-THEORY':'number','GEOMETRY-TOPOLOGY':'geometry','GROUP-THEORISTS':'group'}
for slug in cats:
 k=kw.get(slug,slug.lower()).split('-')[0] if slug not in kw else kw[slug]
 # replicar JS: kw.split(' ')[0]; slug com hifen vira 'african american' -> african
 n=sum(1 for x in idx if k in (x['title']+' '+x['id']).lower())
 print('CAT',slug,n)
# exemplos Paulo
for tid in ['DH-SOCIETIES-WOMEN','DH-BIOGRAPHIES-NEWCOMB','DH-BIOGRAPHIES-HOYLE','DH-BIOGRAPHIES-JEANS','DH-BIOGRAPHIES-LIGHTHILL']:
 m=[i for i in items if i['id']==tid]
 if not m:
  m=[i for i in items if tid.split('-')[-1].lower() in i['id'].lower()][:3]
 for i in m: print('EX',i['id'],i['title'],'links',len(i.get('links') or []),[l['title'] for l in (i.get('links') or [])][:25])
