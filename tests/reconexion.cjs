// Ejecutar desde la raíz con node tests/reconexion.cjs. No requiere credenciales ni red.
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const read=p=>fs.readFileSync('public/'+p,'utf8'),fb=read('shared/fb.js'),coach=read('entrenador/index.html'),client=read('cliente/index.html');
function part(s,a,b){let i=s.indexOf(a),j=s.indexOf(b,i);assert(i>=0&&j>i,a);return s.slice(i,j)}
for(const html of [coach,client])for(const m of html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g))new vm.Script(m[1]);
const tick=()=>new Promise(r=>setImmediate(r));
const u={uid:'a'}, events={},timers=new Map(), fired=[],calls=[],writes=[];
let id=0;
const x=vm.createContext({console,URLSearchParams,location:{search:'?embed=1',pathname:'/cliente/'},setTimeout:(f,n)=>{timers.set(++id,{f,n});return id},clearTimeout:i=>timers.delete(i),addEventListener:(n,f)=>events[n]=f,document:{addEventListener(){},querySelector(){return {}}},F:{onSnapshot:(path,opt,next,error)=>{const c={path,next,error};calls.push(c);return ()=>c.done=true}},$:()=>({}),gate:s=>fired.push(s),startData:()=>fired.push('ready'),esc:v=>v,EMBED:true,coachLogin:msg=>fired.push(msg)});
x.window=x;
function run(code){return vm.runInContext(code,x)}
function advance(n){for(const [i,t] of timers)if(t.n===n){timers.delete(i);t.f();return}throw Error('Missing '+n)}
const snap=(v,metadata={})=>({metadata,exists:()=>!!v,data:()=>v});
run(part(fb,'  const errCode','  const listen =')+';this.ref=wrapRef');
x.__fbApi={configured:true,auth:{user:u,onUser:f=>{f(u);return ()=>{}}},db:{doc:p=>({...x.ref(p),set:d=>writes.push(d)})}};
(async()=>{
 x.parent={__fbApi:x.__fbApi};x.done=h=>x.shared=h;
 await run('('+part(fb,'async function start()', '  if (!firebaseConfig.apiKey')+'})()');
 assert.equal(x.shared,x.__fbApi); console.log('PASS shared iframe API');
 run(part(coach,'let FB=null,accessReady','addEventListener("fb-write-error"')+';boot()');
 let c=calls.at(-1);c.next(snap(null,{fromCache:true}));c.next(snap(u,{hasPendingWrites:true}));advance(6000);await tick();assert.match(fired.at(-1),/Reconectando/);assert(!writes.length);
 advance(30000);await tick();assert(c.done);assert.match(fired.at(-1),/timeout/);events.online();events.online();assert.equal(calls.length,2);calls.at(-1).next(snap(u));await tick();assert.equal(fired.at(-1),'ready');assert.equal(timers.size,0);console.log('PASS cache, pending, timeout, single online recovery');
 const r=x.ref('links/a');let p=r.getServer();calls.at(-1).error({code:'permission-denied'});await assert.rejects(p,e=>e.code==='permission_denied');assert.equal(timers.size,0);console.log('PASS permission denied');
 p=r.getServer();calls.at(-1).error({code:'unavailable'});advance(750);calls.at(-1).next(snap({clientId:'c'}));assert.equal((await p).clientId,'c');assert.equal(timers.size,0);console.log('PASS client transient failure');
 run(part(client,'async function coachEnter()', '/* ===== v96')+';coachEnter()');calls.at(-1).next(snap(u));await tick();
 for(const ms of [750,1500,3000,0]){calls.at(-1).error({code:'unavailable'});if(ms)advance(ms)}
 await tick();assert.match(fired.at(-1),/No pude preparar/);assert.equal(writes.length,0);console.log('PASS no duplicate account on failed link');
 Object.assign(x,{CLIENT:{},roleReady:true,sessSeen:false,__waitClient:true,requestAnimationFrame:()=>{},render:()=>fired.push('plan')});
 run(part(client,'function noClient()', 'document.addEventListener')+part(client,'function revealPlan()', 'function apply()')+part(client,'clearTimeout(window.__waitT);window.__waitT=setTimeout','  const lost='));
 advance(12000);assert.match(fired.at(-1),/historial/);x.sessSeen=true;run('revealPlan()');assert.equal(fired.at(-1),'plan');assert(!x.__waitClient);console.log('PASS delayed history recovery');
 const updates=[];
 r.watchExisting(v=>updates.push(v),assert.fail);
 c=calls.at(-1);c.next(snap(null,{fromCache:true}));assert.equal(updates.length,0);
 c.next(snap({name:'Test'},{fromCache:true}));assert.equal(updates[0].name,'Test');
 c.next(snap(null));assert.equal(updates[1],null);console.log('PASS empty cache vs deleted client');
 const listeners=new Map();
 x.addEventListener=x.document.addEventListener=(n,f)=>listeners.set(n,f);
 x.removeEventListener=x.document.removeEventListener=n=>listeners.delete(n);
 x.navigator={onLine:false};x.CID='a';x.count=0;
 run(part(client,'function retryWhenOnline','async function boot()')+';retryWhenOnline({code:"timeout"},()=>count++)');
 listeners.get('visibilitychange')();assert.equal(x.count,0);
 x.navigator.onLine=true;listeners.get('online')();assert.equal(x.count,1);assert.equal(listeners.size,0);
 run('retryWhenOnline({code:"unavailable"},()=>count++)');x.CID='b';listeners.get('online')();assert.equal(x.count,1);
 console.log('PASS client resume once, ignore changed account');
})().catch(e=>{console.error(e);process.exitCode=1})
