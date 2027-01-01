#!/usr/bin/env python3
"""Gera central de producao a partir do modelo: UMA pagina padrao p/ todos JSON.
Carrega indice.json (busca/identificador), abre chunk da secao sob demanda."""
import pathlib, re, shutil
BASE=pathlib.Path.cwd()
s=(BASE/"modelo/central.html").read_text(encoding="utf-8")
s=re.sub(r'<script type="application/json" id="fallback">.*?</script>','',s,flags=re.S)
s=s.replace('placeholder="Search all loaded JSON…"','placeholder="Search title or identifier (e.g. Dragonfly-vs2s5VJ4qnmq)…"')
# card de indice (sem foto/subtitulo; detalhe carrega chunk)
s=re.sub(r"function card\(it\)\{[^\n]*\}", """function card(it){return `<a class="card" href="central.html#${esc(it._code||it.code||it.id)}" data-id="${esc(it.id)}" style="display:block;color:inherit;text-decoration:none"><h3>${esc(displayTitle(it))}</h3><p>${esc(secName(it.section))}</p></a>`}""", s, flags=re.S) # card com destino real (hub 3 niveis)
new_js = r'''
let INDEX=[];const cache={};
const PARAMS=new URLSearchParams(location.search);
let view=PARAMS.get('section')||'';
let letter=(PARAMS.get('letter')||'').toUpperCase();
let limShow=300;let secFilter=PARAMS.get('section')||'';
const Q0=PARAMS.get('q')||'';
async function chunkItems(file){
 if(!cache[file]){const r=await fetch(file);if(!r.ok)throw new Error(file);cache[file]=(await r.json()).items;}
 return cache[file];
}
function isolate(on){ // autor limpo: sem titulo/busca/lista antes, so o autor
 for(const id of ['sectitle','status','q','app']){const e=document.getElementById(id);if(e)e.hidden=on;}
 document.getElementById('detail').hidden=!on;
 if(!on)document.title='Dragon History — History of Mathematics | Dragonfly';}
const CATS={"Dragonfly-YSUNBndB1kP9": "DH-BIOGRAPHIES-CATEGORY-AFRICAN", "Dragonfly-X6qOp55bypCZ": "DH-BIOGRAPHIES-CATEGORY-AFRICAN-AMERICAN", "Dragonfly-33XCpr9NRzjo": "DH-BIOGRAPHIES-CATEGORY-ARABS", "Dragonfly-w2F4n3y4v9Xu": "DH-BIOGRAPHIES-CATEGORY-ASTRONOMY", "Dragonfly-PMjXqKTFfZC5": "DH-BIOGRAPHIES-CATEGORY-GREEKS", "Dragonfly-q4usnweVtE41": "DH-BIOGRAPHIES-CATEGORY-GROUP-THEORISTS", "Dragonfly-skJSYBuaywKV": "DH-BIOGRAPHIES-CATEGORY-INDIANS", "Dragonfly-M8nVvF45DRxt": "DH-BIOGRAPHIES-CATEGORY-TOPOLOGISTS", "Dragonfly-QxUXwDHvfKRh": "DH-BIOGRAPHIES-CATEGORY-WOMEN", "Dragonfly-5GDajoMTYb2B": "DH-HISTTOPICS-CATEGORY-AFRICAN", "Dragonfly-0sCnGPAeS59Z": "DH-HISTTOPICS-CATEGORY-AFRICAN-AMERICAN", "Dragonfly-Fgm0KdbQzTQh": "DH-HISTTOPICS-CATEGORY-ALGEBRA", "Dragonfly-EtEI89PGGJgl": "DH-HISTTOPICS-CATEGORY-AMERICANS", "Dragonfly-29jfF4885b5Q": "DH-HISTTOPICS-CATEGORY-ANALYSIS", "Dragonfly-Iu537GEou0iM": "DH-HISTTOPICS-CATEGORY-ARABS", "Dragonfly-reAAVk4mNITw": "DH-HISTTOPICS-CATEGORY-ASTRONOMY", "Dragonfly-ER5TPASakSvh": "DH-HISTTOPICS-CATEGORY-BABYLONIANS", "Dragonfly-yMYi9nP4HhGV": "DH-HISTTOPICS-CATEGORY-CHINESE", "Dragonfly-5tagkVHTDDec": "DH-HISTTOPICS-CATEGORY-EGYPTIANS", "Dragonfly-ObyICrsXJQQO": "DH-HISTTOPICS-CATEGORY-GEOMETRY-TOPOLOGY", "Dragonfly-WgpUtW9bQWmf": "DH-HISTTOPICS-CATEGORY-GREEKS", "Dragonfly-NxVrDQyd3hkd": "DH-HISTTOPICS-CATEGORY-INDIANS", "Dragonfly-sO6NdKTQZ1aB": "DH-HISTTOPICS-CATEGORY-MATH-PHYSICS", "Dragonfly-giIt3WEUMHBj": "DH-HISTTOPICS-CATEGORY-NUMBER-THEORY", "Dragonfly-AQOEs9Ol2aCn": "DH-HISTTOPICS-CATEGORY-OTHER", "Dragonfly-Y6YakDqfFo2G": "DH-HISTTOPICS-CATEGORY-OUTINGS", "Dragonfly-zTAF9jiC2Dwa": "DH-HISTTOPICS-CATEGORY-SCOTS"};const CATCODE={"DH-BIOGRAPHIES-CATEGORY-AFRICAN": "Dragonfly-YSUNBndB1kP9", "DH-BIOGRAPHIES-CATEGORY-AFRICAN-AMERICAN": "Dragonfly-X6qOp55bypCZ", "DH-BIOGRAPHIES-CATEGORY-ARABS": "Dragonfly-33XCpr9NRzjo", "DH-BIOGRAPHIES-CATEGORY-ASTRONOMY": "Dragonfly-w2F4n3y4v9Xu", "DH-BIOGRAPHIES-CATEGORY-GREEKS": "Dragonfly-PMjXqKTFfZC5", "DH-BIOGRAPHIES-CATEGORY-GROUP-THEORISTS": "Dragonfly-q4usnweVtE41", "DH-BIOGRAPHIES-CATEGORY-INDIANS": "Dragonfly-skJSYBuaywKV", "DH-BIOGRAPHIES-CATEGORY-TOPOLOGISTS": "Dragonfly-M8nVvF45DRxt", "DH-BIOGRAPHIES-CATEGORY-WOMEN": "Dragonfly-QxUXwDHvfKRh", "DH-HISTTOPICS-CATEGORY-AFRICAN": "Dragonfly-5GDajoMTYb2B", "DH-HISTTOPICS-CATEGORY-AFRICAN-AMERICAN": "Dragonfly-0sCnGPAeS59Z", "DH-HISTTOPICS-CATEGORY-ALGEBRA": "Dragonfly-Fgm0KdbQzTQh", "DH-HISTTOPICS-CATEGORY-AMERICANS": "Dragonfly-EtEI89PGGJgl", "DH-HISTTOPICS-CATEGORY-ANALYSIS": "Dragonfly-29jfF4885b5Q", "DH-HISTTOPICS-CATEGORY-ARABS": "Dragonfly-Iu537GEou0iM", "DH-HISTTOPICS-CATEGORY-ASTRONOMY": "Dragonfly-reAAVk4mNITw", "DH-HISTTOPICS-CATEGORY-BABYLONIANS": "Dragonfly-ER5TPASakSvh", "DH-HISTTOPICS-CATEGORY-CHINESE": "Dragonfly-yMYi9nP4HhGV", "DH-HISTTOPICS-CATEGORY-EGYPTIANS": "Dragonfly-5tagkVHTDDec", "DH-HISTTOPICS-CATEGORY-GEOMETRY-TOPOLOGY": "Dragonfly-ObyICrsXJQQO", "DH-HISTTOPICS-CATEGORY-GREEKS": "Dragonfly-WgpUtW9bQWmf", "DH-HISTTOPICS-CATEGORY-INDIANS": "Dragonfly-NxVrDQyd3hkd", "DH-HISTTOPICS-CATEGORY-MATH-PHYSICS": "Dragonfly-sO6NdKTQZ1aB", "DH-HISTTOPICS-CATEGORY-NUMBER-THEORY": "Dragonfly-giIt3WEUMHBj", "DH-HISTTOPICS-CATEGORY-OTHER": "Dragonfly-AQOEs9Ol2aCn", "DH-HISTTOPICS-CATEGORY-OUTINGS": "Dragonfly-Y6YakDqfFo2G", "DH-HISTTOPICS-CATEGORY-SCOTS": "Dragonfly-zTAF9jiC2Dwa"};

async function openCategory(id){
 // 2027-01-01 (Paulo: categoria vazia): categoria E item real no indice
 // (Topologists 151 links), heuristica por palavra mostrava 1. Abre o item.
 const code=CATCODE[id]||'';const slug=id.replace(/^DH-(HISTTOPICS|BIOGRAPHIES)-/,'').replace(/^CATEGORY-/,'');
 const label=slug.toLowerCase().replace(/-/g,' ').replace(/\b\w/g,c=>c.toUpperCase());
 isolate(true);const d=document.getElementById('detail');
 const ix=INDEX.find(x=>x.id===id);
 if(ix){try{const items=await chunkItems(ix.chunk);const it=items.find(x=>x.identifier===id||x.id===id);
   if(it){const seen=new Set(),ls=[];
    for(const l of (it.links||[])){if(/category-|OtherIndexes|Miscellaneous\/recent|Projects\/|Education\/index|History_overview/.test(l.href||''))continue;const u=linkHref(it,l);const t=(l.title||'').trim();
     if(!u||!t||seen.has(u))continue;seen.add(u);ls.push([t,u]);}
    ls.sort((a,b)=>a[0].localeCompare(b[0]));
    d.innerHTML='<p class="crumb"><a href="index.html">Home</a> / <a href="topics.html">History Topics</a> / '+esc(label)+'</p><h2>'+esc(it.title||label)+'</h2><p class="idline">Identifier: <code>'+esc(code)+'</code></p><p class="idlink"><a href="https://dgfly.pages.dev/">https://dgfly.pages.dev/</a></p><p>'+ls.length.toLocaleString()+' pages</p><ul class="cols">'+ls.map(([t,u])=>'<li><a href="'+esc(u)+'">'+esc(t)+'</a></li>').join('')+'</ul>';
    renderMath(d);document.title=label+' — Dragon History';history.replaceState(null,'','#'+encodeURIComponent(code||id));window.scrollTo({top:0});return;}
  }catch(e){}}
 d.innerHTML='<p>Not found: '+esc(id)+'</p>';
}
async function openItem(id){
 const _m=String(id).match(/^(?:dragonfly|dra|gon|fly)[\-_.~]([A-Za-z0-9]{12})$/i)||String(id).match(/^([A-Za-z0-9]{12})$/);
 if(_m){const _hit=INDEX.find(x=>x.code==='Dragonfly-'+_m[1]);if(_hit)id=_hit.id;else if(CATS['Dragonfly-'+_m[1]])id=CATS['Dragonfly-'+_m[1]];}
 else if(!/^DH-/.test(id))id='DH-'+id.toUpperCase();
 if(id==='DH-OFTHEDAY-TODAY'){const n=new Date();id=ofdId(n.getMonth()+1,n.getDate());}
 let glossAnchor='';
 if(id.startsWith('DH-GLOSSARY-')&&!INDEX.some(x=>x.id===id)){glossAnchor=id.slice(12);id='DH-GLOSSARY';}
 if(CATCODE[id]){openCategory(id);return;}
 isolate(true);
 const d=document.getElementById('detail');
 const ix=INDEX.find(x=>x.id===id);
 if(!ix){d.innerHTML='<p>Not found: '+esc(id)+'</p>';return;}
 d.innerHTML='<p>Loading full text…</p>';
 try{
  const items=await chunkItems(ix.chunk);
  const it=items.find(x=>x.identifier===id||x.id===id);if(it){it._code=ix.code||'';const _f=document.querySelector('.foot-id');if(_f&&it._code)_f.textContent='Page ID: '+it._code;} // rodape = ID da pagina aberta, sem 2 IDs
  d.innerHTML=it?renderItem(it):'<p>Not found in data file: '+esc(id)+'</p>';renderMath(d);if(it){document.title=displayTitle(it)+' — Dragon History';const _s=d.querySelector('.pdfslot');if(_s&&window.DragonPdf)DragonPdf.attachButton(_s,it,ix.code||'', '');}
 }catch(e){d.innerHTML='<p>Could not load '+esc(ix.chunk)+' — <a href="#" onclick="location.reload();return false">retry</a></p>';return;}
 history.replaceState(null,'','#'+encodeURIComponent(glossAnchor?'DH-GLOSSARY-'+glossAnchor:(ix.code||id)));
 if(id==='DH-GLOSSARY')initGlossary(glossAnchor);else window.scrollTo({top:0});
}
function show(){
 isolate(false);
 const q=document.getElementById('q').value.trim().toLowerCase();
 const app=document.getElementById('app');
 const title=document.getElementById('sectitle');
 if(!q&&!view&&!letter){ // central aberta limpa: so busca + portas, sem cartoes misturados
  title.textContent='Search Dragon History';
  app.innerHTML='<ul class="cols"><li><a href="biographies.html">Biographies</a></li><li><a href="topics.html">History Topics</a></li><li><a href="curves.html">Famous Curves</a></li><li><a href="search.html">Search</a></li></ul>';
  return;
 }
 title.textContent=q?'Search results':(letter?'Biographies — '+letter:secName(view));
 let items;
 if(q){const toks=q.split(/[^a-z0-9]+/).filter(Boolean);
  const score=it=>{const title=displayTitle(it).toLowerCase(),hay=(title+' '+it.id.toLowerCase()+' '+(it.code||'').toLowerCase()+' '+secName(it.section).toLowerCase());
   const acro=title.split(/[^a-z]+/).filter(w=>w&&!['for','of','the','and','in'].includes(w)).map(w=>w[0]).join('');
   if(q===acro)return 100; if(title===q)return 90; if(title.startsWith(q))return 80;
   return toks.every(t=>new RegExp('(^|[^a-z0-9])'+t).test(hay))?50+toks.filter(t=>title.includes(t)).length*5:0};
  const seen=new Map();
  for(const it of INDEX){if(secFilter&&it.section!==secFilter)continue;const sc=score(it);if(!sc)continue;
   const deriv=/-(POSTER|PICTDISPLAY|QUOTATIONS)(-|$)/.test(it.id);
   const key=displayTitle(it).toLowerCase().replace(/[^a-z0-9]+/g,' ').trim()+'|'+it.section;
   const rank=sc*100000+(deriv?0:50000)+(it.words||0);
   if(!seen.has(key)||rank>seen.get(key).rank)seen.set(key,{it,rank});}
  items=[...seen.values()].sort((a,b)=>b.rank-a.rank).map(x=>x.it);}
 else{items=INDEX.filter(it=>it.section===(view||'Biographies'));
  // lista da secao (Paulo 2027-01-01 Countries): ordenada e sem o cartao
  // da propria pagina-indice da secao (Countries dentro de Countries)
  if(items.length>1)items=items.filter(it=>it.id!=='DH-'+(view||'Biographies').toUpperCase()&&!/-(POSTER|PICTDISPLAY|QUOTATIONS|CURVESAPPLET)(-|$)/.test(it.id)&&!/-LETTER-[A-Z]$/.test(it.id)); // hub sem derivado/applet/letra vazia
  items.sort((a,b)=>(a.title||a.id).localeCompare(b.title||b.id,undefined,{numeric:true}));}
 if(!q&&letter)items=items.filter(it=>it.id.replace(/^DH-[A-Z]+-/,'').startsWith(letter));
 if(!q&&!letter&&items.length===1){openItem(items[0].id);return;} // secao de 1 pagina abre direto, sem hub de 1 cartao
 const total=items.length;const lim=letter?10000:limShow;items=items.slice(0,lim);
 app.innerHTML=`<p>${total.toLocaleString()} pages${total>lim?' (showing first '+lim+' — search to narrow)':''}</p>`+
  (items.length?`<div class="grid">${items.map(card).join('')}</div>`:'<p>No items found.</p>')+(total>lim?`<p><button id="more">Show more (${(total-lim).toLocaleString()} remaining)</button></p>`:'');
 app.querySelectorAll('.card').forEach(c=>c.onclick=()=>openItem(c.dataset.id));
 const mb=document.getElementById('more');if(mb)mb.onclick=()=>{limShow+=1000;show();};
}
async function load(){
 try{
 const r=await fetch('indice.json');if(!r.ok)throw new Error('indice.json '+r.status);
 INDEX=(await r.json()).items;
 // delta (Paulo 2026-12-31): pagina/foto nova publica so no commit do
 // vigia (raw main), sem republicar o site; falha do delta nao quebra.
 try{const dr=await fetch('https://raw.githubusercontent.com/andradepsa/dragon/main/delta/indice.json',{cache:'no-cache'});
  if(dr.ok){const by=new Map(INDEX.map(i=>[i.id,i]));
   for(const i of (await dr.json()).items)by.set(i.id,i);
   INDEX=[...by.values()];}}catch(e){}
 IDSET=new Set(INDEX.map(i=>i.id));
 if(view&&!INDEX.some(i=>i.section===view))view='';
 if(Q0)document.getElementById('q').value=Q0;
 const h=decodeURIComponent(location.hash.slice(1));
 if(/^jump-\d+$/.test(h)){await openItem('DH-BIOGRAPHIES-CHRONOLOGICAL');const t=document.getElementById(h);if(t)t.scrollIntoView({block:'start'});} // abrir direto #jump-1500 (Paulo): ancora, nao pagina vazia
 else if(h.startsWith('jump-'))show();
 else if(h)openItem(h);else show();
 }catch(e){document.getElementById('status').innerHTML='Could not load the index — <a href="#" onclick="location.reload();return false">retry</a>';}
}
addEventListener('hashchange',()=>{const h=decodeURIComponent(location.hash.slice(1));if(!INDEX.length||h.startsWith('jump-'))return;if(h)openItem(h);else show();}); // #jump-* e ancora interna, nao pagina
document.getElementById('q').addEventListener('input',()=>{secFilter='';limShow=300;show();});
load();
'''
s=re.sub(r"\nfunction show\(\).*?\nload\(\);\n", lambda m:"\n"+new_js, s, flags=re.S)
# regressao 2026-12-31: 'let view' duplicado (modelo + new_js) = SyntaxError,
# script inteiro morre e a central fica em "Loading index…" para sempre.
s=s.replace("let DATA=null,view='all';","let DATA=null;")
assert s.count("let view=")==1, s.count("let view=")
# limpo 2026-12-31 (Paulo): sem abas/botoes de secao, sem hero/badge, cada coisa no seu cantinho
for _bad in ('id="tabs"','function tabs','class="badge"','One central page','id="hero"'):
    assert _bad not in s, _bad
