function cliState(c){const today=iso(TODAY),r=effRoutineC(c),tk=dayKeyOf(TODAY),lv=LV[c.id];
  const days=DAYS.filter(([k])=>(r[k]?.exercises||[]).length).map(([k],i)=>{const di=DAYS.findIndex(x=>x[0]===k),d=new Date(monday);d.setDate(monday.getDate()+di);const date=iso(d);
    return{k,date,done:(SW[date]||[]).some(x=>x.clientId===c.id),past:date<=today}});
  const doneToday=(SW[today]||[]).find(x=>x.clientId===c.id),dayT=r[tk]?.title||"";
  let st,cls,sub;
  if(lv){const tot=(lv.exercises||[]).reduce((a,e)=>a+(parseInt(e.sets,10)||0),0),dn=Object.keys(lv.res||lv.results||{}).length;st="● En vivo";cls="ok";sub=`${lv.title||dayT||"Entrenando"} · ${dn}/${tot||"?"}`}
  else if(doneToday){st="✓ Hoy";cls="ok";sub=doneToday.title||dayT||"Terminó"}
  else if((r[tk]?.exercises||[]).length){st="Pendiente";cls="warn";sub=`${r[cliSwap(c,r,tk,today)]?.title||dayT||"Rutina"} · hoy`}
  else{st=days.length?"Descansa":"Sin rutina";cls="";sub=days.length?`${days.length} día${days.length===1?"":"s"}/semana`:"Ármale su semana"}
  const rank=c.self?0:lv?1:cls==="warn"?2:doneToday?3:4;
  const ask=c.progMode==="aprobar"?Object.values(SW).flat().filter(x=>x.clientId===c.id).reduce((a,x)=>a+new Set((x.prog||[]).filter(g=>g.ask&&!x.progDone?.[exKey(g.ex)]).map(g=>exKey(g.ex))).size,0):0;
  return{st,cls,sub,days,rank,ask,today:!!(r[tk]?.exercises||[]).length}}
function viewClientsC(){const list=Object.values(CL).map(c=>({c,x:cliState(c)})).sort((a,b)=>a.x.rank-b.x.rank||(a.c.name||"").localeCompare(b.c.name||""));
  const hoy=list.filter(o=>o.x.today&&!o.c.self).length,plan=list.reduce((a,o)=>a+o.x.days.length,0),done=list.reduce((a,o)=>a+o.x.days.filter(d=>d.done).length,0);
  const tile=({c,x})=>`<button class="ctile${c.self?" me":""}" ${c.self?'data-tab="hoy"':`data-cli="${esc(c.id)}"`}>
    <span class="ct-top"><b>${c.self?"Tú":esc((c.name||"Cliente").split(" ")[0])}</b><em class="${c.self?"acc":x.cls}">${c.self?"Mi entreno":x.st}</em></span>
    <span class="ct-sub">${esc(x.sub)}</span>${x.ask?`<span class="ct-ask">↑ ${x.ask} por aprobar</span>`:""}
    <span class="ct-bars">${x.days.map(d=>`<i class="${d.done?"d":d.past?"p":""}"></i>`).join("")||"<i></i>"}</span></button>`;
  return `<div class="ctop"><h1>Clientes</h1><span>${hoy} entrenan hoy · ${done}/${plan}</span></div>
    ${Object.keys(CL).length?"":`<div class="preview" style="margin:20px 0">Cargando tus clientes…</div>`}
    <div class="cgrid">${list.map(tile).join("")}<button class="ctile add" id="c-new">+ Nuevo cliente</button></div>`}
/* v147: Reps Coach · cuando ya hiciste tu entreno de hoy (o hoy descansas), Hoy se vuelve el resumen de tus clientes:
   quién viene, qué le toca, quién ya entrenó, quién va atrasado y quién viene mañana. */
function cliSwap(c,r,dk,date){const m=iso(monday);if(date<m||date>addISO(m,6))return dk;
  const done=new Set(Object.entries(SW).filter(([d])=>d!==date).flatMap(([,a])=>a||[]).filter(x=>x.clientId===c.id&&x.day).map(x=>x.day));
  if(!done.has(dk))return dk;return DAYS.map(x=>x[0]).find(k=>(r[k]?.exercises||[]).length&&!done.has(k))||dk}
