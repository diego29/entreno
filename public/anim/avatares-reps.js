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
    const response = await fetch(path + '.mesh.gz?v=1');
    if (!response.ok || !response.body) throw new Error('Malla Reps no disponible');
    const stream = response.body.pipeThrough(new DecompressionStream('gzip'));
    const decoded = decode(await new Response(stream).arrayBuffer());
    const texture = await new THREE.TextureLoader().loadAsync(path + '-n.webp?v=1');
    texture.flipY = true;
    return {decoded, texture};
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
    const localSkin = skeleton.bones.map((bone, i) => mesh.bindMatrixInverse.clone()
      .multiply(bone.matrixWorld).multiply(skeleton.boneInverses[i]).multiply(mesh.bindMatrix));
    const blend = new THREE.Matrix4();
    const unpose = new THREE.Matrix3();
    const point = new THREE.Vector3();
    const normal = new THREE.Vector3();

    for (let i = 0; i < vertexCount; i++) {
      const offset = start + i * recordSize;
      blend.elements.fill(0);
      let weightSum = 0;
      for (let j = 0; j < 4; j++) {
        const bone = remap[data.getUint8(offset + 13 + j)];
        const raw = data.getUint8(offset + 17 + j);
        if (bone === undefined) throw new Error('Índice de hueso inválido');
        const w = raw / 255;
        skinIndex[i * 4 + j] = bone;
        skinWeight[i * 4 + j] = w;
        weightSum += raw;
        if (raw) {
          const elements = localSkin[bone].elements;
          for (let k = 0; k < 16; k++) blend.elements[k] += elements[k] * w;
        }
      }
      if (weightSum !== 255 || Math.abs(blend.determinant()) < 1e-6) throw new Error('Pesos Reps inválidos');
      blend.invert();
      point.set(data.getInt16(offset, true), data.getInt16(offset + 2, true), data.getInt16(offset + 4, true))
        .multiplyScalar(.01).applyMatrix4(worldToLocal).applyMatrix4(blend).toArray(position, i * 3);
      normal.set(data.getInt8(offset + 10), data.getInt8(offset + 11), data.getInt8(offset + 12))
        .applyMatrix3(normalToLocal).applyMatrix3(unpose.setFromMatrix4(blend)).normalize().toArray(normals, i * 3);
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
    geometry.computeBoundingSphere();
    const previous = mesh.geometry;
    mesh.geometry = geometry;
    mesh.morphTargetDictionary = undefined;
    mesh.morphTargetInfluences = undefined;
    mesh.userData.repsAvatar = true;
    previous.dispose();
    return mesh;
  }

  window.RepsAvatars = {load, apply};
})();
