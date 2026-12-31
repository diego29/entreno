const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const src=fs.readFileSync('public/shared/fb.js','utf8');
const mergeRoutine=new Function(src.slice(src.indexOf('export function mergeRoutine'),src.indexOf('// end-routine')).replace('export ','')+';return mergeRoutine')();
const make=new Function('F','auth','r','mergeRoutine','clean','fs','return ({'+src.slice(src.indexOf('    saveRoutine: '),src.indexOf('    getServer: slow'))+'}).saveRoutine');
function mock(user,client){
 const r={parent:{path:'clients'}},F={doc:()=>0,runTransaction:async(_,fn)=>fn({
 get:async key=>({exists:()=>!!client,data:()=>key===r?client:{uid:'coach'}}),
 update:(key,data)=>{assert.equal(key,r);Object.assign(client,data)}
 })};
 return make(F,{currentUser:{uid:user}},r,mergeRoutine,structuredClone,{})
}
const day={title:'Pierna',exercises:[{name:'Sentadilla',weight:'50',reps:'8',sets:3,rest:90}]};
for(const self of [null,'coach'])test(self?'own routine':'client routine',async()=>{
 const c={self,routine:{},name:'test'},save=mock('coach',c);
 await save({},{routine:{lu:day}});
 const old=structuredClone(c.routine),next=structuredClone(old);
 next.lu.exercises[0].weight='60';c.routine.ma=day;
 await save(old,{routine:next});await save(old,{routine:next});
 assert.deepEqual(c.routine,{...next,ma:day});assert.equal(c.name,'test');
 await save(c.routine,{routine:{ma:day}});assert.deepEqual(c.routine,{ma:day});
});
test('conflict',()=>assert.throws(()=>mergeRoutine({lu:day},{lu:{}},{lu:{title:'Cambio'}}),/routine-conflict/));
for(const [user,c] of [['client',{}],['coach',null],['coach',{solo:true}],['coach',{self:'other'}]])
 test('deny '+user+JSON.stringify(c),()=>assert.rejects(mock(user,c)({},{routine:{lu:day}}),/coach-only/));
for(const path of ['cliente','entrenador'])test(path+' scripts',()=>{
 const html=fs.readFileSync('public/'+path+'/index.html','utf8');
 for(const [,js] of html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g))new Function(js);
});
test('editor waits for Firebase, restores after failure and allows retry',async()=>{
 const html=fs.readFileSync('public/entrenador/index.html','utf8');
 const src=html.slice(html.indexOf('const routineBases='),html.indexOf('/* ---------- Render ----------'));
 const c={id:'me',routine:{lu:day}},label={},S={clients:{me:c},clientId:'me'};
 let fail=true;
 S.db={doc:()=>({saveRoutine:async()=>{if(fail)throw Error('offline')}})};
 const save=new Function('S','$','toast','render','syncActiveSessions','accessReady',src+';routineBases.set(S.clients.me,{});return saveRoutine')(S,()=>label,()=>{},()=>{},()=>{},true);
 const p=save(c);assert.match(label.textContent,/Guardando/);assert.equal(await p,false);
 assert.deepEqual(S.clients.me.routine,{});assert.match(label.textContent,/No se guardó/);
 fail=false;S.clients.me.routine.lu=day;assert.equal(await save(S.clients.me),true);
 assert.match(label.textContent,/guardada en Firebase/);
});
test('coach tile opens personal editor and keeps clients separate',()=>{
 const js=fs.readFileSync('public/cliente/coach-v179.js','utf8');
 const view=new Function('CL','cliState','esc',js.slice(js.indexOf('function viewClientsC()'),js.indexOf('/* v147:'))+';return viewClientsC()');
 const html=view([{id:'one',self:'coach'},{id:'two',name:'Cliente'}],()=>({days:[]}),String);
 assert.match(html,/data-cli="one"/);assert.match(html,/data-cli="two"/);assert.match(html,/Mi rutina/);
});
test('client page displays updated prescription without changing other clients',async()=>{
 const html=fs.readFileSync('public/cliente/index.html','utf8');
 const map=new Function('DAYS','toLbW','eqFrom','xfLib',html.slice(html.indexOf('function effRoutineC('),html.indexOf('let CLIENT=null'))+';return c=>mapRoutine(effRoutineC(c))')([['lu','L','Lunes']],e=>e.weight,()=>({}),()=>({}));
 const a={routine:{}},b={routine:{lu:day}},save=mock('coach',a);
 const next=structuredClone(day);Object.assign(next.exercises[0],{noImg:true,sets:4,reps:'10',weight:'75',rest:120});
 await save({},{routine:{lu:next}});
 const ex=map(a).lu.ex[0];
 assert.deepEqual([ex.sets,ex.reps,ex.weight,ex.rest],[4,'10','75',120]);assert.equal(b.routine.lu.exercises[0].weight,'50');
});