function exPrev(d){const ex=(d?.exercises||[]).filter(e=>e?.name);if(!ex.length)return"";return ex.slice(0,3).map(e=>e.name.replace(/ (en|con|sentado|de pie) .*/i,"")).join(" · ")+(ex.length>3?` +${ex.length-3}`:"")}
function minOf(d){return Math.round((d?.exercises||[]).reduce((a,e)=>a+(parseInt(e.sets,10)||0)*(0.75+(parseInt(e.rest,10)||0)/60),0)+5)}
function viewCoachHoy(){const today=iso(TODAY),tk=dayKeyOf(TODAY),tm=new Date(TODAY);tm.setDate(TODAY.getDate()+1);const tmk=dayKeyOf(tm),tmd=iso(tm);
  const me=SESSIONS.find(x=>x.date===today),fn=c=>esc((c.name||"Cliente").split(" ")[0]);
  const all=Object.values(CL).filter(c=>!c.self).map(c=>{const r=effRoutineC(c),x=cliState(c),k=cliSwap(c,r,tk,today),d=r[k];
    const dn=(SW[today]||[]).find(s=>s.clientId===c.id),lv=LV[c.id];
    const past=x.days.filter(z=>z.date<today).length,before=new Set(Object.keys(SW).filter(z=>z>=iso(monday)&&z<today&&(SW[z]||[]).some(s=>s.clientId===c.id))).size;
    const tmr=tmd<=addISO(iso(monday),6)?r[cliSwap(c,r,tmk,tmd)]:(c.routine||{})[tmk];
    return{c,r,x,k,d,dn,lv,owe:Math.max(0,past-before),tmr,toca:!!(d?.exercises||[]).length}}).sort((a,b)=>(a.c.name||"").localeCompare(b.c.name||""));
  const live=all.filter(o=>o.lv),done=all.filter(o=>o.dn&&!o.lv),toca=all.filter(o=>o.toca&&!o.dn&&!o.lv),late=all.filter(o=>!o.toca&&!o.dn&&!o.lv&&o.owe),tmr=all.filter(o=>(o.tmr?.exercises||[]).length);
  const tot=live.length+done.length+toca.length,pct=tot?Math.round(done.length/tot*100):0;
  const row=(o,title,sub,chip,cls)=>`<button class="drow" data-cli="${esc(o.c.id)}"><span class="dav">${esc((o.c.name||"?")[0])}</span><span class="grow"><b>${fn(o.c)}${title?` <em>· ${esc(title)}</em>`:""}</b><small>${sub}</small></span><span class="dchip ${cls||""}">${chip}</span></button>`;
  const sec=(t,n,body)=>`<div class="dsec"><div class="eyebrow">${t}</div><span class="muted" style="font-size:13px">${n}</span></div><div class="drows">${body}</div>`;
  let h=`<div class="top"><div><div class="eyebrow">${esc(TODAY.toLocaleDateString("es-MX",{weekday:"long",day:"numeric",month:"long"}))}</div><h1>Hola, ${esc(ME.name)}</h1></div>
    <button class="avatar" id="profile" aria-label="Mi perfil">${esc(ME.name[0]||"")}</button></div>`;
  h+=`<div class="card dme">${me?`<span class="dok">✓</span><span class="grow"><b>Ya hiciste tu entreno</b><small>${esc(me.title||"Rutina")}${me.minutes?` · ${me.minutes} min`:""}${me.sets?` · ${me.sets} series`:""}</small></span><button class="btn ghost" data-tab="semana">Mi semana</button>`
    :`<span class="grow"><b>Hoy descansas</b><small>No tienes rutina hoy</small></span>${Object.keys(WEEK).length?`<button class="btn ghost" id="pick-day">Entrenar</button>`:""}`}</div>`;
  if(!Object.keys(CL).length)return h+`<div class="preview" style="margin:20px 0">Cargando tus clientes…</div>`;
  h+=`<div class="card dsum"><div class="dnums"><div><b>${tot}</b><small>entrenan hoy</small></div><div><b class="ok">${done.length}</b><small>ya vinieron</small></div><div><b class="acc">${live.length}</b><small>en vivo</small></div><div><b class="warn">${toca.length}</b><small>faltan</small></div></div><div class="mbar"><i style="width:${pct}%;animation:none"></i></div></div>`;
  if(live.length)h+=sec("Entrenando ahora",live.length,live.map(o=>{const L=o.lv,t=(L.exercises||[]).reduce((a,e)=>a+(parseInt(e.sets,10)||0),0),n=Object.keys(L.res||L.results||{}).length,cur=(L.exercises||[])[L.plan?.[L.k||0]?.ei]?.name||"";
    return row(o,L.title||o.d?.title||"",cur?`Va en: ${esc(cur)}`:"Empezando",`● ${n}/${t||"?"}`,"ok")}).join(""));
  if(toca.length)h+=sec("Les toca hoy",toca.length,toca.map(o=>row(o,(o.d.title||"Rutina")+(o.k!==tk?" (cambiada)":""),`${esc(exPrev(o.d))} · ~${minOf(o.d)} min`,o.owe?`Debe ${o.owe}`:"Pendiente","warn")).join(""));
  if(done.length)h+=sec("Ya entrenaron",done.length,done.map(o=>{const s=o.dn;return row(o,s.title||"",`${s.minutes?s.minutes+" min · ":""}${s.sets||0} series${s.energyStart&&ENERGY[s.energyStart]?` · energía ${ENERGY[s.energyStart].t.toLowerCase()}`:""}${s.notes?` · “${esc(String(s.notes).slice(0,60))}”`:""}`,o.x.ask?`↑ ${o.x.ask} por aprobar`:"✓",o.x.ask?"acc":"ok")}).join(""));
  if(late.length)h+=sec("Atrasados esta semana",late.length,late.map(o=>row(o,"",`Hoy descansa · lleva ${o.x.days.filter(z=>z.done).length} de ${o.x.days.length} esta semana`,`Debe ${o.owe}`,"warn")).join(""));
  if(!tot&&!late.length)h+=`<div class="card" style="padding:16px;margin-top:14px;text-align:center" ><b>Hoy nadie tiene rutina</b><div class="muted" style="font-size:13px">Día tranquilo en el gym.</div></div>`;
  if(tmr.length)h+=sec("Mañana",tmr.length,tmr.map(o=>row(o,o.tmr.title||"Rutina",`${esc(exPrev(o.tmr))} · ~${minOf(o.tmr)} min`,"","")).join(""));
  return h}
