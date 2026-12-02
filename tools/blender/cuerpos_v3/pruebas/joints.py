import bpy,sys,math,numpy as np
from mathutils import Vector,Matrix
f,out,tag=sys.argv[-3],sys.argv[-2],sys.argv[-1]
[bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
bpy.ops.import_scene.fbx(filepath=f)
b=[o for o in bpy.data.objects if o.type=='MESH'][0];a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='STUDIO';sc.display.shading.color_type='SINGLE';sc.display.shading.single_color=(.55,.56,.58)
sc.display.shading.show_cavity=False;sc.render.resolution_x=sc.render.resolution_y=360;sc.render.film_transparent=False
W=bpy.data.worlds.new('w');sc.world=W
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=50
def P(n):return a.matrix_world@a.pose.bones['mixamorig:'+n].head
def rot(n,axis,deg):
    pb=a.pose.bones['mixamorig:'+n];h=pb.head.copy();pb.matrix=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,axis)@Matrix.Translation(-h)@pb.matrix;bpy.context.view_layer.update()
def ss(e0,e1,x):t=min(1,max(0,(x-e0)/(e1-e0)));return t*t*(3-2*t)
def drive():
    down=P('Hips')-P('Spine2');kb=b.data.shape_keys.key_blocks
    for s in ('Left','Right'):
        k=s[0];ua=P(s+'ForeArm')-P(s+'Arm');fa=P(s+'Hand')-P(s+'ForeArm');th=P(s+'Leg')-P(s+'UpLeg')
        kb['shoulder_up_'+k].value=ss(100,170,math.degrees(ua.angle(down)));kb['elbow_flex_'+k].value=ss(70,145,math.degrees(ua.angle(fa)));kb['hip_flex_'+k].value=ss(60,115,math.degrees(th.angle(down)))
from mathutils import Quaternion
def tw(q):return 2*math.atan2(-q.y,-q.w) if q.w<0 else 2*math.atan2(q.y,q.w)
def helpers():   # igual que rigFx() del visor
    pb=a.pose.bones
    for s in ('Left','Right'):
        def B(n):return pb['mixamorig:'+n]
        def setq(n,q):
            if 'mixamorig:'+n in pb: B(n).rotation_mode='QUATERNION';B(n).rotation_quaternion=q
        q=B(s+'Arm').matrix_basis.to_quaternion();setq(s+'ShoulderHelper',Quaternion().slerp(q,.5));setq(s+'ArmTwist',Quaternion((0,1,0),-.5*tw(q)))
        q=B(s+'ForeArm').matrix_basis.to_quaternion();setq(s+'ElbowHelper',Quaternion().slerp(q,.5))
        q=B(s+'Hand').matrix_basis.to_quaternion();setq(s+'ForeArmTwist',Quaternion((0,1,0),.5*tw(q)))
        q=B(s+'UpLeg').matrix_basis.to_quaternion();setq(s+'UpLegTwist',Quaternion((0,1,0),-.5*tw(q)))
    bpy.context.view_layer.update()
def reset():
    for pb in a.pose.bones: pb.matrix_basis=Matrix()
    bpy.context.view_layer.update()
def look(tgt,frm):cam.location=frm;cam.rotation_euler=(Vector(tgt)-Vector(frm)).to_track_quat('-Z','Y').to_euler()
tests=[]
for d in (0,45,90,125,145): tests.append(('codo',d,lambda d=d:rot('LeftForeArm','Z',d),lambda:(P('LeftForeArm'),P('LeftForeArm')+Vector((0.05,-0.25,0.7)))))
for d in (0,40,70,90): tests.append(('hombro',90+d,lambda d=d:rot('LeftArm','Y',-d),lambda:(P('LeftArm')+Vector((0.05,0,0.05)),P('LeftArm')+Vector((0.35,-0.85,0.2)))))
for d in (0,45,90,120): tests.append(('cadera',d,lambda d=d:rot('LeftUpLeg','X',-d),lambda:(P('LeftUpLeg')+Vector((0,-0.1,-0.1)),P('LeftUpLeg')+Vector((0.95,-0.35,0.0)))))
for name,deg,fn,cv in tests:
    reset();fn();helpers();drive();t,fr=cv();look(t,fr)
    sc.render.filepath=f'{out}/{tag}_{name}_{deg:03d}.png';bpy.ops.render.render(write_still=True)
    vals={k.name:round(k.value,2) for k in b.data.shape_keys.key_blocks if k.value>0 and k.name.endswith('_L')}
    print('T',tag,name,deg,vals)
