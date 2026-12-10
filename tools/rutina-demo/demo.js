/* Reps · demo sin servidor: reemplaza la conexión con Firebase por datos de ejemplo en memoria.
   ?id=pierna  → Laura, 45 años, día de pierna en gym (calentamiento obligatorio por edad)
   ?id=alta    → Marco, 28 años, día de parte alta en gym (calentamiento opcional, laterales con 3 lb) */
(function(){
var q=new URLSearchParams(location.search),CID=q.get("id")==="alta"?"alta":"pierna";
try{localStorage.removeItem("mi-entreno-pausa");localStorage.setItem("mi-entreno",JSON.stringify({clientId:CID}));sessionStorage.setItem("reps-perfil-later","1")}catch(e){}
var DK=["dom","lun","mar","mie","jue","vie","sab"],today=new Date(),tk=DK[today.getDay()];
function iso(d){return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0")}
function ago(n){var d=new Date(today);d.setDate(d.getDate()-n);return d}
function E(name,img,pattern,sets,reps,rest,w,x){return Object.assign({name:name,img:"anim:"+img,pattern:pattern,sets:String(sets),reps:reps,rest:String(rest),weight:String(w),unit:"lb"},x||{})}
var BAR={load:"plates2",bar:45},DB={equip:"db"};
var C={
 pierna:{client:{name:"Laura (ejemplo)",anim:"mujer",age:45,goal:"Ganar fuerza",title:"Pierna",ex:[
   E("Sentadilla libre con barra","sentadilla-libre","sentadilla",3,"8-10",120,95,BAR),
   E("Peso muerto rumano con barra","peso-muerto-barra","bisagra",3,"8-10",120,85,BAR),
   E("Curl femoral acostado","curl-femoral-acostado","curl_fem",3,"10-12",90,50),
   E("Pantorrilla de pie en máquina","pantorrilla-de-pie","pantorrilla",3,"12-15",60,70)]},
   hist:[[[8,95],[8,95],[7,95]],[[9,85],[8,85],[8,85]],[[11,50],[10,50],[10,50]],[[14,70],[13,70],[12,70]]]},
 alta:{client:{name:"Marco (ejemplo)",anim:"hombre",age:28,goal:"Ganar músculo",title:"Parte alta",ex:[
   E("Press de pecho con barra","press-pecho-barra","empuje_h",3,"8-10",120,155,BAR),
   E("Jalón al pecho con agarre abierto","jalon-pecho-abierto-barra","jalon_v",3,"10-12",90,130),
   E("Press de hombro con mancuernas en banco","press-hombro-mancuernas-banco","empuje_v",3,"10-12",90,45,DB),
   E("Elevación lateral con mancuernas","elevacion-lateral-mancuernas","hombro_lat",3,"12-15",60,25,DB),
   E("Extensión de tríceps en polea con soga","extension-triceps-polea-soga","ext_codo",3,"12-15",60,50)]},
   hist:[[[8,155],[8,155],[7,155]],[[11,130],[10,130],[10,130]],[[10,45],[10,45],[9,45]],[[12,25],[12,25],[11,25]],[[13,50],[12,50],[12,50]]]}
}[CID];
var S={};
S["meta/profile"]={name:"Diego"};
S["links/demo"]={clientId:CID,code:"DEMO"};
S["perfiles/"+CID]={v:3};
var rt={};rt[tk]={title:C.client.title,exercises:C.client.ex};
S["clients/"+CID]={name:C.client.name,anim:C.client.anim,age:C.client.age,goal:C.client.goal,note:"",code:"DEMO",routine:rt,progMode:"auto",
  quiz:{lugar:"gym",zonas:[],v:3},perfil:{v:3},createdAt:ago(30).getTime()};
[14,7].forEach(function(n,j){var d=ago(n),dt=iso(d),t=d.getTime();
  C.client.ex.forEach(function(e,i){var w=+e.weight;S["logs/h"+j+"_"+i]={clientId:CID,date:dt,day:DK[d.getDay()],exName:e.name,by:"cliente",createdAt:t,
    sets:C.hist[i].map(function(r){var x=j?r[1]:Math.max(5,r[1]-5);return{reps:String(r[0]),w:x,unit:"lb",weight:x+" lb",feel:"media"}})}});
  S["sessions/s"+j]={clientId:CID,date:dt,day:DK[d.getDay()],title:C.client.title,by:"cliente",energyStart:"medio",energyEnd:"medio",minutes:52,sets:C.client.ex.length*3,volumeKg:0,createdAt:t,startedAt:t-52*6e4}});
var L=[];
function pub(p){var v=S[p];return v?Object.assign({id:p.split("/").pop()},v):null}
function col(c,f,v){return{docs:Object.keys(S).filter(function(k){var a=k.split("/");return a.length===2&&a[0]===c&&(!f||S[k][f]===v)}).map(function(k){return{id:k.split("/")[1],data:function(){return S[k]}}})}}
function fire(p){var c=p.split("/")[0];L.forEach(function(l){if(l.doc===p)l.cb(pub(p));else if(l.col===c)l.cb(col(c,l.f,l.v))})}
function sub(l){L.push(l);setTimeout(function(){l.doc?l.cb(pub(l.doc)):l.cb(col(l.col,l.f,l.v))},0);return function(){var i=L.indexOf(l);if(i>=0)L.splice(i,1)}}
var cl=function(d){return JSON.parse(JSON.stringify(d))};
var db={
  doc:function(p){return{get:function(){return Promise.resolve(pub(p))},
    set:function(d){S[p]=cl(d);fire(p);return Promise.resolve()},
    update:function(d){S[p]=Object.assign({},S[p]||{},cl(d));fire(p);return Promise.resolve()},
    delete:function(){delete S[p];fire(p);return Promise.resolve()},
    onSnapshot:function(cb){return sub({doc:p,cb:cb})}}},
  collection:function(c){return{onSnapshot:function(cb){return sub({col:c,cb:cb})}}},
  query:function(c,f,v){return{onSnapshot:function(cb){return sub({col:c,f:f,v:v,cb:cb})},get:function(){return Promise.resolve(col(c,f,v))}}},
  batchSet:function(items){items.forEach(function(it){S[it.path]=cl(it.data)});items.forEach(function(it){fire(it.path)});return Promise.resolve()}};
var user={uid:"demo",isAnonymous:true};
var api={configured:true,
  auth:{user:user,ensure:function(){return Promise.resolve(user)},out:function(){return Promise.resolve()},google:function(){return Promise.resolve()},withGoogleToken:function(){return Promise.resolve()},onUser:function(cb){cb(user)},anon:function(){return Promise.resolve(user)}},
  db:db,assets:null,
  push:{configured:false,send:function(){return Promise.resolve()},state:function(){return"off"},isOff:function(){return true},refresh:function(){},enable:function(){return Promise.reject({code:"off"})},disable:function(){return Promise.resolve(true)},diag:function(){return Promise.resolve([])}}};
window.__fbApi=api;window.FBready=Promise.resolve(api);
})();
