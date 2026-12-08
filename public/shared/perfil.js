/* v156: cuestionario inicial de Reps (perfil del usuario). Lo usan Reps (para preguntar y armar la rutina)
   y Reps Coach (para ver el perfil del cliente). Todo vive en window.PERFIL. */
(function(){
  var Q=[
    {id:"obj",sec:"Tu meta",t:"¿Qué quieres lograr?",o:[["grasa","Bajar grasa","Perder peso sin perder músculo"],["musculo","Ganar músculo","Verte más grande y marcado"],["fuerza","Ganar fuerza","Levantar más peso"],["salud","Salud y condición","Sentirte mejor, moverte sin dolor"],["volver","Volver a entrenar","Retomar después de un tiempo parado"]]},
    {id:"edad",sec:"Sobre ti",t:"¿Cuántos años tienes?",h:"Ajusta los rangos de repeticiones y qué tan rápido sube el peso.",g:1,o:[["18","18–29"],["30","30–39"],["40","40–49"],["50","50–59"],["60","60 o más"]]},
    {id:"pers",sec:"Sobre ti",t:"¿Con qué personaje quieres ver los ejercicios?",g:1,solo:1,o:[["hombre","Hombre"],["mujer","Mujer"]]},
    {id:"exp",sec:"Sobre ti",t:"¿Cuánto tiempo llevas entrenando con pesas?",o:[["0","Nunca o casi nunca"],["1","Menos de 6 meses"],["2","De 6 meses a 2 años"],["3","Más de 2 años"]]},
    {id:"lugar",sec:"Dónde y con qué",t:"¿Dónde vas a entrenar?",o:[["gym","En el gym","Con máquinas, poleas y pesos libres"],["casa","En casa"],["ambos","Las dos","Unos días gym y otros en casa"]]},
    {id:"equipo",sec:"Dónde y con qué",t:"¿Qué tienes en casa?",h:"Elige todo lo que tengas.",multi:1,none:"nada",when:function(a){return a.lugar&&a.lugar!=="gym"},o:[["manc","Mancuernas"],["ligas","Ligas de resistencia"],["barra","Barra de dominadas"],["banco","Banco o silla firme"],["nada","Nada, solo mi cuerpo"]]},
    {id:"manc",sec:"Dónde y con qué",t:"¿Cómo son tus mancuernas?",when:function(a){return a.lugar!=="gym"&&(a.equipo||[]).indexOf("manc")>=0},o:[["par","Un solo par","Mismo peso para todo"],["varias","Dos o tres pares","Ligeras, medianas y pesadas"],["ajus","Ajustables","Puedo cambiar el peso"]]},
    {id:"dias",sec:"Tu tiempo",t:"¿Cuántos días a la semana?",g:1,o:[["2","2 días"],["3","3 días"],["4","4 días"],["5","5 días"],["6","6 días"]]},
    {id:"dur",sec:"Tu tiempo",t:"¿Cuánto tiempo tienes por sesión?",o:[["20","Express · 20–30 min","Lo esencial, en biseries"],["45","Normal · 40–50 min"],["60","Completa · 60 min o más"]]},
    {id:"abs",sec:"Tu tiempo",t:"¿Quieres abdomen al final?",o:[["si","Sí, todos los días"],["alg","Algunos días","2 o 3 veces por semana"],["no","No"]]},
    {id:"parq",sec:"Seguridad",t:"¿Te pasa algo de esto?",h:"Solo para cuidarte. Elige todas las que apliquen.",multi:1,none:"ning",o:[["pecho","Dolor en el pecho al hacer esfuerzo"],["mareo","Mareos o desmayos"],["corazon","Problema del corazón o presión alta"],["embarazo","Embarazo o parto reciente"],["cirugia","Cirugía en los últimos 6 meses"],["ning","Ninguna"]]},
    {id:"zonas",sec:"Lesiones",t:"¿Tienes alguna molestia o lesión?",h:"Elige todas las zonas que te molesten.",multi:1,none:"ning",g:1,o:[["hombro","Hombro"],["codo","Codo o muñeca"],["cuello","Cuello"],["espalda","Espalda baja"],["cadera","Cadera"],["rodilla","Rodilla"],["tobillo","Tobillo"],["ning","Ninguna"]]},
    {id:"nivel",sec:"Lesiones",t:"¿Qué tan fuerte es?",h:"Una respuesta por zona.",levels:1,when:function(a){return (a.zonas||[]).some(function(z){return z!=="ning"})}}
  ];
  var LVL=[["leve","Molestia leve","Lo siento, pero puedo entrenar"],["dolor","Duele al moverme","Ciertos movimientos me duelen"],["diag","Lesión diagnosticada","En tratamiento o con indicación médica"]];
  var ZN={hombro:"Hombro",codo:"Codo o muñeca",cuello:"Cuello",espalda:"Espalda baja",cadera:"Cadera",rodilla:"Rodilla",tobillo:"Tobillo"};
  var ADAPT={
    hombro:{leve:"Press con agarre neutro y rango controlado; laterales solo hasta la altura del hombro.",dolor:"Sin press por encima de la cabeza ni fondos. Empujes en máquina con agarre neutro y remos para fortalecer la espalda alta."},
    codo:{leve:"Agarre neutro (martillo) en vez de barra recta; sin extensiones de tríceps tras nuca.",dolor:"Solo máquinas y mancuernas con agarre neutro; sin fondos ni curls con barra recta."},
    cuello:{leve:"Abdominales con manos en el pecho, sin jalar la cabeza; encogimientos ligeros.",dolor:"Sin encogimientos ni cargas sobre los hombros; ejercicios con respaldo."},
    espalda:{leve:"Peso muerto rumano ligero en vez de convencional; remo con apoyo de pecho.",dolor:"Sin carga sobre la columna (sentadilla con barra, peso muerto). Prensa, hip thrust y máquinas con respaldo."},
    cadera:{leve:"Sentadilla hasta donde no moleste; aductor ligero.",dolor:"Sin sentadilla profunda ni zancadas largas; puente de glúteo y prensa con rango corto."},
    rodilla:{leve:"Sentadilla a caja y prensa con rango cómodo; sin saltos.",dolor:"Sin sentadilla profunda ni zancadas; curl femoral, puente de glúteo y extensión de cuádriceps con poco peso y rango corto."},
    tobillo:{leve:"Sin saltos; cardio en bici o caminadora inclinada.",dolor:"Ejercicios sentados o en máquina; prensa en vez de zancadas; cardio en bici."}
  };
  var DIAG="No se programan ejercicios con carga para esta zona hasta que un profesional dé el visto bueno. Se trabaja el resto del cuerpo.";
  function lab(id,v){var q=Q.filter(function(x){return x.id===id})[0];var o=q&&q.o.filter(function(x){return x[0]===v})[0];return o?o[1]:""}
  function zonas(a){return (a.zonas||[]).filter(function(z){return z!=="ning"&&ZN[z]})}
  function riesgo(a){return (a.parq||[]).filter(function(p){return p!=="ning"})}
  /* Repeticiones al inicio: 50+ → 12-15; principiante → 10-12; fuerza con experiencia y menos de 40 → 6-8; resto 8-10 */
  function reps(a){if(riesgo(a).length||a.edad==="50"||a.edad==="60")return"12-15";if(+a.exp<=1||a.obj==="volver"||a.obj==="salud")return"10-12";if(a.obj==="fuerza"&&+a.exp>=2&&(a.edad==="18"||a.edad==="30"))return"6-8";return"8-10"}
  function edadNum(a){return {18:25,30:35,40:45,50:55,60:62}[a.edad]||""}
  function desc(a,name){
    var ed={18:"de 18 a 29",30:"de 30 a 39",40:"de 40 a 49",50:"de 50 a 59",60:"de 60 o más"}[a.edad]||"";
    var ex=["que nunca ha entrenado con pesas","que lleva menos de 6 meses entrenando","con experiencia intermedia","con más de 2 años de experiencia"][+a.exp]||"";
    var ob={grasa:"bajar grasa sin perder músculo",musculo:"ganar músculo",fuerza:"ganar fuerza",salud:"mejorar su salud y condición",volver:"retomar el entrenamiento poco a poco"}[a.obj]||"entrenar";
    var dur={20:"sesiones express de 20 a 30 minutos",45:"sesiones de 40 a 50 minutos",60:"sesiones completas de una hora"}[a.dur]||"";
    var lug=a.lugar==="gym"?"en el gym":a.lugar==="casa"?"en casa":"entre el gym y su casa";
    var s=(name?name+": ":"")+(a.pers==="mujer"?"mujer ":a.pers==="hombre"?"hombre ":"persona ")+ed+" años "+ex+". Quiere "+ob+". Entrena "+a.dias+" días a la semana "+lug+(dur?", con "+dur:"")+".";
    if(a.lugar!=="gym"){var eq=a.equipo||[];s+=eq.indexOf("nada")>=0||!eq.length?" En casa solo usa su peso corporal.":" En casa tiene "+eq.map(function(x){return lab("equipo",x).toLowerCase()}).join(", ")+"."}
    var z=zonas(a);s+=z.length?" Tiene molestias en "+z.map(function(x){return ZN[x].toLowerCase()}).join(", ")+", así que su rutina se adapta para proteger esas zonas.":" No reporta lesiones.";
    return s}
  function cuidados(a){return zonas(a).map(function(z){var n=(a.nivel||{})[z]||"leve";return{zona:ZN[z],nivel:(LVL.filter(function(l){return l[0]===n})[0]||LVL[0])[1],txt:n==="diag"?DIAG:ADAPT[z][n]}})}
  window.PERFIL={Q:Q,LVL:LVL,ZN:ZN,ADAPT:ADAPT,DIAG:DIAG,lab:lab,zonas:zonas,riesgo:riesgo,reps:reps,edadNum:edadNum,desc:desc,cuidados:cuidados,V:2};
})();
