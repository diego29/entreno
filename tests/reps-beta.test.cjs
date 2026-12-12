const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const crypto = require("node:crypto");
const source = file => fs.readFileSync(path.join(__dirname, "..", file), "utf8");
const training = {window:{}};
for (const module of ["training", "perfil", "armar"]) {
  vm.runInNewContext(source("public/shared/"+module+".js"), training);
  Object.assign(training, training.window);
}
const T = training.window.REPS_TRAINING;
const A = training.window.ARMAR;
const scenario = changes => T.next({
  reps:12, load:40, feel:"facil", target:"10-12", step:2.5, experience:2, format:String, ...changes
});
test("agreed progression table and safety gates", () => {
  for (const [reps, feel, limit, target, load, range] of [
    [8,"facil","","6-8",40,"8-10"], [10,"facil","","8-10",40,"10-12"],
    [12,"facil","","10-12",42.5,"8-10"], [12,"media","","10-12",42.5,"6-8"],
    [12,"dificil","cardio","10-12",42.5,"6-8"], [12,"dificil","dolor","10-12",40,"10-12"],
    [12,"dificil","tecnica","10-12",40,"10-12"], [12,"dificil","agotamiento","10-12",40,"10-12"]
  ]) {
    const next=scenario({reps,feel,limit,target});
    assert.equal(next.w,load);
    assert.equal(next.range,range);
  }
  for (const flags of [{same:true,experience:1},{same:true,approval:true},{frozen:true},{unilateral:true},{maxLoad:40}]) {
    assert.equal(scenario(flags).w,40);
  }
});
test("record comparisons normalize units, edits and equipment", () => {
  const sets = [{w:45,unit:"kg"}, {w:150,unit:"lb",prExcluded:true}];
  const exercise={name:"Remo",variantKey:"a"};
  const logs=[{exName:"Remo",exerciseVariant:"b",sets:[{w:200}]},{exName:"Remo",exerciseVariant:"a",sets}];
  assert.ok(Math.abs(T.recordBest(logs,exercise,x=>T.weightInLb(x.w,x.unit))-99.208)<.01);
});
test("one low-energy session leaves workload unchanged", () => {
  const low={energyStart:"bajo",energyReason:"sueno"};
  assert.equal(T.recovery([low],3),null);
  assert.equal(T.recovery([low,low,low],3),"ligera");
  assert.equal(T.deloadSets(10,"ligera"),8);
  assert.equal(T.deloadSets(10,"moderada"),6);
  assert.equal(T.deloadSets(10,"profunda"),4);
  assert.equal(T.rest(0,"dificil","cardio"),0);
  assert.equal(T.rest(90,"dificil","cardio"),120);
});
test("short sessions keep priority exercises and preserve the source routine", () => {
  const full=[{pattern:"flex_codo",sets:4,rest:90},{pattern:"remo",sets:4,rest:120},{pattern:"sentadilla",sets:4,rest:150}];
  const short=A.fitSession(full,15,new Set(["remo"]),false);
  assert.equal(short[0].pattern,"remo");
  assert.ok(short.reduce((n,x)=>n+x.sets,0)<12);
  assert.equal(full[0].sets,4);
});
test("gym preferences appear for experienced trainees with gym access", () => {
  const pref=training.PERFIL.Q.find(x=>x.id==="preferGym");
  assert.ok(pref.multi&&pref.when({exp:"2",lugar:"gym"}));
  assert.equal(pref.when({exp:"1",lugar:"gym"}),false);
  assert.equal(pref.when({exp:"3",lugar:"casa"}),false);
});
test("outbox survives reload and retains conflicts", async () => {
  const localStorage=Object.create(null);
  Object.defineProperties(localStorage,{
    getItem:{value:key=>localStorage[key]||null},
    setItem:{value:(key,value)=>localStorage[key]=value},
    removeItem:{value:key=>delete localStorage[key]}
  });
  const status={style:{},setAttribute(){}};
  const sandbox={window:{},crypto,localStorage,navigator:{onLine:false},setTimeout(){},
    document:{getElementById:()=>status,body:{append(){}}}};
  const reload=()=>{const context={...sandbox,window:{}};vm.runInNewContext(source("public/shared/workout-sync.js"),context);return context.window.REPS_SYNC};
  const owner="client:u:c", client="c", startedAt=1723214301000;
  const first=reload();
  const workout=first.workoutId(client,startedAt);
  const docs=[{path:"sessions/"+workout,data:{sets:1}},{path:"logs/"+workout+"_0",data:{sets:[{reps:"8"}]}}];
  const token=first.enqueue(owner,client,startedAt,docs);
  assert.equal(first.enqueue(owner,client,startedAt,docs),token);
  await first.flush(null,owner);
  assert.equal(reload().pending(owner,client,startedAt),true);
  assert.equal(reload().pending("client:other:c",client,startedAt),false);
  sandbox.navigator.onLine=true;
  await reload().flush({commitWorkout:async()=>{throw Error("offline");}},owner);
  assert.equal(reload().pending(owner,client,startedAt),true);
  await reload().flush({commitWorkout:async item=>{assert.equal(item.docs.length,2);return "conflict";}},owner);
  assert.match(status.textContent,/conflicto/);
  assert.equal(reload().pending(owner,client,startedAt),true);
  const secondOwner="coach:u";
  reload().enqueue(secondOwner,client,startedAt,docs);
  await reload().flush({commitWorkout:async()=>"confirmed",clearWorkoutLive:async()=>{}},secondOwner);
  assert.equal(reload().pending(secondOwner,client,startedAt),false);
});

