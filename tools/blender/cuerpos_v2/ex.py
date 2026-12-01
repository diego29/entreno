import bpy, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
import lib, rig2
from rig2 import B, SIDES, aim, rot_world, set_hips, spine_curve, legs_planted, foot_pos, auto_clavicle, drive_helpers
# ---------- agarre ----------
GRIP={'Index':(55,85,45),'Middle':(58,88,45),'Ring':(60,90,45),'Pinky':(62,90,45)}
def grip(a,amount=1.0):
    for s,sg in SIDES:
        for f,(j1,j2,j3) in GRIP.items():
            for j,ang in zip((1,2,3),(j1,j2,j3)): rot_world_local(a,'%sHand%s%d'%(s,f,j),'Y',sg*ang*amount)
        # pulgar: cierra hacia la palma y cruza por debajo
        rot_world_local(a,s+'HandThumb1','X',-25*amount);rot_world_local(a,s+'HandThumb1','Y',sg*20*amount)
        rot_world_local(a,s+'HandThumb2','Y',sg*35*amount);rot_world_local(a,s+'HandThumb3','Y',sg*30*amount)
def rot_world_local(a,name,axis,deg): rot_world(a,name,axis,deg)
def base_reset(a,amount=1.0):
    for pb in a.pose.bones: pb.matrix_basis=Matrix()
    bpy.context.view_layer.update();lib.posture(a);grip(a,amount)
def grip_point(a,s):
    pb=a.pose.bones[B(s+'HandMiddle1')];p2=a.pose.bones[B(s+'HandMiddle2')]
    return (pb.head*0.35+p2.head*0.65)  # punto medio entre nudillo y falange
# ---------- orientacion de palma ----------
def orient_palm(a,s,sg,want):
    pb=a.pose.bones[B(s+'Hand')];fa=(pb.tail-pb.head).normalized()
    rest=pb.bone.matrix_local.to_3x3();cur=pb.matrix.to_3x3()
    n0=Vector((0,0,-1))                                 # palma hacia abajo en pose T
    n=(cur@rest.inverted()@n0)
    w=Vector(want);w=(w-fa*w.dot(fa));n=(n-fa*n.dot(fa))
    if w.length<1e-4 or n.length<1e-4: return
    w.normalize();n.normalize()
    angd=math.degrees(math.atan2(fa.dot(n.cross(w)),n.dot(w)))
    h=pb.head.copy();R=Matrix.Translation(h)@Matrix.Rotation(math.radians(angd),4,fa)@Matrix.Translation(-h)
    pb.matrix=R@pb.matrix;bpy.context.view_layer.update()
def arm_side(a,s,sg,ad,fd,palm,clav=True):
    ad=(sg*ad[0],ad[1],ad[2]);fd=(sg*fd[0],fd[1],fd[2]);pw=(sg*palm[0],palm[1],palm[2])
    if clav: auto_clavicle(a,s,sg,ad)
    aim(a,s+'Arm',ad);aim(a,s+'ForeArm',fd)
    pb=a.pose.bones[B(s+'Hand')];aim(a,s+'Hand',fd)
    orient_palm(a,s,sg,pw)
def lerp(x,y,t): return tuple(x[i]+(y[i]-x[i])*t for i in range(3))
def ease(t): return 0.5-0.5*math.cos(math.pi*t)
# ---------- ejercicios: fase t en [0,1] (0 inicio, 1 contraccion) ----------
def curl(a,t,mode='supino'):
    base_reset(a);feet=foot_pos(a)
    th=math.radians(12+(140-12)*t)
    for s,sg in SIDES:
        fd=(0.07,-math.sin(th),-math.cos(th))
        palm=(0,-math.cos(th),math.sin(th)) if mode=='supino' else (-1,0,0)
        arm_side(a,s,sg,(0.07,-0.04-0.08*t,-1),fd,palm,clav=False)
def press(a,t):
    base_reset(a)
    ad=lerp((0.5,-0.45,-0.75),(0.3,-0.06,1),t);fd=lerp((0.04,-0.18,1),(0.08,-0.04,1),t)
    for s,sg in SIDES: arm_side(a,s,sg,ad,fd,(0,-1,0))
