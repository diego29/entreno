const QCHK=`<svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>`;
const QBACK=`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>`;
function qVis(){return PERFIL.Q.filter(q=>(!q.solo||QF.mode==="solo")&&(!q.when||q.when(QF.a))&&(!q.perZone||q.zf(QF.a).length))}
function qDone(q){const a=QF.a;if(q.levels)return PERFIL.zonas(a).every(z=>(a.nivel||{})[z]);
  if(q.perZone)return q.zf(a).every(z=>{const v=(a[q.id]||{})[z];return q.multi?(v||[]).length>0:!!v});if(q.multi)return (a[q.id]||[]).length>0;return !!a[q.id]}
/* ===== v160: preguntas dinámicas del cuestionario: rueda de edad, cuerpo tocable (lesiones en rojo, músculos en verde),
   fotos de gym y casa, mosaicos con íconos, barra de nivel, semana y anillos de tiempo. Las demás quedan como lista. */
const QI={"obj:grasa":'<path d="M12 2c2 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-5 3-7 1 2 2 3 3 3 0-3-1-5 0-7z"/>',
  "obj:musculo":'<path d="M4 16c0-6 3-10 7-11l2 3-3 2 1 3c3-1 6 0 7 3 1 4-3 6-7 6H7c-2 0-3-2-3-6z"/>',
  "obj:fuerza":'<path d="M2 12h20M5 8v8M8 6v12M16 6v12M19 8v8"/>',
  "obj:salud":'<path d="M20.8 5.6a5 5 0 0 0-7.1 0L12 7.3l-1.7-1.7a5 5 0 0 0-7.1 7.1L12 21.5l8.8-8.8a5 5 0 0 0 0-7.1z"/><path d="M6 12h3l1.5-2.5 2.5 5 1.5-2.5H18"/>',
  "obj:volver":'<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
  "act:sentado":'<path d="M7 3v10h10v8M7 13v8M7 9h8"/>',
  "act:pie":'<circle cx="13" cy="4" r="2"/><path d="M10 21l2-6 3 3v4M8 12l3-4 4 2 3 3M12 9l-1 6"/>',
  "act:fisico":'<path d="M3 8l9-5 9 5v8l-9 5-9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
  "equipo:manc":'<path d="M3 9v6M6 7v10M18 7v10M21 9v6M6 12h12"/>',
  "equipo:ligas":'<path d="M4 12c0-4 4-6 8-6s8 2 8 6-4 6-8 6-8-2-8-6z"/><path d="M9 12c0-1.5 1.5-2.5 3-2.5s3 1 3 2.5-1.5 2.5-3 2.5-3-1-3-2.5z"/>',
  "equipo:ligasC":'<path d="M4 12c0-3 3.6-5 8-5s8 2 8 5-3.6 5-8 5-8-2-8-5z"/><path d="M4 12v2c0 3 3.6 5 8 5s8-2 8-5v-2"/>',
  "equipo:ligasL":'<path d="M7 3c-2 0-3 1.5-3 3.5v11C4 19.5 5 21 7 21s3-1.5 3-3.5v-11C10 4.5 9 3 7 3zM17 3c-2 0-3 1.5-3 3.5v11c0 2 1 3.5 3 3.5s3-1.5 3-3.5v-11C20 4.5 19 3 17 3z"/>',
  "equipo:tapete":'<path d="M3 15l4-6h14l-4 6z"/><path d="M3 15v2h14l4-6v-2"/>',
  "equipo:barra":'<path d="M2 5h20M6 5v3M18 5v3M9 8v5l3 3 3-3V8"/>',
  "equipo:banco":'<path d="M3 11h18M6 11v6M18 11v6M4 17h4M16 17h4"/>',
  "equipo:nada":'<circle cx="12" cy="4" r="2"/><path d="M12 8v6M7 10h10M9 21l3-7 3 7"/>',
  "manc:par":'<path d="M3 9v6M6 7v10M18 7v10M21 9v6M6 12h12"/>',
  "manc:varias":'<path d="M5 5v4M7 4v6M17 4v6M19 5v4M7 7h10M4 15v3M6 14v5M18 14v5M20 15v3M6 16.5h12"/>',
  "manc:ajus":'<circle cx="12" cy="12" r="8"/><path d="M12 12l4-3M12 4v2M20 12h-2M12 20v-2M4 12h2"/>',
  "cmaq:Caminadora":'<path d="M3 18h14l4-8M17 18v2M6 18v2"/><circle cx="14" cy="5" r="2"/><path d="M12 8l-2 4 3 2v4M10 12l-3 2"/>',
  "cmaq:Elíptica":'<circle cx="6" cy="18" r="3"/><path d="M6 15l6-10h3M12 5l3 13M9 18h12"/>',
  "cmaq:Bicicleta fija":'<path d="M6 21h12M9 21l2-9h5l1 5M11 12l-2-6H6M16 12V7h3"/>',
  "cmaq:Escaladora":'<path d="M4 20h4v-4h4v-4h4V8h4V4"/>',
  "cmaq:Caminar afuera":'<circle cx="13" cy="4" r="2"/><path d="M10 21l2-6 3 3v4M8 12l3-4 4 2 3 3M3 21h18"/>'};
const QCK2=`<span class="qt-ck">${QCHK}</span>`;
const qIco=p=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
function qOn(q,a,v){return q.multi?(a[q.id]||[]).includes(v):a[q.id]===v}
function qOpts(q,a){return q.o.filter(x=>!q.ofilter||q.ofilter(a,x))}
function qzTiles(q,a,o={}){return `<div class="qz-opts qt${o.cls?" "+o.cls:""}" style="grid-template-columns:repeat(${o.cols||2},minmax(0,1fr))">${qOpts(q,a).map((x,k)=>{const on=qOn(q,a,x[0]);
  return `<button class="qo qt-i" aria-pressed="${on}" data-qv="${esc(x[0])}" style="--k:${k}">${QCK2}${o.art?o.art(x,a):`<span class="qt-ic">${qIco(QI[q.id+":"+x[0]]||"")}</span>`}<b>${x[1]}</b>${x[2]&&!o.nosub?`<small>${x[2]}</small>`:""}</button>`}).join("")}</div>`}
const EMIN=16,EMAX=80,EH=56;
const eBucket=n=>n<30?"18":n<40?"30":n<50?"40":n<60?"50":"60";
function zSet(a){const S=new Set();for(const z of PERFIL.zonas(a)){const l=(a.lado||{})[z];if(!/hombro|codo|cadera|rodilla|tobillo/.test(z)){S.add(z);continue}
  if(l==="izq"||l==="der")S.add(z+":"+l);else{S.add(z+":izq");S.add(z+":der")}}return S}
