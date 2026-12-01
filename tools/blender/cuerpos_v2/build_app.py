# Genera el cuerpo para la app: malla ligera con la silueta esculpida, mapa normal con el detalle,
# rig v2 (pesos, huesos de apoyo/torsion), postura corregida como pose de reposo y correctivos.
import sys,os;sys.path.insert(0,'.')
from lib import *; import sculpt; from sculpt import *; import lib, rig2
who=sys.argv[1];OUT=sys.argv[2];RES=int(sys.argv[3]) if len(sys.argv)>3 else 2048
if who=='mujer': sculpt.FEM=True; lib.POST=(-6,-8,11)
b,a=load(who);rig2.build(b,a)
vl=bpy.context.view_layer
def act(o):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);vl.objects.active=o
# 1) postura corregida -> pose de reposo
for pb in a.pose.bones: pb.matrix_basis=Matrix()
vl.update();lib.posture(a)
act(b);am=[m for m in b.modifiers if m.type=='ARMATURE'][0]
bpy.ops.object.modifier_copy(modifier=am.name);bpy.ops.object.modifier_apply(modifier=am.name)
act(a);bpy.ops.object.mode_set(mode='POSE');bpy.ops.pose.armature_apply(selected=False);bpy.ops.object.mode_set(mode='OBJECT')
for pb in a.pose.bones: pb.matrix_basis=Matrix()
vl.update()
if who=='mujer': smooth_region(b,0.0,1.38,0.09,10,False,0.0)
# 2) version detallada
act(b);bpy.ops.object.duplicate();hi=bpy.context.active_object;hi.name='High'
for m in list(hi.modifiers): hi.modifiers.remove(m)
subdivide(hi,2)
if who=='mujer':
    sculpt.RAMP=0.07;mannequin_head(hi,70,1.38);smooth_region(hi,0.076,1.158,0.035,20);smooth_region(hi,0.0,0.745,0.065,25)
else: mannequin_head(hi)
displace(hi,1.0)
# 3) malla ligera con la silueta de la detallada
act(b);sw=b.modifiers.new('sw','SHRINKWRAP');sw.target=hi;sw.wrap_method='NEAREST_SURFACEPOINT'
bpy.ops.object.modifier_move_to_index(modifier='sw',index=0);bpy.ops.object.modifier_apply(modifier='sw')
cs=b.modifiers.new('cs','SMOOTH');cs.factor=0.3;cs.iterations=2;bpy.ops.object.modifier_move_to_index(modifier='cs',index=0);bpy.ops.object.modifier_apply(modifier='cs')
for p in b.data.polygons: p.use_smooth=True
for p in hi.data.polygons: p.use_smooth=True
# 4) hornear mapa normal (detalle muscular) de la detallada a la ligera
img=bpy.data.images.new('normal_'+who,RES,RES,alpha=False,float_buffer=False);img.colorspace_settings.name='Non-Color'
mt=bpy.data.materials.new('MAT_Body');mt.use_nodes=True;nt=mt.node_tree
tex=nt.nodes.new('ShaderNodeTexImage');tex.image=img;nt.nodes.active=tex
b.data.materials.clear();b.data.materials.append(mt)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=1;sc.cycles.device='CPU'
sc.render.bake.use_selected_to_active=True;sc.render.bake.cage_extrusion=0.008;sc.render.bake.max_ray_distance=0.016;sc.render.bake.margin=8
bpy.ops.object.select_all(action='DESELECT');hi.select_set(True);b.select_set(True);vl.objects.active=b
# la detallada sin armadura para que coincida en reposo
for m in list(hi.modifiers):
    if m.type=='ARMATURE': m.show_viewport=False;m.show_render=False
bpy.ops.object.bake(type='NORMAL',normal_space='TANGENT')
img.filepath_raw=os.path.join(OUT,who+'_n.png');img.file_format='PNG';img.save()
bpy.data.objects.remove(hi)
# 5) correctivos por angulo sobre la malla ligera
rig2.make_correctives(b,a)
for pb in a.pose.bones: pb.matrix_basis=Matrix()
vl.update()
# 6) exportar FBX (solo huesos que deforman: los controles IK se quedan en Blender)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,who+'_app.blend'))
bpy.ops.object.select_all(action='DESELECT');a.select_set(True);b.select_set(True);vl.objects.active=a
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,who+'.fbx'),use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=False,path_mode='STRIP',use_armature_deform_only=True,use_mesh_modifiers=False)
print('OK',who,len(b.data.vertices),[k.name for k in b.data.shape_keys.key_blocks],len([x for x in a.data.bones if x.use_deform]))
