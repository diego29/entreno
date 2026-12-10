window.__coll=function(){const {C,EQ,THREE}=window.__G();const V=(x,y,z)=>new THREE.Vector3(x,y,z);
  C.root.updateMatrixWorld(true);const pts=[],bn=[];const v=V();
  C.root.traverse(s=>{if(!s.isSkinnedMesh)return;const P=s.geometry.attributes.position,SI=s.geometry.attributes.skinIndex,SW=s.geometry.attributes.skinWeight,B=s.skeleton.bones;
    for(let i=0;i<P.count;i+=2){v.fromBufferAttribute(P,i);s.boneTransform(i,v);v.applyMatrix4(s.matrixWorld);pts.push(v.clone());let bw=0,bi=0;for(let k=0;k<4;k++){const w=SW.array[i*4+k];if(w>bw){bw=w;bi=SI.array[i*4+k]}}bn.push(B[bi].name)}});
  let mi=0;pts.forEach((p,i)=>{if(p.y<pts[mi].y)mi=i});const out={floor:+pts[mi].y.toFixed(3),fb:bn[mi].replace(/^mixamorig:?/,'')},rc=new THREE.Raycaster();
  Object.entries(EQ).forEach(([k,g])=>{if(!g.visible||k==='mat')return;g.updateMatrixWorld(true);const ms=[];g.traverse(m=>{if(m.isMesh&&m.visible&&m.geometry&&m.geometry.type!=='TubeGeometry'){let o=m,ok=true;while(o){if(!o.visible)ok=false;o=o.parent}if(ok)ms.push(m)}});
    if(!ms.length)return;ms.forEach(m=>{if(m.material){m.material.side=THREE.DoubleSide}});
    const box=new THREE.Box3();ms.forEach(m=>box.expandByObject(m));const hits={};let n=0;
    pts.forEach((p,i)=>{if(!box.containsPoint(p))return;let inside=0;for(const d of [V(0,1,0),V(0,-1,0),V(1,0,0)]){rc.set(p,d);const h=rc.intersectObjects(ms,false);if(h.length%2===1)inside++}
      if(inside>=2){n++;const b=bn[i].replace(/^mixamorig:?/,'');hits[b]=(hits[b]||0)+1}});
    if(n)out[k]={n,hits:Object.entries(hits).sort((a,b)=>b[1]-a[1]).slice(0,5)}});
  return JSON.stringify(out)};