function zWrite(a,S){const z={};S.forEach(k=>{const[n,sd]=k.split(":");z[n]=z[n]||new Set();if(sd)z[n].add(sd)});
  a.zonas=Object.keys(z);a.lado={};a.mapa=true;for(const n in z)if(z[n].size)a.lado[n]=z[n].size===2?"ambos":[...z[n]][0];
  for(const k of ["nivel","mov"])if(a[k])for(const n in a[k])if(!a.zonas.includes(n))delete a[k][n]}
const ladoTx=(z,l)=>l==="ambos"?" (los dos)":l?(/espalda|cadera|rodilla/.test(z)?(l==="izq"?" izquierda":" derecha"):(l==="izq"?" izquierdo":" derecho")):"";
function atlasSync(){
 const frame=document.getElementById('qAtlas');
 if(!frame)return;
 const a=QF.a,inj=frame.dataset.mode==='zonas';
 try{frame.contentWindow.syncBody?.(inj?[...zSet(a)]:a.prio||[])}catch(e){qzSwitchAtlas()}
}
window.atlasTap=(source,key)=>{
 const frame=document.getElementById('qAtlas');
 if(frame?.contentWindow!==source)return;
 if(frame.dataset.mode==='zonas')bzTap(key);else bmTap(key);
};
function atlasRefresh(){
 const host=$("#qAtlasHost"),wrap=$("#atlasActions");if(!host||!wrap)return;
 const mode=host.dataset.mode;wrap.innerHTML=qzBody(mode,true);
 if(host.dataset.view==="list")host.innerHTML=qzAtlasList(mode);
 const q=qVis()[QF.i],ok=$("#qz-ok");if(ok&&q)ok.disabled=!qDone(q);
 atlasSync();
}
function qzBody(mode,onlyActions=false){const a=QF.a,sex=a.pers==="mujer"?"mujer":"hombre",inj=mode==="zonas";
  const S=inj?zSet(a):null,pr=a.prio||[],all=pr.includes("ning");
  const on=inj?k=>S.has(k):k=>all||pr.includes(k);
  const chips=inj?PERFIL.zonas(a).map(z=>`<span>${esc(PERFIL.ZN[z]+ladoTx(z,(a.lado||{})[z]))}</span>`).join(""):
    pr.filter(x=>x!=="ning").map(x=>`<span>${esc(PERFIL.lab("prio",x))}</span>`).join("")+(all?"<span>Todo el cuerpo</span>":"");
  const none=inj?(a.zonas||[]).includes("ning"):all;
  const showAtlas=!inj||(!none&&(QF.injuryAtlas||PERFIL.zonas(a).length>0));
  const actions=`${inj?`<button type="button" id="bz-yes" class="qo" aria-pressed="${!!showAtlas}"><span class="qck">${QCHK}</span><b>Sí, tengo molestias</b></button>`:""}<div class="qb-chips" aria-live="polite">${chips||(inj&&!showAtlas?"":`<em>${inj?"Toca la zona que te molesta":"Toca hasta 4 grupos musculares"}</em>`)}</div>
    ${inj?"":`<button class="qo qb-abs" aria-pressed="${pr.includes("abdomen")}" data-bm="abdomen">${QCK2}<b>Abdomen</b></button>`}
    <button class="qo qb-none" aria-pressed="${none}" id="${inj?"bz-none":"bm-all"}"><span class="qck">${QCHK}</span><b>${inj?"No tengo molestias":"Todo parejo"}</b></button>`;
  if(onlyActions)return actions;
  return `<div id="atlasActions">${actions}</div><div id="qAtlasHost" data-mode="${mode}" data-view="atlas">${showAtlas?`<div style="display:grid;grid-template-columns:1fr 1fr;text-align:center;color:var(--muted);font-size:13px;padding:6px 0"><b>Frente</b><b>Espalda</b></div><iframe title="Mapa anatómico Atlas frontal y posterior" id="qAtlas" data-mode="${mode}" src="../atlas/index.html?mode=${mode}&sex=${sex}&fixed=1&dual=1&v=184" onload="atlasSync()" style="display:block;width:100%;height:clamp(330px,46dvh,530px);border:0;border-radius:20px"></iframe><button type="button" class="qz-view-toggle" id="qAtlasToggle">Seleccionar por nombre</button>`:""}</div>`
}
function bzTap(k){const a=QF.a,S=zSet(a);if(!/:/.test(k)||S.has(k))S.has(k)?S.delete(k):S.add(k);else S.add(k);zWrite(a,S);navigator.vibrate?.(8);atlasRefresh()}
function bmTap(k){const a=QF.a;let p=(a.prio||[]).filter(x=>x!=="ning");p=p.includes(k)?p.filter(x=>x!==k):[...p,k];if(p.length>4){toast("Puedes elegir hasta 4 grupos. Deselecciona uno para cambiarlo.");return;}a.prio=p;navigator.vibrate?.(8);atlasRefresh()}
const DLET=[["lun","L"],["mar","M"],["mie","M"],["jue","J"],["vie","V"],["sab","S"],["dom","D"]];
const qSex=a=>a.pers==="mujer"?"mujer":"hombre";
const qPhotoTiles=(q,a,imgOf,o={})=>`<div class="qz-opts qt${o.cls?" "+o.cls:""}" style="grid-template-columns:repeat(${o.cols||2},minmax(0,1fr))">${qOpts(q,a).map((x,k)=>{const on=qOn(q,a,x[0]);
  return `<button class="qo qt-i qphoto" aria-pressed="${on}" data-qv="${esc(x[0])}" style="--k:${k}">${QCK2}<span class="qpx" style="background-image:url(../img/qz/${imgOf(x[0],qSex(a))})"></span><span class="qpt"><b>${x[1]}</b>${x[2]&&!o.nosub?`<small>${x[2]}</small>`:""}</span></button>`}).join("")}</div>`;
