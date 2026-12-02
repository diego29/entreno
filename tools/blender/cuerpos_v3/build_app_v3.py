# Genera el cuerpo para la app: malla ligera con la silueta esculpida, mapa normal con el detalle,
# rig v2 (pesos, huesos de apoyo/torsion), postura corregida como pose de reposo y correctivos.
import sys,os;sys.path.insert(0,'.')
from lib import *; import sculpt; from sculpt import *; import lib, rig2
def blank_face(o,a):
    # rostro de maniquí: la cara se funde con un óvalo (elipsoide ajustado a la cabeza): sin cejas, nariz, boca ni cuencas
    import rigfix
    me=o.data;n=len(me.vertices);P=np.empty(n*3);me.vertices.foreach_get('co',P);P=P.reshape(-1,3)
    hz=rigfix.head(a,'Head')[2];H=(P[:,2]>hz+0.02)&(np.abs(P[:,0])<0.15);top=P[H,2].max()
    c=np.array([0.0,(np.percentile(P[H,1],1)+np.percentile(P[H,1],99))/2,(hz+top)/2+0.01])
    R=np.array([np.percentile(np.abs(P[H,0]),99.5),(np.percentile(P[H,1],99)-np.percentile(P[H,1],1))/2,(top-hz)/2+0.01])
    V=P-c;k=1/np.sqrt(((V/R)**2).sum(1)+1e-12);T=c+V*k[:,None]            # punto del elipsoide en la misma dirección
    fz=np.clip((P[:,2]-(hz+0.03))/0.05,0,1)                                 # se apaga hacia la mandíbula/cuello
    fy=np.clip((c[1]-P[:,1])/0.03,0,1)                                      # solo el frente (la cara mira a -Y)
    fx=np.clip((R[0]*0.8-np.abs(P[:,0]))/0.02,0,1)                          # no toca orejas/costados
    w=(fz*fy*fx)**1.0*float(os.environ.get('FACEK','1.0'));w=smooth_field(me,w,8)
    P=P+(T-P)*w[:,None];me.vertices.foreach_set('co',P.ravel());me.update()
    print('blank_face c',c.round(3),'R',R.round(3),'max move',float((np.linalg.norm(T-P,axis=1)*0+np.linalg.norm((T-P)*w[:,None],axis=1)).max()))
def micro(o,amp):
    # microdetalle sutil: ondulación suave de baja amplitud (rompe la superficie perfectamente lisa sin parecer piel)
    if amp<=0: return
    me=o.data;n=len(me.vertices);P=np.empty(n*3);N=np.empty(n*3);me.vertices.foreach_get('co',P);me.vertices.foreach_get('normal',N);P=P.reshape(-1,3);N=N.reshape(-1,3)
    rng=np.random.default_rng(7);D=np.zeros(n)
    for f,a in ((55,1.0),(110,0.5),(220,0.25)):
        k=rng.normal(size=(6,3));k/=np.linalg.norm(k,axis=1)[:,None];ph=rng.uniform(0,6.283,6)
        D+=a*np.sin((P@k.T)*f+ph).sum(1)/6
    head=np.clip((P[:,2]-(1.40 if sculpt.FEM else 1.50))/0.04,0,1);D*=1-head
    D=smooth_field(me,D,2);P=P+N*(amp*D)[:,None];me.vertices.foreach_set('co',P.ravel());me.update()
who=sys.argv[1];OUT=sys.argv[2];RES=int(sys.argv[3]) if len(sys.argv)>3 else 2048
DISP=float(os.environ.get('DISP','1.3'));MICRO=float(os.environ.get('MICRO','0.00035'))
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
    sculpt.RAMP=0.07;mannequin_head(hi,int(os.environ.get('HEADIT_F','220')),1.38);smooth_region(hi,0.076,1.158,0.035,20);smooth_region(hi,0.0,0.745,0.065,25)
else: mannequin_head(hi,int(os.environ.get('HEADIT_M','160')))
blank_face(hi,a)
displace(hi,DISP*(0.85 if who=='mujer' else 1.0))
micro(hi,MICRO)
# 3) malla ligera con la silueta de la detallada
act(b);sw=b.modifiers.new('sw','SHRINKWRAP');sw.target=hi;sw.wrap_method='NEAREST_SURFACEPOINT'
bpy.ops.object.modifier_move_to_index(modifier='sw',index=0);bpy.ops.object.modifier_apply(modifier='sw')
cs=b.modifiers.new('cs','SMOOTH');cs.factor=0.3;cs.iterations=2;bpy.ops.object.modifier_move_to_index(modifier='cs',index=0);bpy.ops.object.modifier_apply(modifier='cs')
for p in b.data.polygons: p.use_smooth=True
for p in hi.data.polygons: p.use_smooth=True
# 3b) UV: reacomodar islas para aprovechar todo el mapa (antes ~1/3 sin usar)
act(b);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=True,margin=0.004);bpy.ops.object.mode_set(mode='OBJECT')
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
# 4b) mapa de cavidad (oclusión corta): oscurece las separaciones entre músculos, quita el aspecto de plástico liso
ao=bpy.data.images.new('ao_'+who,RES,RES,alpha=False,float_buffer=True);ao.colorspace_settings.name='Non-Color';tex.image=ao
# cavidad por curvatura de la malla detallada (los surcos entre músculos son cóncavos)
me=hi.data;n=len(me.vertices);P=np.empty(n*3);N=np.empty(n*3);me.vertices.foreach_get('co',P);me.vertices.foreach_get('normal',N);P=P.reshape(-1,3);N=N.reshape(-1,3)
E=adjacency(me);deg=np.bincount(E.ravel(),minlength=n).astype(float)
def lap(X):
    acc=np.zeros_like(X);np.add.at(acc,E[:,0],X[E[:,1]]);np.add.at(acc,E[:,1],X[E[:,0]]);return acc/np.maximum(deg,1)[:,None]-X
Ps=P.copy()
for _ in range(int(os.environ.get('CVS','6'))): Ps=Ps+0.5*lap(Ps)        # curvatura a escala de músculo, no de polígono
K=(lap(Ps)*N).sum(1)                                                      # >0 = cóncavo
K=smooth_field(me,K,3);sc_=np.percentile(np.abs(K),97)+1e-9;cav=np.clip(K/sc_,0,1)
v=1-cav
ca=me.color_attributes.new('cav','FLOAT_COLOR','POINT')
ca.data.foreach_set('color',np.repeat(v,4).reshape(-1,4).astype(np.float32).ravel())
em=bpy.data.materials.new('cavm');em.use_nodes=True;t=em.node_tree;t.nodes.clear()
at=t.nodes.new('ShaderNodeAttribute');at.attribute_name='cav';es=t.nodes.new('ShaderNodeEmission');mo=t.nodes.new('ShaderNodeOutputMaterial')
t.links.new(at.outputs['Color'],es.inputs['Color']);t.links.new(es.outputs[0],mo.inputs['Surface'])
hi.data.materials.clear();hi.data.materials.append(em);sc.cycles.samples=1
bpy.ops.object.bake(type='EMIT')
ao.filepath_raw=os.path.join(OUT,who+'_ao.exr');ao.file_format='OPEN_EXR';ao.save()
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
