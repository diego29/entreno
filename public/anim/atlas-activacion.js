/* Reps • anatomical activation shared by both animated viewers.
   The atlas field is sampled in the undeformed body, never in camera space. */
(function(){
'use strict';
const ids={"pec":[1,2,3],"pecSup":[1],"deltAnt":[4],"deltLat":[5],"deltPost":[6],"biceps":[7,8],"braquial":[9],"triceps":[10,11,12],"braquiorradial":[13],"flexores":[14],"extensores":[15],"trapSup":[16],"espalda":[17,18],"dorsal":[19,21],"infraespinoso":[20],"erectores":[22],"abdomen":[23,24],"oblicuos":[25],"serrato":[26],"gluteo":[27],"gluteoMed":[28],"cuadriceps":[29,30,31],"sartorio":[32],"aductores":[33,34,35],"isquios":[36,37,38],"gemelos":[39,40],"soleo":[41],"tibial":[42],"peroneos":[43],"trapInf":[18],"deltoides":[4,5,6]};
const models=new Map();
async function load(model){
 if(!models.has(model))models.set(model,decode(model).catch(error=>{
   console.warn('Atlas no disponible, usando activación de respaldo',error);
   models.delete(model);return null;
 }));
 return models.get(model);
}
async function decode(model){
 const blocks=await Promise.all([0,1,2,3].map(async i=>{
   const r=await fetch('../atlas/'+model+'36-'+i+'.bin');
   if(!r.ok)throw Error('Atlas '+r.status);
   return r.arrayBuffer()
 }));
 const b=new Blob(blocks);
 const data=typeof DecompressionStream==='function'
   ?new Uint8Array(await new Response(b.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())
   :fflate.gunzipSync(new Uint8Array(await b.arrayBuffer()));
 const n=101*409*93,w=2048,h=Math.ceil(n/w);
 if(data.length!==n*2)throw Error('Campo anatómico incompleto');
 const rgba=new Uint8Array(w*h*4);
 for(let i=0;i<n;i++){rgba[i*4]=data[i*2];rgba[i*4+3]=data[i*2+1]}
 return texture(rgba,w,h)
}
function texture(bytes,w,h){
 const t=new THREE.DataTexture(bytes,w,h,THREE.RGBAFormat);
 t.magFilter=t.minFilter=THREE.NearestFilter;t.generateMipmaps=false;t.needsUpdate=true;return t
}
// Convert the rig's neutral T pose to the two A-pose atlas coordinate systems.
// Coordinates are fixed on the skin before morph targets and bone animation.
function register(out,i,v,height,f){
 const side=v.x<0?-1:1,x=Math.abs(v.x)*100/height,y=v.y*100/height-50,z=v.z*100/height;
 const lerp=(a,b,t)=>a+(b-a)*t;
 const smooth=t=>{t=Math.max(0,Math.min(1,t));return t*t*(3-2*t)};
 const bend=(a,b,c,d)=>lerp(a,b,smooth((y-c)/(d-c)));
 // Origin of the rig is centered between the back of the heel and the toes.
 let X=x*bend(f?1:.94,f?1:.98,-17,0),Y=y,Z=z+(f?2.21:.72);
 if(f)Z+=bend(-3.2,0,-43,-25)+bend(0,-2.2,-21,0)+bend(0,-2.7,0,23);
 else Z+=bend(-2,2.65,-43,-20)+bend(0,-3,-19,-3)+bend(0,-2.05,-5,26);
 const shoulder=f?9.6:11.6;
 const arm=smooth((x-shoulder+2.4)/4.8)*smooth((y-(f?17:19))/5);
 if(arm>0){
   const u=x-shoulder,t=smooth(u/15),radial=y-(f?26.6:28.4)-1.9*t;
   const aX=(f?10.7:13.3)+.302*u+.97*radial;
   const aY=(f?26.2:28.2)-.985*u+.255*radial;
   const aZ=z+(f?2.21:.72)-(f?3.45:2.8)+smooth((u-14)/13)*(f?1.65:2.45);
   X=lerp(X,aX,arm);Y=lerp(Y,aY,arm);Z=lerp(Z,aZ,arm);
 }
 out[i*4]=side*X*.01;out[i*4+3]=arm;out[i*4+1]=Y*.01;out[i*4+2]=Z*.01;
}
const fragment=`
varying vec4 vReps;
uniform sampler2D fieldTex,selectionTex;
uniform float female,repsEffort,repsOn,repsSide;
const vec2 atlasSize=vec2(2048.,1876.);
const vec3 gridSize=vec3(101.,409.,93.),gridOrigin=vec3(0.,-.51,-.115);
const float gridStep=.0025,distMax=.015,fasciaWidth=.046,spineWidth=.0022,albaWidth=.0018,tendonWidth=.0014;
vec2 cell(vec3 i){float j=i.x+gridSize.x*(i.y+gridSize.y*i.z);vec2 uv=(vec2(mod(j,atlasSize.x),floor(j/atlasSize.x))+.5)/atlasSize;vec4 t=texture2D(fieldTex,uv);return vec2(floor(t.r*255.+.5),t.a*distMax);}
float enabled(float id){return texture2D(selectionTex,vec2((id+.5)/64.,.5)).r;}
float sd(vec2 t,float id){return (abs(t.x-id)<.1?1.:-1.)*t.y;}
float atlasPower=0.;
float field(vec3 p){vec3 g=clamp((vec3(abs(p.x),p.y,p.z)-gridOrigin)/gridStep,vec3(0.),gridSize-vec3(1.001));vec3 i=floor(g),f=fract(g),b=1.-f;
vec2 a=cell(i),c=cell(i+vec3(1,0,0)),d=cell(i+vec3(0,1,0)),e=cell(i+vec3(1,1,0)),h=cell(i+vec3(0,0,1)),j=cell(i+vec3(1,0,1)),k=cell(i+vec3(0,1,1)),l=cell(i+vec3(1,1,1));
vec4 w=vec4(b.x*b.y,b.y*f.x,b.x*f.y,f.x*f.y)*b.z, v=vec4(b.x*b.y,b.y*f.x,b.x*f.y,f.x*f.y)*f.z;
// Nearest lattice sample supplies one candidate. A competing label supplies the other.
vec2 near0=mix(mix(mix(a,c,step(.5,f.x)),mix(d,e,step(.5,f.x)),step(.5,f.y)),mix(mix(h,j,step(.5,f.x)),mix(k,l,step(.5,f.x)),step(.5,f.y)),step(.5,f.z));float id=near0.x,other=id,score=-1.;
${['a','c','d','e','h','j','k','l'].map((n,i)=>`if(abs(${n}.x-id)>.1&&${i<4?'w':'v'}.${'xyzw'[i%4]}>score){score=${i<4?'w':'v'}.${'xyzw'[i%4]};other=${n}.x;}`).join('\n')}
float s1=dot(w,vec4(sd(a,id),sd(c,id),sd(d,id),sd(e,id)))+dot(v,vec4(sd(h,id),sd(j,id),sd(k,id),sd(l,id)));
float s2=dot(w,vec4(sd(a,other),sd(c,other),sd(d,other),sd(e,other)))+dot(v,vec4(sd(h,other),sd(j,other),sd(k,other),sd(l,other)));
float label=s1>=s2?id:other;
atlasPower=enabled(label);
// Prevent transfer across the armpit, the inner thigh or the wrist.
if((label>=7. && label<=15. && vReps.w<.5) ||
   (label>=16. && label<=43. && vReps.w>.75))atlasPower=0.;
return max(s1,s2);}
float ell(vec2 p,vec2 c,vec2 r){return (length((p-c)/r)-1.)*min(r.x,r.y);}
float windowCut(float line,float y,float lo,float hi){return max(line,max(lo-y,y-hi));}
float anatomy(vec3 p,float d){float x=abs(p.x),y=p.y,z=p.z;float f=female;float top=mix(.207,.174,f),bottom=mix(.012,-.010,f),rw=mix(.044,.036,f);float u=x/rw;
// Anterior midline, continuous in model coordinates (not triangle IDs).
float sternum=windowCut(x-albaWidth,y,bottom,mix(.343,.310,f));d=min(d,max(sternum,.016-z));
// Rectus: symmetric analytic envelope and tendinous intersections. Override only
// its central anterior footprint; preserve adjacent obliques/serratus selection.
float rectTop=top+.04*((x/mix(.107,.092,f)-.38)*(x/mix(.107,.092,f)-.38));
float rectW=rw*(.84+.16*smoothstep(.035,.11,y));float rect=min(min(rectW-x,y-bottom),min(rectTop-y,z-.035));
float middle=mix(.120,.091,f)+.004*u*u;float partD=abs(y-middle);
// Preserve outside field; insert smooth rectus interior with no arbitrary holes.
if(rect>.001&&vReps.w<.5)atlasPower=enabled(y>middle?23.:24.);
float rectPaint=min(rect,partD);d=mix(d,rectPaint,smoothstep(-.001,.003,rect));
float rows=min(abs(y-(mix(.164,.128,f)+.004*u*u)),min(abs(y-middle),abs(y-(mix(.070,.048,f)+.004*u*u))))-tendonWidth;
float rowCut=max(rows,max(-rect,.029-z));d=min(d,rowCut);d=min(d,max(sternum,.016-z));
// Posterior fascia: broad softened diamond and continuous spine / sacral slit.
float fc=mix(.077,.064,f),fh=mix(.084,.077,f),fw=fasciaWidth*mix(1.,.91,f);
float diamond=(sqrt(x*x+.000002)/fw+sqrt((y-fc)*(y-fc)+.000003)/fh-1.)*fw;
float backGate=z+.018;
float sidePatch=min(-ell(vec2(x,y),vec2(mix(.078,.068,f),mix(.117,.101,f)),vec2(.019,.028)), -.012-z);if(sidePatch>d&&vReps.w<.5){d=sidePatch;atlasPower=enabled(19.);}
d=min(d,max(diamond,backGate));
float sp=windowCut(x-spineWidth*(.85+.35*smoothstep(.14,.32,y)),y,mix(-.045,-.055,f),mix(.366,.337,f));d=min(d,max(sp,backGate));
// Tapered joint exclusion regions, with curved rather than constant-Y ends.
float kx=mix(.076,.068,f),ky=mix(-.187,-.208,f);float knee=ell(vec2(x,y),vec2(kx,ky),vec2(.031,.021));d=min(d,knee);
float ex=mix(.174,.152,f),ey=mix(.154,.124,f);float elbowLine=abs(y-ey+.28*(x-ex)+.0015*((x-ex)/.035)*((x-ex)/.035))-.006;float elbow=max(elbowLine,mix(.116,.103,f)-x);d=min(d,elbow);
// Wrist and ankle: tapered terminal envelopes, no red on hands/Achilles.
float wrist=y-mix(.041,.007,f)+.28*(x-mix(.208,.191,f));d=min(d,max(wrist,mix(.159,.145,f)-x));
float ax=mix(.096,.087,f);float calfEnd=mix(-.367,-.371,f)+.017*exp(-((x-ax)*(x-ax)/(.017*.017)))+.006*(1.-smoothstep(-.075,-.04,z));d=min(d,max(y-calfEnd,y+.25));
// The preceding max gate must apply only below the knee, not the upper body.
return d;}
vec3 repsActivation(){
 vec3 p=vReps.xyz;
 float d=field(p);
 d=anatomy(p,d);
 float edge=clamp(.7*fwidth(d),.00025,.002);
 float fill=smoothstep(.00062-edge,.00062+edge,d);
 if(repsSide*p.x<0. && atlasPower>.25)atlasPower=0.;
 float strength=atlasPower*clamp(repsEffort,0.,1.)*fill;
 float core=smoothstep(.001,.014,d);
 return mix(vec3(.155,.165,.185),vec3(.72+.2*core,.014,.009),strength);
}
`;
function bind(mesh,positions,field,model){
 if(!field)return null;
 const table=new Uint8Array(64*4),selection=texture(table,64,1);
 const uniforms={fieldTex:{value:field},selectionTex:{value:selection},female:{value:+(model==='mujer')},repsEffort:{value:1},repsOn:{value:1},repsSide:{value:0}};
 mesh.geometry.setAttribute('repsRest',new THREE.BufferAttribute(positions,4));
 const mt=mesh.material,previous=mt.onBeforeCompile;
 mt.onBeforeCompile=function(shader,renderer){
   previous.call(this,shader,renderer);
   Object.assign(shader.uniforms,uniforms);
   shader.vertexShader='attribute vec4 repsRest;varying vec4 vReps;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvReps=repsRest;');
   shader.fragmentShader=fragment+'\n'+shader.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\nif(repsOn>.5)diffuseColor.rgb=repsActivation();');
 };
 mt.customProgramCacheKey=()=> 'reps-atlas-314';
 mt.needsUpdate=true;
 return {
  set(mu){
   table.fill(0);
   this.joint=Object.keys(mu).some(key=>key.startsWith('j'));
   uniforms.repsOn.value=this.joint?0:1;
   for(const [key,force] of Object.entries(mu))for(const id of ids[key]||[]){
     table[id*4]=Math.max(table[id*4],Math.round(255*Math.max(0,Math.min(1,force))));
   }
   selection.needsUpdate=true;
  },
  pulse(k,side=0){uniforms.repsEffort.value=k;uniforms.repsSide.value=side}
 };
}
window.RepsAtlas={load,register,bind};
})();