/* v175: calentamiento de movilidad para Reps Coach (modo "En vivo" y tu propio entreno).
   Es la misma lógica que el de la app del cliente (public/cliente/index.html, v169-v174): mismos movimientos,
   tiempos (15 s, o 10 s por lado si es un pie o brazo a la vez), orden por día y reglas de "va completo".
   Si cambias algo aquí, cámbialo también allá. */
(function(){
const MOV={
  cuello:["mov-cuello","Rotación de cuello","Cuello","Voltea despacio a un lado y al otro, sin forzar ni hacer círculos completos."],
  hombros:["mov-hombros","Círculos de hombros","Hombros","Sube los hombros, llévalos atrás y bájalos, con los brazos sueltos."],
  brazos:["mov-brazos","Círculos de brazos","Hombros","Brazos en cruz y casi rectos: la mitad hacia adelante y la mitad hacia atrás."],
  munecas:["mov-munecas","Círculos de muñecas","Muñecas","Codos pegados y puño suelto: la mitad hacia cada lado."],
  tronco:["mov-tronco","Rotación de tronco","Columna","Manos en la cintura; gira el pecho y deja la cadera mirando al frente."],
  frontales:["mov-frontales","Frontales alternadas sin peso","Hombros","Brazo casi recto y pulgar arriba; sube hasta arriba, baja despacio y cambia de brazo."],
  laterales:["mov-laterales","Laterales sin peso","Hombros","Codos apenas doblados; sube hasta la altura del hombro sin encogerlos."],
  latmc:["mov-laterales-mancuernas","Laterales con mancuernas","Hombros","Codos apenas doblados; sube hasta la altura del hombro sin encogerlos."],
  tobillos:["mov-tobillos","Círculos de tobillo","Tobillos","Punta del pie apenas levantada dibujando círculos: 10 s por pie."],
  rodillas:["mov-rodillas","Talón al glúteo","Rodillas","Alterna piernas; el muslo se queda vertical y el talón sube atrás."],
  cadera:["mov-cadera","Círculos de cadera","Cadera","Pies fijos y rodillas suaves: la mitad del tiempo hacia cada lado."],
  balanceo:["mov-balanceo","Balanceo al frente y atrás","Cadera","Mano en la pared si hace falta; pierna suelta: 10 s por pierna."],
  balanceoLat:["mov-balanceo-lateral","Balanceo lateral","Cadera","Hacia afuera y cruzando por delante de la pierna de apoyo: 10 s por pierna."],
  sentadilla:["mov-sentadilla","Sentadilla sin peso","Cadera, rodillas y tobillos","Pies al ancho de hombros; cadera atrás hasta que el muslo quede paralelo, talones en el piso. Sube en 1 s, baja en 2 s."]};
const UNI={tobillos:"pie",rodillas:"pierna",frontales:"brazo",balanceo:"pierna",balanceoLat:"pierna"},MIR={tobillos:1,balanceo:1,balanceoLat:1};
const DAY={alta:"Parte alta",baja:"Parte baja",mixto:"Cuerpo completo"},ZN={alta:["cuello","hombro","codo","espalda"],baja:["espalda","cadera","rodilla","tobillo"]};
const WARMP={sentadilla:"pierna",bisagra:"pierna",zancada:"pierna",ext_cadera:"pierna",patada:"pierna",empuje_h:"empuje",empuje_v:"empuje",empuje_inc:"empuje",fondos:"empuje",jalon_v:"jalon",remo:"jalon"};
const num=v=>parseFloat(String(v??"").replace(",","."))||0;
const seg=k=>UNI[k]?20:15;
function lado(k,i){const u=UNI[k];return u==="pie"?(i?"Pie izquierdo":"Pie derecho"):u==="pierna"?(i?"Pierna izquierda":"Pierna derecha"):(i?"Brazo izquierdo":"Brazo derecho")}
function reg(e){if(!e)return"";const p=e.pattern||"";if(p)return WARMP[p]||"";const n=e.name||"";
  if(/lateral|curl|extensi[oó]n|apertura|fly|cruce|franc[eé]s|pantorrilla|abducci|aducci|crunch|plancha/i.test(n))return"";
  return /sentadilla|prensa|peso muerto|hip thrust|zancada|b[uú]lgara/i.test(n)?"pierna":/jal[oó]n|remo|dominada/i.test(n)?"jalon":/press|fondos/i.test(n)?"empuje":""}
function zones(ex,skip){const z=new Set();(ex||[]).forEach((e,i)=>{if(skip?.[i])return;const r=reg(e),p=e.pattern||"",n=e.name||"";
  if(r)z.add(r);if(/abd_cadera|pantorrilla|femoral|cuadriceps/.test(p)||/pierna|femoral|cu[aá]driceps|gl[uú]teo|pantorrilla|abducci|aducci/i.test(n))z.add("pierna");
  if(/hombro_lat|triceps/.test(p)||!p&&!r&&/hombro|pecho|tr[ií]ceps|fondos|lateral/i.test(n))z.add("empuje");if(/hombro_post|biceps/.test(p)||/b[ií]ceps|face pull|posterior/i.test(n))z.add("jalon")});return z}
function day(ex,skip){const z=zones(ex,skip),lo=z.has("pierna"),up=z.has("empuje")||z.has("jalon");return lo&&!up?"baja":up&&!lo?"alta":"mixto"}
function home(ex,skip,quiz){const l=quiz?.lugar;if(l==="casa")return true;if(l==="gym")return false;
  return !(ex||[]).some((e,i)=>!skip?.[i]&&/m[aá]quina|polea|smith|barra|prensa|hack|jal[oó]n|hammer|nautilus|cross|scott|banco|rack/i.test(e.name||""))}
/* ctx: {ex, skip, age, quiz, hurt:[zonas de molestias recientes], latMax: 1RM estimado en lb de elevación lateral con mancuernas, self} */
function why(d,c){const P=window.PERFIL,q=c.quiz,t=c.self;
  if(Math.max(num(c.age),q&&P?num(P.edadNum(q)):0)>=40)return t?"Hoy va completo por tu edad: a partir de los 40 las articulaciones lo agradecen.":"Va completo por su edad: a partir de los 40 las articulaciones lo agradecen.";
  if(q&&P&&P.riesgo(q).length)return t?"Hoy va completo por lo que marcaste de salud en tu cuestionario.":"Va completo por lo que marcó de salud en su cuestionario.";
  if(q?.act==="sentado")return t?"Hoy va completo porque pasas casi todo el día sentado.":"Va completo porque pasa casi todo el día sentado.";
  const zs=d==="mixto"?[...ZN.alta,...ZN.baja]:ZN[d],had=[...(q&&P?P.zonas(q):[]),...(c.hurt||[])];
  const z=zs.find(k=>had.includes(k));return z?(t?"Hoy va completo por la molestia en ":"Va completo por su molestia en ")+String(P?.ZN?.[z]||z).toLowerCase()+".":""}
function latLb(mx){const d=num(mx)*.1;return d>=5?5:d>=3?3:0}
function plan(c){const d=day(c.ex,c.skip),lb=latLb(c.latMax),up=home(c.ex,c.skip,c.quiz)?"frontales":lb?"latmc":"laterales";
  const seq=(d==="alta"?["cuello","hombros","brazos","munecas","tronco",up]:
    d==="baja"?["tobillos","rodillas","cadera","tronco","balanceo","balanceoLat","sentadilla"]:
    ["hombros","brazos","munecas","tobillos","rodillas","cadera","tronco","balanceo","sentadilla"]);
  let at=0;const L=seq.map(k=>{const [id,n,j,cue]=MOV[k],s=seg(k),o={k,id,n:k==="latmc"?"Laterales con "+lb+" lb":n,j,c:cue,s,at};at+=s;return o});
  return{day:d,L,tot:at,why:why(d,c),el:0,run:false}}
window.MOB={MOV,UNI,MIR,DAY,seg,lado,plan,zones};
})();
