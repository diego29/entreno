import bpy, os
from mathutils import Vector, Matrix

log = []
try:
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    scene = bpy.context.scene
    arm = [o for o in scene.objects if o.type == 'ARMATURE'][0]
    meshes = [o for o in scene.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    body = max(meshes, key=lambda o: len(o.data.vertices))
    vl = bpy.context.view_layer

    def activate(o):
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        vl.objects.active = o

    # 1) nombres estilo Mixamo
    for b in arm.data.bones:
        if not b.name.startswith('mixamorig'):
            b.name = 'mixamorig:' + b.name

    # 2) quitar shape keys (dejando la forma) y borrar helpers
    activate(body)
    if body.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for m in list(body.modifiers):
        if m.type == 'MASK':
            bpy.ops.object.modifier_apply(modifier=m.name)

    # 3) brazos a pose T
    activate(arm)
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.select_all(action='SELECT')
    bpy.ops.pose.transforms_clear()

    def align(pb, target):
        vl.update()
        M = pb.matrix.copy()
        head = M.translation.copy()
        cur = (pb.tail - pb.head).normalized()
        R = cur.rotation_difference(target).to_matrix().to_4x4()
        pb.matrix = Matrix.Translation(head) @ R @ Matrix.Translation(-head) @ M

    for side, sx in (('Left', 1), ('Right', -1)):
        for n in ('Arm', 'ForeArm', 'Hand'):
            align(arm.pose.bones['mixamorig:' + side + n], Vector((sx, 0, 0)))
    vl.update()
    bpy.ops.object.mode_set(mode='OBJECT')

    # 4) hornear la pose en la malla y hacerla la pose de reposo
    activate(body)
    am = [m for m in body.modifiers if m.type == 'ARMATURE'][0]
    bpy.ops.object.modifier_copy(modifier=am.name)
    bpy.ops.object.modifier_apply(modifier=am.name)
    activate(arm)
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode='OBJECT')

    # 5) revisar huesos que usa el visor
    need = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head']
    for s in ('Left', 'Right'):
        need += [s + x for x in ('Shoulder', 'Arm', 'ForeArm', 'Hand', 'UpLeg', 'Leg', 'Foot', 'ToeBase')]
        need += [s + 'Hand' + f + str(k) for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky') for k in (1, 2, 3)]
    missing = [n for n in need if 'mixamorig:' + n not in arm.data.bones]
    log.append('Huesos: %d' % len(arm.data.bones))
    log.append('FALTAN: ' + (', '.join(missing) if missing else 'ninguno'))
    la = arm.data.bones['mixamorig:LeftArm']
    log.append('LeftArm %s -> %s' % (tuple(round(v, 3) for v in la.head_local), tuple(round(v, 3) for v in la.tail_local)))
    log.append('Malla: %s, %d vertices, alto %.2f' % (body.name, len(body.data.vertices), body.dimensions.z))

    # 6) exportar FBX
    out = os.path.join(os.path.expanduser('~'), 'Documents', os.path.splitext(bpy.path.basename(bpy.data.filepath))[0] + '.fbx')
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    body.select_set(True)
    vl.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'ARMATURE', 'MESH'},
                             add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
    log.append('OK exportado: ' + out)
except Exception as e:
    import traceback
    log.append('ERROR: ' + repr(e))
    log.append(traceback.format_exc())

t = bpy.data.texts.get('RESULTADO') or bpy.data.texts.new('RESULTADO')
t.clear()
t.write('\n'.join(log))
for area in bpy.context.screen.areas:
    if area.type == 'TEXT_EDITOR':
        area.spaces[0].text = t
