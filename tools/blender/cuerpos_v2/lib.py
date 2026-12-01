import bpy, math, sys, numpy as np
from mathutils import Vector, Matrix
def load(who='hombre'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath='/home/claude/entreno/public/anim/modelos/%s.fbx'%who)
    b=bpy.data.objects['Human'];bpy.context.view_layer.objects.active=b
    try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except Exception as e: print('normals',e)
    print('custom normals', b.data.has_custom_normals)
    return b, bpy.data.objects['Human.rig']
def rotb(arm,name,axis,deg):
    pb=arm.pose.bones[name];h=pb.head.copy()
    R=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,axis)@Matrix.Translation(-h)
    pb.matrix=R@pb.matrix;bpy.context.view_layer.update()
POST=(-4,-8,12)
def posture(arm):
    rotb(arm,'mixamorig:Spine2','X',POST[0])
    rotb(arm,'mixamorig:Neck','X',POST[1])
    rotb(arm,'mixamorig:Head','X',POST[2])
def fingers(arm):
    for side,s in (('Left',1),('Right',-1)):
        for f,amt,spr in (('Index',9,6),('Middle',12,0),('Ring',14,-4),('Pinky',16,-8)):
            rotb(arm,'mixamorig:%sHand%s1'%(side,f),'Z',s*spr)
            for j in (1,2,3): rotb(arm,'mixamorig:%sHand%s%d'%(side,f,j),'Y',s*amt*(0.6 if j==1 else 1.0))
            arm.pose.bones['mixamorig:%sHand%s1'%(side,f)].scale=(0.93,0.92,0.95) if False else arm.pose.bones['mixamorig:%sHand%s1'%(side,f)].scale
            pb=arm.pose.bones['mixamorig:%sHand%s1'%(side,f)];ax=list(pb.scale);pb.scale=(1.06,0.92,1.06);bpy.context.view_layer.update()
        for j in (1,2,3): rotb(arm,'mixamorig:%sHandThumb%d'%(side,j),'Y',s*5)
def pose_A(arm, deg=48):
    posture(arm);fingers(arm)
    for side,s in (('Left',1),('Right',-1)):
        pb=arm.pose.bones['mixamorig:%sArm'%side]
        h=pb.head.copy()
        R=Matrix.Translation(h)@Matrix.Rotation(math.radians(s*deg),4,'Y')@Matrix.Translation(-h)
        pb.matrix=R@pb.matrix
        bpy.context.view_layer.update()
def material(o):
    mat=bpy.data.materials.get('MAT_Body_WarmGray') or bpy.data.materials.new('MAT_Body_WarmGray')
    mat.use_nodes=True
    p=mat.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(0.2,0.195,0.19,1);p.inputs['Roughness'].default_value=0.5
    o.data.materials.clear();o.data.materials.append(mat)
    for poly in o.data.polygons: poly.use_smooth=True
    return mat
def studio(res=(600,900),samples=40):
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=samples;sc.cycles.use_denoising=True
    sc.render.resolution_x,sc.render.resolution_y=res
    sc.view_settings.view_transform='AgX'
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(0.01,0.012,0.017,1);w.node_tree.nodes['Background'].inputs[1].default_value=1
    c=Vector((0,0,0.95))
    def light(name,loc,energy,size,col=(1,1,1)):
        l=bpy.data.lights.new(name,'AREA');l.energy=energy;l.size=size;l.color=col
        o=bpy.data.objects.new(name,l);sc.collection.objects.link(o);o.location=loc
        o.rotation_euler=(c-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
    rig=bpy.data.objects.new('lights',None);sc.collection.objects.link(rig)
    for o in (light('key',(-2.4,-1.9,2.6),420,1.0),light('rim',(2.2,2.4,1.9),420,0.9,(1,0.5,0.4)),light('rim2',(-2.2,2.0,1.6),220,0.9),light('fill',(2.4,-2.2,0.9),18,3)):
        o.parent=rig
    cam=bpy.data.cameras.new('cam');cam.lens=60;co=bpy.data.objects.new('cam',cam);sc.collection.objects.link(co)
    co.location=(0,-5.0,0.95);co.rotation_euler=(math.radians(90),0,0);sc.camera=co
    return rig,co
def render_views(rig,co,prefix,views=(('frente',0),('lado',90),('espalda',180))):
    sc=bpy.context.scene;out=[]
    piv=bpy.data.objects.new('piv',None);sc.collection.objects.link(piv)
    co.parent=piv;rig.parent=piv
    for name,a in views:
        piv.rotation_euler=(0,0,math.radians(a));bpy.context.view_layer.update()
        sc.render.filepath='%s_%s.png'%(prefix,name);bpy.ops.render.render(write_still=True);out.append(sc.render.filepath)
    return out
