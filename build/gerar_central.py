#!/usr/bin/env python3
"""Gera central de producao a partir do modelo: UMA pagina padrao p/ todos JSON.
Carrega indice.json (busca/identificador), abre chunk da secao sob demanda."""
import pathlib, re, shutil
BASE=pathlib.Path.cwd()
s=(BASE/"modelo/central.html").read_text(encoding="utf-8")
s=re.sub(r'<script type="application/json" id="fallback">.*?</script>','',s,flags=re.S)
s=s.replace("MODEL FOR APPROVAL","FULL ARCHIVE")
s=s.replace("This single page loads <strong>dados.json</strong> and renders every type — biography, topic, curve, society, obituary and generic — from one generic schema. In production it loads one JSON per section/volume, only when opened.",
 "This single page renders every type — biography, topic, curve, society, obituary and generic — from one generic JSON schema. Search by title or Dragon History ID; the full text loads only when opened.")
s=s.replace("Loading dados.json…","Loading index…")
s=s.replace('placeholder="Search all loaded JSON…"','placeholder="Search title or Dragon History ID (e.g. DH-BIOGRAPHIES-EULER)…"')
# card de indice (sem foto/subtitulo; detalhe carrega chunk)
s=re.sub(r"function card\(it\)\{[^\n]*\}", """function card(it){return `<article class="card" data-id="${esc(it.id)}"><span class="tag">${esc(it.type)} · ${esc(it.section)}</span><h3>${esc(it.title)}</h3><p><code>${esc(it.id)}</code></p><p>${(it.words||0).toLocaleString()} words · ${it.images||0} images</p></article>`}""", s, flags=re.S)
new_js = r'''
let INDEX=[];const cache={};
const PARAMS=new URLSearchParams(location.search);
let view=PARAMS.get('section')||'Biographies';
let letter=(PARAMS.get('letter')||'').toUpperCase();
let limShow=300;let secFilter=PARAMS.get('section')||'';
const Q0=PARAMS.get('q')||'';
async function chunkItems(file){
 if(!cache[file]){const r=await fetch(file);if(!r.ok)throw new Error(file);cache[file]=(await r.json()).items;}
 return cache[file];
}
function isolate(on){ // pagina do autor limpa: sem hero, busca, abas nem cartoes antes
 for(const id of ['hero','q','app','tabs']){const e=document.getElementById(id);if(e)e.hidden=on;}
 document.getElementById('detail').hidden=!on;
 if(!on)document.title='Dragon History — History of Mathematics | Dragonfly';}
async function openItem(id){
 isolate(true);
 const d=document.getElementById('detail');
 const ix=INDEX.find(x=>x.id===id);
 if(!ix){d.innerHTML='<p>Not found: '+esc(id)+'</p>';return;}
 d.innerHTML='<p>Loading full text…</p>';
 try{
  const items=await chunkItems(ix.chunk);
  const it=items.find(x=>x.identifier===id||x.id===id);
  d.innerHTML=it?renderItem(it):'<p>Not found in data file: '+esc(id)+'</p>';if(it)document.title=(it.title||id)+' — Dragon History';
 }catch(e){d.innerHTML='<p>Could not load '+esc(ix.chunk)+' — <a href="#" onclick="location.reload();return false">retry</a></p>';return;}
 history.replaceState(null,'','#'+encodeURIComponent(id));
 window.scrollTo({top:0});
}
function show(){
 isolate(false);
 const q=document.getElementById('q').value.trim().toLowerCase();
 const app=document.getElementById('app');
 let items=q?INDEX.filter(it=>(!secFilter||it.section===secFilter)&&(it.title+' '+it.id+' '+it.section).toLowerCase().includes(q))
            :INDEX.filter(it=>it.section===view);
 if(!q&&letter)items=items.filter(it=>it.id.replace(/^DH-[A-Z]+-/,'').startsWith(letter));
 const total=items.length;const lim=letter?10000:limShow;items=items.slice(0,lim);
 app.innerHTML=`<p id="status">${total.toLocaleString()} pages${letter&&!q?' — letter '+letter:''}${total>lim?' (showing first '+lim+' — search to narrow)':''}</p>`+
  (items.length?`<div class="grid">${items.map(card).join('')}</div>`:'<p>No items found.</p>')+(total>lim?`<p><button id="more">Show more (${(total-lim).toLocaleString()} remaining)</button></p>`:'');
 app.querySelectorAll('.card').forEach(c=>c.onclick=()=>openItem(c.dataset.id));
 const mb=document.getElementById('more');if(mb)mb.onclick=()=>{limShow+=1000;show();};
}
function tabs(){
 const secs=[...new Set(INDEX.map(i=>i.section))].filter(v=>!['Home','Search','license','contactus'].includes(v));
 const nav=document.getElementById('tabs');
 nav.innerHTML=secs.map(v=>`<button data-view="${esc(v)}" class="${v===view?'on':''}">${esc(v)}</button>`).join('');
 nav.querySelectorAll('button').forEach(b=>b.onclick=()=>{history.replaceState(null,'',location.pathname);view=b.dataset.view;letter='';limShow=300;document.getElementById('q').value='';secFilter='';tabs();show();});
}
async function load(){
 try{
 const r=await fetch('indice.json');if(!r.ok)throw new Error('indice.json '+r.status);
 INDEX=(await r.json()).items;IDSET=new Set(INDEX.map(i=>i.id));
 document.getElementById('status').textContent=
  `${INDEX.length.toLocaleString()} pages, ${INDEX.reduce((a,i)=>a+(i.words||0),0).toLocaleString()} words, full text with photos and identifier on every page.`;
 if(!INDEX.some(i=>i.section===view))view='Biographies';
 if(Q0)document.getElementById('q').value=Q0;
 const h=decodeURIComponent(location.hash.slice(1));
 tabs();if(h)openItem(h.toUpperCase());else show();
 }catch(e){document.getElementById('status').innerHTML='Could not load the index — <a href="#" onclick="location.reload();return false">retry</a>';}
}
addEventListener('hashchange',()=>{const h=decodeURIComponent(location.hash.slice(1));if(!INDEX.length)return;if(h)openItem(h.toUpperCase());else show();});
document.getElementById('q').addEventListener('input',()=>{secFilter='';limShow=300;show();});
load();
'''
s=re.sub(r"\nfunction show\(\).*?\nload\(\);\n", "\n"+new_js, s, flags=re.S)
# regressao 2026-12-31: 'let view' duplicado (modelo + new_js) = SyntaxError,
# script inteiro morre e a central fica em "Loading index…" para sempre.
s=s.replace("let DATA=null,view='all';","let DATA=null;")
assert s.count("let view=")==1, s.count("let view=")
out=BASE/"producao/central.html"; out.write_text(s,encoding="utf-8")
shutil.copy2(out,BASE/"producao/volumes/vol-01/central.html")
print(out,out.stat().st_size)
