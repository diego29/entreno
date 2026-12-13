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

  async function load(model, classic) {
    if (classic || typeof DecompressionStream !== 'function') return null;
    const path = 'modelos/' + model + '-reps';
    const response = await fetch(path + '.mesh.gz?v=2');
    if (!response.ok || !response.body) throw new Error('Malla Reps no disponible');
    const stream = response.body.pipeThrough(new DecompressionStream('gzip'));
    const decoded = decode(await new Response(stream).arrayBuffer());
    const texture = await new THREE.TextureLoader().loadAsync(path + '-n.webp?v=1');
    texture.flipY = true;
    decoded.model = model;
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
    const male = decoded.model === 'hombre';
    // Raise both shoulder pivots along the anatomical neck axis; preserve
    // segment lengths and let the existing pose engine use the new rest joints.
    if (!before) {
      const get = n => skeleton.bones[byName.get(n)];
      const l = get('LeftArm'), r = get('RightArm'), neck = get('Neck'), head = get('Head');
      if (l && r && neck && head) {
        const a = l.getWorldPosition(new THREE.Vector3()), b = r.getWorldPosition(new THREE.Vector3());
        const up = head.getWorldPosition(new THREE.Vector3()).sub(neck.getWorldPosition(new THREE.Vector3())).normalize();
        const lift = a.distanceTo(b)*(male?.008:.012);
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
    const femaleFrames = {};
    if (!male && up && lateral) {
      for (const side of ['Left','Right']) {
        const pivot = landmark(side+'Arm'), elbow = landmark(side+'ForeArm');
        if (!pivot || !elbow) continue;
        const axis = elbow.clone().sub(pivot), length = axis.length();
        if (length < 1) continue;
        axis.normalize();
        const top = up.clone().addScaledVector(axis,-up.dot(axis)).normalize();
        // Reps viewer uses positive Z as anterior in its anatomical frame.
        const front = new THREE.Vector3(0,0,1);
        front.addScaledVector(axis,-front.dot(axis)).addScaledVector(top,-front.dot(top)).normalize();
        femaleFrames[side] = {pivot,axis,length,top,front};
      }
    }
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
      if (male) {
        p.addScaledVector(radial,.085*cap*shell*aboveAxilla);
      } else {
        // Female: three overlapping heads on one continuous muscle envelope.
        // The source pose is T; measure along the actual humeral axis.
        const frame = signedX >= 0 ? femaleFrames.Left : femaleFrames.Right;
        if (!frame) return;
        const q = p.clone().sub(frame.pivot);
        const t = q.dot(frame.axis)/frame.length;
        q.addScaledVector(frame.axis,-q.dot(frame.axis));
        const radius = q.length();
        if (radius < 1e-5) return;
        const a = q.dot(frame.front)/radius;
        const u = q.dot(frame.top)/radius;
        // Broad proximal origin, rounded belly, tapered common insertion.
        const anterior = smooth(.12,.85,a);
        const posterior = smooth(.12,.85,-a);
        const middle = smooth(.05,.85,u);
        const proximal = smooth(-.12,.08,t);
        const anteriorBelly = proximal*(1-smooth(.20,.48,t));
        const middleBelly = proximal*(1-smooth(.24,.52,t));
        const posteriorBelly = proximal*(1-smooth(.18,.48,t));
        const envelope = smooth(.10,.22,radius/halfWidth)*(1-smooth(.48,.76,radius/halfWidth));
        const axilla = smooth(-.55,-.12,u);
        const strength = (.10*anterior*anteriorBelly+.15*middle*middleBelly+.12*posterior*posteriorBelly)*envelope*axilla;
        p.addScaledVector(q,strength);
      }

    }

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
      if (!before) refineShoulders(point);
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
    if (correctives.length) {
      geometry.morphAttributes.position = correctives;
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
