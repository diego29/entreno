window.__check=function(){
 const {C,EQ,THREE}=window.__G(),R=new THREE.Raycaster(),V=(x,y,z)=>new THREE.Vector3(x,y,z);
 const mach=[];EQ.prf.traverse(o=>{if(o.isMesh&&o.visible){let n=o.name||'',q=o;while(q&&!/^prf_|^lf/.test(q.name||'')&&q.parent)q=q.parent;mach.push({o,part:((q&&q.name)||n).replace(/_\d+$/,'')})}});
 mach.forEach(m=>{m.o.updateMatrixWorld(true);m.box=new THREE.Box3().setFromObject(m.o);const mt=Array.isArray(m.o.material)?m.o.material:[m.o.material];mt.forEach(x=>x.side=THREE.DoubleSide)});
 const inside=(pt,m)=>{if(!m.box.containsPoint(pt))return false;let c=0;for(const d of [V(1,.013,.017),V(-.011,1,.019)]){R.set(pt,d.normalize());c+=R.intersectObject(m.o,false).length%2}return c==2};
 const out={};const add=(k,pt)=>{out[k]=out[k]||{n:0,ex:null};out[k].n++;if(!out[k].ex)out[k].ex=pt.toArray().map(v=>+v.toFixed(3))};
 // cuerpo vs máquina
 const sk=[];C.root.traverse(o=>{if(o.isSkinnedMesh)sk.push(o)});
 sk.forEach(s=>{const pos=s.geometry.attributes.position,si=s.geometry.attributes.skinIndex,sw=s.geometry.attributes.skinWeight,bn=s.skeleton.bones;
  for(let i=0;i<pos.count;i+=4){let bi=si.getX(i),w=sw.getX(i);for(const k of ['Y','Z','W']){if(sw['get'+k](i)>w){w=sw['get'+k](i);bi=si['get'+k](i)}}
   const bname=bn[bi].name.replace(/^mixamorig:?/,'');const pt=V().fromBufferAttribute(pos,i);s.boneTransform(i,pt);pt.applyMatrix4(s.matrixWorld);
   for(const m of mach){if(/Hand/.test(bname)&&/manerales/.test(m.part))continue;if(inside(pt,m))add('cuerpo['+bname.replace(/(Right|Left)/,'$1 ').split(' ')[0]+(bname.match(/Hand|ForeArm|Arm|Spine|Leg|UpLeg|Hips|Foot|Shoulder|Neck|Head/)||[''])[0]+'] -> '+m.part+'/'+(m.o.material.name||''),pt)}}});
 // manerales y yugo vs marco
 const g=n=>mach.filter(m=>m.part==n);
 for(const a of ['prf_manerales','prf_yugo'])for(const ma of g(a)){const pos=ma.o.geometry.attributes.position;for(let i=0;i<pos.count;i+=2){const pt=V().fromBufferAttribute(pos,i).applyMatrix4(ma.o.matrixWorld);for(const mb of mach){if(mb.part==a||(a=='prf_manerales'&&mb.part=='prf_yugo'))continue;if(inside(pt,mb))add(a+'/'+(ma.o.material.name||'')+' -> '+mb.part+'/'+(mb.o.material.name||''),pt)}}}
 const el=['Right','Left'].map(s=>{const A=C.bones[s+'Arm'].getWorldPosition(V()),E=C.bones[s+'ForeArm'].getWorldPosition(V()),H=C.bones[s+'Hand'].getWorldPosition(V());return {codo:E.toArray().map(v=>+v.toFixed(3)),flex:+(180-THREE.MathUtils.radToDeg(A.clone().sub(E).angleTo(H.clone().sub(E)))).toFixed(1)}});
 const mb=new THREE.Box3();g('prf_manerales').forEach(m=>mb.union(m.box));const hd=['Right','Left'].map(s=>C.bones[s+'Hand'].getWorldPosition(V()).toArray().map(v=>+v.toFixed(3)));
 let gy=9;sk.forEach(s=>{const pos=s.geometry.attributes.position;for(let i=0;i<pos.count;i+=2){const pt=V().fromBufferAttribute(pos,i);s.boneTransform(i,pt);pt.applyMatrix4(s.matrixWorld);if(Math.abs(pt.x)<.17&&pt.z>-.17&&pt.z<.05&&pt.y<gy)gy=pt.y}});const seat=window.__PRF.g.children.find(o=>/asiento/.test(o.name));
 return {gluteo:+gy.toFixed(4),asiento:seat?+seat.position.y.toFixed(4):null,choques:out,brazos:el,manos:hd,manerales:[mb.min.toArray().map(v=>+v.toFixed(3)),mb.max.toArray().map(v=>+v.toFixed(3))]}};
