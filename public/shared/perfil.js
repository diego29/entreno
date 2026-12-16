/* v156: cuestionario inicial de Reps (perfil del usuario). Lo usan Reps (para preguntar y armar la rutina)
   y Reps Coach (para ver el perfil del cliente). Todo vive en window.PERFIL.
   v158: actividad diaria, músculos prioritarios, cardio y lesiones más finas (lado, qué movimiento duele y
   lesiones con nombre). Las reglas de lesiones viven aquí (PERFIL.reglas) para que las usen el armado de la
   rutina y el botón "Me molesta".
   v159: formato por tiempo de sesión (express / 45 / 60+), seguridad que manda sobre todo (riesgo alto pide visto bueno
   médico, embarazo con su lista propia, sin biseries con cualquier marca), espalda con dolor solo abdomen de
   estabilidad, principiantes hasta 4 días.
   v160: edad exacta (edadN) con rueda; zonas y músculos se eligen tocando un cuerpo (las zonas guardan el lado, así que
   ya no se pregunta "¿de qué lado?" cuando vienen del cuerpo: a.mapa). */
(function(){
  var ZN={hombro:"Hombro",codo:"Codo o muñeca",cuello:"Cuello",espalda:"Espalda baja",cadera:"Cadera",rodilla:"Rodilla",tobillo:"Tobillo"};
  var SIDED={hombro:1,codo:1,cadera:1,rodilla:1,tobillo:1};
  var FEM={espalda:1,cadera:1,rodilla:1};
  function ladoTxt(z,sd){return sd==="izq"?(FEM[z]?" izquierda":" izquierdo"):sd==="der"?(FEM[z]?" derecha":" derecho"):""}
  /* Qué movimiento duele, por zona: [valor, texto, ayuda, patrones que se quitan, nombres que se quitan] */
  var MOV={
    hombro:[["arriba","Subir el brazo por encima de la cabeza","Press de hombro, jalones",["empuje_v","hombro_ant"],/tras nuca|remo al ment[oó]n|dominadas/i],
            ["empujar","Empujar al frente","Press de pecho, lagartijas",["empuje_h","empuje_inc","fondos","apertura"],/fondos|flexiones/i],
            ["jalar","Jalar hacia mí","Remos, jalones",["jalon_v","remo"],/dominadas|remo inclinado/i],
            ["abrir","Abrir el brazo hacia un lado","Laterales, aperturas",["hombro_lat","apertura","hombro_post"],/remo al ment[oó]n|pec fly/i]],
    codo:[["extender","Estirar el brazo con peso","Tríceps, fondos",["ext_codo","fondos"],/fondos|flexiones diamante/i],
          ["doblar","Doblar el brazo con peso","Curl de bíceps",["flex_codo"],null],
          ["agarrar","Agarrar fuerte","Barras, peso muerto, colgarme",[],/barra recta|con barra|peso muerto|dominadas|colgado/i],
          ["apoyar","Apoyar peso en la mano","Lagartijas, planchas",[],/flexiones|fondos|plancha/i]],
    cuello:[["cargar","Cargar peso sobre los hombros","Sentadilla con barra, encogimientos",[],/encogimiento|sentadilla con barra|sentadilla libre|smith/i],
            ["arriba","Subir los brazos por encima de la cabeza","Press de hombro",["empuje_v","hombro_ant"],null],
            ["abdomen","Hacer abdominales","Crunch, elevaciones",["core_flex"],null]],
    espalda:[["agacharme","Agacharme o inclinarme con peso","Peso muerto, remo inclinado",["bisagra"],/peso muerto|remo inclinado|good morning/i],
             ["cargar","Cargar peso de pie","Sentadilla con barra, press de pie",[],/sentadilla con barra|sentadilla libre|smith|goblet|sentadilla con mancuernas|zancadas con mancuernas|press militar|hack/i],
             ["abdomen","Hacer abdominales","Crunch, elevaciones de piernas",["core_flex"],null],
             ["girar","Girar el tronco","Leñadores, giros rusos",[],/le[nñ]ador|rusos|giro/i]],
    cadera:[["profundo","Bajar profundo","Sentadilla profunda",[],/sentadilla|hack|b[uú]lgara/i],
            ["unapierna","Apoyarme en una pierna","Zancadas, búlgara",["zancada"],/b[uú]lgara|una pierna/i],
            ["abrir","Abrir o cerrar la pierna","Abductores, aductores",["abd_cadera"],/aductor|abducci/i],
            ["rodilla","Subir la rodilla al pecho","Elevaciones de piernas",["core_flex"],/elevaci[oó]n de (piernas|rodillas)/i]],
    rodilla:[["doblar","Doblarla mucho","Sentadilla profunda, zancadas",["zancada"],/sentadilla|hack|b[uú]lgara/i],
             ["escaleras","Escaleras o zancadas","Subir escalón, zancadas",["zancada"],/step|b[uú]lgara|escal/i],
             ["estirar","Estirarla con peso","Extensión de cuádriceps",["ext_rodilla"],null],
             ["impacto","Saltar o correr","Impacto",[],/salto|jump|burpee|trote/i]],
    tobillo:[["puntas","Ponerme de puntas","Pantorrilla",["pantorrilla"],null],
             ["doblar","Doblarlo con peso","Sentadilla, zancadas",["zancada"],/sentadilla|b[uú]lgara|goblet/i],
             ["impacto","Saltar o correr","Impacto",[],/salto|jump|burpee|trote/i]]
  };
  /* Lesiones con nombre: [valor, texto, zona, patrones que se quitan, nombres que se quitan, cuidado] */
  var COND=[
    ["hernia","Hernia de disco lumbar","espalda",["bisagra","core_flex"],/coaster|declinado|rusos|peso muerto|sentadilla con barra|sentadilla libre|smith|hack|remo inclinado|remo en t\b|press militar|good morning/i,"Sin carga sobre la columna ni abdominales de flexión. Plancha en vez de crunch; prensa y máquinas con respaldo."],
    ["ciatica","Ciática","espalda",["bisagra"],/peso muerto|sentadilla con barra|sentadilla libre|smith|good morning|remo inclinado/i,"Sin inclinarse con peso. Si el dolor baja por la pierna durante un ejercicio, se detiene."],
    ["escoliosis","Escoliosis","espalda",[],/sentadilla libre|sentadilla con barra/i,"Más trabajo a una mano o a una pierna para equilibrar los dos lados."],
    ["manguito","Manguito rotador","hombro",["empuje_v","hombro_ant"],/remo al ment[oó]n|fondos|tras nuca|dominadas/i,"Nada por encima de la cabeza. Laterales hasta la altura del hombro y face pull para fortalecerlo."],
    ["luxacion","Hombro que se ha zafado","hombro",["empuje_v","apertura","fondos"],/tras nuca|fondos|dominadas|pec fly/i,"Sin aperturas abiertas, fondos ni jalones tras nuca. Press con rango corto."],
    ["tunel","Túnel carpiano o tendinitis de muñeca","codo",[],/barra recta|con barra|flexiones|fondos|colgado de barra/i,"Agarre neutro y muñeca recta. Sin apoyar peso sobre la muñeca doblada."],
    ["epicondilitis","Codo de tenista o de golfista","codo",[],/barra recta|con barra|barra z|remo inclinado/i,"Agarre neutro y poco peso en curl y tríceps. Sin barras rectas."],
    ["cervical","Hernia cervical","cuello",["empuje_v","core_flex"],/encogimiento|sentadilla con barra|sentadilla libre|smith/i,"Sin carga sobre los hombros ni abdominales jalando el cuello."],
    ["protesis_cad","Prótesis de cadera","cadera",["zancada"],/sentadilla libre|sentadilla con barra|b[uú]lgara|hack|aductor|peso muerto|salto/i,"Sin doblar la cadera más de 90° ni cruzar la pierna. Prensa con rango corto y puente de glúteo."],
    ["menisco","Menisco","rodilla",["zancada"],/sentadilla libre|b[uú]lgara|hack|salto/i,"Sin sentadilla profunda ni giros con la rodilla doblada. Prensa con rango corto."],
    ["ligamento","Ligamento de rodilla (cruzado o lateral)","rodilla",["zancada"],/b[uú]lgara|salto|sentadilla libre/i,"Sin saltos ni zancadas. Extensión de cuádriceps solo con rango corto y poco peso."],
    ["rotula","Condromalacia o dolor de rótula","rodilla",["zancada"],/b[uú]lgara|sentadilla libre|hack|salto/i,"Rango cómodo: sin bajar de 90° en sentadilla y prensa."],
    ["protesis_rod","Prótesis de rodilla","rodilla",["zancada","ext_rodilla"],/sentadilla libre|sentadilla con barra|b[uú]lgara|hack|salto/i,"Sin impacto ni sentadilla profunda. Prensa, puente de glúteo y máquinas."],
    ["esguince","Esguinces de tobillo repetidos","tobillo",[],/salto|pantorrilla de pie|talones en step|trote/i,"Sin impacto. Pantorrilla sentado y trabajo de equilibrio."]
  ];
  var Q=[
    {id:"pers",sec:"Personalización",t:"¿Con qué perfil entrenas?",h:"Adapta las fotos, el mapa muscular y las guías 3D.",g:1,o:[["hombre","Hombre"],["mujer","Mujer"]]},
    {id:"obj",sec:"Tu meta",t:"¿Qué quieres lograr?",o:[["grasa","Bajar grasa","Perder peso sin perder músculo"],["musculo","Ganar músculo","Verte más grande y marcado"],["fuerza","Ganar fuerza","Levantar más peso"],["salud","Salud y condición","Sentirte mejor, moverte sin dolor"],["volver","Volver a entrenar","Retomar después de un tiempo parado"]]},
    {id:"edad",sec:"Sobre ti",t:"¿Cuántos años tienes?",h:"Ajusta los rangos de repeticiones y qué tan rápido sube el peso.",g:1,o:[["18","18–29"],["30","30–39"],["40","40–49"],["50","50–59"],["60","60 o más"]]},
    {id:"exp",sec:"Sobre ti",t:"¿Cuánto tiempo llevas entrenando con pesas?",o:[["0","Nunca o casi nunca"],["1","Menos de 6 meses"],["2","De 6 meses a 2 años"],["3","Más de 2 años"]]},
    {id:"act",sec:"Sobre ti",t:"¿Cómo es tu día normal?",h:"Fuera del gym.",o:[["sentado","Sentado casi todo el día","Oficina, escuela, manejar"],["pie","De pie o caminando buena parte","Tienda, mesero, maestro"],["fisico","Trabajo físico pesado","Cargar, construcción, almacén"]]},
    {id:"lugar",sec:"Dónde y con qué",t:"¿Dónde vas a entrenar?",o:[["gym","En el gym","Con máquinas, poleas y pesos libres"],["casa","En casa"],["ambos","Las dos","Unos días gym y otros en casa"]]},
    {id:"equipo",sec:"Dónde y con qué",t:"¿Qué material tienes en casa?",h:"Elige todo lo que tengas. Con eso armamos tu rutina.",multi:1,none:"nada",when:function(a){return a.lugar&&a.lugar!=="gym"},o:[["manc","Mancuernas básicas"],["ligasC","Ligas cortas"],["ligasL","Ligas largas"],["tapete","Tapete"],["nada","Nada, solo mi cuerpo"]]},
    {id:"manc",sec:"Dónde y con qué",t:"¿Cómo son tus mancuernas?",when:function(a){return a.lugar!=="gym"&&(a.equipo||[]).indexOf("manc")>=0},o:[["par","Un solo par","Mismo peso para todo"],["varias","Dos o tres pares","Ligeras, medianas y pesadas"],["ajus","Ajustables","Puedo cambiar el peso"]]},
    /* v164: qué puede hacer hoy con su propio peso. De aquí arranca la escalera de cada patrón en casa
       (lagartija: pared → sillón → rodillas → completa → con mochila; sentadilla: a la silla → mochila al pecho → mochila en la espalda;
       búlgara y peso muerto: sin peso o pie atrás → con mochila o a una pierna). */
    {id:"lagart",sec:"Tu nivel",t:"¿Hasta dónde llegas en lagartijas?",h:"Elige la más difícil que puedes hacer 10 veces seguidas. De ahí arranca tu progresión.",when:function(a){return a.lugar&&a.lugar!=="gym"},
      o:[["1","En la pared","O todavía ninguna"],["2","Manos en el sillón","Inclinado, más fácil que en el piso"],["3","Con las rodillas apoyadas"],["4","Completas","En el piso, 10 seguidas"],["5","Completas, 15 o más fácil","Ya necesito peso extra"]]},
    {id:"sentad",sec:"Tu nivel",t:"¿Puedes hacer sentadillas sin peso?",h:"Bajando hasta que los muslos queden paralelos al piso.",when:function(a){return a.lugar&&a.lugar!=="gym"},
      o:[["0","Me cuesta","Me apoyo para pararme de una silla"],["1","Sí, 10 o más","Sin apoyarme"],["2","Sí, 20 o más fácil","Necesito peso para que me cueste"]]},
    {id:"equil",sec:"Tu nivel",t:"¿Puedes hacer zancadas sin perder el equilibrio?",h:"Un paso largo hacia adelante y bajar la rodilla de atrás.",when:function(a){return a.lugar&&a.lugar!=="gym"},
      o:[["1","Me tambaleo","Necesito apoyarme"],["2","Sí, sin problema","Firme con las dos piernas"]]},
    {id:"dias",sec:"Tu tiempo",t:"¿Cuántos días a la semana?",g:1,hf:function(a){return +a.exp<=1?"Para empezar, hasta 4 días: así te recuperas bien entre sesiones.":""},
      ofilter:function(a,o){return +a.exp>1||+o[0]<=4},o:[["2","2 días"],["3","3 días"],["4","4 días"],["5","5 días"],["6","6 días"]]},
    {id:"dur",sec:"Tu tiempo",t:"¿Cuánto tiempo tienes por sesión?",o:[["20","Express · 20–30 min","4 ejercicios básicos"],["45","Normal · 45–60 min","6 ejercicios en biseries"],["60","Completa · 60 min o más","6 ejercicios, más pesado y con calma"]]},
    {id:"prio",sec:"Tu rutina",t:"¿Qué quieres trabajar más?",h:"Toca hasta 4 grupos musculares. Les damos prioridad.",multi:1,max:4,none:"ning",g:1,o:[["gluteo","Femoral y glúteos"],["cuadriceps","Cuádriceps y aductores"],["pantorrilla","Pantorrilla"],["pecho","Pecho"],["espalda","Espalda"],["hombro","Hombro"],["brazos","Brazos"],["abdomen","Abdomen"],["ning","Todo parejo"]]},
    {id:"abs",sec:"Tu rutina",t:"¿Quieres abdomen al final?",when:function(a){return (a.prio||[]).indexOf("abdomen")<0},o:[["si","Sí, todos los días"],["alg","Algunos días","2 o 3 veces por semana"],["no","No"]]},
    {id:"cardio",sec:"Tu rutina",t:"¿Quieres cardio al terminar?",o:[["no","No"],["poco","Un poco","10–15 minutos"],["medio","Sí","20–30 minutos"]]},
    {id:"cmaq",sec:"Tu rutina",t:"¿En qué haces cardio?",when:function(a){return a.cardio&&a.cardio!=="no"},
      ofilter:function(a,o){return a.lugar==="casa"?(o[0]==="Bicicleta fija"||o[0]==="Caminar afuera"):true},
      o:[["Caminadora","Caminadora"],["Elíptica","Elíptica"],["Bicicleta fija","Bicicleta fija"],["Escaladora","Escaladora"],["Caminar afuera","Caminar afuera","Calle, parque"]]},
    {id:"parq",sec:"Seguridad",t:"¿Te pasa algo de esto?",h:"Solo para cuidarte. Elige todas las que apliquen.",multi:1,none:"ning",o:[["pecho","Dolor en el pecho al hacer esfuerzo"],["mareo","Mareos o desmayos"],["corazon","Problema del corazón o presión alta"],["embarazo","Embarazo o parto reciente"],["cirugia","Cirugía en los últimos 6 meses"],["ning","Ninguna"]]},
    {id:"zonas",sec:"Lesiones",t:"¿Tienes alguna molestia o lesión?",h:"Toca en el cuerpo dónde te molesta. Puedes elegir varias.",multi:1,none:"ning",g:1,o:[["hombro","Hombro"],["codo","Codo o muñeca"],["cuello","Cuello"],["espalda","Espalda baja"],["cadera","Cadera"],["rodilla","Rodilla"],["tobillo","Tobillo"],["ning","Ninguna"]]},
    {id:"nivel",sec:"Lesiones",t:"¿Qué tan fuerte es?",h:"Una respuesta por zona.",levels:1,when:function(a){return zonas(a).length>0}},
    {id:"lado",sec:"Lesiones",t:"¿De qué lado?",perZone:1,when:function(a){return !a.mapa},zf:function(a){return zonas(a).filter(function(z){return SIDED[z]})},
      zo:function(){return [["izq","Izquierdo"],["der","Derecho"],["ambos","Los dos"]]},g:1},
    {id:"mov",sec:"Lesiones",t:"¿Qué movimiento te duele?",h:"Solo quitamos de tu rutina lo que duele.",perZone:1,multi:1,none:"todo",
      zf:function(a){return zonas(a).filter(function(z){return (a.nivel||{})[z]&&(a.nivel||{})[z]!=="diag"})},
      zo:function(z){return MOV[z].map(function(m){return [m[0],m[1],m[2]]}).concat([["todo","Todo o no sé","Cuidamos la zona completa"]])}},
    {id:"cond",sec:"Lesiones",t:"¿Te han dicho que tienes alguna de estas?",h:"Si no sabes, elige la última.",multi:1,none:"ning",
      when:function(a){return COND.some(function(c){return zonas(a).indexOf(c[2])>=0})},
      ofilter:function(a,o){return o[0]==="ning"||zonas(a).indexOf(o[2])>=0},
      o:COND.map(function(c){return [c[0],c[1],c[2]]}).concat([["ning","Ninguna o no sé"]]),hideSub:1}
  ];
  var LVL=[["leve","Molestia leve","Lo siento, pero puedo entrenar"],["dolor","Duele al moverme","Ciertos movimientos me duelen"],["diag","Lesión diagnosticada","En tratamiento o con indicación médica"]];
  var ADAPT={
    hombro:{leve:"Press con agarre neutro y rango controlado; laterales solo hasta la altura del hombro.",dolor:"Sin press por encima de la cabeza ni fondos. Empujes en máquina con agarre neutro y remos para fortalecer la espalda alta."},
    codo:{leve:"Agarre neutro (martillo) en vez de barra recta; sin extensiones de tríceps tras nuca.",dolor:"Solo máquinas y mancuernas con agarre neutro; sin fondos ni curls con barra recta."},
    cuello:{leve:"Abdominales con manos en el pecho, sin jalar la cabeza; encogimientos ligeros.",dolor:"Sin encogimientos ni cargas sobre los hombros; ejercicios con respaldo."},
    espalda:{leve:"Peso muerto rumano ligero en vez de convencional; remo con apoyo de pecho.",dolor:"Sin carga sobre la columna (sentadilla con barra, peso muerto). Prensa, hip thrust y máquinas con respaldo. Abdomen solo de estabilidad (plancha), sin crunch."},
    cadera:{leve:"Sentadilla hasta donde no moleste; aductor ligero.",dolor:"Sin sentadilla profunda ni zancadas largas; puente de glúteo y prensa con rango corto."},
    rodilla:{leve:"Sentadilla a caja y prensa con rango cómodo; sin saltos.",dolor:"Sin sentadilla profunda ni zancadas; curl femoral, puente de glúteo y extensión de cuádriceps con poco peso y rango corto."},
    tobillo:{leve:"Sin saltos; cardio en bici o caminadora inclinada.",dolor:"Ejercicios sentados o en máquina; prensa en vez de zancadas; cardio en bici."}
  };
  var EMB=/press de (pecho|banca) con (barra|mancuernas)|press (plano|de banca)|acostado|hip thrust|^puente|crunch|coaster|declinado|sentadilla con barra|sentadilla libre|smith|hack|peso muerto|good morning|salto|burpee|trote|rusos|b[uú]lgara|una pierna/i;
  var DIAG="No se programan ejercicios con carga para esta zona hasta que un profesional dé el visto bueno. Se trabaja el resto del cuerpo.";
  /* Lesiones: patrones o nombres que no se programan según la zona y qué tan fuerte es (cuando no dijo qué movimiento duele) */
  var INJX={hombro:{dolor:[["empuje_v","hombro_lat","hombro_ant","fondos","apertura"],/fondos|tras nuca/i],diag:[["empuje_v","hombro_lat","hombro_ant","fondos","apertura","empuje_h","empuje_inc"],/fondos/i]},
    codo:{dolor:[[],/fondos|barra z|barra recta|con barra/i],diag:[["ext_codo","flex_codo"],/fondos/i]},
    cuello:{dolor:[["empuje_v"],/encogimiento/i],diag:[["empuje_v"],/encogimiento/i]},
    espalda:{dolor:[["bisagra","core_flex"],/peso muerto|sentadilla libre|goblet|sentadilla con mancuernas|remo inclinado|smith|b[uú]lgara|hip thrust con barra|coaster|declinado|rusos|le[nñ]ador/i],diag:[["bisagra","zancada","core_flex"],/peso muerto|sentadilla libre|goblet|sentadilla con mancuernas|remo inclinado|smith|b[uú]lgara|hip thrust|coaster|declinado|rusos|le[nñ]ador/i]},
    cadera:{dolor:[["zancada","abd_cadera"],/sentadilla libre|b[uú]lgara/i],diag:[["zancada","abd_cadera","sentadilla","bisagra","ext_cadera","patada"],null]},
    rodilla:{dolor:[["zancada"],/sentadilla|hack|b[uú]lgara|salto/i],diag:[["sentadilla","zancada","ext_rodilla","curl_fem"],null]},
    tobillo:{dolor:[["zancada"],/pantorrilla de pie|talones en step|sentadilla libre/i],diag:[["zancada","pantorrilla"],/pantorrilla de pie|talones|sentadilla libre/i]}};
  /* Patrones que tocan cada zona (para la nota "cuida tu…" y para preferir trabajo a una mano o una pierna) */
  var INJP={hombro:/empuje|hombro|apertura|jalon|remo/,codo:/codo|empuje|jalon|remo/,cuello:/empuje_v|core_flex/,espalda:/bisagra|sentadilla|remo/,cadera:/sentadilla|zancada|bisagra|abd_cadera|ext_cadera|patada/,rodilla:/sentadilla|zancada|ext_rodilla|curl_fem/,tobillo:/zancada|pantorrilla|sentadilla/};
  /* Músculos prioritarios → patrones que reciben una serie más (y un ejercicio extra donde quepa) */
  var PRIO={gluteo:["curl_fem","bisagra","ext_cadera","abd_cadera","patada","zancada"],cuadriceps:["sentadilla","ext_rodilla","zancada","add_cadera","adu_cadera"],pantorrilla:["pantorrilla"],pierna:["sentadilla","curl_fem","ext_rodilla","zancada"],pecho:["empuje_h","apertura"],espalda:["jalon_v","remo","hombro_post"],
    hombro:["hombro_lat","empuje_v","hombro_post"],brazos:["flex_codo","ext_codo"],abdomen:["core_estab","core_flex"]};
  function q1(id){return Q.filter(function(x){return x.id===id})[0]}
  function lab(id,v){var q=q1(id);var o=q&&q.o&&q.o.filter(function(x){return x[0]===v})[0];return o?o[1]:(id==="prio"&&v==="pierna"?"Pierna (anterior)": "")}
  function zonas(a){return (a.zonas||[]).filter(function(z){return z!=="ning"&&ZN[z]})}
  function riesgo(a){return (a.parq||[]).filter(function(p){return p!=="ning"})}
  /* v159: marcas que piden visto bueno médico antes de armar la rutina sola */
  function riesgoAlto(a){return riesgo(a).filter(function(p){return p==="pecho"||p==="mareo"||p==="embarazo"})}
  function diasOk(a){var d=Math.min(6,Math.max(2,+a.dias||3));return +a.exp<=1?Math.min(4,d):d}
  /* v159: cómo se arma cada sesión según el tiempo (propuesta de Diego):
     express 20–30: 4 básicos en 2 biseries de 3 series, 75 s entre biseries.
     45–60: 6 ejercicios en 3 biseries de 3 series, sin descanso dentro, 2 min entre biseries, 2–3 reps en reserva.
     60+: 6 ejercicios × 3 series sin biseries, 1–2 reps en reserva, 2 min en básicos y 90 s en aislamiento.
     Principiante o con cualquier marca de seguridad: nunca biseries (45 → 5 ejercicios normales), descanso mínimo 90 s. */
  function formato(a){var r=riesgo(a).length>0,nuevo=+a.exp<=1,seguro=r||nuevo,emb=riesgo(a).indexOf("embarazo")>=0,f;
    if(a.dur==="20")f={nEx:4,multi:true,ss:!seguro,sets:3,rest:seguro?90:75,restIso:seguro?90:75,rir:"2–3",
      txt:seguro?"4 ejercicios básicos, uno tras otro":"2 biseries de 3 series"};
    else if(a.dur==="45")f=seguro?{nEx:5,ss:false,sets:3,rest:90,restIso:60,rir:"2–3",txt:"5 ejercicios, series normales"}
      :{nEx:6,ss:true,sets:3,rest:120,restIso:120,rir:"2–3",txt:"3 biseries de 3 series · 2 min entre biseries"};
    else f={nEx:nuevo?5:6,ss:false,sets:3,rest:a.obj==="grasa"?90:120,restIso:a.obj==="grasa"?60:90,rir:nuevo?"2–3":"1–2",
      txt:(nuevo?"5":"6")+" ejercicios × 3 series · "+(a.obj==="grasa"?"90 s":"2 min")+" en básicos"};
    if(r){f.sets=2;f.rest=Math.max(f.rest,emb?120:90);f.restIso=Math.max(f.restIso,emb?120:90);f.rir="3+"}
    f.intens=f.rir==="1–2"?"Pesado: que te queden 1–2 reps":f.rir==="2–3"?"Media: que te queden 2–3 reps":"Suave: que te queden 3 o más reps";
    return f}
  function conds(a){return (a.cond||[]).map(function(v){return COND.filter(function(c){return c[0]===v})[0]}).filter(function(c){return c&&zonas(a).indexOf(c[2])>=0})}
  function movs(a,z){return ((a.mov||{})[z]||[]).filter(function(m){return m!=="todo"}).map(function(v){return MOV[z].filter(function(m){return m[0]===v})[0]}).filter(Boolean)}
  /* Reglas de la rutina según las lesiones: devuelve qué patrones y nombres se quitan, qué patrones conviene hacer
     a una mano / una pierna, y la nota de cuidado por patrón. */
  function reglas(a){
    var pats={},rx=[],uni={},notes=[];
    zonas(a).forEach(function(z){var lv=(a.nivel||{})[z]||"leve",ms=movs(a,z),side=(a.lado||{})[z];
      if(lv==="diag"){var r=INJX[z].diag;r[0].forEach(function(p){pats[p]=1});if(r[1])rx.push(r[1])}
      else if(lv==="dolor"){if(ms.length)ms.forEach(function(m){m[3].forEach(function(p){pats[p]=1});if(m[4])rx.push(m[4])});
        else{var d=INJX[z].dolor;d[0].forEach(function(p){pats[p]=1});if(d[1])rx.push(d[1])}}
      if(lv!=="diag"){var txt="Cuida tu "+ZN[z].toLowerCase()+ladoTxt(z,side)+": rango cómodo, sin dolor."+(lv==="leve"&&ms.length?" Ojo al "+ms.map(function(m){return m[1].toLowerCase()}).join(" y al ")+".":"");
        notes.push([INJP[z],txt])}
      if(side==="izq"||side==="der")uni[z]=INJP[z]});
    conds(a).forEach(function(c){c[3].forEach(function(p){pats[p]=1});if(c[4])rx.push(c[4]);if(c[0]==="escoliosis")uni.escoliosis=/./});
    /* v159: embarazo o parto reciente: sin abdominales de flexión, sin inclinarse con peso, nada boca arriba ni boca abajo,
       sin carga sobre la espalda ni impacto */
    if(riesgo(a).indexOf("embarazo")>=0){["core_flex","bisagra","zancada"].forEach(function(p){pats[p]=1});rx.push(EMB)}
    /* v159: 60+ que nunca ha entrenado: bisagra en máquina o hip thrust las primeras semanas, sin peso muerto libre */
    if(a.edad==="60"&&+a.exp<=1)rx.push(/peso muerto|good morning|sentadilla libre|sentadilla con barra/i);
    return{pats:pats,rx:rx,uni:uni,notes:notes,
      banned:function(L){return !!pats[L.pattern]||rx.some(function(r){return r.test(L.name||"")})},
      bannedPat:function(p){return !!pats[p]},
      note:function(p){return notes.filter(function(n){return n[0].test(p)}).map(function(n){return n[1]}).join(" ")},
      wantsUni:function(p){for(var k in uni)if(uni[k].test(p))return true;return false}}}
  /* Repeticiones al inicio: 50+ → 12-15; principiante → 10-12; fuerza con experiencia y menos de 40 → 6-8; resto 8-10 */
  function reps(a){if(riesgo(a).length||a.edad==="50"||a.edad==="60")return"12-15";if(+a.exp<=1||a.obj==="volver"||a.obj==="salud"||(+a.edadN&&+a.edadN<18))return"10-12";if(a.obj==="fuerza"&&+a.exp>=2&&(a.edad==="18"||a.edad==="30"))return"6-8";return"8-10"}
  function edadNum(a){return +a.edadN||{18:25,30:35,40:45,50:55,60:62}[a.edad]||""}
  function cardioPlan(a){if(!a.cardio||a.cardio==="no")return null;var m=a.cmaq||"";
    var z=a.nivel||{},imp=["rodilla","tobillo"].some(function(k){return zonas(a).indexOf(k)>=0&&z[k]&&z[k]!=="leve"});
    if(imp&&(m==="Caminadora"||m==="Escaladora"||m==="Caminar afuera"))m="Bicicleta fija";
    /* v159: con cualquier marca de seguridad, cardio suave y corto; con trabajo físico pesado, en días alternos */
    var r=riesgo(a).length>0;
    return{machine:m,min:a.cardio==="poco"||r?"15":"25",suave:r,alterno:a.act==="fisico"}}
  function desc(a,name){
    var ed={18:"de 18 a 29",30:"de 30 a 39",40:"de 40 a 49",50:"de 50 a 59",60:"de 60 o más"}[a.edad]||"";
    var ex=["que nunca ha entrenado con pesas","que lleva menos de 6 meses entrenando","con experiencia intermedia","con más de 2 años de experiencia"][+a.exp]||"";
    var ob={grasa:"bajar grasa sin perder músculo",musculo:"ganar músculo",fuerza:"ganar fuerza",salud:"mejorar su salud y condición",volver:"retomar el entrenamiento poco a poco"}[a.obj]||"entrenar";
    var dur={20:"sesiones express de 20 a 30 minutos",45:"sesiones de 45 a 60 minutos",60:"sesiones completas de una hora"}[a.dur]||"";
    var lug=a.lugar==="gym"?"en el gym":a.lugar==="casa"?"en casa":"entre el gym y su casa";
    var s=(name?name+": ":"")+(a.pers==="mujer"?"mujer ":a.pers==="hombre"?"hombre ":"persona ")+(a.edadN?"de "+a.edadN:ed)+" años "+ex+". Quiere "+ob+". Entrena "+diasOk(a)+" días a la semana "+lug+(dur?", con "+dur:"")+".";
    if(a.act)s+={sentado:" Pasa casi todo el día sentado.",pie:" Pasa buena parte del día de pie o caminando.",fisico:" Tiene un trabajo físico pesado."}[a.act]||"";
    if(a.lugar!=="gym"){var eq=a.equipo||[];s+=eq.indexOf("nada")>=0||!eq.length?" En casa solo usa su peso corporal.":" En casa tiene "+eq.map(function(x){return lab("equipo",x).toLowerCase()}).join(", ")+"."}
    if(a.lugar!=="gym"&&(a.lagart||a.sentad)){var nv=[];if(a.lagart)nv.push("lagartijas: "+lab("lagart",a.lagart).toLowerCase());if(a.sentad)nv.push("sentadilla sin peso: "+lab("sentad",a.sentad).toLowerCase());if(a.equil)nv.push("zancadas: "+lab("equil",a.equil).toLowerCase());s+=" Su nivel hoy, "+nv.join("; ")+"."}
    var pr=(a.prio||[]).filter(function(p){return p!=="ning"});if(pr.length)s+=" Quiere trabajar más "+pr.map(function(p){return lab("prio",p).toLowerCase()}).join(" y ")+".";
    var cp=cardioPlan(a);if(cp)s+=" Cardio al final: "+cp.min+" min"+(cp.machine?" en "+cp.machine.toLowerCase():"")+".";
    var z=zonas(a);s+=z.length?" Tiene molestias en "+z.map(function(x){var sd=(a.lado||{})[x];return ZN[x].toLowerCase()+(sd==="izq"||sd==="der"?" ("+ladoTxt(x,sd).trim()+")":"")}).join(", ")+", así que su rutina se adapta para proteger esas zonas.":" No reporta lesiones.";
    var c=conds(a);if(c.length)s+=" Le diagnosticaron: "+c.map(function(x){return x[1].toLowerCase()}).join(", ")+".";
    return s}
  function cuidados(a){
    var out=zonas(a).map(function(z){var n=(a.nivel||{})[z]||"leve",ms=movs(a,z),sd=(a.lado||{})[z];
      var zona=ZN[z]+(sd==="ambos"?" (los dos lados)":ladoTxt(z,sd));
      var txt=n==="diag"?DIAG:ms.length?(n==="dolor"?"Le duele: ":"Le molesta: ")+ms.map(function(m){return m[1].toLowerCase()}).join(", ")+"."+(n==="dolor"?" Se quitan solo esos movimientos.":" Rango cómodo en esos movimientos."):ADAPT[z][n];
      if(sd==="izq"||sd==="der")txt+=" Más trabajo a una mano o una pierna para cuidar el lado "+(sd==="izq"?"izquierdo":"derecho")+".";
      return{zona:zona,nivel:(LVL.filter(function(l){return l[0]===n})[0]||LVL[0])[1],txt:txt}});
    conds(a).forEach(function(c){out.push({zona:c[1],nivel:"Diagnóstico",txt:c[5]})});
    return out}
  // Los cuestionarios antiguos de clientes copiaban anim sin preguntar.
  function modelo3D(c,p){
    const valid=x=>x==="mujer"||x==="hombre"?x:null;
    const choice=p?.avatar3D;
    if(valid(choice?.value)&&(!choice.rev||choice.rev!==c?.animRef))return choice.value;
    if(c?.animRef&&valid(c.anim))return c.anim;
    return (p?.mode!=="cliente"&&valid(p?.a?.pers))||valid(c?.perfil?.a?.pers)||valid(c?.quiz?.pers)||valid(c?.anim)||valid(p?.a?.pers)||"hombre";
  }
  function syncModelo3D(model){
    document.querySelectorAll("#player iframe.anim3d").forEach(f=>{
      const url=new URL(f.dataset.currentSrc||f.src,document.baseURI);
      if(!url.searchParams.has("modelo")||url.searchParams.get("modelo")===model)return;
      url.searchParams.set("modelo",model);
      if(f.id==="mob-f"&&f.dataset.cur)url.searchParams.set("ej",f.dataset.cur);
      delete f.dataset.currentSrc;
      f.src=url.href;
    });
  }
  window.PERFIL={modelo3D,syncModelo3D,Q:Q,LVL:LVL,ZN:ZN,MOV:MOV,COND:COND,ADAPT:ADAPT,DIAG:DIAG,INJX:INJX,INJP:INJP,PRIO:PRIO,lab:lab,zonas:zonas,riesgo:riesgo,conds:conds,reglas:reglas,
    reps:reps,edadNum:edadNum,cardioPlan:cardioPlan,desc:desc,cuidados:cuidados,riesgoAlto:riesgoAlto,diasOk:diasOk,formato:formato,EMB:EMB,V:3};
})();
