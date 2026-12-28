const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const code=fs.readFileSync('public/shared/fb.js','utf8');
const reconcile=new Function(code.slice(code.indexOf('export function reconcileLive'),code.indexOf('// end-p0')).replace('export ','')+';return reconcileLive')();
const base={startedAt:1,rev:1,k:0,results:{},plan:[]}, set={w:20,reps:'8'},local={...base,updatedBy:'client',rev:2,results:{'0-0':set}},remote={...base,updatedBy:'coach',rev:2};
test('100 replays',()=>{let d=remote;for(let i=0;i<100;i++)d=reconcile(base,local,d).data;assert.deepEqual(d.results,local.results)});
test('30 serialized sets and restart',()=>{let d=structuredClone(local);for(let i=0;i<30;i++)d.results['0-'+i]=set;const copy=JSON.parse(JSON.stringify(d));assert.equal(Object.keys(reconcile(base,copy,remote).data.results).length,30)});
test('independent edits and rest',()=>{const r=reconcile(base,local,{...remote,k:2,restEnd:444,results:{'0-1':set}});assert.equal(Object.keys(r.data.results).length,2);assert.equal(r.data.restEnd,444)});
test('conflicting weight',()=>assert.equal(reconcile(base,local,{...remote,results:{'0-0':{...set,w:40}}}).conflicts.length,1));
test('closed or replaced session',()=>{for(const d of [null,{...remote,startedAt:2}])assert(reconcile(base,local,d).blocked)});
