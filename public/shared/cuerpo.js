/* v161: mapa muscular (frente y espalda, hombre o mujer) para el cuestionario de Reps, estilo lámina anatómica:
   silueta gris con cada músculo separado por líneas.
   CUERPO.svg(sexo, vista, modo, on)
   - modo "zonas": zonas tocables (data-bz="rodilla:izq", "cuello", "espalda") que se ponen rojas.
   - modo "musculos": músculos tocables (data-bm="pecho", …) que se ponen verdes.
   - modo "ver": solo la figura.
   Se dibuja la mitad izquierda de la pantalla y se refleja. De frente, la izquierda de la pantalla es el lado derecho
   de la persona; de espalda, el izquierdo. La figura de mujer sale de la misma, ajustando el ancho por altura
   (hombros y cintura más angostos, cadera más ancha). */
(function(){
  /* [forma, clave en modo músculos, clave en modo zonas ("*" = lleva lado), 1 = va al centro (no se refleja), líneas] */
  var FRENTE=[
    ["M100,8 C114,8 122,19 121,33 C120,46 112,56 100,57 C88,56 80,46 79,33 C78,19 86,8 100,8Z",0,0,1],
    ["M91,52 C93,58 93,64 88,70 L112,70 C107,64 107,58 109,52Z",0,"cuello",1],
    ["M88,68 L100,72 L100,80 L70,80 C76,76 82,72 88,68Z","espalda"],
    ["M100,80 L70,80 C69,88 68,94 66,100 C65,110 70,118 80,121 C89,123 96,121 100,118Z","pecho"],
    ["M66,100 C65,112 70,120 80,121 C74,128 70,138 70,152 C68,136 66,118 66,100Z","abdomen"],
    ["M80,121 L87,121 L86,186 C82,192 77,198 73,203 C71,186 70,168 70,152 C70,138 74,127 80,121Z","abdomen"],
    ["M87,121 C91,123 96,123 100,122 L100,194 C95,195 90,192 86,186Z","abdomen",0,0,"M88,138 H100 M88,154 H100 M88,170 H100"],
    ["M73,203 C82,211 92,216 100,218 L100,236 C92,230 80,222 70,214Z",0],
    ["M70,79 C58,78 49,86 47,100 C46,108 47,115 49,121 C53,112 58,104 66,99 C68,93 69,86 70,79Z","hombro","hombro*"],
    ["M49,121 C45,136 42,152 40,170 L56,173 C59,154 62,136 66,100 C58,104 53,112 49,121Z","brazos"],
    ["M40,170 C36,190 33,214 33,236 L43,238 C46,216 52,196 56,173Z","brazos",0,0,"M47,176 C43,196 40,214 38,234"],
    ["M33,236 C28,244 26,256 29,266 C33,271 40,269 42,262 C45,252 45,244 43,238Z",0],
    ["M70,214 C64,240 64,282 71,314 C79,320 90,320 96,313 C98,284 99,256 100,236 C92,230 80,222 70,214Z","pierna",0,0,"M78,226 C76,260 78,290 84,312 M92,236 C88,262 88,290 90,314"],
    ["M71,314 C79,320 90,320 96,313 L95,330 C88,335 79,335 74,330Z",0,"rodilla*"],
    ["M74,330 C70,356 72,382 77,404 L90,404 C94,382 96,356 95,330Z","pierna",0,0,"M86,336 C84,360 84,384 85,402"],
    ["M77,404 C73,410 71,418 74,425 L92,425 C94,417 92,409 90,404Z",0]];
  var ESPALDA=[
    ["M100,8 C114,8 122,19 121,33 C120,46 112,56 100,57 C88,56 80,46 79,33 C78,19 86,8 100,8Z",0,0,1],
    ["M91,52 C93,58 93,64 88,70 L112,70 C107,64 107,58 109,52Z",0,"cuello",1],
    ["M70,79 C69,92 68,106 70,118 C80,122 90,132 98,150 L100,150 C92,108 82,86 70,79Z","espalda"],
    ["M70,118 C80,122 90,132 98,150 L92,198 C86,199 80,201 73,203 C71,186 70,168 70,152 C69,140 69,128 70,118Z","espalda"],
    ["M88,66 L100,60 L100,150 C92,108 82,86 70,79Z","espalda"],
    ["M92,150 L100,150 L100,201 C96,201 93,200 90,198Z","espalda","espalda"],
    ["M100,200 C92,202 82,202 73,203 C66,214 65,234 72,247 C82,256 95,254 100,246Z","gluteo"],
    ["M70,79 C58,78 49,86 47,100 C46,108 47,115 49,121 C53,112 58,104 66,99 C68,93 69,86 70,79Z","hombro","hombro*"],
    ["M49,121 C45,136 42,152 40,170 L56,173 C59,154 62,136 66,100 C58,104 53,112 49,121Z","brazos",0,0,"M55,112 C50,130 48,150 49,168"],
    ["M40,170 C36,190 33,214 33,236 L43,238 C46,216 52,196 56,173Z","brazos"],
    ["M33,236 C28,244 26,256 29,266 C33,271 40,269 42,262 C45,252 45,244 43,238Z",0],
    ["M72,247 C66,270 68,296 71,314 C79,320 90,320 96,313 C98,290 99,268 100,250 C94,256 82,256 72,247Z","pierna",0,0,"M86,256 C84,280 84,300 86,316"],
    ["M71,314 C79,320 90,320 96,313 L95,330 C88,335 79,335 74,330Z",0,"rodilla*"],
    ["M74,330 C68,346 69,366 76,382 C82,388 90,388 94,380 C97,364 97,346 95,330Z","pierna",0,0,"M85,334 C84,350 84,366 85,384"],
    ["M76,382 C82,388 90,388 94,380 L90,404 L77,404Z","pierna"],
    ["M77,404 C74,410 74,418 78,422 L90,422 C93,416 92,408 90,404Z",0]];
  var BUSTO="M99,98 C99,112 92,121 82,121 C73,121 68,114 69,105 C76,100 88,98 99,98Z";
  /* articulaciones sin forma propia: [x, y, radio, zona] */
  var JOINT=[[48,172,7.5,"codo"],[38,237,6.5,"codo"],[76,212,9,"cadera"],[83,405,7,"tobillo"]];
  var KY=[0,60,78,110,150,190,214,250,320,400,440],KF=[.94,.94,.87,.86,.83,.84,1.07,1.06,1,.95,.95];
  function kf(y){for(var i=1;i<KY.length;i++)if(y<=KY[i]){var t=(y-KY[i-1])/(KY[i]-KY[i-1]);return KF[i-1]+t*(KF[i]-KF[i-1])}return KF[KF.length-1]}
  function hline(d){var y=0;return d.replace(/M(-?[\d.]+),(-?[\d.]+)|H(-?[\d.]+)/g,function(m,x,yy,hx){if(x!=null){y=+yy;return m}return "L"+hx+","+y})}
  function warp(d,fem,mir){return d.replace(/(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)/g,function(_,x,y){x=+x;y=+y;
    if(fem)x=100+(x-100)*kf(y);if(mir)x=200-x;return x.toFixed(1)+","+y})}
  function svg(sexo,vista,modo,on){
    var fem=sexo==="mujer",back=vista==="espalda",L=back?ESPALDA:FRENTE,o=[],deco=[];on=on||function(){return false};
    function side(mir){return mir===back?"izq":"der"}
    function el(d,mk,zk,mir){var cls="p",at="";
      if(modo==="musculos"&&mk){cls+=" z"+(on(mk)?" on":"");at=' data-bm="'+mk+'"'}
      if(modo==="zonas"&&zk){var k=zk.slice(-1)==="*"?zk.slice(0,-1)+":"+side(mir):zk;cls+=" z"+(on(k)?" on":"");at=' data-bz="'+k+'"'}
      return '<path class="'+cls+'"'+at+' d="'+warp(d,fem,mir)+'"/>'}
    L.forEach(function(s){o.push(el(s[0],s[1],s[2],false));if(!s[3])o.push(el(s[0],s[1],s[2],true));
      if(s[4]){var h=hline(s[4]);deco.push(warp(h,fem,false));deco.push(warp(h,fem,true))}});
    if(fem&&!back)[false,true].forEach(function(m){o.push(el(BUSTO,"pecho",0,m))});
    if(modo==="zonas")JOINT.forEach(function(j){[false,true].forEach(function(m){var x=fem?100+(j[0]-100)*kf(j[1]):j[0];if(m)x=200-x;
      var k=j[3]+":"+side(m);o.push('<circle class="p z j'+(on(k)?" on":"")+'" data-bz="'+k+'" cx="'+x.toFixed(1)+'" cy="'+j[1]+'" r="'+j[2]+'"/>')})});
    return '<svg class="bd" viewBox="20 2 160 428" role="img" aria-label="Cuerpo '+(back?"de espalda":"de frente")+'">'+o.join("")+
      '<path class="ln" d="'+deco.join(" ")+'"/></svg>'}
  window.CUERPO={svg:svg};
})();
