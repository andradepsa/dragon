#!/usr/bin/env python3
"""Cadastro facil: novos/*.json -> producao/dados/Novos-001.json + indice.json, id e codigo automaticos."""
import json,re,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parent.parent
NOVOS=ROOT/'novos'; PROD=ROOT.parent/'producao'
cod=json.loads((ROOT/'build/codigos.json').read_text())
items=[]
for f in sorted(NOVOS.glob('*.json')):
    if f.name=='modelo.json': continue
    d=json.loads(f.read_text())
    assert d.get('title') and d.get('body'), f'{f}: falta title/body'
    slug=re.sub(r'[^A-Za-z0-9]+','-',f.stem).strip('-').upper()
    d['id']=d['identifier']='DH-NOVOS-'+slug
    d.setdefault('section','Biographies'); d.setdefault('type','generic')
    d.setdefault('links',[]); d.setdefault('images',[]); d.setdefault('meta',{})
    d['source_path']='Novos/'+f.stem+'.html'; d['full_text']=True
    d['word_count']=sum(len(p.split()) for p in d['body'])
    items.append(d)
print(f'{len(items)} novo(s) valido(s)')
if '--check' in sys.argv: sys.exit(0)
(PROD/'dados').mkdir(parents=True,exist_ok=True)
(PROD/'dados/Novos-001.json').write_text(json.dumps({'items':items},ensure_ascii=False))
idx=json.loads((PROD/'indice.json').read_text())
idx['items']=[i for i in idx['items'] if not i['id'].startswith('DH-NOVOS-')]
for d in items:
    idx['items'].append({'id':d['id'],'title':d['title'],'section':d['section'],'type':d['type'],
      'chunk':'dados/Novos-001.json','words':d['word_count'],'images':len(d['images']),'src':d['source_path']})
(PROD/'indice.json').write_text(json.dumps(idx,ensure_ascii=False))
print('indice atualizado:',len(idx['items']))