const QOBJ=(v,s)=>({grasa:`${s}-caminadora.jpg`,musculo:`${s}-musculo.jpg`,fuerza:"eq-manc.jpg",salud:"cmaq-afuera.jpg",volver:"lugar-gym.jpg"}[v]||`${s}-musculo.jpg`);
const QEQ=(v,s)=>({manc:"eq-manc.jpg",ligasC:"eq-ligas.jpg",ligasL:"eq-ligas.jpg",tapete:"lugar-casa.jpg",nada:`${s}-lag-4.jpg`}[v]||"lugar-casa.jpg");
const QCMAQ=(v,s)=>({"Caminadora":`${s}-caminadora.jpg`,"Elíptica":"cmaq-eliptica.jpg","Bicicleta fija":"cmaq-bici.jpg","Escaladora":"cmaq-escaladora.jpg","Caminar afuera":"cmaq-afuera.jpg"}[v]||"cmaq-afuera.jpg");
const QUI={
  obj:(q,a)=>qPhotoTiles(q,a,QOBJ,{cls:"odd"}),
  edad:(q,a)=>{if(!a.edadN){const m={18:25,30:35,40:45,50:55,60:62};a.edadN=m[a.edad]||25}a.edad=eBucket(a.edadN);
    let it="";for(let n=EMIN;n<=EMAX;n++)it+=`<div class="wh-i">${n}${n===EMAX?"+":""}</div>`;
    return `<div class="wheel"><div class="wh-sel" aria-hidden="true"></div><div class="wh" id="qz-wheel" tabindex="0" aria-label="Edad">${it}</div></div><p class="wh-cap">Edad seleccionada: <b id="qz-age">${a.edadN}</b></p>`},
  pers:(q,a)=>`<div class="qz-opts qpers">${qOpts(q,a).map((x,k)=>`<button class="qo qp-card" aria-pressed="${qOn(q,a,x[0])}" data-qv="${x[0]}" style="--k:${k}"><img src="../img/qz/${x[0]}-perfil.jpg" alt="${x[1]}">${QCK2}<span class="qp-lbl"><b>${x[1]}</b><small>${x[0]==="hombre"?"Fotos y cuerpo masculino":"Fotos y cuerpo femenino"}</small></span></button>`).join("")}</div>`,
  exp:(q,a)=>`<div class="qz-opts">${qOpts(q,a).map((x,k)=>`<button class="qo qlv" aria-pressed="${qOn(q,a,x[0])}" data-qv="${x[0]}" style="--k:${k}"><span class="lv">${[0,1,2,3].map(i=>`<i class="${i<=k?"f":""}"></i>`).join("")}</span><b>${x[1]}</b></button>`).join("")}</div>`,
  act:(q,a)=>qPhotoTiles(q,a,(v,s)=>`${s}-dia-${({sentado:1,pie:2,fisico:3})[v]}.jpg`,{cls:"odd q-life"}),
  lugar:(q,a)=>{const o=qOpts(q,a),s=qSex(a);const card=x=>`<button class="qo ql" aria-pressed="${qOn(q,a,x[0])}" data-qv="${x[0]}" style="--k:${x[0]==="gym"?0:1}"><span class="ql-img" style="background-image:url(../img/qz/lugar-${x[0]}.jpg)"></span><span class="ql-t"><b>${x[1]}</b><small>${x[0]==="gym"?"Máquinas, poleas y pesos libres":"Con lo que tengas a la mano"}</small></span>${QCK2}</button>`;
    return `<div class="qz-opts qlug">${o.filter(x=>x[0]!=="ambos").map(card).join("")}
      <button class="qo ql2" aria-pressed="${qOn(q,a,"ambos")}" data-qv="ambos" style="--k:2"><span class="ql2-th"><i style="background-image:url(../img/qz/lugar-gym.jpg)"></i><i style="background-image:url(../img/qz/${s}-musculo.jpg)"></i></span><span><b>Las dos</b><small>Unos días gym y otros en casa</small></span>${QCK2}</button></div>`},
  equipo:(q,a)=>qPhotoTiles(q,a,QEQ,{cls:"odd",nosub:1}),
  /* v176: cada nivel de lagartija y sentadilla con su fotografía Obsidian Studio en variante hombre/mujer */
  lagart:(q,a)=>qPhotoTiles(q,a,(v,s)=>`${s}-lag-${v}.jpg`,{cls:"odd"}),
  sentad:(q,a)=>`<div class="qz-opts qsent">${qOpts(q,a).map((x,k)=>`<button class="qo qphoto" aria-pressed="${qOn(q,a,x[0])}" data-qv="${x[0]}" style="--k:${k}"><span class="qpx" style="background-image:url(../img/qz/${qSex(a)}-sent-${x[0]}.jpg)"></span><span class="qpt"><b>${x[1]}</b>${x[2]?`<small>${x[2]}</small>`:""}</span>${QCK2}</button>`).join("")}</div>`,
  equil:(q,a)=>qzLevels(q,a),
  manc:(q,a)=>qzTiles(q,a,{cols:3}),
  dias:(q,a)=>{const n=a.dias?PERFIL.diasOk(a):0,on=new Set(n?diasK(a,n):[]);
    return `<div class="qz-opts qdn" style="grid-template-columns:repeat(${qOpts(q,a).length},minmax(0,1fr))">${qOpts(q,a).map((x,k)=>`<button class="qo qd" aria-pressed="${qOn(q,a,x[0])}" data-qv="${x[0]}" style="--k:${k}" aria-label="${x[1]}">${x[0]}</button>`).join("")}</div>
      <div class="qweek">${DLET.map(([k,l])=>`<button class="${on.has(k)?"on":""}" data-wd="${k}" aria-pressed="${on.has(k)}" aria-label="${{lun:"Lunes",mar:"Martes",mie:"Miércoles",jue:"Jueves",vie:"Viernes",sab:"Sábado",dom:"Domingo"}[k]}">${l}</button>`).join("")}</div><p class="qz-help" style="text-align:center">${n?`Toca los días para cambiarlos · ${n} días`:"Elige cuántos días, o toca los días de la semana"}</p>`},
  dur:(q,a)=>{const fr={20:.35,45:.72,60:1};return `<div class="qz-opts">${qOpts(q,a).map((x,k)=>`<button class="qo qdur" aria-pressed="${qOn(q,a,x[0])}" data-qv="${x[0]}" style="--k:${k}"><svg class="ring" viewBox="0 0 44 44" aria-hidden="true"><circle cx="22" cy="22" r="18"/><circle class="v" cx="22" cy="22" r="18" stroke-dasharray="${(fr[x[0]]*113).toFixed(0)} 113" transform="rotate(-90 22 22)"/><text x="22" y="26.5">${x[0]}${x[0]==="60"?"+":""}</text></svg><span><b>${x[1].split(" · ")[0]}</b><small>${x[2]||""}</small></span></button>`).join("")}</div>`},
  prio:()=>qzBody("musculos"),
  abs:(q,a)=>qPhotoTiles(q,a,(v,s)=>`${s}-abs-${({si:1,alg:2,no:3})[v]}.jpg`,{cls:"odd q-life",nosub:1}),
  cardio:(q,a)=>qzTiles(q,a,{cols:3,art:x=>{const n={no:0,poco:1,medio:2}[x[0]];return `<span class="qbars">${[0,1,2].map(i=>`<i class="${i<n?"f":""}" style="height:${8+i*7}px"></i>`).join("")}</span>`}}),
  cmaq:(q,a)=>qPhotoTiles(q,a,QCMAQ,{cls:"odd",nosub:1}),
  zonas:()=>qzBody("zonas")};