function coachLiveCard(){if(!COACH)return"";const ids=Object.keys(LV).filter(id=>!CL[id]?.self);if(!ids.length)return"";
  const det=ids.slice(0,2).map(id=>{const lv=LV[id],tot=(lv.exercises||[]).reduce((a,e)=>a+(parseInt(e.sets,10)||0),0),dn=Object.keys(lv.res||lv.results||{}).length;return `${esc((CL[id]?.name||lv.clientName||"Cliente").split(" ")[0])} · ${dn}/${tot}`}).join(" · ");
  return `<button class="card livec" data-tab="vivo"><i></i><span class="grow"><b>${ids.length} cliente${ids.length===1?"":"s"} entrenando ahora</b><small>${det}</small></span><span class="lv">Ver</span></button>`}
function viewMas(){const it=(attr,ic,t,s)=>`<button class="mrow" ${attr}><span class="mic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ic}</svg></span><span class="grow"><b>${t}</b><small>${s}</small></span><span class="mch">›</span></button>`;
  return `<div class="ctop"><h1>Más</h1></div><div class="eyebrow" style="margin:6px 0 8px">Tu entreno</div><div class="card mlist">
    ${it('data-tab="semana"','<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',"Semana","Tu rutina de la semana")}
    ${it('data-tab="progreso"','<path d="M3 20h18M5 16l4-5 4 3 6-8"/>',"Mi progreso","Tus pesos y récords")}</div>
    <div class="eyebrow" style="margin:18px 0 8px">Coach</div><div class="card mlist">
    ${it('id="coach-method"','<path d="M3 6h5m4 0h9M3 12h11m4 0h3M3 18h3m4 0h11"/><circle cx="10" cy="6" r="2"/><circle cx="16" cy="12" r="2"/><circle cx="8" cy="18" r="2"/>',"Mi metodología","Define cómo programas y evalúas el progreso")}
    ${it('data-cgo="plantillas"','<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/>',"Rutinas","Plantillas para armar semanas")}
    ${it('data-cgo="biblioteca"','<path d="M2 12h3M19 12h3M5 8v8M19 8v8M8 6v12M16 6v12M8 12h8"/>',"Biblioteca","Ejercicios, fotos y 3D")}
    ${it('data-cgo="progreso"','<path d="M3 20h18M5 16l4-5 4 3 6-8"/>',"Progreso de clientes","Gráficas por cliente y ejercicio")}
    ${it('id="demo-new"','<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4.5-6 8-6s7 2 8 6"/><path d="M19 3v6M16 6h6"/>',"Cliente de ejemplo","Contesta el cuestionario y prueba su rutina")}
    ${it('data-cgo="settings"','<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',"Ajustes del panel","Tu nombre, teléfono y avisos")}</div>
    ${WAIT.length?`<div class="eyebrow" style="margin:18px 0 8px">Coaches en espera · ${WAIT.length}</div><div class="card mlist">${WAIT.map(w=>`<a class="mrow" style="text-decoration:none;color:inherit" ${w.phone?`href="https://wa.me/${esc(String(w.phone).replace(/\D/g,""))}" target="_blank"`:w.email?`href="mailto:${esc(w.email)}"`:""}><span class="grow"><b>${esc(w.name||"Coach")}</b><small>${esc([w.clients?w.clients+" clientes":"",w.phone||w.email||""].filter(Boolean).join(" · "))}</small></span>${w.phone||w.email?'<span class="mch">›</span>':""}</a>`).join("")}</div>`:""}
    <div class="card mlist" style="margin-top:18px">${it('id="profile"','<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4.5-6 8-6s7 2 8 6"/>',"Perfil y avisos","Tema, letra grande y cerrar sesión")}</div>`}