assert "split(/(<[^>]*>)/g)" in s, "linkify so no texto, nunca dentro de href"
assert "katex.min.css" in s and s.count("renderMath(d)")>=2, "formula KaTeX item+categoria"
assert "flushTable" in s and "letters='ABCDEFGHIJKLMNOPQRSTUVWXYZ'" in s, "tabela agrupada + glossario A-Z"
assert "category-|OtherIndexes" in s and "const acro=" in s, "categoria sem navegacao + busca sem falso/duplicado"
assert "hub sem derivado/applet/letra vazia" in s and "secao de 1 pagina abre direto" in s
assert "jumpitem" in s and "Related sem truncar" in s and "sem 2o ID" in s, "Chronological limpo (Paulo 2027-01-01)"
assert "cauda de navegacao da secao" in s and "Related sem repetir" in s and "sem o cartao" in s, "Countries limpo (Paulo 2027-01-01)"
assert "categoria E item real" in s and "_bioKey" in s, "categoria real + nome lista (Paulo 2027-01-01)"
assert s.count("it.external_links")==2, "link externo inline/relacionados (Paulo 2026-12-31)"
assert 'id="sectitle"' in s and "Search Dragon History" in s
assert 'href="#jump-' not in s and "data-jump" in s and "jump-\\d" in s, "jump interno/direto sem pagina vazia"
for _must in ("resolveThisUrl","thisQueue","image_links","imgTag","data-jump"):
    assert _must in s, ("THIS LINK/selos",_must)
# OfTheDay limpo: titulo data, lista Born/Died, poster, sem Related poluido
for _must in ("const ofdBody=it=>","Mathematicians of the Day","class=\"daylist\"","posterlink","DH-OFTHEDAY-TODAY"):
    assert _must in s, _must
# Glossary leve: por letra, busca, link direto ao termo (Paulo: travou)
for _must in ("function glossaryBody(it)","function initGlossary(anchor)","class=\"glossnav\"","DH-GLOSSARY-'","content-visibility:auto"):
    assert _must in s, _must
out=BASE/"producao/central.html"; out.write_text(s,encoding="utf-8")
shutil.copy2(out,BASE/"producao/volumes/vol-01/central.html")
print(out,out.stat().st_size)
