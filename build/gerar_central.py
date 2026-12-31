#!/usr/bin/env python3
"""Gera central de producao a partir do modelo: UMA pagina padrao p/ todos JSON.
Carrega indice.json (busca/identificador), abre chunk da secao sob demanda."""
import pathlib, re, shutil
BASE=pathlib.Path.cwd()
s=(BASE/"modelo/central.html").read_text(encoding="utf-8")
s=re.sub(r'<script type="application/json" id="fallback">.*?</script>','',s,flags=re.S)
s=s.replace('placeholder="Search all loaded JSON…"','placeholder="Search title or identifier (e.g. Dragonfly-vs2s5VJ4qnmq)…"')
# card de indice (sem foto/subtitulo; detalhe carrega chunk)
s=re.sub(r"function card\(it\)\{[^\n]*\}", """function card(it){return `<article class="card" data-id="${esc(it.id)}"><h3>${esc(displayTitle(it))}</h3><p>${esc(secName(it.section))}</p></article>`}""", s, flags=re.S)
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
async function openItem(id){
 const _m=String(id).match(/^(?:dragonfly|dra|gon|fly)[\-_.~]([A-Za-z0-9]{12})$/i)||String(id).match(/^([A-Za-z0-9]{12})$/);
 if(_m){const _hit=INDEX.find(x=>x.code==='Dragonfly-'+_m[1]);if(_hit)id=_hit.id;}
 else if(!/^DH-/.test(id))id='DH-'+id.toUpperCase();
 if(id==='DH-OFTHEDAY-TODAY'){const n=new Date();id=ofdId(n.getMonth()+1,n.getDate());}
 let glossAnchor='';
 if(id.startsWith('DH-GLOSSARY-')&&!INDEX.some(x=>x.id===id)){glossAnchor=id.slice(12);id='DH-GLOSSARY';}
 isolate(true);
 const d=document.getElementById('detail');
 const ix=INDEX.find(x=>x.id===id);
 if(!ix){d.innerHTML='<p>Not found: '+esc(id)+'</p>';return;}
 d.innerHTML='<p>Loading full text…</p>';
 try{
  const items=await chunkItems(ix.chunk);
  const it=items.find(x=>x.identifier===id||x.id===id);if(it)it._code=ix.code||'';
  d.innerHTML=it?renderItem(it):'<p>Not found in data file: '+esc(id)+'</p>';if(it)document.title=displayTitle(it)+' — Dragon History';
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
 let items=q?INDEX.filter(it=>(!secFilter||it.section===secFilter)&&(displayTitle(it)+' '+it.title+' '+it.id+' '+(it.code||'')+' '+secName(it.section)).toLowerCase().includes(q))
            :INDEX.filter(it=>it.section===(view||'Biographies'));
 if(!q&&letter)items=items.filter(it=>it.id.replace(/^DH-[A-Z]+-/,'').startsWith(letter));
 const total=items.length;const lim=letter?10000:limShow;items=items.slice(0,lim);
 app.innerHTML=`<p>${total.toLocaleString()} pages${total>lim?' (showing first '+lim+' — search to narrow)':''}</p>`+
  (items.length?`<div class="grid">${items.map(card).join('')}</div>`:'<p>No items found.</p>')+(total>lim?`<p><button id="more">Show more (${(total-lim).toLocaleString()} remaining)</button></p>`:'');
 app.querySelectorAll('.card').forEach(c=>c.onclick=()=>openItem(c.dataset.id));
 const mb=document.getElementById('more');if(mb)mb.onclick=()=>{limShow+=1000;show();};
}
async function load(){
 try{
 const r=await fetch('indice.json');if(!r.ok)throw new Error('indice.json '+r.status);
 INDEX=(await r.json()).items;IDSET=new Set(INDEX.map(i=>i.id));
 if(view&&!INDEX.some(i=>i.section===view))view='';
 if(Q0)document.getElementById('q').value=Q0;
 const h=decodeURIComponent(location.hash.slice(1));
 if(h)openItem(h);else show();
 }catch(e){document.getElementById('status').innerHTML='Could not load the index — <a href="#" onclick="location.reload();return false">retry</a>';}
}
addEventListener('hashchange',()=>{const h=decodeURIComponent(location.hash.slice(1));if(!INDEX.length)return;if(h)openItem(h);else show();});
document.getElementById('q').addEventListener('input',()=>{secFilter='';limShow=300;show();});
load();
'''
s=re.sub(r"\nfunction show\(\).*?\nload\(\);\n", "\n"+new_js, s, flags=re.S)
# regressao 2026-12-31: 'let view' duplicado (modelo + new_js) = SyntaxError,
# script inteiro morre e a central fica em "Loading index…" para sempre.
s=s.replace("let DATA=null,view='all';","let DATA=null;")
assert s.count("let view=")==1, s.count("let view=")
# limpo 2026-12-31 (Paulo): sem abas/botoes de secao, sem hero/badge, cada coisa no seu cantinho
for _bad in ('id="tabs"','function tabs','class="badge"','One central page','id="hero"'):
    assert _bad not in s, _bad
assert 'id="sectitle"' in s and "Search Dragon History" in s
# OfTheDay limpo: titulo data, lista Born/Died, poster, sem Related poluido
for _must in ("const ofdBody=it=>","Mathematicians of the Day","class=\"daylist\"","posterlink","DH-OFTHEDAY-TODAY"):
    assert _must in s, _must
# Glossary leve: por letra, busca, link direto ao termo (Paulo: travou)
for _must in ("function glossaryBody(it)","function initGlossary(anchor)","class=\"glossnav\"","DH-GLOSSARY-'","content-visibility:auto"):
    assert _must in s, _must
out=BASE/"producao/central.html"; out.write_text(s,encoding="utf-8")
shutil.copy2(out,BASE/"producao/volumes/vol-01/central.html")
print(out,out.stat().st_size)