const QREDRAW=new Set(["dias","exp"]);
function qzLevels(q,a){const o=qOpts(q,a);return `<div class="qz-opts">${o.map((x,k)=>`<button class="qo qlv" aria-pressed="${qOn(q,a,x[0])}" data-qv="${x[0]}" style="--k:${k}"><span class="lv">${o.map((_,i)=>`<i class="${i<=k?"f":""}"></i>`).join("")}</span><span><b>${x[1]}</b>${x[2]?`<small>${x[2]}</small>`:""}</span></button>`).join("")}</div>`}
/* v161: días elegidos en la semana (a.diasSem); si no coinciden con el número, los de siempre */
function diasK(a,n){const ord=DLET.map(d=>d[0]),s=(a.diasSem||[]).filter(d=>ord.includes(d));return s.length===n?ord.filter(d=>s.includes(d)):SDAYS[n]}
function wdTap(k){const a=QF.a,ord=DLET.map(d=>d[0]),max=+a.exp<=1?4:6;let s=new Set(a.dias?diasK(a,PERFIL.diasOk(a)):[]);
  if(s.has(k)){if(s.size<=2){toast("Mínimo 2 días");return}s.delete(k)}else{if(s.size>=max){toast(max===4?"Para empezar, hasta 4 días":"Máximo 6 días");return}s.add(k)}
  a.diasSem=ord.filter(d=>s.has(d));a.dias=String(a.diasSem.length);navigator.vibrate?.(6);qzRedraw()}
function qzRedraw(){const y=scrollY;QF.dir=0;qzDraw();scrollTo(0,y)}
function wheelInit(){const w=$("#qz-wheel");if(!w)return;const items=[...w.querySelectorAll(".wh-i")],cap=$("#qz-age");
  /* v161: ruleta: el número del centro crece y se pinta rojo; al soltar se acomoda solo en el número más cercano */
  const idx=()=>Math.max(0,Math.min(items.length-1,Math.round(w.scrollTop/EH)));
  const paint=()=>{const c=w.scrollTop/EH;items.forEach((el,i)=>{const d=Math.abs(i-c),dd=Math.min(2.6,d);
      el.style.opacity=String(Math.max(.12,1-dd*.34));el.style.transform=`scale(${(d<1?1.28-.28*d:1-(dd-1)*.1).toFixed(3)})`;el.classList.toggle("on",d<.5)});
    if(cap)cap.textContent=EMIN+idx()};
  const commit=()=>{const v=EMIN+idx();if(v!==QF.a.edadN){QF.a.edadN=v;QF.a.edad=eBucket(v);navigator.vibrate?.(4)}};
  let t,snapping=false;
  const settle=()=>{const target=idx()*EH;commit();if(Math.abs(w.scrollTop-target)>1){snapping=true;w.scrollTo({top:target,behavior:"smooth"});setTimeout(()=>snapping=false,350)}};
  w.scrollTop=(QF.a.edadN-EMIN)*EH;paint();
  w.addEventListener("scroll",()=>{requestAnimationFrame(paint);const k=idx();if(k!==w._k){w._k=k;navigator.vibrate?.(3)}clearTimeout(t);if(!snapping)t=setTimeout(settle,110)},{passive:true});
  if("onscrollend" in w)w.addEventListener("scrollend",()=>{if(!snapping)settle()});
  w.addEventListener("keydown",e=>{if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();w.scrollBy({top:e.key==="ArrowDown"?EH:-EH,behavior:"smooth"})}});
  items.forEach((el,i)=>el.onclick=()=>w.scrollTo({top:i*EH,behavior:"smooth"}))}
function openQuizNow(mode,o={}){
  qzNavUntil=0;
  const old=o.blank?{}:CLIENT?.perfil?.a||PERF.doc?.a||{};
  const ageOld=o.blank?0:+(CLIENT?.age||0),edad=ageOld?(ageOld<30?"18":ageOld<40?"30":ageOld<50?"40":ageOld<60?"50":"60"):"";
  QF={open:true,demo:!!o.demo,a:{...(edad?{edad}:{}),...(CLIENT?.anim&&!o.blank?{pers:CLIENT.anim==="mujer"?"mujer":"hombre"}:{}),...structuredClone(old)},i:0,dir:1,stage:mode==="solo"&&!o.existing?"name":"q",mode,u:o.u||null,existing:!!o.existing,
    name:o.name||CLIENT?.name||"",fromEdit:false};
  document.querySelector(".tabs").hidden=true;qzDraw();scrollTo(0,0)}
function qzClose(){qzStopAtlas();anatomyCache=null;QF.open=false;document.querySelector(".tabs").hidden=false;render()}
function qzOpt(v,b,s,on,multi,k,extra=""){return `<button class="qo${multi?" m":""}" aria-pressed="${on}" data-qv="${esc(v)}" style="--k:${k}" ${extra}><span class="qck">${QCHK}</span><span><b>${b}</b>${s?`<small>${s}</small>`:""}</span></button>`}
function qzShell(body,foot,o={}){
  qzStopAtlas();
  const L=qVis(),n=L.length+(QF.mode==="solo"&&!QF.existing?1:0);
  const pos=QF.stage==="name"?0:QF.stage==="q"?QF.i+(QF.mode==="solo"&&!QF.existing?1:0):n;
  const canBack=!(QF.stage==="q"&&QF.i===0&&QF.mode==="cliente")&&QF.stage!=="done";
  $("#app").innerHTML=`<div class="qz qz-in-${QF.dir>0?"r":QF.dir<0?"l":"0"}">
    <div class="qz-top"><button class="qz-back" id="qz-b" ${canBack?"":"disabled"} aria-label="Regresar">${QBACK}Atrás</button>
      <div class="qz-bar"><i style="width:${Math.round(pos/n*100)}%"></i></div><span class="qz-n">${o.count||`${Math.min(pos+1,n)} de ${n}`}</span></div>
    <div class="qz-body">${body}</div><div class="qz-foot">${foot}</div></div>`;if(QF.dir)scrollTo(0,0);qzWatchAtlas();const next=$("#qz-ok");if(next){next.type="button";next.onclick=e=>{e.preventDefault();e.stopPropagation();qzNext()}}}
