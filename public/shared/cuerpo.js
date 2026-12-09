/* v160: cuerpo humano estilizado (frente y espalda, hombre o mujer) para el cuestionario de Reps.
   CUERPO.svg(sexo, vista, modo, on) devuelve el SVG.
   - modo "zonas": articulaciones tocables (data-bz="rodilla:izq", "cuello", "espalda") que se ponen rojas.
   - modo "musculos": músculos tocables (data-bm="pecho", …) que se ponen verdes.
   - modo "ver": solo la silueta (sin nada tocable).
   on(clave) dice si una zona o músculo está marcado. Frente: la izquierda de la pantalla es el lado derecho de la persona. */
(function(){
  var P={hombre:{tt:40,sh:42,w:27,h:31,arm:55,leg:15,tw:28},mujer:{tt:35,sh:37,w:23,h:34,arm:49,leg:17,tw:30}};
  var C=100;
  function E(tag,at){var s="<"+tag;for(var k in at)if(at[k]!=null)s+=" "+k+'="'+at[k]+'"';return s+"/>"}
  function svg(sexo,vista,modo,on){
    var p=P[sexo==="mujer"?"mujer":"hombre"],back=vista==="espalda",fem=sexo==="mujer";on=on||function(){return false};
    var o=[],tt=p.tt,w=p.w,h=p.h;
    /* lado de la persona según de qué lado de la pantalla está */
    function side(sx){return (sx<0)===back?"izq":"der"}   // sx<0 = mitad izquierda de la pantalla
    function cls(base,key,kind){var c=base;if(key&&modo===kind){c+=" z";if(on(key))c+=" on"}return c}
    function part(tag,at,key,kind){var a={};for(var k in at)a[k]=at[k];a["class"]=cls(at["class"]||"p",key,kind);
      if(key&&modo===kind)a[kind==="zonas"?"data-bz":"data-bm"]=key;return E(tag,a)}
    /* cabeza y cuello */
    if(fem)o.push(E("ellipse",{cx:C,cy:back?20:15,rx:back?14:10,ry:back?12:7,"class":"p hair"}));
    o.push(E("ellipse",{cx:C,cy:34,rx:17,ry:21,"class":"p"}));
    if(fem&&back)o.push(E("path",{d:"M"+(C-6)+",48 Q"+C+",72 "+(C+6)+",48 Z","class":"p hair"}));
    /* torso */
    var torso="M"+(C-tt+6)+",66 Q"+C+",60 "+(C+tt-6)+",66 L"+(C+tt)+",78 Q"+(C+tt-1)+",128 "+(C+w)+",178 L"+(C+h)+",212 L"+(C+h-3)+",240 L"+C+",246 L"+(C-h+3)+",240 L"+(C-h)+",212 L"+(C-w)+",178 Q"+(C-tt+1)+",128 "+(C-tt)+",78 Z";
    o.push(E("path",{d:torso,"class":"p"}));
    o.push(part("rect",{x:C-8,y:50,width:16,height:18,rx:5},"cuello","zonas"));
    if(!back){
      /* pecho y abdomen */
      [-1,1].forEach(function(s){var x1=C+s*2,x2=C+s*(tt-10);
        o.push(part("path",{d:"M"+x1+",80 L"+x1+",112 Q"+(C+s*16)+",120 "+x2+",106 Q"+(C+s*(tt-6))+",88 "+(C+s*(tt-12))+",80 Z"},"pecho","musculos"));
        if(fem)o.push(part("ellipse",{cx:C+s*13,cy:106,rx:12,ry:10},"pecho","musculos"))});
      o.push(part("rect",{x:C-15,y:120,width:30,height:56,rx:9},"abdomen","musculos"));
      if(modo==="musculos")o.push('<path class="ln" d="M'+C+',124 V172 M'+(C-12)+',138 H'+(C+12)+' M'+(C-12)+',156 H'+(C+12)+'"/>');
    }else{
      /* espalda alta (dorsales y trapecio) y espalda baja */
      [-1,1].forEach(function(s){o.push(part("path",{d:"M"+(C+s*2)+",70 L"+(C+s*(tt-8))+",74 Q"+(C+s*(tt-2))+",120 "+(C+s*(w+1))+",160 L"+(C+s*2)+",166 Z"},"espalda","musculos"))});
      o.push(part("rect",{x:C-w+5,y:170,width:(w-5)*2,height:28,rx:10},modo==="zonas"?"espalda":"espalda",modo==="zonas"?"zonas":"musculos"));
    }
    [-1,1].forEach(function(s){var sd=side(s);
      /* brazo */
      var ax=C+s*p.arm,rot=-s*6,er=rot*Math.PI/180,ex=ax-64*Math.sin(er),ey=94+64*Math.cos(er);
      o.push(part("rect",{x:ax-9,y:94,width:18,height:64,rx:9,transform:"rotate("+rot+" "+ax+" 94)"},"brazos","musculos"));
      o.push(part("rect",{x:ex-8,y:ey,width:16,height:58,rx:8,transform:"rotate("+(-s*4)+" "+ex.toFixed(1)+" "+ey.toFixed(1)+")"},"brazos","musculos"));
      var wx=ex+s*4,wy=ey+58;
      o.push(E("ellipse",{cx:(wx+s*1).toFixed(1),cy:(wy+10).toFixed(1),rx:7,ry:10,"class":"p"}));
      o.push(part("ellipse",{cx:C+s*p.sh,cy:82,rx:13,ry:15},modo==="zonas"?"hombro:"+sd:"hombro",modo==="zonas"?"zonas":"musculos"));
      /* pierna */
      var lx=C+s*p.leg;
      o.push(part("rect",{x:lx-p.tw/2,y:214,width:p.tw,height:96,rx:14},"pierna","musculos"));
      o.push(part("rect",{x:lx-10,y:322,width:20,height:74,rx:10},"pierna","musculos"));
      o.push(E("ellipse",{cx:lx+s*3,cy:408,rx:11,ry:6,"class":"p"}));
      if(modo==="zonas"){
        o.push(part("circle",{cx:ex.toFixed(1),cy:ey.toFixed(1),r:9},"codo:"+sd,"zonas"));
        o.push(part("circle",{cx:wx.toFixed(1),cy:wy.toFixed(1),r:7},"codo:"+sd,"zonas"));
        o.push(part("circle",{cx:C+s*(h-8),cy:216,r:11},"cadera:"+sd,"zonas"));
        o.push(part("circle",{cx:lx,cy:316,r:12},"rodilla:"+sd,"zonas"));
        o.push(part("circle",{cx:lx,cy:398,r:8},"tobillo:"+sd,"zonas"));
      }else{
        o.push(E("circle",{cx:lx,cy:316,r:10,"class":"p"}));
      }
    });
    /* glúteos encima de las piernas para que se vean completos */
    if(back)[-1,1].forEach(function(s){o.push(part("path",{d:"M"+(C+s*1)+",206 Q"+(C+s*(h+2))+",200 "+(C+s*(h-1))+",232 Q"+(C+s*(h-6))+",250 "+(C+s*1)+",244 Z"},"gluteo","musculos"))});
    return '<svg class="bd" viewBox="12 -4 176 424" role="img" aria-label="Cuerpo '+(back?"de espalda":"de frente")+'">'+o.join("")+"</svg>"}
  window.CUERPO={svg:svg};
})();