// El cuestionario se abre únicamente desde Más y se conserva por cuenta en este dispositivo.
document.addEventListener('click',event=>{
  if(!event.target.closest('#coach-method')||!COACH||S.tab!=='mas'||document.getElementById('methodDialog'))return;
  const owner=FB.auth.user?.uid;
  if(!owner)return;
  const dialog=document.createElement('dialog');
  dialog.id='methodDialog';
  dialog.style.cssText='position:fixed;inset:0;margin:0;padding:0;border:0;width:100%;height:100%;max-width:none;max-height:none;background:#101012;color:white;overflow:hidden';
  dialog.innerHTML='<button class="btn" style="margin:50px 18px" type="button">Volver a Más</button><iframe title="Mi metodología" hidden style="border:0;width:100%;height:100%"></iframe>';
  const frame=dialog.querySelector('iframe');
  function close(){dialog.close()}
  dialog.querySelector('button').onclick=close;
  frame.methodOwner=owner;
  frame.exitMethod=close;
  frame.onload=()=>{
    if(!COACH||FB.auth.user?.uid!==owner||!frame.contentWindow.methodReady){
      close();toast('No se pudo abrir tu metodología. Revisa la conexión e inténtalo de nuevo.');return
    }
    dialog.querySelector('button').hidden=true;
    frame.hidden=false;frame.focus()
  };
  const back=e=>{e.preventDefault();frame.contentWindow?.methodBack?frame.contentWindow.methodBack():close()};
  const pop=e=>{e.stopImmediatePropagation();armBack();back(e)};
  dialog.oncancel=back;
  window.addEventListener('popstate',pop,true);
  const oldBack=window.__appBack;
  window.__appBack=()=>back({preventDefault(){}});
  const oldOverflow=document.body.style.overflow;
  document.body.style.overflow='hidden';
  dialog.onclose=()=>{
    window.removeEventListener('popstate',pop,true);
    window.__appBack=oldBack;
    document.body.style.overflow=oldOverflow;
    dialog.remove();
    document.getElementById('coach-method')?.focus({preventScroll:true})
  };
  frame.src='./metodologia-v1?v=194';
  document.body.append(dialog);
  dialog.showModal()
});
