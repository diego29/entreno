const fs=require('node:fs'),test=require('node:test'),assert=require('node:assert/strict');
const read=f=>fs.readFileSync('public/'+f,'utf8');
const fb=read('shared/fb.js');
const src=fb.slice(0,fb.indexOf('// end-p0')).replace('export ','')+fb.slice(fb.indexOf('  const liveChains='),fb.indexOf('  A.onAuthStateChanged(auth,()=>setTimeout(retryLive'));
function setup(storage,remote,uid='me'){
 const navigator={onLine:false},auth={currentUser:{uid}},r={id:'person'};
 const F={doc:()=>r,runTransaction:async(_,handler)=>handler({get:async()=>({data:()=>remote}),set:(ref,val)=>{assert.equal(ref.id,r.id);Object.assign(remote,val)}})};
 const win={addEventListener(){},confirm(){return false}},doc={getElementById(){return {}},hidden:false};
 const api=new Function('F','auth','localStorage','window','document','navigator','clean','setTimeout','fs',src+';return {liveWrite,retryLive,liveChains}')(F,auth,storage,win,doc,navigator,structuredClone,()=>{},null);
 return {save:(d,b)=>api.liveWrite(r,d,b,'client'),async connect(){navigator.onLine=true;api.retryLive();await Promise.allSettled(api.liveChains.values())}};
}
const storage=()=>Object.create({getItem(k){return this[k]??null},setItem(k,v){this[k]=v},removeItem(k){delete this[k]}});
const session=()=>({startedAt:1,clientId:'person',plan:[],rev:1,k:0,results:{'0-0':{reps:6,w:35}},updatedBy:'coach',updatedAt:Date.now()});
test('30 offline sets, restart, other account, independent coach correction, reconnect',async()=>{
 const base=session(),db=structuredClone(base),s=storage(),a=setup(s,db);
 const d={...structuredClone(base),updatedBy:'phone'};
 for(let i=1;i<=30;i++){d.results[i+'-0']={reps:8,w:25};d.rev++;d.k++;await a.save(d,base)}
 assert.equal(Object.keys(s).length,1);
 db.results['0-0'].w=40;db.rev++;
 await setup(s,db,'other').connect();assert.equal(Object.keys(db.results).length,1);
 const b=setup(s,db);await b.connect();await b.connect();
 assert.equal(Object.keys(db.results).length,31);assert.equal(db.results['0-0'].w,40);assert.equal(Object.keys(s).length,0)
});
test('same set conflict remains pending until user chooses',async()=>{
 const base=session(),db=structuredClone(base),s=storage(),d=structuredClone(base);
 d.results['0-0'].w=55;d.updatedBy='phone';db.results['0-0'].w=50;db.rev++;
 await setup(s,db).save(d,base);await setup(s,db).connect();
 assert.equal(db.results['0-0'].w,50);assert.ok(s['reps:p0:me:person'])
});
test('different workout protected and backup retained',async()=>{
 const base=session(),db={...session(),startedAt:2},s=storage();
 await setup(s,db).save(base,base);await setup(s,db).connect();
 assert.equal(db.startedAt,2);assert.ok(s['reps:p0:me:person:backup'])
});
for(const dir of ['cliente','entrenador'])test(dir+' posters resolve and retain 3D IDs',()=>{
 const html=read(dir+'/index.html'),start=html.indexOf('const ANIMS=');
 const list=JSON.parse(html.slice(start+12).split(';')[0]);
 const code=html.slice(html.indexOf('function poseURL'),html.indexOf('const animSrc='));
 const resolve=new Function('ANIMS','imgFor',code+';return id=>{const url=resolveImg("anim:"+id);return [url,'+(dir==='cliente'?'animOf':'animOfE')+'(url)]}')(list,x=>x);
 for(const id in list){const [url,actual]=resolve(id);assert.equal(actual,id);if(url.endsWith('.png'))assert.ok(fs.existsSync('public/'+dir+'/'+url),id)}
 assert.ok(html.includes('class="in session'));assert.ok(html.includes('holdFrame=true'));
});
test('PNG transparency',()=>{
 const files=fs.readdirSync('public/anim/png');assert.equal(files.length,158);
 for(const f of files){const b=fs.readFileSync('public/anim/png/'+f);assert.equal(b.toString('ascii',1,4),'PNG');assert.ok(b.includes('tRNS'))}
});
