/* v173: armado de la semana desde el cuestionario, compartido por Reps (quien entrena solo y el cliente de ejemplo)
   y Reps Coach (botón "Armar semana con su cuestionario", que deja un borrador para que el coach lo edite).
   Necesita window.PERFIL (perfil.js). Exporta window.ARMAR. */
(function(){
const exKey=n=>String(n||"").trim().toLowerCase();
const DLET=[["lun","L"],["mar","M"],["mie","M"],["jue","J"],["vie","V"],["sab","S"],["dom","D"]];
function diasK(a,n){const ord=DLET.map(d=>d[0]),s=(a.diasSem||[]).filter(d=>ord.includes(d));return s.length===n?ord.filter(d=>s.includes(d)):SDAYS[n]}
/* Plantillas por número de días: cada día es una lista de patrones de movimiento (los mismos de la biblioteca).
   v156: el abdomen ya no va en la plantilla; se agrega según la respuesta de abdomen. */
const SPLITS={
  2:[["Cuerpo completo A",["sentadilla","empuje_h","remo","bisagra","hombro_lat","ext_codo"]],["Cuerpo completo B",["prensa|sentadilla","jalon_v","empuje_v","curl_fem","flex_codo","ext_cadera"]]],
  3:[["Cuerpo completo A",["sentadilla","empuje_h","remo","curl_fem","hombro_lat","flex_codo"]],["Cuerpo completo B",["bisagra","jalon_v","empuje_v","zancada","ext_codo","hombro_post"]],["Cuerpo completo C",["sentadilla","empuje_h","jalon_v","ext_cadera","flex_codo","pantorrilla"]]],
  4:[["Superior A",["empuje_h","remo","empuje_v","jalon_v","hombro_lat","ext_codo"]],["Inferior A",["sentadilla","curl_fem","zancada","ext_rodilla","pantorrilla","ext_cadera"]],["Superior B",["jalon_v","empuje_h","remo","hombro_post","flex_codo","apertura|hombro_lat"]],["Inferior B",["bisagra","sentadilla","ext_cadera","abd_cadera","pantorrilla","curl_fem"]]],
  5:[["Empuje",["empuje_h","empuje_v","apertura|empuje_h","hombro_lat","ext_codo","hombro_ant|ext_codo"]],["Jalón",["jalon_v","remo","remo","hombro_post","flex_codo","flex_codo"]],["Pierna A",["sentadilla","sentadilla","zancada","ext_rodilla","pantorrilla","abd_cadera"]],["Superior",["empuje_h","jalon_v","empuje_v","remo","hombro_lat","flex_codo"]],["Pierna B",["bisagra","ext_cadera","curl_fem","abd_cadera","zancada","pantorrilla"]]]};
SPLITS[6]=[SPLITS[5][0],SPLITS[5][1],SPLITS[5][2],["Empuje B",SPLITS[5][0][1]],["Jalón B",SPLITS[5][1][1]],SPLITS[5][4]];
const SDAYS={2:["lun","jue"],3:["lun","mie","vie"],4:["lun","mar","jue","vie"],5:["lun","mar","mie","jue","vie"],6:["lun","mar","mie","jue","vie","sab"]};
const ISOL=/hombro_lat|hombro_post|hombro_ant|ext_codo|flex_codo|pantorrilla|core|apertura|abd_cadera|ext_rodilla|curl_fem/;
/* En casa: qué se puede hacer con lo que hay */
const GYMW=/m[aá]quina|polea|prensa|smith|hack|jal[oó]n|nautilus|hammer|pec deck|paralelas|silla de capit|coaster|declinado|scott|predicador|grillete|tko|barra z|con barra|barra larga|barra fija|remo t\b|sentadilla libre/i;
const BODYW=/plancha|elevaci[oó]n de piernas (estiradas )?acostado|^sentadilla b[uú]lgara$|flexiones|peso corporal|^puente|^crunch/i;
function homeOK(L,eq){const n=L.name||"";if(/dominadas|colgado de barra/i.test(n))return eq.has("barra");if(GYMW.test(n))return false;if(/banda|liga/i.test(n))return eq.has("ligas");if(BODYW.test(n))return true;
  return /mancuerna/i.test(n)&&eq.has("manc")}   // en casa solo lo que dice claramente que es con mancuerna o sin equipo
/* Ejercicios de casa sin animación todavía, para cuando la biblioteca no tiene uno que se pueda hacer */
const HOMEFB={sentadilla:"Sentadilla con peso corporal",zancada:"Zancadas alternas sin peso",bisagra:"Peso muerto a una pierna sin peso",ext_cadera:"Puente de glúteo",curl_fem:"Curl femoral deslizando los pies (toalla)",
  pantorrilla:"Elevación de talones en escalón",empuje_h:"Flexiones (lagartijas)",empuje_v:"Flexiones pica",remo:"Superman con jalón de brazos",jalon_v:"Superman en Y",ext_codo:"Flexiones diamante",
  abd_cadera:"Abducción de cadera acostado de lado",hombro_post:"Superman en T",core_estab:"Plancha",core_flex:"Crunch abdominal"};
/* v163: en casa la rutina sale de la Biblioteca 3D según el material: mancuernas básicas, ligas cortas, ligas largas y tapete.
   Lagartijas en escalera (pared → sillón → rodillas → completa → con mochila) y pasos previos en sentadilla, búlgara y peso muerto. */
let CASA_CAT=null;
const CASA_EXTRA=new Set(["elevacion-lateral-mancuernas","peso-muerto-mancuernas","elevacion-frontal-mancuernas","sentadilla-goblet"]);
async function casaCat(){if(CASA_CAT)return CASA_CAT;try{const r=await fetch("../anim/catalogo.json",{cache:"no-cache"}),j=await r.json();CASA_CAT=(j.ejercicios||[]).filter(e=>/^Casa ·/.test(e.var||"")||CASA_EXTRA.has(e.id))}catch(e){CASA_CAT=[]}return CASA_CAT}
const LIGA_L=/^(curl-liga-larga|elevacion-lateral-liga|press-hombro-liga|pull-apart-liga|remo-liga-sentado)$/,LIGA_C=/^(caminata-lateral-liga|patada-gluteo-liga|puente-liga|almeja-liga)$/;
const PISO=/^lagartijas(-mochila)?$|lagartija-rodillas|lagartija-pike|plancha|crunch|puente|almeja|patada|piso|boca-abajo|toalla|remo-liga-sentado|abduccion-lado|curl-femoral/;
const LADDER={"lagartija-pared":1,"lagartija-sillon-manos":2,"lagartija-rodillas":3,"lagartijas":4,"lagartijas-mochila":5,"sentadilla-mochila":1,"sentadilla-mochila-espalda":2,
  "bulgara-sillon":1,"bulgara-sillon-mochila":2,"peso-muerto-pie-atras-mochila":1,"peso-muerto-pie-atras-mancuernas":1,"peso-muerto-una-pierna-mochila":2};
const casaNeed=id=>LIGA_L.test(id)?"ligasL":LIGA_C.test(id)?"ligasC":/mancuerna|goblet/.test(id)?"manc":"";
function casaList(eq){return(CASA_CAT||[]).map(e=>{const need=casaNeed(e.id);return{id:"casa_"+e.id,anim:e.id,name:e.nombre,pattern:e.lib?.pattern||"",img:"anim:"+e.id,casa:true,need,
  floor:PISO.test(e.id),lvl:LADDER[e.id]||0,band:need==="ligasL"?"larga":need==="ligasC"?"corta":"",notes:""}}).filter(x=>x.pattern&&(!x.need||eq.has(x.need)))}
/* v159: express — cuerpo completo cada día y solo básicos, en parejas pierna + empuje y bisagra/glúteo + jalón */
const XPRESS=[["Express A",["sentadilla","empuje_h|empuje_inc|fondos","bisagra|ext_cadera","jalon_v|remo"]],["Express B",["zancada|sentadilla","empuje_v|empuje_inc|empuje_h","ext_cadera|bisagra","remo|jalon_v"]]];
/* v159: relleno cuando las lesiones dejan un día con menos de 4 ejercicios (sin repetir patrones del día) */
const FILL={sup:["remo","jalon_v","hombro_post","empuje_h","empuje_inc","hombro_lat","flex_codo","ext_codo","apertura"],
  inf:["ext_cadera","curl_fem","bisagra","abd_cadera","sentadilla","ext_rodilla","pantorrilla"],
  multi:["sentadilla","ext_cadera","remo","jalon_v","empuje_h","empuje_inc","empuje_v","zancada","bisagra"]};
FILL.todo=FILL.sup.map((x,i)=>[FILL.inf[i],x]).flat().filter(Boolean);
/* v159: biseries que no compiten: empuje + jalón, pierna + torso, cuádriceps + femoral solo en aislamiento.
   Nunca sentadilla, zancada o peso muerto juntos, ni dos del mismo grupo. */
const REG=p=>/sentadilla|zancada|ext_rodilla/.test(p)?"quad":/bisagra|curl_fem|ext_cadera|patada|abd_cadera|pantorrilla/.test(p)?"post":/empuje|apertura|hombro_ant|hombro_lat|ext_codo|fondos/.test(p)?"push":/jalon|remo|hombro_post|flex_codo/.test(p)?"pull":"core";
const HEAVYL=/^(sentadilla|bisagra|zancada|ext_cadera)$/;
/* músculo principal, para no juntar dos que trabajan lo mismo */
const MUS=p=>/empuje_h|empuje_inc|apertura|fondos/.test(p)?"pecho":/empuje_v|hombro_lat|hombro_ant/.test(p)?"hombro":/ext_codo/.test(p)?"triceps":/jalon|remo/.test(p)?"espalda":
  /hombro_post/.test(p)?"posterior":/flex_codo/.test(p)?"biceps":/sentadilla|zancada|ext_rodilla/.test(p)?"cuad":/bisagra|curl_fem/.test(p)?"femoral":/ext_cadera|patada|abd_cadera/.test(p)?"gluteo":/pantorrilla/.test(p)?"pantorrilla":"core";
function ssScore(p,q){p=p||"";q=q||"";const a=REG(p),b=REG(q),low=x=>x==="quad"||x==="post";
  if(a==="core"||b==="core"||MUS(p)===MUS(q))return 0;
  if(low(a)&&low(b))return HEAVYL.test(p)&&HEAVYL.test(q)?0:1;          // nunca sentadilla con peso muerto o hip thrust
  if(a===b)return ISOL.test(p)&&ISOL.test(q)?1:0;                         // mismo grupo: solo dos de aislamiento (lateral + tríceps)
  return low(a)!==low(b)?2:3}                                             // empuje + jalón es la mejor pareja
/* Arma el mayor número de biseries posible (y las mejores) sin cambiar mucho el orden */
function pairUp(ex){const n=ex.length,memo=new Map();
  const best=used=>{if(memo.has(used))return memo.get(used);let i=0;while(i<n&&used&(1<<i))i++;if(i>=n)return{p:0,s:0,seq:[]};
    let r=best(used|(1<<i));r={p:r.p,s:r.s,seq:[[i]].concat(r.seq)};
    for(let j=i+1;j<n;j++){if(used&(1<<j))continue;const sc=ssScore(ex[i].pattern,ex[j].pattern);if(!sc)continue;
      const t=best(used|(1<<i)|(1<<j));if(t.p+1>r.p||(t.p+1===r.p&&t.s+sc>r.s))r={p:t.p+1,s:t.s+sc,seq:[[i,j]].concat(t.seq)}}
    memo.set(used,r);return r};
  return best(0).seq.flatMap(g=>g.length===2?[{...ex[g[0]],ss:true},{...ex[g[1]],ss:false}]:[{...ex[g[0]],ss:false}])}
function gymEquipment(x){
  const name=x.name||"";
  if(x.equip==="db"||/mancuerna/i.test(name))return"manc";
  if(/polea|cable/i.test(name))return"polea";
  if(x.load==="plates1"||/m[aá]quina|smith|hack|prensa|nautilus|hammer|tko/i.test(name))return"maq";
  if(x.load||x.equip==="fixbar"||/con barra|barra z/i.test(name))return"barra";
  if(x.bw||BODYW.test(name)||/lagartija|dominada/i.test(name))return"cuerpo";
  return"";
}
function fitSession(exercises, minutes, priority, allowPairs){
  const time=Math.max(10,Number(minutes)||0)*60;
  const counts=exercises.map(e=>({...e,sets:Math.max(1,Number(e.sets)||1),ss:false}));
  const score=e=>(priority.has(e.pattern)?4:0)+(ISOL.test(e.pattern||"")?0:2);
  counts.sort((a,b)=>score(b)-score(a));
  const plan=()=>allowPairs?pairUp(counts.map(e=>({...e}))):counts;
  const seconds=ex=>180+ex.reduce((total,e)=>total+Number(e.sets)*(e.uni?80:45)+Number(e.sets)*(e.ss?0:Number(e.rest)||0),0);
  while(counts.length>1&&seconds(plan())>time){
    const last=counts.at(-1);
    if(last.sets>1)last.sets--;
    else counts.pop();
  }
  if(counts.length===1)while(counts[0].sets>1&&seconds(counts)>time)counts[0].sets--;
  return plan();
}
function makeWeek(lib,a,context={}){
  /* v158: lesiones (zona, nivel, lado, movimiento que duele y diagnóstico) con PERFIL.reglas; músculos prioritarios,
     actividad diaria y cardio del cuestionario.
     v159: formato por tiempo (PERFIL.formato), mínimo 4 ejercicios por día, sin repetir el patrón de una zona
     lastimada, reps mínimas 8–10 donde hay molestia, principiantes hasta 4 días y cardio en días alternos con trabajo pesado. */
  const all=Object.values(lib),exp=+a.exp||0,nuevo=exp<=1,risk=PERFIL.riesgo(a).length>0,eq=new Set(a.equipo||[]),R=PERFIL.reglas(a),used=new Set(),week={};
  if(eq.has("ligas")){eq.add("ligasC");eq.add("ligasL")}   // respuesta vieja: "ligas de resistencia" = las dos
  if(eq.has("ligasC")||eq.has("ligasL"))eq.add("ligas");    // v164: los ejercicios de liga de la biblioteca también cuentan
  const casaL=casaList(eq),old=+PERFIL.edadNum(a)>=60;
  // nivel de la escalera de cada patrón: lagartijas 1-5 según experiencia (un paso menos a los 60+); los demás 1-2
  // v164: si contestó qué puede hacer hoy (lagartijas, sentadilla, zancadas), la escalera arranca ahí
  const lvlT=x=>x.pattern==="empuje_h"?(+a.lagart||Math.max(1,[2,3,4,5][Math.min(3,exp)]-(old?1:0))):
    x.pattern==="sentadilla"&&a.sentad!=null&&a.sentad!==""?Math.max(1,+a.sentad):
    /^(zancada|bisagra)$/.test(x.pattern)&&a.equil?(+a.equil===2&&a.sentad!=="0"?2:1):(exp>=2&&!old?2:1);
  // la lagartija de su nivel va primero (aunque tenga mancuernas): es la progresión que eligió en el cuestionario
  const homeRank=x=>(x.casa?4:0)+(x.need==="manc"?2:x.need?1.5:0)-(x.lvl?Math.abs(x.lvl-lvlT(x))*1.2:0)+(a.lagart&&x.pattern==="empuje_h"&&x.lvl===lvlT(x)?3:0);
  const chair=a.sentad==="0";
  // en casa: la segunda vez que sale un patrón en la semana se cambia de material (mancuernas ↔ ligas) para variar;
  // la liga va primero en apertura posterior y abductores. El ejercicio de su escalón sí se repite: es su progresión.
  const usedNeed={},atLvl=x=>x.lvl&&x.lvl===lvlT(x),
    homeRank2=x=>homeRank(x)-((usedNeed[x.pattern]||new Set()).has(x.need||"bw")?1:0)+(x.band&&/hombro_post|abd_cadera/.test(x.pattern)?1:0),
    usedK=(x,home)=>used.has(x.id)&&!(home&&atLvl(x))?1:0;   // le cuesta pararse de una silla: su sentadilla es a la silla, sin peso
  const F=PERFIL.formato(a),reps=PERFIL.reps(a),pesado=a.act==="fisico";
  const prio=(a.prio||[]).filter(p=>PERFIL.PRIO[p]),prioPats=new Set(prio.flatMap(p=>PERFIL.PRIO[p]));
  const absMode=prio.includes("abdomen")?"si":a.abs;
  const gymPrefs=new Set((a.preferGym||[]).filter(x=>x!=="ning"));
  const machine=x=>/m[aá]quina|polea|prensa|smith|hack|jal[oó]n/i.test(x.name||"");
  const isUni=x=>!!x.uni||/una (mano|pierna)|unilateral|alternad|concentrado|b[uú]lgara|zancada/i.test(x.name||"");
  const hurtPat=p=>!!R.note(p||"");      // el patrón carga una zona con molestia (no diagnosticada)
  const cp=PERFIL.cardioPlan(a);
  const pick=(pats,home,day,strict)=>{const dayP=new Set(day.map(e=>e.pattern)),dayN=new Set(day.map(e=>exKey(e.name)));
    for(const pat of pats.split("|")){if(R.bannedPat(pat))continue;if(dayP.has(pat)&&(strict||hurtPat(pat)))continue;const uni=R.wantsUni(pat);
      if(home&&chair&&pat==="sentadilla"&&!dayN.has(exKey("Sentadilla a la silla"))&&!R.banned({pattern:pat,name:"Sentadilla a la silla"}))
        return{id:"fb_silla"+(used.has("fb_silla")?"2":""),name:"Sentadilla a la silla",pattern:pat,bw:true,lvl:0,
          notes:"Siéntate despacio en la orilla de una silla y párate sin impulsarte con las manos"};
      const o=(home?[...casaL,...all.filter(x=>homeOK(x,eq)&&!casaL.some(c=>exKey(c.name)===exKey(x.name||"")))]:all).filter(x=>x.pattern===pat&&!R.banned(x)&&!dayN.has(exKey(x.name||"")));
      if(o.length){o.sort((p,q)=>(usedK(p,home)-usedK(q,home))||(home?homeRank2(q)-homeRank2(p):Number(gymPrefs.has(gymEquipment(q)))-Number(gymPrefs.has(gymEquipment(p))))||(uni?(isUni(q)*2+/mancuerna/i.test(q.name||"")-isUni(p)*2-/mancuerna/i.test(p.name||"")):0)||(nuevo&&!home?(machine(q)-machine(p)):0)||(p.name||"").localeCompare(q.name||""));return o[0]}
      if(home&&HOMEFB[pat]){let nm=HOMEFB[pat];if(pat==="ext_codo"&&eq.has("banco"))nm="Fondos en banco o silla";if(pat==="empuje_h"&&exp===0)nm="Flexiones con rodillas apoyadas";if(pat==="jalon_v"&&eq.has("barra"))continue;
        if(R.banned({pattern:pat,name:nm})||dayN.has(exKey(nm)))continue;
        return{id:"fb_"+pat+(used.has("fb_"+pat)?"2":""),name:nm,pattern:pat,bw:true}}}return null};
  const n=PERFIL.diasOk(a),DK=diasK(a,n);
  const plan=a.dur==="20"?DK.map((_,i)=>XPRESS[i%2]):SPLITS[n];
  plan.forEach(([title,pats],di)=>{
    const direct=new Set(pats.flatMap(p=>p.split("|")));
    const earlier=prio.flatMap(p=>PERFIL.PRIO[p]).find(p=>direct.has(p));
    const accessory=prio.flatMap(p=>PERFIL.PRIO[p]).find(p=>!R.bannedPat(p)&&ISOL.test(p));
    const lead=earlier||(di>=2&&!risk&&a.dur!=="20"?accessory:null);
    if(lead)pats=[lead,...pats.filter(p=>p!==lead)];
    const home=a.lugar==="casa"||(a.lugar==="ambos"&&di%2===1);let ex=[];const cap=F.nEx;
    const add=(pt,strict)=>{const L=pick(pt,home,ex,strict);if(!L)return false;used.add(L.id);if(home)(usedNeed[L.pattern]=usedNeed[L.pattern]||new Set()).add(L.need||"bw");ex.push(mk(L,false));return true};
    for(const pt of pats){if(ex.length>=cap)break;add(pt)}
    /* v159: si las lesiones dejaron el día corto, se rellena con patrones permitidos de otro grupo */
    const min=Math.min(cap,4);let tt=title;
    if(ex.length<min){const kind=F.multi?"multi":/Superior|Empuje|Jal/.test(title)?"sup":/Inferior|Pierna/.test(title)?"inf":"todo";
      const before=new Set(ex.map(e=>REG(e.pattern)));
      for(const pt of [...FILL[kind],...FILL.todo,"core_estab"]){if(ex.length>=min)break;add(pt,true)}
      if(ex.some(e=>!before.has(REG(e.pattern))&&REG(e.pattern)!=="core")&&!F.multi)tt=title+" · adaptado"}
    if(F.ss)ex=pairUp(ex);
    const abs=absMode==="si"||(absMode==="alg"&&di%2===0);
    if(abs&&!ex.some(e=>/core/.test(e.pattern))){const L=pick(di%2?"core_flex|core_estab":"core_estab|core_flex",home,ex);if(L){used.add(L.id);ex.push(mk(L,true))}}
    let cd=null;if(cp&&(!cp.alterno||di%2===0)){cd={machine:cp.machine,min:cp.min};if(home&&cd.machine!=="Bicicleta fija")cd.machine="Caminar afuera"}
    const budget={20:30,45:60,60:75}[a.dur]||60;
    const estimated=3+ex.reduce((n,e)=>n+(Number(e.sets)||0)*((e.uni?80:45)+(e.ss?0:Number(e.rest)||0))/60,0);
    if(estimated>budget)ex=fitSession(ex,budget,prioPats,F.ss);
    if(ex.length)week[DK[di]]={title:tt+(a.lugar==="ambos"?(home?" · casa":" · gym"):""),exercises:ex,...(cd?{cardio:cd}:{})}});
  function mk(L,core){const iso=ISOL.test(L.pattern||"");let sets=F.sets;
    if(core)sets=2;
    else{if(nuevo&&iso&&!risk)sets=Math.max(2,sets-1);
      if(pesado&&a.dur==="60"&&!iso&&!risk)sets=Math.max(2,sets-1);   // trabajo físico pesado: una serie menos en los básicos (solo en 60+)
      if(context.recovery==="baja")sets=Math.max(1,sets-1);
      if(context.tolerated?.[L.pattern]&&exp>=2&&!risk)sets=Math.min(4,sets+1)}
    const bwC=L.bw||(L.casa&&!L.need);   // en casa sin mancuernas ni ligas: peso corporal o mochila
    let rp=/core_estab/.test(L.pattern)?(L.reps||"30"):core?"15":bwC&&!risk?"12-15":reps;
    if(rp==="6-8"&&hurtPat(L.pattern))rp="8-10";                   // nada pesado donde hay molestia
    const nxL=/^fb_silla/.test(L.id||"")?casaL.find(x=>x.pattern==="sentadilla"&&x.lvl===1):L.lvl?(casaL.find(x=>x.pattern===L.pattern&&x.lvl===L.lvl+1&&x.need===L.need)||casaL.find(x=>x.pattern===L.pattern&&x.lvl===L.lvl+1)):null,
      extra=[L.band?"Sube al siguiente color de liga cuando llegues al tope de repeticiones.":"",nxL?"Cuando hagas 15 fácil, pasa a: "+nxL.name:"",L.floor&&!eq.has("tapete")?"Sin tapete: pon una toalla doblada debajo.":""];
    const nt=[L.notes||"",R.note(L.pattern||""),...extra].filter(Boolean).map(x=>/[.!?]$/.test(x.trim())?x.trim():x.trim()+".").join(" ");
    const bandW=L.band?String(exp<=0?1:L.band==="corta"&&exp>=2?3:2):"";
    return{name:L.name,pattern:L.pattern||"",...(L.bw||L.casa?{}:{libId:L.id}),sets:String(sets),reps:rp,rest:String(iso||core?F.restIso:F.rest),
      weight:bandW,unit:L.band?"liga":"lb",...(L.band?{band:L.band}:{}),media:L.media||"",notes:nt,...(L.img?{img:L.img}:{}),load:L.load||"",bar:L.bar??"",equip:L.equip||"",uni:!!L.uni,barType:L.barType||"",ss:false}}
  return week}
window.ARMAR={makeWeek,fitSession,casaCat,SDAYS,diasK,ISOL};
})();
