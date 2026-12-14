/* Reuse the installed FBX skeleton and pose engine with the Reps character surfaces. */
(function () {
  const recordSize = 21;
  const nameOf = name => name.replace(/^mixamorig:?/, '');

  function decode(buffer) {
    const data = new DataView(buffer);
    if (buffer.byteLength < 16 || data.getUint32(0) !== 0x52505331) throw new Error('Malla Reps inválida');
    const vertexCount = data.getUint32(4, true);
    const indexCount = data.getUint32(8, true);
    const nameLength = data.getUint32(12, true);
    const start = 16 + nameLength;
    const end = start + vertexCount * recordSize;
    if (!vertexCount || vertexCount > 65535 || indexCount % 3 || end + indexCount * 2 !== buffer.byteLength) {
      throw new Error('Malla Reps incompleta');
    }
    const names = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 16, nameLength)));
    if (!Array.isArray(names) || names.some(name => typeof name !== 'string')) throw new Error('Huesos Reps inválidos');
    return {data, vertexCount, indexCount, start, end, names};
  }

  async function load(model, classic, previous = false) {
    if (classic || typeof DecompressionStream !== 'function') return null;
    const path = 'modelos/' + model;
    const female = model === 'mujer';
    const url = previous
      ? path + '-reps.mesh.gz?v=' + (female ? '3' : '2')
      : path + '-hyper.mesh.gz?v=2';
    const response = await fetch(url);
    if (!response.ok || !response.body) throw new Error('Malla Reps no disponible');
    const stream = response.body.pipeThrough(new DecompressionStream('gzip'));
    const decoded = decode(await new Response(stream).arrayBuffer());
    decoded.model = model;
    decoded.hyper = !previous;
    const texture = previous
      ? await new THREE.TextureLoader().loadAsync(path + '-reps-n.webp?v=' + (female ? '2' : '1'))
      : null;
    if (texture) texture.flipY = true;
    return {decoded, texture};
  }

  const helperSources = {
    ShoulderHelper: 'Arm', ArmTwist: 'Arm',
    ElbowHelper: 'ForeArm', ForeArmTwist: 'ForeArm', UpLegTwist: 'UpLeg'
  };
  const referenceCell = 3; // Coordinates in the shared FBX scene are centimeters.
  const referenceRadius = 6;
  const morphStrength = .65;

  function classicReference(mesh, localSkin) {
    const {attributes, morphAttributes, morphTargetsRelative} = mesh.geometry;
    const {position, skinIndex, skinWeight} = attributes;
    const helpers = mesh.skeleton.bones.flatMap((bone, index) => {
      const match = /^(Left|Right)(ShoulderHelper|ArmTwist|ElbowHelper|ForeArmTwist|UpLegTwist)$/.exec(nameOf(bone.name));
      if (!match) return [];
      const donor = mesh.skeleton.bones.findIndex(b => nameOf(b.name) === match[1] + helperSources[match[2]]);
      return donor < 0 ? [] : [{index, donor}];
    });
    const donorFor = new Map(helpers.map(({index, donor}) => [index, donor]));
    const morphs = (morphAttributes.position || []).filter(a => /^(shoulder_up|elbow_flex|hip_flex)_[LR]$/.test(a.name));
    if (!helpers.length && !morphs.length) return null;
    const bins = new Map(), seen = new Set();
    const p = new THREE.Vector3(), d = new THREE.Vector3(), v = new THREE.Vector3();
    const linear = localSkin.map(m => new THREE.Matrix3().setFromMatrix4(m));
    const influences = new Array(4);
    for (let i = 0; i < position.count; i++) {
      const row = 4 * i;
      mesh.boneTransform(i, p.fromBufferAttribute(position, i)).applyMatrix4(mesh.matrixWorld);
      const key = [p.x, p.y, p.z].map(n => Math.round(n * 1000)).join(',');
      if (seen.has(key)) continue;
      seen.add(key);
      const cell = [p.x, p.y, p.z].map(n => Math.floor(n / referenceCell)).join(',');
      if (!bins.has(cell)) bins.set(cell, []);

      for (let j = 0; j < 4; j++) influences[j] = [skinIndex.array[row + j], skinWeight.array[row + j]];
      const byDonor = new Map();
      for (const [bone, weight] of influences) {
        const donor = donorFor.get(bone) ?? bone;
        byDonor.set(donor, (byDonor.get(donor) || 0) + weight);
      }
      const shares = influences.flatMap(([bone, weight]) => {
        const donor = donorFor.get(bone);
        if (donor === undefined || weight <= 0) return [];
        return [[bone, donor, weight / byDonor.get(donor)]];
      });
      const deltas = morphs.map(attribute => {
        d.fromBufferAttribute(attribute, i);
        if (!morphTargetsRelative) d.sub(v.fromBufferAttribute(position, i));
        if (!d.lengthSq()) return null;
        const delta = new THREE.Vector3();
        for (const [bone, weight] of influences) {
          if (weight) delta.addScaledVector(v.copy(d).applyMatrix3(linear[bone]), weight);
        }
        return delta;
      });
      bins.get(cell).push({x:p.x, y:p.y, z:p.z, shares, deltas});
    }
    return {bins, morphs};
  }

  function sampleReference(reference, point) {
    if (!reference) return [];
    const neighbors = [];
    const cell = Math.floor;
    for (let x = cell((point.x-referenceRadius)/referenceCell); x <= cell((point.x+referenceRadius)/referenceCell); x++) {
      for (let y = cell((point.y-referenceRadius)/referenceCell); y <= cell((point.y+referenceRadius)/referenceCell); y++) {
        for (let z = cell((point.z-referenceRadius)/referenceCell); z <= cell((point.z+referenceRadius)/referenceCell); z++) {
          for (const sample of reference.bins.get([x,y,z].join(',')) || []) {
            const ds = (sample.x-point.x)**2 + (sample.y-point.y)**2 + (sample.z-point.z)**2;
            if (ds >= referenceRadius**2 || (neighbors.length === 4 && ds >= neighbors[3].ds)) continue;
            const index = neighbors.findIndex(hit => ds < hit.ds);
            neighbors.splice(index < 0 ? neighbors.length : index, 0, {sample, ds});
            if (neighbors.length > 4) neighbors.pop();
          }
        }
      }
    }
    const total = neighbors.reduce((sum, hit) => sum + 1 / (.35 + hit.ds), 0);
    for (const hit of neighbors) {
      const a = Math.max(0, Math.min(1, (referenceRadius - Math.sqrt(hit.ds)) / 3));
      hit.factor = (a*a*(3-2*a)) / ((.35 + hit.ds) * total);
    }
    return neighbors;
  }

  function reweight(original, neighbors) {
    const weights = new Map(original);
    const additions = new Map();
    for (const {sample, factor} of neighbors) {
      for (const [helper, donor, share] of sample.shares) {
        const amount = (weights.get(donor) || 0) * share * factor * .85;
        if (amount > 0) {
          const entry = additions.get(helper) || {donor, amount:0};
          entry.amount += amount;
          additions.set(helper, entry);
        }
      }
    }
    // Keep four influences for Three.js skinning. Drop small additions before taking
    // weight from their donor so discarded helpers cannot change another joint.
    if (!additions.size) return original;
    const adjusted = new Map(weights);
    for (const [bone, {donor, amount}] of additions) {
      adjusted.set(donor, adjusted.get(donor) - amount);
      adjusted.set(bone, amount);
    }
    const selected = Array.from(adjusted).sort((a, b) => b[1] - a[1]).slice(0, 4);
    const keep = new Map(selected);
    for (const [bone, {donor, amount}] of additions) {
      if (!keep.has(bone) && keep.has(donor)) keep.set(donor, keep.get(donor) + amount);
    }
    const total = Array.from(keep.values()).reduce((sum, weight) => sum + weight, 0);
    return Array.from(keep, ([bone, weight]) => [bone, weight / total]);
  }

  function apply(root, decoded) {
    const candidates = [];
    root.updateMatrixWorld(true);
    root.traverse(object => {
      if (object.isSkinnedMesh && !/joint/i.test(object.name)) candidates.push(object);
    });
    if (candidates.length !== 1) throw new Error('Esqueleto Reps no compatible');
    const mesh = candidates[0];
    const skeleton = mesh.skeleton;
    const byName = new Map(skeleton.bones.map((bone, index) => [nameOf(bone.name), index]));
    const remap = decoded.names.map(name => byName.get(name));
    if (remap.some(index => index === undefined)) throw new Error('El esqueleto no contiene todos los huesos');

    const {data, vertexCount, indexCount, start, end} = decoded;
    const position = new Float32Array(vertexCount * 3);
    const normals = new Float32Array(vertexCount * 3);
    const uv = new Float32Array(vertexCount * 2);
    const skinIndex = new Uint16Array(vertexCount * 4);
    const skinWeight = new Float32Array(vertexCount * 4);
    const indices = new Uint16Array(indexCount);
    const worldToLocal = mesh.matrixWorld.clone().invert();
    const normalToLocal = new THREE.Matrix3().getNormalMatrix(worldToLocal);
    const makeLocalSkin = () => skeleton.bones.map((bone, i) => mesh.bindMatrixInverse.clone()
      .multiply(bone.matrixWorld).multiply(skeleton.boneInverses[i]).multiply(mesh.bindMatrix));
    let localSkin = makeLocalSkin();
    const blend = new THREE.Matrix4();
    const unpose = new THREE.Matrix3();
    const point = new THREE.Vector3();
    const normal = new THREE.Vector3();
    const delta = new THREE.Vector3();
    const reference = classicReference(mesh, localSkin);
    const before = new URLSearchParams(location.search).get('anatomia') === 'antes';
    const refineLegacyMale = !decoded.hyper && decoded.model === 'hombre';
    // Raise both shoulder pivots along the anatomical neck axis; preserve
    // segment lengths and let the existing pose engine use the new rest joints.
    if (!before && refineLegacyMale) {
      const get = n => skeleton.bones[byName.get(n)];
      const l = get('LeftArm'), r = get('RightArm'), neck = get('Neck'), head = get('Head');
      if (l && r && neck && head) {
        const a = l.getWorldPosition(new THREE.Vector3()), b = r.getWorldPosition(new THREE.Vector3());
        const up = head.getWorldPosition(new THREE.Vector3()).sub(neck.getWorldPosition(new THREE.Vector3())).normalize();
        const lift = a.distanceTo(b)*.008;
        for (const arm of [l,r]) {
          const target = arm.getWorldPosition(new THREE.Vector3()).addScaledVector(up,lift);
          arm.position.copy(arm.parent.worldToLocal(target));
        }
        root.updateMatrixWorld(true);
        localSkin = makeLocalSkin();
      }
    }
    const hasAuthoredHelpers = decoded.names.some(name => /Helper$|Twist$/.test(name));
    const correctives = (reference?.morphs || []).map(morph => {
      const attr = new THREE.BufferAttribute(new Float32Array(vertexCount * 3), 3);
      attr.name = morph.name;
      return attr;
    });

    // Refine the upper torso in the source pose, before inverse skinning.
    // Use anatomical landmarks so the same correction scales to either avatar.
    const landmark = name => {
      const index = byName.get(name);
      return index === undefined ? null : skeleton.bones[index].getWorldPosition(new THREE.Vector3());
    };
    const neck = landmark('Neck');
    const left = landmark('LeftArm'), right = landmark('RightArm');
    const head = landmark('Head');
    const smooth = (a,b,x) => { const t = Math.max(0,Math.min(1,(x-a)/(b-a))); return t*t*(3-2*t); };
    const shoulderCenter = left && right ? left.clone().add(right).multiplyScalar(.5) : null;
    const halfWidth = left && right ? left.distanceTo(right)*.5 : 0;
    const lateral = left && right ? left.clone().sub(right).normalize() : null;
    const up = neck && head ? head.clone().sub(neck).normalize() : null;
    const relative = new THREE.Vector3();
    // V4: superior deltoid cap, driven by lateral abduction, not rest pose.
    const caps = decoded.hyper && !before && up && lateral && halfWidth > 1
      ? ['L','R'].map(k => {
        const attr = new THREE.BufferAttribute(new Float32Array(vertexCount * 3), 3);
        attr.name = 'shoulder_cap_' + k;
        return attr;
      }) : [];
    const capLocal = new THREE.Matrix3().setFromMatrix4(worldToLocal);
    const capVector = new THREE.Vector3();
    function refineShoulders(p) {
      if (!neck || !shoulderCenter || !up || halfWidth < 1 || !lateral) return;
      relative.copy(p).sub(shoulderCenter);
      const x = Math.abs(relative.dot(lateral))/halfWidth;
      const y = relative.dot(up)/halfWidth;
      const neckY = neck.clone().sub(shoulderCenter).dot(up)/halfWidth;
      // Taper to zero at the neck, upper arm and chest. Lift outer shoulder
      // surface and soften the medial trapezius ridge without stretching limbs.
      const band = smooth(-.25,.04,y)*(1-smooth(neckY+.12,neckY+.55,y));
      const trap = smooth(.12,.30,x)*(1-smooth(.55,.85,x));
      const outer = smooth(.76,.95,x)*(1-smooth(1.08,1.30,x));
      const ridge = smooth(-.02,.25,y)*(1-smooth(neckY,neckY+.25,y));
      // Further reduce remaining upper trapezius elevation by 20% at the center of the mask.
      const correctedRidge = Math.max(0,y-.13*band*trap*ridge);
      p.addScaledVector(up,halfWidth*band*(.065*outer-.13*trap*ridge-.20*trap*ridge*correctedRidge));
      // Rounded deltoid cap in the source T pose. Expand radially around
      // the proximal humerus, not around the neck or the entire upper arm.
      const signedX = relative.dot(lateral);
      const pivot = signedX >= 0 ? left : right;
      const radial = p.clone().sub(pivot);
      const axial = radial.dot(lateral);
      radial.addScaledVector(lateral,-axial);
      const distance = radial.length()/halfWidth;
      const along = Math.abs(signedX)/halfWidth;
      const cap = smooth(.94,1.08,along)*(1-smooth(1.22,1.46,along));
      const shell = smooth(.08,.20,distance)*(1-smooth(.48,.75,distance));
      const aboveAxilla = smooth(-.32,-.06,y);
      p.addScaledVector(radial,.085*cap*shell*aboveAxilla);

    }

    // Experimental: smooth only shoulder-chain weights along the actual mesh
    // topology. Preserve the original neutral surface via inverse skinning below.
    // Weld duplicate vertices for weight sampling so UV seams do not split.
    function smoothHyperShoulderWeights() {
      if (!decoded.hyper || before || !left || !right || !up || !lateral || halfWidth < 1) return null;
      const chain = new Set();
      for (const side of ['Left', 'Right']) {
        for (const suffix of ['Shoulder','Arm','ShoulderHelper','ArmTwist']) {
          const id = byName.get(side + suffix);
          if (id !== undefined) chain.add(id);
        }
      }
      const groups = [], keys = new Map(), groupOf = new Uint32Array(vertexCount);
      for (let i=0; i<vertexCount; i++) {
        const o=start+i*recordSize;
        const xyz=[data.getInt16(o,true),data.getInt16(o+2,true),data.getInt16(o+4,true)];
        const key=xyz.join(',');
        let g=keys.get(key);
        if (g===undefined) {
          g=groups.length; keys.set(key,g);
          const p=new THREE.Vector3(...xyz).multiplyScalar(.01).sub(shoulderCenter);
          const x=Math.abs(p.dot(lateral))/halfWidth, y=p.dot(up)/halfWidth;
          // Fade outside the deltoid/axilla region, away from neck and elbow.
          const mask=smooth(.65,.92,x)*(1-smooth(1.25,1.60,x))*smooth(-.62,-.25,y)*(1-smooth(.43,.80,y));
          groups.push({mask, weights:new Map(), count:0, neighbors:new Set()});
        }
        groupOf[i]=g;
        const row=groups[g]; row.count++;
        for(let j=0;j<4;j++){
          const bone=remap[data.getUint8(o+13+j)], w=data.getUint8(o+17+j)/255;
          if(w && chain.has(bone)) row.weights.set(bone,(row.weights.get(bone)||0)+w);
        }
      }
      for(let k=0;k<indexCount;k+=3){
        const ids=[0,1,2].map(j=>groupOf[data.getUint16(end+2*(k+j),true)]);
        if(ids.some(id=>id===undefined)) throw new Error('Índice de malla inválido');
        for(let j=0;j<3;j++){
          const a=ids[j],b=ids[(j+1)%3];
          if(a!==b && (groups[a].mask || groups[b].mask)){
            groups[a].neighbors.add(b); groups[b].neighbors.add(a);
          }
        }
      }
      let field=groups.map(g=>new Map(Array.from(g.weights,([b,w])=>[b,w/g.count])));
      for(let pass=0;pass<3;pass++){
        field=groups.map((g,i)=>{
          if(!g.mask || !g.neighbors.size) return field[i];
          const own=field[i], next=new Map(), alpha=.38*g.mask;
          for(const [b,w] of own) next.set(b,w*(1-alpha));
          for(const n of g.neighbors) for(const [b,w] of field[n]){
            next.set(b,(next.get(b)||0)+alpha*w/g.neighbors.size);
          }
          return next;
        });
      }
      return (i, original)=>{
        const g=groups[groupOf[i]];
        if(!g.mask) return original;
        const fixed=original.filter(([b])=>!chain.has(b));
        const total=original.reduce((sum,[b,w])=>sum+(chain.has(b)?w:0),0);
        if(total<.001 || fixed.length>=4) return original;
        const available=4-fixed.length;
        const chosen=Array.from(field[groupOf[i]]).filter(([,w])=>w>1e-6).sort((a,b)=>b[1]-a[1]).slice(0,available);
        const sum=chosen.reduce((a,[,w])=>a+w,0);
        if(sum<1e-6) return original;
        return fixed.concat(chosen.map(([b,w])=>[b,w*total/sum]));
      };
    }
    const shoulderWeights = smoothHyperShoulderWeights();

    function blendFor(influences) {
      blend.elements.fill(0);
      for (const [bone, weight] of influences) {
        const elements = localSkin[bone].elements;
        for (let k = 0; k < 16; k++) blend.elements[k] += elements[k] * weight;
      }
    }

    for (let i = 0; i < vertexCount; i++) {
      const offset = start + i * recordSize;
      const original = [];
      let weightSum = 0;
      for (let j = 0; j < 4; j++) {
        const bone = remap[data.getUint8(offset + 13 + j)];
        const raw = data.getUint8(offset + 17 + j);
        if (bone === undefined) throw new Error('Índice de hueso inválido');
        if (raw) original.push([bone, raw / 255]);
        weightSum += raw;
      }
      if (weightSum !== 255) throw new Error('Pesos Reps inválidos');
      point.set(data.getInt16(offset, true), data.getInt16(offset + 2, true), data.getInt16(offset + 4, true))
        .multiplyScalar(.01);
      const neighbors = sampleReference(reference, point);
      let influences = hasAuthoredHelpers ? original : reweight(original, neighbors);
      if (shoulderWeights) influences = shoulderWeights(i, influences);
      blendFor(influences);
      if (Math.abs(blend.determinant()) < 1e-6) {
        influences = original;
        blendFor(influences);
      }
      if (Math.abs(blend.determinant()) < 1e-6) throw new Error('Pesos Reps inválidos');
      influences.forEach(([bone, weight], j) => {
        skinIndex[i * 4 + j] = bone;
        skinWeight[i * 4 + j] = weight;
      });
      blend.invert();
      unpose.setFromMatrix4(blend);
      if (!before && refineLegacyMale) refineShoulders(point);
      point.applyMatrix4(worldToLocal).applyMatrix4(blend).toArray(position, i * 3);
      normal.set(data.getInt8(offset + 10), data.getInt8(offset + 11), data.getInt8(offset + 12))
        .applyMatrix3(normalToLocal).applyMatrix3(unpose).normalize().toArray(normals, i * 3);
      correctives.forEach((attr, k) => {
        delta.set(0, 0, 0);
        for (const {sample, factor} of neighbors) {
          if (sample.deltas[k]) delta.addScaledVector(sample.deltas[k], factor);
        }
        let strength = morphStrength;
        if (!before && /^shoulder_up_/.test(attr.name) && shoulderCenter && halfWidth > 1 && lateral && up) {
          // Keep the latissimus and thorax out of the shoulder corrective.
          const sourceX = data.getInt16(offset,true)*.01;
          const sourceY = data.getInt16(offset+2,true)*.01;
          const sourceZ = data.getInt16(offset+4,true)*.01;
          relative.set(sourceX,sourceY,sourceZ).sub(shoulderCenter);
          const x = Math.abs(relative.dot(lateral))/halfWidth;
          const y = relative.dot(up)/halfWidth;
          strength *= smooth(.65,.98,x)*smooth(-.55,-.15,y);
        }
        delta.multiplyScalar(strength).applyMatrix3(unpose).toArray(attr.array, i * 3);
      });
      if (caps.length) {
        relative.set(data.getInt16(offset,true),data.getInt16(offset+2,true),data.getInt16(offset+4,true))
          .multiplyScalar(.01).sub(shoulderCenter);
        const signed = relative.dot(lateral)/halfWidth;
        const x = Math.abs(signed), y = relative.dot(up)/halfWidth;
        // V5: broaden the cap towards the arm and taper the superior ridge.
        const mask = smooth(.85,1.10,x)*(1-smooth(1.26,1.60,x))
          * smooth(-.18,.08,y)*(1-smooth(.32,.65,y));
        const lift = halfWidth * (decoded.model === 'hombre' ? .15 : .12) * mask;
        capVector.copy(up).multiplyScalar(.88)
          .addScaledVector(lateral,signed >= 0 ? .28 : -.28)
          .normalize().multiplyScalar(lift).applyMatrix3(capLocal).applyMatrix3(unpose);
        capVector.toArray(caps[signed >= 0 ? 0 : 1].array,i*3);
      }
      uv[i * 2] = data.getUint16(offset + 6, true) / 65535;
      uv[i * 2 + 1] = data.getUint16(offset + 8, true) / 65535;
    }
    for (let i = 0; i < indexCount; i++) {
      const index = data.getUint16(end + 2 * i, true);
      if (index >= vertexCount) throw new Error('Índice de malla inválido');
      indices[i] = index;
    }

    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(position, 3));
    geometry.setAttribute('normal', new THREE.BufferAttribute(normals, 3));
    geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geometry.setAttribute('skinIndex', new THREE.BufferAttribute(skinIndex, 4));
    geometry.setAttribute('skinWeight', new THREE.BufferAttribute(skinWeight, 4));
    geometry.setIndex(new THREE.BufferAttribute(indices, 1));
    if (correctives.length || caps.length) {
      geometry.morphAttributes.position = correctives.concat(caps);
      geometry.morphTargetsRelative = true;
    }
    geometry.computeBoundingSphere();
    const previous = mesh.geometry;
    mesh.geometry = geometry;
    mesh.morphTargetDictionary = undefined;
    mesh.morphTargetInfluences = undefined;
    mesh.updateMorphTargets();
    mesh.userData.repsAvatar = true;
    previous.dispose();
    return mesh;
  }

  window.RepsAvatars = {load, apply};
})();