def remo(a,t):
    base_reset(a);feet=foot_pos(a)
    set_hips(a,pitch=55,down=0.09,back=0.14);spine_curve(a,-6);rot_world(a,'Neck','X',-16)
    legs_planted(a,feet,(0,-1,0.0))
    ad=lerp((0.12,-0.22,-1),(0.28,0.78,-0.55),t);fd=lerp((0.04,-0.06,-1),(0.05,0.12,-1),t)
    for s,sg in SIDES: arm_side(a,s,sg,ad,fd,(0,1,0))
EXS={'curl':lambda a,t:curl(a,t,'supino'),'curl_martillo':lambda a,t:curl(a,t,'martillo'),'press_barra':press,'remo_barra':remo}
EQUIP={'curl':'dumbbells','curl_martillo':'dumbbells','press_barra':'bar','remo_barra':'bar'}
# ciclo: subida 1s, pausa 0.3, bajada 1.7, pausa 0.4  (30 fps)
def phase(frame,total=102):
    f=frame%total
    if f<30: return ease(f/30)
    if f<39: return 1.0
    if f<90: return 1-ease((f-39)/51)
    return 0.0
# ---------- equipo ----------
def mat(name,col,rough=0.4,metal=0.0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=col;p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
def cyl(name,r,depth,mtl,loc=(0,0,0),rot=(0,0,0),verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=loc,rotation=rot)
    o=bpy.context.active_object;o.name=name;o.data.materials.append(mtl)
    for p in o.data.polygons: p.use_smooth=True
    return o
def join(objs,name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0];bpy.ops.object.join();o=bpy.context.active_object;o.name=name
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);return o
def dumbbell(name):
    steel=mat('MAT_Acero',(0.55,0.56,0.58,1),0.3,1.0);plate=mat('MAT_Disco',(0.06,0.065,0.08,1),0.55);acc=mat('MAT_Coral',(0.94,0.32,0.26,1),0.5)
    parts=[cyl(name+'_h',0.016,0.15,steel,rot=(math.pi/2,0,0))]
    for y in (-0.095,0.095):
        parts.append(cyl(name+'_p',0.075,0.045,plate,loc=(0,y,0),rot=(math.pi/2,0,0)))
        parts.append(cyl(name+'_c',0.03,0.006,acc,loc=(0,y*1.25,0),rot=(math.pi/2,0,0)))
    return join(parts,name)
def barbell(name,half):
    steel=mat('MAT_Acero',(0.55,0.56,0.58,1),0.3,1.0);plate=mat('MAT_Disco',(0.06,0.065,0.08,1),0.55);acc=mat('MAT_Coral',(0.94,0.32,0.26,1),0.5)
    parts=[cyl(name+'_b',0.014,2.0,steel,loc=(0,0,0),rot=(math.pi/2,0,0))]
    for y in (-0.82,0.82):
        parts.append(cyl(name+'_p',0.17,0.05,plate,loc=(0,y,0),rot=(math.pi/2,0,0),verts=48))
        parts.append(cyl(name+'_c',0.172,0.008,acc,loc=(0,y*1.035,0),rot=(math.pi/2,0,0),verts=48))
        parts.append(cyl(name+'_k',0.03,0.03,steel,loc=(0,y*0.955,0),rot=(math.pi/2,0,0)))
    o=join(parts,name);return o
def attach(o,a,s,frame_fn,center=False):
    # coloca el objeto en el agarre (en pose de referencia) y lo cuelga del hueso de la mano
    frame_fn()
    pb=a.pose.bones[B(s+'Hand')];c=grip_point(a,s)
    # eje de la barra = de lado pulgar a lado meñique (perpendicular a los dedos, en el plano de la palma)
    i1=a.pose.bones[B(s+'HandIndex1')].head;p1=a.pose.bones[B(s+'HandPinky1')].head
    ax=(p1-i1).normalized();fing=(a.pose.bones[B(s+'HandMiddle1')].tail-a.pose.bones[B(s+'HandMiddle1')].head).normalized()
    if center: ax=Vector((1 if ax.x>0 else -1,0,0))
    z=ax.cross(fing).normalized();x=ax.cross(z).normalized()
    M=Matrix((x,ax,z)).transposed().to_4x4();M.translation=c
    if center:
        d=-c.x/ax.x if abs(ax.x)>0.3 else 0
        o.data.transform(Matrix.Translation((0,d,0)))
        M.translation=c
    o.parent=a;o.parent_type='BONE';o.parent_bone=B(s+'Hand');bpy.context.view_layer.update()
    o.matrix_world=a.matrix_world@M;bpy.context.view_layer.update()
