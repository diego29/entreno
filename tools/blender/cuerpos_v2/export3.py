import sys;sys.path.insert(0,'.')
from lib import *; import sculpt; from sculpt import *; import lib, rig2, ex
who=sys.argv[1]
if who=='mujer': sculpt.FEM=True; lib.POST=(-6,-8,11)
b,a=load(who);bpy.context.scene.render.fps=30;rig2.build(b,a)
subdivide(b,2)
if who=='mujer':
    sculpt.RAMP=0.07;mannequin_head(b,70,1.38);smooth_region(b,0.076,1.158,0.035,20);smooth_region(b,0.0,0.745,0.065,25)
else: mannequin_head(b)
displace(b,1.0)
bpy.context.view_layer.objects.active=b
d=b.modifiers.new('dec','DECIMATE');d.ratio=0.4
bpy.ops.object.modifier_move_to_index(modifier='dec',index=0);bpy.ops.object.modifier_apply(modifier='dec')
for p in b.data.polygons: p.use_smooth=True
material(b)
rig2.make_correctives(b,a)
EQ=[]
for side in ('Left','Right'):
    o=ex.dumbbell('EQ_dumbbell_'+side[0]);ex.attach(o,a,side,lambda: ex.base_reset(a));EQ.append(o)
o=ex.barbell('EQ_bar_press',1);ex.attach(o,a,'Left',lambda: ex.press(a,0),center=True);EQ.append(o)
o=ex.barbell('EQ_bar_remo',1);ex.attach(o,a,'Left',lambda: ex.remo(a,0),center=True);EQ.append(o)
a.animation_data_create()
deform=[pb for pb in a.pose.bones if pb.bone.use_deform]
ACTS=[]
for name in rig2.POSES:
    rig2.pose(a,name)
    act=bpy.data.actions.new(name);act.use_fake_user=True;a.animation_data.action=act
    for pb in deform:
        for path in ('location','rotation_quaternion','scale'): pb.keyframe_insert(path,frame=1)
    a.animation_data.action=None
    ACTS.append((name,act))
for exn,fn in ex.EXS.items():
    act=bpy.data.actions.new('ex_'+exn);act.use_fake_user=True;a.animation_data.action=act
    for f in range(0,103,3):
        fn(a,ex.phase(f));rig2.drive_helpers(a)
        for pb in deform:
            for path in ('location','rotation_quaternion','scale'): pb.keyframe_insert(path,frame=f+1)
    a.animation_data.action=None;ACTS.append(('ex_'+exn,act))
for name,act in ACTS:
    tr=a.animation_data.nla_tracks.new();tr.name=name;tr.strips.new(name,1,act)
rig2.reset(a)
for pb in a.pose.bones: pb.matrix_basis=Matrix()
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/work/out/rig_%s.blend'%who)
b.data.materials.clear()
bpy.ops.object.select_all(action='DESELECT');b.select_set(True);a.select_set(True)
for o in EQ: o.select_set(True)
bpy.ops.export_scene.gltf(filepath='/home/claude/work/visor/rig_%s.gltf'%who,use_selection=True,export_format='GLTF_SEPARATE',export_materials='EXPORT',export_skins=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_morph=True,export_morph_normal=False,export_try_sparse_sk=True,export_def_bones=True)
print('done',len(b.data.vertices),[k.name for k in b.data.shape_keys.key_blocks])