test("concurrent live snapshots preserve independently recorded sets", () => {
  const ctx={window:{}};
  vm.runInNewContext(source("public/shared/workout-sync.js"),ctx);
  const merge=ctx.window.REPS_SYNC.mergeLogged;
  const exercises=[{name:"Remo",variantKey:"a"}];
  const a={loggedAt:30,reps:"8"}, b={loggedAt:20,reps:"10"};
  const merged=merge([[a,null]],[[null,b]],exercises,exercises);
  assert.equal(merged.changed,true);
  assert.equal(merged.next[0][0],a);
  assert.equal(merged.next[0][1],b);
  assert.equal(merge([[a]],[[b]],exercises,[{name:"Remo",variantKey:"b"}]),null);
});

function guestContext(values=new Map(), fetchOverride) {
  const ctx={window:{},localStorage:{
    getItem:key=>values.get(key)??null,
    setItem:(key,value)=>values.set(key,value),
    removeItem:key=>values.delete(key)
  },fetch:fetchOverride};
  vm.runInNewContext(source("public/shared/guest.js"),ctx);
  return ctx.window.REPS_GUEST;
}
test("guest profile, routine and completed sets survive reload without a cloud session", () => {
  const backing=new Map([["mi-entreno",JSON.stringify({clientId:"existing-linked-user"})]]);
  const guest=guestContext(backing);
  assert.equal(guest.active(),false);
  guest.setActive(true);
  guest.saveProfile({name:"Prueba",routine:{lun:{exercises:[{name:"Remo"}]}}});
  const id="r_guest-local_1723214301000";
  guest.saveWorkout(id,[
    {path:"sessions/"+id,data:{sets:1,volumeKg:120}},
    {path:"logs/"+id+"_0",data:{exName:"Remo",sets:[{reps:"8",w:33}]}}
  ]);
  const reloaded=guestContext(backing);
  assert.equal(reloaded.active(),true);
  assert.equal(reloaded.read().profile.routine.lun.exercises[0].name,"Remo");
  assert.equal(reloaded.read().workouts[id].logs[0].sets[0].reps,"8");
  reloaded.saveWorkout(id,[{path:"sessions/"+id,data:{sets:2}}]);
  assert.equal(reloaded.read().workouts[id].summary.sets,1);
  reloaded.saveProfile({name:"Prueba actualizada",routine:{}});
  reloaded.setActive(false);
  assert.equal(reloaded.read().workouts[id].logs.length,1);
  assert.equal(reloaded.active(),false);
  assert.equal(JSON.parse(backing.get("mi-entreno")).clientId,"existing-linked-user");
});
test("guest routine generation uses bundled catalogue and questionnaire preferences", async () => {
  const assets={
    "../seed/inicial.json":{library:{d:{name:"Press con mancuernas",pattern:"empuje_h",equip:"db"}}},
    "../anim/catalogo.json":{ejercicios:[
      {id:"press",lib:{libId:"press",name:"Press en máquina",pattern:"empuje_h"}},
      {id:"remo",lib:{libId:"remo",name:"Remo máquina",pattern:"remo"}},
      {id:"prensa",lib:{libId:"prensa",name:"Prensa",pattern:"prensa"}},
      {id:"sentadilla",lib:{libId:"sentadilla",name:"Sentadilla",pattern:"sentadilla"}}
    ]}
  };
  const guest=guestContext(new Map(),async url=>({ok:Boolean(assets[url]),json:async()=>assets[url]}));
  const library=await guest.library();
  assert.equal(library.press.img,"anim:press");
  const week=A.makeWeek(library,{exp:"2",lugar:"gym",preferGym:["maq"],dias:"2",dur:"45",obj:"musculo"});
  assert.equal(Object.keys(week).length,2);
  assert.ok(Object.values(week).some(d=>d.exercises.some(x=>x.name==="Press en máquina")));
});
