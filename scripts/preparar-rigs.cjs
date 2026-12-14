// Node 20+ con three@0.128.0 instalado. Ejecutar desde la raíz del repositorio.
// node scripts/preparar-rigs.cjs
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const THREE=require('three');
assert.equal(THREE.REVISION,'128');
const dir='public/anim/modelos/',src=p=>fs.readFileSync(p,'utf8');
const ctx={THREE,TextDecoder,URLSearchParams,console,location:{search:''}};
ctx.window=ctx.self=ctx;
vm.createContext(ctx);
for(const path of ['libs/fflate.min.js','loaders/FBXLoader.js'])
  vm.runInContext(src(require.resolve('three/examples/js/'+path)),ctx);
vm.runInContext(src('public/anim/avatares-reps.js').replace('{load, apply}','{load, apply, decode}'),ctx);
const {fflate,RepsAvatars}=ctx;
const viewer=src('public/anim/visor-ejercicios.html');
const unpack=vm.runInContext('('+viewer.slice(viewer.indexOf('function unpackRig('),viewer.indexOf("const appearance=Q.get('avatar')"))+')',ctx);
function packRig(root, mesh, fflate){
  const nodes=[], objects=[];
  root.traverse(o=>{objects.push(o);nodes.push([o.name,o.type,objects.indexOf(o.parent),o.position.toArray(),o.quaternion.toArray(),o.scale.toArray()])});
  const parts=[], attributes=[];
  let length=0;
  function push(name,a){
    const b=new Uint8Array(a.array.buffer,a.array.byteOffset,a.array.byteLength),w=a.array.BYTES_PER_ELEMENT;
    const plane=new Uint8Array(b.length);
    for(let j=0;j<w;j++)for(let i=0;i<b.length/w;i++)plane[j*b.length/w+i]=b[i*w+j];
    parts.push(plane);length+=plane.length;
    attributes.push([name,a.itemSize,a.array.constructor.name,b.length,a.name])
  }
  const g=mesh.geometry;
  Object.entries(g.attributes).forEach(([k,a])=>push(k,a));
  push('index',g.index);
  g.morphAttributes.position.forEach(a=>push('morph',a));
  const info={nodes,attributes,bind:mesh.bindMatrix.toArray(),inverse:mesh.bindMatrixInverse.toArray(),
    bones:mesh.skeleton.bones.map(o=>objects.indexOf(o)),inverses:mesh.skeleton.boneInverses.map(m=>m.toArray())};
  const head=fflate.strToU8(JSON.stringify(info)),data=new Uint8Array(4+head.length+length);
  new DataView(data.buffer).setUint32(0,head.length,true);data.set(head,4);
  let p=4+head.length;for(const b of parts){data.set(b,p);p+=b.length}
  return fflate.gzipSync(data,{level:7,mtime:0})
}
for(const model of ['hombre','mujer']){
  const base=dir+model;
  const root=new THREE.FBXLoader().parse(Uint8Array.from(fs.readFileSync(base+'.fbx')).buffer,'');
  const decoded=RepsAvatars.decode(fflate.gunzipSync(fs.readFileSync(base+'-hyper.mesh.gz')).buffer);
  const mesh=RepsAvatars.apply(root,Object.assign(decoded,{hyper:true,model}));
  const bytes=packRig(root,mesh,fflate),result=unpack(fflate.gunzipSync(bytes).buffer,THREE);
  const copy=result.getObjectByName(mesh.name);
  const attrs=g=>[...Object.values(g.attributes),g.index,...g.morphAttributes.position];
  const received=attrs(copy.geometry);
  attrs(mesh.geometry).forEach((a,i)=>{
    assert.equal(a.name,received[i].name);
    assert.ok(Buffer.from(a.array.buffer).equals(Buffer.from(received[i].array.buffer)))
  });
  root.updateMatrixWorld(true);
  for(let i=0;i<mesh.geometry.attributes.position.count;i++){
    const point=o=>o.boneTransform(i,new THREE.Vector3().fromBufferAttribute(o.geometry.attributes.position,i)).applyMatrix4(o.matrixWorld);
    assert.equal(point(mesh).distanceTo(point(copy)),0)
  }
  fs.writeFileSync(base+'-rig-v1.bin',bytes);
  console.log(model,bytes.length,'bytes')
}