let anatomyCache=null;
let qzNavUntil=0,qzAtlasTimer=0,qzAtlasPoll=0;
const qzStyle=document.createElement("style");
qzStyle.textContent=`
.qz,.qz *{-webkit-tap-highlight-color:transparent}
.wrap:has(>.qz){padding-bottom:0}
.qz:has(#qz-later) .qz-body{padding-bottom:calc(118px + env(safe-area-inset-bottom))}
.qz button:focus:not(:focus-visible){outline:none}
.qz button:focus-visible{outline:2px solid #ff957e}
.qz .qz-body{padding-bottom:calc(76px + env(safe-area-inset-bottom))}
.qz .qz-foot:empty{display:none}
.qz .qz-foot{position:fixed;left:50%;transform:translateX(-50%);width:min(560px,calc(100% - 32px));bottom:0;z-index:5;padding:12px 0 max(8px,env(safe-area-inset-bottom));background:linear-gradient(transparent,var(--bg) 30%)}
.qz .qz-foot .go{min-height:54px;border-radius:999px;font:700 16px var(--body);letter-spacing:0;text-transform:none;background:linear-gradient(120deg,var(--accent),#ff7057);color:#fff;border:1px solid rgba(255,255,255,.14);box-shadow:0 5px 18px #0003;animation:none!important}
.qz .qz-foot .go:disabled{background:var(--surface);color:var(--muted);border-color:var(--line);opacity:1;box-shadow:none}
@media(prefers-reduced-motion:no-preference){
.qz-in-r .qz-body,.qz-in-l .qz-body{animation:qzSmooth .3s cubic-bezier(.2,.75,.25,1) backwards}
@keyframes qzSmooth{from{opacity:0;transform:translateY(8px)}}
.qz button{transition:transform .16s ease,background-color .2s ease,border-color .2s ease}
.qz button:active{transform:scale(.98)}
}
.qz .qo,.qz .qz-card,.qz .qz-hero{animation:none}
.qz-view-toggle{align-self:center;background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:999px;padding:10px 18px;font:600 14px var(--body)}
@media(prefers-reduced-motion:reduce){.qz .qz-body{animation:none!important}}
`;
document.head.appendChild(qzStyle);
function qzStopAtlas(){clearTimeout(qzAtlasTimer);clearInterval(qzAtlasPoll)}
function qzAtlasList(mode){
 const a=QF.a,inj=mode==="zonas",q=PERFIL.Q.find(x=>x.id===(inj?"zonas":"prio"));
 const keys=inj?zSet(a):new Set(a.prio||[]);
 return '<div class="qz-opts">'+q.o.filter(x=>x[0]!=="ning").flatMap(([k,label])=>{
 const choices=inj&&/^(hombro|codo|cadera|rodilla|tobillo)$/.test(k)?[[k+":izq",label+" · Izq."],[k+":der",label+" · Der."]]:[[k,label]];
 return choices.map(([v,t])=>'<button type="button" class="qo" aria-pressed="'+keys.has(v)+'" data-'+(inj?"bz":"bm")+'="'+esc(v)+'"><span class="qck">'+QCHK+'</span><b>'+esc(t)+'</b></button>');
 }).join("")+'</div>';
}
function qzSwitchAtlas(){
 const host=$("#qAtlasHost");if(!host||!$("#qAtlas"))return;
 qzStopAtlas();host.dataset.view="list";host.innerHTML=qzAtlasList(host.dataset.mode);
}
function qzWatchAtlas(){
 qzStopAtlas();const frame=$("#qAtlas");if(!frame)return;
 qzAtlasTimer=setTimeout(()=>{if($("#qAtlas")===frame)qzSwitchAtlas()},8000);
 qzAtlasPoll=setInterval(()=>{if($("#qAtlas")!==frame){qzStopAtlas();return}
  try{const status=frame.contentDocument?.getElementById("status")?.textContent||"";
   if(/No se pudo cargar|Contexto WebGL perdido|Modo Canvas/.test(status))qzSwitchAtlas();
   else if(/Toca para seleccionar/.test(status))clearTimeout(qzAtlasTimer);
  }catch(e){qzSwitchAtlas()}
 },500);
}
function quizAnatomy(sex){
  if(anatomyCache?.sex===sex)return anatomyCache.data;
  const read=async(version,count)=>{
    const blocks=await Promise.all(Array.from({length:count},async(_,i)=>{
      const r=await fetch('../atlas/'+sex+version+'-'+i+'.bin',{priority:'low'});
      if(!r.ok)throw Error('Atlas '+r.status);return r.arrayBuffer()
    }));
    return new Response(new Blob(blocks).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
  };
  const data=Promise.all([read('34',sex==='mujer'?6:7),read('36',4)]);
  anatomyCache={sex,data};data.catch(()=>{if(anatomyCache?.data===data)anatomyCache=null});
  return data
}
window.repsAnatomy=sex=>QF.open&&sex===(QF.a.pers==='mujer'?'mujer':'hombre')?quizAnatomy(sex):null;
function qzDraw(){
  if(QF.stage==="name")return qzShell(`<p class="qz-sec">Tu rutina</p><h1>¿Cómo te llamas?</h1><p class="qz-help">Así te vamos a saludar en la app.</p>
      <input class="inp" id="qz-name" autocomplete="name" autocapitalize="words" value="${esc(QF.name)}" placeholder="Tu nombre">`,
    `<button class="go" id="qz-ok" ${QF.name.trim()?"":"disabled"}>Aceptar</button>`);
  if(QF.stage==="s")return qzSum();
  if(QF.stage==="e")return qzEdit();
  const L=qVis();QF.i=Math.max(0,Math.min(QF.i,L.length-1));const q=L[QF.i],a=QF.a;
  if(a.pers&&canWarm()&&typeof DecompressionStream==='function'&&L.slice(QF.i+1,QF.i+4).some(v=>['prio','zonas'].includes(v.id))){
    const sex=a.pers;try{idleReps(()=>{if(canWarm()&&QF.open&&QF.a.pers===sex)window.repsAnatomy(sex)?.catch(()=>{})})}catch(e){console.warn("Quiz precarga",e)}
  }
  const hh=q.hf?q.hf(a):q.h;
  let h=`<p class="qz-sec">${q.sec}</p><h1>${q.t}</h1>${hh?`<p class="qz-help">${hh}</p>`:""}`;
  if(q.levels)h+=PERFIL.zonas(a).map(z=>`<div class="qz-zone"><h3>${PERFIL.ZN[z]}</h3><div class="qz-opts sev">${PERFIL.LVL.map((l,k)=>qzOpt(l[0],l[1],l[2],(a.nivel||{})[z]===l[0],0,k,`data-qz="${z}"`)).join("")}</div></div>`).join("");
  else if(q.perZone)h+=q.zf(a).map(z=>{const cur=(a[q.id]||{})[z];return `<div class="qz-zone"><h3>${PERFIL.ZN[z]}</h3><div class="qz-opts${q.g?" g2":""}">${q.zo(z).map((o,k)=>qzOpt(o[0],o[1],o[2],q.multi?(cur||[]).includes(o[0]):cur===o[0],q.multi,k,`data-qz="${z}"`)).join("")}</div></div>`}).join("");
  else if(QUI[q.id])h+=QUI[q.id](q,a);
  else h+=`<div class="qz-opts${q.g?" g2":""}">${q.o.filter(o=>!q.ofilter||q.ofilter(a,o)).map((o,k)=>qzOpt(o[0],o[1],q.hideSub?"":o[2],q.multi?(a[q.id]||[]).includes(o[0]):a[q.id]===o[0],q.multi,k)).join("")}</div>`;
  const last=QF.i===L.length-1;
  qzShell(h,`<button class="go" id="qz-ok" ${qDone(q)?"":"disabled"}>${last?"Ver resumen":"Siguiente"}</button>${QF.mode==="cliente"&&QF.i===0&&!QF.fromEdit?`<button class="qz-skip" id="qz-later">Ahora no</button>`:""}`);
  if(q.id==="edad")wheelInit()}
function qzPick(btn){
  const q=qVis()[QF.i],v=btn.dataset.qv,a=QF.a;if(!q)return;
  const tog=(arr,max)=>{let s=new Set(arr||[]);if(v===q.none)s=new Set(s.has(v)?[]:[v]);else{s.delete(q.none);s.has(v)?s.delete(v):s.add(v);if(max&&s.size>max)s.delete([...s][0])}return[...s]};
  const zk=btn.dataset.qz;
  if(q.levels)a.nivel={...(a.nivel||{}),[zk]:v};
  else if(q.perZone)a[q.id]={...(a[q.id]||{}),[zk]:q.multi?tog((a[q.id]||{})[zk]):v};
  else if(q.multi){a[q.id]=tog(a[q.id],q.max);
    if(q.id==="zonas")for(const k of ["nivel","lado","mov"])if(a[k])for(const z in a[k])if(!a.zonas.includes(z))delete a[k][z]}
  else a[q.id]=v;
  if(q.id==="exp"&&+v<=1&&+a.dias>4){delete a.dias;delete a.diasSem}
  if(q.id==="dias")a.diasSem=SDAYS[PERFIL.diasOk(a)].slice();   // v159: principiante hasta 4 días
  /* v158: si cambia el nivel a "diagnosticada", ya no aplica "qué movimiento duele" para esa zona */
  if(q.levels&&v==="diag"&&a.mov)delete a.mov[zk];
  /* sin pasar sola a la siguiente: solo se marca la opción y se activa "Aceptar" */
  const box=btn.closest(".qz-opts");
  const sel=q.perZone&&q.multi?(a[q.id][zk]||[]):a[q.id];
  if(q.multi)box.querySelectorAll(".qo").forEach(b=>b.setAttribute("aria-pressed",String(sel.includes(b.dataset.qv))));
  else box.querySelectorAll(".qo").forEach(b=>b.setAttribute("aria-pressed",String(b===btn)));
  const ok=$("#qz-ok");if(ok){const was=ok.disabled;ok.disabled=!qDone(q);if(was&&!ok.disabled){ok.classList.remove("ready");ok.classList.add("ready")}}
  if(QREDRAW.has(q.id))qzRedraw()}
function qzNext(){
  if(Date.now()<qzNavUntil)return;
  if(QF.stage==="name"){const n=($("#qz-name")?.value||"").trim();if(!n)return;qzNavUntil=Date.now()+240;QF.name=n;QF.stage="q";QF.i=0;QF.dir=1;return qzDraw()}
  const L=qVis(),q=L[QF.i];if(!q||!qDone(q)){toast("Selecciona una respuesta para continuar");return}qzNavUntil=Date.now()+240;QF.dir=1;
  if(QF.fromEdit){const k=L.findIndex((x,j)=>j>QF.i&&!qDone(x));if(k<0){QF.fromEdit=false;QF.stage="s";return qzDraw()}QF.i=k;return qzDraw()}
  if(QF.i<L.length-1){QF.i++;return qzDraw()}
  QF.stage="s";qzDraw()}
function qzBack(){if(Date.now()<qzNavUntil)return;qzNavUntil=Date.now()+240;QF.dir=-1;
  if(QF.stage==="e"){QF.stage="s";return qzDraw()}
  if(QF.stage==="s"){QF.stage="q";QF.i=qVis().length-1;return qzDraw()}
  if(QF.stage==="name"){if(QF.demo)return qzClose();anatomyCache=null;QF.open=false;return newUser()}
  if(QF.fromEdit){QF.fromEdit=false;QF.stage="e";return qzDraw()}
  if(QF.i>0){QF.i--;return qzDraw()}
  if(QF.mode==="solo"&&!QF.existing){QF.stage="name";return qzDraw()}
  if(QF.mode==="solo"&&QF.existing)return qzClose()}
function qzPlan(a){
  /* v159: sale de PERFIL.formato, igual que el armado de la rutina */
  const d=PERFIL.diasOk(a),casa=a.lugar==="casa",eq=a.equipo||[],soloCuerpo=a.lugar!=="gym"&&(!eq.length||eq.includes("nada")),F=PERFIL.formato(a);
  const split=a.dur==="20"?"Cuerpo completo cada día":d<=3?"Cuerpo completo":d===4?"Torso / pierna":"Empuje / jalón / pierna";
  let equipo=a.lugar==="gym"?"Máquinas, poleas y peso libre":soloCuerpo?"Peso corporal":eq.map(x=>PERFIL.lab("equipo",x).toLowerCase()).join(", ");
  if(a.lugar==="ambos")equipo="Gym y en casa: "+equipo;
  return{split,equipo,dias:d,formato:F.txt,intens:F.intens,series:String(F.sets),reps:PERFIL.reps(a),lugar:a.lugar==="gym"?"Gym":casa?"Casa":"Gym y casa",
    descanso:F.ss?`${F.rest} s entre biseries`:F.rest===F.restIso?`${F.rest} s`:`${F.rest} s básicos · ${F.restIso} s aislamiento`,soloCuerpo}}
function qzSum(){
  const a=QF.a,p=qzPlan(a),risk=PERFIL.riesgo(a),cu=PERFIL.cuidados(a),solo=QF.mode==="solo";
  let h=`<div class="qz-hero"><small>${solo?"Tu perfil":"Tu perfil para "+esc(ME.trainer||"tu entrenador")}</small><h2>${esc(PERFIL.lab("obj",a.obj))}</h2><p>${esc(PERFIL.desc(a,QF.name.split(" ")[0]))}</p>
    <div class="qz-chips"><span>${p.dias} días</span><span>${esc(PERFIL.lab("dur",a.dur).split(" · ")[0])}</span><span>${p.lugar}</span>${a.abs!=="no"?"<span>Abdomen</span>":""}</div></div>`;
  const alto=PERFIL.riesgoAlto(a);
  if(risk.length)h+=`<div class="qz-alert"><b>Antes de empezar, consulta a tu médico</b>Marcaste: ${esc(risk.map(r=>PERFIL.lab("parq",r).toLowerCase()).join(", "))}. ${solo?(alto.length?"Con esto no armamos tu rutina sin el visto bueno de tu médico. Cuando lo tengas, arranca suave: 2 series, 12–15 reps, sin biseries y con descansos largos.":"Tu rutina arranca suave (2 series, 12–15 reps, sin biseries) hasta que un médico te dé el visto bueno."):"Tu entrenador lo va a ver antes de subirte la intensidad."}</div>`;
  if(solo&&alto.length)h+=`<label class="qz-med"><input type="checkbox" id="qz-med"${QF.med?" checked":""}><span>Ya hablé con mi médico y me dio el visto bueno para entrenar</span></label>`;
  if(+a.exp<=1&&+a.dias>4)h+=`<div class="qz-tip"><b>Empiezas con ${p.dias} días.</b> Al principio rinde más descansar bien; cuando lleves unos meses puedes subir a ${a.dias}.</div>`;
  if(solo&&p.soloCuerpo&&+a.exp>=2)h+=`<div class="qz-tip"><b>Con tu experiencia, el peso corporal se queda corto pronto.</b> Unas ligas o una barra de dominadas te dejan seguir subiendo. Mientras, haz las repeticiones más lentas y con pausa abajo.</div>`;
  let k=1;
  if(solo)h+=`<div class="qz-card" style="--k:${k++}"><h3>Tu plan</h3>
    <div class="qz-row"><span>División</span><span>${p.split}</span></div>
    <div class="qz-row"><span>Equipo</span><span>${esc(p.equipo)}</span></div>
    <div class="qz-row"><span>Cada sesión</span><span>${esc(p.formato)}</span></div>
    <div class="qz-row"><span>Series</span><span>${p.series} por ejercicio</span></div>
    <div class="qz-row"><span>Descanso</span><span>${esc(p.descanso)}</span></div>
    <div class="qz-row"><span>Intensidad</span><span>${esc(p.intens)}</span></div>
    <div class="qz-row"><span>Repeticiones al inicio</span><span>${p.reps}</span></div>
    ${(a.prio||[]).filter(x=>x!=="ning").length?`<div class="qz-row"><span>Más trabajo en</span><span>${esc(a.prio.filter(x=>x!=="ning").map((x,i)=>i?PERFIL.lab("prio",x).toLowerCase():PERFIL.lab("prio",x)).join(" y "))}</span></div>`:""}
    ${PERFIL.cardioPlan(a)?`<div class="qz-row"><span>Cardio al final</span><span>${PERFIL.cardioPlan(a).min} min${PERFIL.cardioPlan(a).machine?" · "+esc(PERFIL.cardioPlan(a).machine):""}${PERFIL.cardioPlan(a).alterno?" · días alternos":""}</span></div>`:""}
    <div class="qz-row"><span>Personaje 3D</span><span>${a.pers==="mujer"?"Mujer":"Hombre"}</span></div></div>`;
  if(cu.length)h+=`<div class="qz-card" style="--k:${k++}"><h3>Cuidados por lesión</h3>${cu.map(c=>`<div class="qz-inj"><b>${esc(c.zona)}<em>${esc(c.nivel)}</em></b><p>${esc(c.txt)}</p></div>`).join("")}</div>`;
  h+=`<p class="qz-note">${solo?(QF.existing&&Object.keys(CLIENT?.routine||{}).length?"Al aceptar se arma tu rutina de nuevo con estas respuestas (reemplaza la actual).":"Al aceptar se arma tu rutina con estas respuestas."):`${esc(ME.trainer||"Tu entrenador")} verá este resumen para ajustar tu rutina.`}</p>`;
  qzShell(h,`<div class="row2"><button class="qz-ghost" id="qz-no">Rechazar</button><button class="go" id="qz-yes"${solo&&alto.length&&!QF.med?" disabled":""}>Aceptar</button></div>`,{count:"Resumen"})}
function qzEdit(){
  const L=qVis(),a=QF.a;
  const val=q=>q.perZone?q.zf(a).map(z=>{const v=(a[q.id]||{})[z],o=q.zo(z);const t=x=>(o.find(y=>y[0]===x)||[])[1]||"";return PERFIL.ZN[z]+": "+(Array.isArray(v)?v.map(t).join(", "):t(v)).toLowerCase()}).join(" · "):q.levels?PERFIL.zonas(a).map(z=>PERFIL.ZN[z]+": "+((PERFIL.LVL.find(l=>l[0]===(a.nivel||{})[z])||[])[1]||"").toLowerCase()).join(" · "):q.multi?(a[q.id]||[]).map(x=>PERFIL.lab(q.id,x)).join(", "):q.id==="edad"&&a.edadN?a.edadN+" años":PERFIL.lab(q.id,a[q.id]);
  const nm=QF.mode==="solo"&&!QF.existing?`<button class="qo" data-qe="name" style="--k:0"><span><b>¿Cómo te llamas?</b><small>${esc(QF.name)}</small></span></button>`:"";
  qzShell(`<p class="qz-sec">Rechazaste el resumen</p><h1>¿Qué quieres cambiar?</h1><p class="qz-help">Toca una respuesta para corregirla.</p>
    <div class="qz-opts qz-edit">${nm}${L.map((q,k)=>`<button class="qo" data-qe="${k}" style="--k:${k+1}"><span><b>${q.t}</b><small>${esc(val(q))}</small></span></button>`).join("")}</div>`,
    `<button class="go" id="qz-sum">Ver resumen otra vez</button>`,{count:"Cambiar"})}
function qzThanks(t,sub){QF.stage="done";
  qzShell(`<div class="qz-done"><div class="ring"><svg width="44" height="44" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></div><h1>${t}</h1><p class="qz-help">${sub}</p></div>`,"",{count:"Listo"})}
function perfilData(){const a=QF.a;return{v:PERFIL.V,a:structuredClone(a),desc:PERFIL.desc(a),name:QF.name||CLIENT?.name||"",mode:QF.mode,at:Date.now()}}
async function qzAccept(){
  const b=$("#qz-yes");if(b){b.disabled=true;b.textContent="Guardando…"}
  if(QF.mode==="cliente"){const data=perfilData();PERF.doc=data;await savePerfil(CID,data);
    const rk=PERFIL.riesgo(QF.a),zs=PERFIL.zonas(QF.a);
    if(rk.length||zs.length)notifyTrainer(`${QF.name||ME.name||"Tu cliente"}: revisa su perfil`,[rk.length?"Salud: "+rk.map(r=>PERFIL.lab("parq",r).toLowerCase()).join(", "):"",zs.length?"Molestias: "+zs.map(z=>PERFIL.ZN[z].toLowerCase()).join(", "):""].filter(Boolean).join(" · "),"entrenador/");
    qzThanks("¡Gracias!",`${esc(ME.trainer||"Tu entrenador")} ya tiene tu perfil.`);setTimeout(qzClose,1600);return}
  if(QF.demo)return buildDemo();
  return buildSolo()}
/* ===== v164: cliente de ejemplo (Más → Cliente de ejemplo). El coach contesta el cuestionario como si fuera alguien nuevo
   y Reps arma la semana igual que para quien entrena solo, en un cliente "demo-casa" con su código, para abrirlo
   en otro teléfono o en una ventana de incógnito. Se puede rehacer cuantas veces quieras: siempre es el mismo cliente y el mismo código. */
async function buildDemo(){
  const a=QF.a,id="demo-casa";qzThanks("Armando la semana de ejemplo…","Un momento.");
  try{const prev=await FB.db.doc("clients/"+id).get().catch(()=>null),code=prev?.code||newCodeC();
    const goal={musculo:"Ganar músculo",grasa:"Bajar grasa",fuerza:"Ganar fuerza",salud:"Salud y condición",volver:"Volver a entrenar"}[a.obj]||"",perfil=perfilData();
    await casaCat();const week=makeWeek(await libOnce(),a);
    await FB.db.doc("clients/"+id).set({name:(QF.name||"").trim()||"Ejemplo casa",goal,note:"",anim:a.pers||"hombre",age:PERFIL.edadNum(a),code,routine:week,
      createdAt:prev?.createdAt||Date.now(),progMode:"auto",quiz:a,perfil,demo:true},{confirm:true});
    await FB.db.doc("codes/"+code).set({clientId:id,at:Date.now()},{confirm:true});
    await savePerfil(id,perfil);
    const url=new URL("../cliente/?id="+encodeURIComponent(id),location.href).href,dias=Object.keys(week).length;
    QF.stage="done";
    qzShell(`<p class="qz-sec">Cliente de ejemplo</p><h1>Listo para probar</h1><p class="qz-help">${dias} días por semana${a.lugar==="casa"?" en casa":""}. Ábrelo en otro teléfono o en una ventana de incógnito y entra con este código:</p>
      <div class="card" style="padding:16px;text-align:center;font-size:30px;font-weight:800;letter-spacing:.18em">${esc(code)}</div>
      <p class="qz-help" style="word-break:break-all">${esc(url)}</p>`,
      `<button class="go" id="demo-copy">Copiar link y código</button><button class="btn ghost" id="demo-close" style="align-self:center">Cerrar</button>`,{count:"Listo"});
    $("#demo-copy").onclick=async()=>{try{await navigator.clipboard.writeText(url+"\nCódigo: "+code);toast("Copiado")}catch(e){toast("Mantén presionado el link para copiarlo")}};
    $("#demo-close").onclick=()=>qzClose()}
  catch(e){QF.stage="s";qzShell(`<p class="qz-sec">Cliente de ejemplo</p><h1>No se pudo crear</h1><p class="qz-help">Revisa tu internet e intenta otra vez.<br><small>${esc(e?.code||e?.message||"")}</small></p>`,`<button class="go" id="qz-yes">Reintentar</button>`,{count:"Error"})}}
document.addEventListener("click",e=>{
  if(!QF.open)return;
  if(Date.now()<qzNavUntil)return;
  if(e.target.closest("#qAtlasToggle"))return qzSwitchAtlas();
  const bz=e.target.closest("[data-bz]");if(bz)return bzTap(bz.dataset.bz);
  const bm=e.target.closest("[data-bm]");if(bm)return bmTap(bm.dataset.bm);
  const wd=e.target.closest("[data-wd]");if(wd)return wdTap(wd.dataset.wd);
  if(e.target.closest("#bz-yes")){QF.injuryAtlas=true;if((QF.a.zonas||[]).includes("ning"))QF.a.zonas=[];return qzRedraw()}
  if(e.target.closest("#bz-none")){const a=QF.a;QF.injuryAtlas=false;a.zonas=["ning"];a.lado={};a.nivel={};a.mov={};a.cond=[];return qzRedraw()}
  if(e.target.closest("#bm-all")){const a=QF.a;a.prio=["ning"];return atlasRefresh()}
  const o=e.target.closest(".qo[data-qv]");if(o)return qzPick(o);
  const ed=e.target.closest("[data-qe]");if(ed){QF.dir=1;if(ed.dataset.qe==="name"){QF.stage="name";return qzDraw()}QF.stage="q";QF.i=+ed.dataset.qe;QF.fromEdit=true;return qzDraw()}
  if(e.target.closest("#qz-ok"))return;
  if(e.target.closest("#qz-b"))return qzBack();
  if(e.target.closest("#qz-no")){QF.dir=1;QF.stage="e";return qzDraw()}
  if(e.target.closest("#qz-sum")){QF.dir=-1;QF.stage="s";return qzDraw()}
  if(e.target.closest("#qz-yes"))return qzAccept();
  if(e.target.id==="qz-med"){QF.med=e.target.checked;const y=$("#qz-yes");if(y)y.disabled=!QF.med;return}
  if(e.target.closest("#qz-later")){try{sessionStorage.setItem("reps-perfil-later","1")}catch(x){}return qzClose()}});
document.addEventListener("input",e=>{if(e.target.id==="qz-name"){QF.name=e.target.value;const ok=$("#qz-ok");if(ok)ok.disabled=!e.target.value.trim()}});
document.addEventListener("keydown",e=>{if(e.key==="Enter"&&e.target.id==="qz-name")qzNext()});
/* v173: el armado de la semana (SPLITS, casa, biseries y makeWeek) vive en ../shared/armar.js */
const {makeWeek,casaCat,SDAYS}=window.ARMAR;
function libOnce(){return new Promise(r=>{let un=null,done=false;const fin=v=>{if(done)return;done=true;try{un&&un()}catch(e){}r(v)};
  un=FB.db.collection("library").onSnapshot(sn=>{const o={};sn.docs.forEach(d=>o[d.id]={id:d.id,...d.data()});if(Object.keys(o).length)fin(o)},()=>fin({}));setTimeout(()=>fin({}),12000)})}
async function buildSolo(){
  const a=QF.a,existing=QF.existing;qzThanks("Armando tu semana…","Un momento.");
  const u=FB.auth.user;if(!u||u.isAnonymous){anatomyCache=null;QF.open=false;return newUser()}
  const id="s_"+u.uid,goal={musculo:"Ganar músculo",grasa:"Bajar grasa",fuerza:"Ganar fuerza",salud:"Salud y condición",volver:"Volver a entrenar"}[a.obj]||"";
  const perfil=perfilData();
  try{
    if(!existing){const code=newCodeC();
      await FB.db.doc("clients/"+id).set({name:QF.name,goal,note:"",anim:a.pers||"hombre",age:PERFIL.edadNum(a),code,routine:{},createdAt:Date.now(),self:u.uid,solo:true,quiz:a,perfil,email:u.email||""},{confirm:true});
      await FB.db.doc("links/"+u.uid).set({clientId:id,code,at:Date.now()},{confirm:true})}
    await casaCat();const week=makeWeek(await libOnce(),a);
    await FB.db.doc("clients/"+id).update({routine:week,goal,anim:a.pers||"hombre",age:PERFIL.edadNum(a),quiz:a,perfil},{confirm:true});
    savePerfil(id,perfil);
    setIntent("");try{localStorage.setItem("mi-entreno",JSON.stringify({clientId:id}))}catch(e){}
    if(existing){PERF.doc=perfil;qzThanks("Tu rutina está lista",`${Object.keys(week).length} días por semana. Empieza desde Hoy.`);setTimeout(qzClose,1600);return}
    location.replace(location.pathname+"?id="+encodeURIComponent(id))}
  catch(e){QF.stage="s";qzShell(`<p class="qz-sec">Tu rutina</p><h1>No se pudo crear</h1><p class="qz-help">Revisa tu internet e intenta otra vez.<br><small>${esc(e?.code||e?.message||"")}</small></p>`,`<button class="go" id="qz-yes">Reintentar</button>`,{count:"Error"})}}