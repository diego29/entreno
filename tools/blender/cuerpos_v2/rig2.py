import bpy, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
from sculpt import adjacency
import rigfix, lib
SIDES=(('Left',1),('Right',-1))
def B(n): return 'mixamorig:'+n
def ss(e0,e1,x): t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
# ---------------- pesos ----------------
def build_weights(b,a):
    me=b.data;n=len(me.vertices);P=np.empty(n*3);me.vertices.foreach_get('co',P);P=P.reshape(-1,3)
    E=adjacency(me);deg=np.bincount(E.ravel(),minlength=n).astype(float)
    W=rigfix.weights(b)
    hd=lambda k: rigfix.head(a,k)
    def ball(c,r): d=np.linalg.norm(P-c,axis=1);return np.clip((r-d)/(0.5*r),0,1)
    zh=hd('Hips')[2];zn=hd('Neck')[2]
    torso=np.clip(1-np.abs(P[:,2]-(zh+zn)/2)/((zn-zh)/2+0.05),0,1)*(np.abs(P[:,0])<0.22)
    m1=np.clip(torso*1.6,0,1)
    W=rigfix.smooth_w(W,E,deg,m1,25)           # flexion gradual de columna (pelvis->cuello)
    m2=np.zeros(n)
    for s,_ in SIDES:
        m2=np.maximum(m2,ball(hd(s+'Arm'),0.16))      # hombro/axila/pecho/escapula
        m2=np.maximum(m2,ball(hd(s+'ForeArm'),0.09))  # codo
        m2=np.maximum(m2,ball(hd(s+'Hand'),0.05))     # muneca
        m2=np.maximum(m2,ball(hd(s+'UpLeg'),0.17))    # cadera/ingle/gluteo
        m2=np.maximum(m2,ball(hd(s+'Leg'),0.09))      # rodilla
    m2=np.maximum(m2,ball(hd('Neck'),0.10))           # base del cuello / trapecio
    W=rigfix.smooth_w(W,E,deg,m2,15)
    return P,W
# ---------------- huesos ----------------
def add_bones(a):
    bpy.context.view_layer.objects.active=a;bpy.ops.object.mode_set(mode='EDIT');eb=a.data.edit_bones
    made=[]
    def mk(name,parent,head,tail,roll,deform=True):
        nb=eb.new(B(name));nb.head=head;nb.tail=tail;nb.roll=roll;nb.parent=eb[B(parent)] if parent else None;nb.use_deform=deform;made.append(name);return nb
    for s,sg in SIDES:
        arm=eb[B(s+'Arm')];fa=eb[B(s+'ForeArm')];ul=eb[B(s+'UpLeg')];lg=eb[B(s+'Leg')];hand=eb[B(s+'Hand')];foot=eb[B(s+'Foot')]
        mk(s+'ShoulderHelper',s+'Shoulder',arm.head.copy(),arm.head+(arm.tail-arm.head).normalized()*0.05,arm.roll)
        mk(s+'ElbowHelper',s+'Arm',fa.head.copy(),fa.head+(fa.tail-fa.head).normalized()*0.05,fa.roll)
        mk(s+'ArmTwist',s+'Arm',arm.head.copy(),arm.head.lerp(arm.tail,0.5),arm.roll)
        mk(s+'ForeArmTwist',s+'ForeArm',fa.head.lerp(fa.tail,0.5),fa.tail.copy(),fa.roll)
        mk(s+'UpLegTwist',s+'UpLeg',ul.head.copy(),ul.head.lerp(ul.tail,0.5),ul.roll)
        # controles IK (no deforman, no se exportan)
        mk('IK_Hand_'+s[0],None,hand.head.copy(),hand.head+Vector((sg*0.08,0,0)),0,False)
        mk('Pole_Elbow_'+s[0],None,fa.head+Vector((0,0.35,0)),fa.head+Vector((0,0.40,0)),0,False)
        mk('IK_Foot_'+s[0],None,foot.head.copy(),foot.head+Vector((0,-0.1,0)),0,False)
        mk('Pole_Knee_'+s[0],None,lg.head+Vector((0,-0.45,0)),lg.head+Vector((0,-0.5,0)),0,False)
    bpy.ops.object.mode_set(mode='POSE')
    for pb in a.pose.bones: pb.rotation_mode='QUATERNION'
    # IK constraints (muteados = FK por defecto)
    for s,_ in SIDES:
        for chain,tgt,pole in ((s+'ForeArm','IK_Hand_'+s[0],'Pole_Elbow_'+s[0]),(s+'Leg','IK_Foot_'+s[0],'Pole_Knee_'+s[0])):
            c=a.pose.bones[B(chain)].constraints.new('IK');c.name='IK';c.target=a;c.subtarget=B(tgt);c.pole_target=a;c.pole_subtarget=B(pole);c.chain_count=2;c.mute=True
    bpy.ops.object.mode_set(mode='OBJECT')
    return made
def tune_poles(a):
    # elige pole_angle que no mueva la cadena en reposo
    for s,_ in SIDES:
        for chain in (s+'ForeArm',s+'Leg'):
            pb=a.pose.bones[B(chain)];c=pb.constraints['IK'];c.mute=False;par=pb.parent
            ref=(par.tail.copy(),pb.tail.copy())
            best=None
            for ang in range(-180,181,5):
                c.pole_angle=math.radians(ang);bpy.context.view_layer.update()
                d=(a.pose.bones[B(chain)].parent.tail-ref[0]).length
                if best is None or d<best[0]: best=(d,ang)
            c.pole_angle=math.radians(best[1]);c.mute=True;bpy.context.view_layer.update()
def weight_twists(b,a,P,W):
    n=len(P);vg=b.vertex_groups
    for s,_ in SIDES:
        for tw,src,lo,hi,frac,prox in ((s+'ForeArmTwist',s+'ForeArm',0.25,0.9,0.85,False),(s+'ArmTwist',s+'Arm',0.15,0.75,0.6,True),(s+'UpLegTwist',s+'UpLeg',0.15,0.75,0.6,True)):
            bn=a.data.bones[B(src)];h=np.array(a.matrix_world@bn.head_local);t=np.array(a.matrix_world@bn.tail_local)
            g=vg.new(name=B(tw));W=np.hstack([W,np.zeros((n,1))]);si=vg[B(src)].index
            u=((P-h)@(t-h))/((t-h)@(t-h))
            f=(1-ss(lo,hi,u))*(u>-0.1) if prox else ss(lo,hi,u)
            mv=W[:,si]*f*frac;W[:,si]-=mv;W[:,g.index]+=mv
    for s,_ in SIDES:
        for hp,src,joint,r in ((s+'ShoulderHelper',s+'Arm',s+'Arm',0.11),(s+'ElbowHelper',s+'ForeArm',s+'ForeArm',0.06)):
            g=vg.new(name=B(hp));W=np.hstack([W,np.zeros((n,1))])
            par=a.data.bones[B(hp)].parent.name;si=vg[B(src)].index;pi=vg[par].index
            c=rigfix.head(a,joint);w=np.clip((r-np.linalg.norm(P-c,axis=1))/(0.5*r),0,1)*0.6
            m1=W[:,si]*w*0.5;m2=W[:,pi]*w*0.5;W[:,si]-=m1;W[:,pi]-=m2;W[:,g.index]+=m1+m2
    return W
def build(b,a):
    P,W=build_weights(b,a)
    add_bones(a)
    W=weight_twists(b,a,P,W)
    rigfix.set_weights(b,W)
    tune_poles(a)
# ---------------- automatismos (se hornean en cada pose) ----------------
def twist_angle(q):
    return 2*math.atan2(q.y,q.w)
def drive_helpers(a):
    for s,_ in SIDES:
        pb=lambda n:a.pose.bones[B(n)]
        qa=pb(s+'Arm').matrix_basis.to_quaternion();qf=pb(s+'ForeArm').matrix_basis.to_quaternion()
        pb(s+'ShoulderHelper').rotation_quaternion=Quaternion().slerp(qa,0.5)
        pb(s+'ElbowHelper').rotation_quaternion=Quaternion().slerp(qf,0.5)
        pb(s+'ForeArmTwist').rotation_quaternion=Quaternion((0,1,0),0.5*twist_angle(pb(s+'Hand').matrix_basis.to_quaternion()))
        pb(s+'ArmTwist').rotation_quaternion=Quaternion((0,1,0),-0.5*twist_angle(qa))
        pb(s+'UpLegTwist').rotation_quaternion=Quaternion((0,1,0),-0.5*twist_angle(pb(s+'UpLeg').matrix_basis.to_quaternion()))
    bpy.context.view_layer.update()
def rot_world(a,name,axis,deg,pivot=None):
    pb=a.pose.bones[B(name)];h=pb.head.copy() if pivot is None else pivot
    pb.matrix=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,axis)@Matrix.Translation(-h)@pb.matrix;bpy.context.view_layer.update()
def aim(a,name,d):
    pb=a.pose.bones[B(name)];h=pb.head.copy();cur=(pb.tail-h).normalized();d=Vector(d).normalized()
    q=cur.rotation_difference(d).to_matrix().to_4x4()
    pb.matrix=Matrix.Translation(h)@q@Matrix.Translation(-h)@pb.matrix;bpy.context.view_layer.update()
def auto_clavicle(a,s,sg,armdir):
    d=Vector(armdir).normalized()
    ab=math.degrees(math.acos(max(-1,min(1,-d.z))))        # 0 colgando, 180 arriba
    elev=max(0,ab-60)*0.10
    retr=22*max(0,d.y)-8*max(0,-d.y)                          # atras = retraccion, adelante = protraccion
    rot_world(a,s+'Shoulder','Y',-sg*elev)
    rot_world(a,s+'Shoulder','Z',sg*retr)
def two_bone(a,upper,lower,target,pole):
    # IK analitico: coloca codo/rodilla con un vector de polo
    pu=a.pose.bones[B(upper)];pl=a.pose.bones[B(lower)]
    root=pu.head.copy();L1=pu.length;L2=pl.length;T=Vector(target)
    v=T-root;d=min(v.length,L1+L2-1e-4);v.normalize()
    pv=Vector(pole);pv=(pv-v*pv.dot(v)).normalized()
    cosA=(L1*L1+d*d-L2*L2)/(2*L1*d);A=math.acos(max(-1,min(1,cosA)))
    mid=root+(v*math.cos(A)+pv*math.sin(A))*L1
    aim(a,upper,mid-root);aim(a,lower,T-a.pose.bones[B(lower)].head)
def reset(a):
    for pb in a.pose.bones: pb.matrix_basis=Matrix()
    bpy.context.view_layer.update();lib.posture(a);lib.fingers(a)
def set_hips(a,pitch=0,down=0,back=0):
    pb=a.pose.bones[B('Hips')]
    pb.matrix=Matrix.Translation((0,back,-down))@pb.matrix;bpy.context.view_layer.update()
    if pitch: rot_world(a,'Hips','X',pitch)
def spine_curve(a,total):
    # reparte flexion: 30% lumbar, 35% dorsal, 35% alta
    for n,f in (('Spine',0.3),('Spine1',0.35),('Spine2',0.35)): rot_world(a,n,'X',total*f)
def arms(a,armdir,foredir,clav=True):
    for s,sg in SIDES:
        ad=(sg*armdir[0],armdir[1],armdir[2]);fd=(sg*foredir[0],foredir[1],foredir[2])
        if clav: auto_clavicle(a,s,sg,ad)
        aim(a,s+'Arm',ad);aim(a,s+'ForeArm',fd)
def legs_planted(a,feet,pole=(0,-1,0.1)):
    for (s,sg),f in zip(SIDES,feet):
        two_bone(a,s+'UpLeg',s+'Leg',f,(pole[0]+sg*0.15,pole[1],pole[2]))
        # pie plano: restaurar orientacion de reposo en mundo
        pf=a.pose.bones[B(s+'Foot')];bone=pf.bone
        pf.matrix=Matrix.Translation(pf.head)@(a.matrix_world.inverted()@a.matrix_world@bone.matrix_local).to_3x3().to_4x4();bpy.context.view_layer.update()
def foot_pos(a):
    return [a.pose.bones[B(s+'Foot')].head.copy() for s,_ in SIDES]
POSES=['neutral','elevacion_lateral','press_militar','press_militar_abajo','curl','sentadilla','peso_muerto','remo','fondos','flexion_brazos']
def pose(a,name):
    reset(a);feet=foot_pos(a)
    if name=='neutral': arms(a,(0.67,0,-0.74),(0.62,-0.08,-0.78))
    elif name=='elevacion_lateral': arms(a,(1,-0.12,0.05),(1,-0.18,0.08))
    elif name=='press_militar': arms(a,(0.3,-0.05,1),(0.12,-0.05,1))
    elif name=='press_militar_abajo': arms(a,(1,-0.1,0.0),(0.08,-0.15,1))
    elif name=='curl': arms(a,(0.12,0.05,-1),(0.12,-0.8,0.6))
    elif name=='sentadilla':
        set_hips(a,pitch=18,down=0.40,back=0.16);spine_curve(a,6)
        legs_planted(a,[f+Vector((0,0,0)) for f in feet],(0,-1,0.15))
        arms(a,(0.35,-0.9,-0.25),(0.0,-0.85,0.5))
    elif name=='peso_muerto':
        set_hips(a,pitch=55,down=0.08,back=0.14);spine_curve(a,-8);rot_world(a,'Neck','X',-15)
        legs_planted(a,feet,(0,-1,0.0))
        arms(a,(0.08,-0.15,-1),(0.04,-0.1,-1))
    elif name=='remo':
        set_hips(a,pitch=62,down=0.10,back=0.15);spine_curve(a,-6);rot_world(a,'Neck','X',-18)
        legs_planted(a,feet,(0,-1,0.0))
        arms(a,(0.3,0.75,-0.55),(0.05,0.05,-1))
    elif name=='fondos':
        set_hips(a,down=0.42)
        for s,sg in SIDES: aim(a,s+'UpLeg',(sg*0.12,-1,0.0));aim(a,s+'Leg',(sg*0.04,0.1,-1))
        spine_curve(a,-6)
        arms(a,(0.28,0.6,-0.75),(0.08,-0.3,-1))
    elif name=='flexion_brazos':
        rot_world(a,'Hips','X',80)
        for s,sg in SIDES: aim(a,s+'UpLeg',(sg*0.05,0.97,-0.22));aim(a,s+'Leg',(sg*0.02,0.97,-0.22))
        rot_world(a,'Neck','X',-20)
        arms(a,(0.5,0.45,-0.55),(0.05,0.1,-1))
        hz=min(a.pose.bones[B(s+'Hand')].head.z for s,_ in SIDES);set_hips(a,down=hz-0.05)
    drive_helpers(a)
# ---------------- correctivos por pose ----------------
def _skin_mats(b,a):
    me=b.data;n=len(me.vertices);vg=b.vertex_groups
    R={}
    for g in vg:
        pb=a.pose.bones.get(g.name)
        if pb is None: continue
        R[g.index]=np.array((pb.matrix@pb.bone.matrix_local.inverted()).to_3x3())
    M=np.zeros((n,3,3));S=np.zeros(n)
    for v in me.vertices:
        for g in v.groups:
            if g.group in R and g.weight>0: M[v.index]+=g.weight*R[g.group];S[v.index]+=g.weight
    M[S==0]=np.eye(3)
    return M
def _eval_co(b):
    dg=bpy.context.evaluated_depsgraph_get();ev=b.evaluated_get(dg);m=ev.to_mesh()
    P=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',P);ev.to_mesh_clear();return P.reshape(-1,3)
CORR=[('shoulder_up','Arm',0.17,lambda a: arms(a,(0.3,-0.05,1),(0.12,-0.05,1))),
      ('elbow_flex','ForeArm',0.10,lambda a: arms(a,(0.12,0.05,-1),(0.1,-0.55,0.83),clav=False)),
      ('hip_flex','UpLeg',0.19,lambda a: [aim(a,s+'UpLeg',(sg*0.15,-0.93,0.33)) for s,sg in SIDES])]
def make_correctives(b,a):
    me=b.data;n=len(me.vertices)
    R0=np.empty(n*3);me.vertices.foreach_get('co',R0);R0=R0.reshape(-1,3)
    if not me.shape_keys: b.shape_key_add(name='Basis')
    for key,joint,r,fn in CORR:
        reset(a);fn(a);drive_helpers(a)
        cen={s:np.array(a.data.bones[B(s+joint)].head_local) for s,_ in SIDES}
        mask=np.zeros(n)
        for s,_ in SIDES: d=np.linalg.norm(R0-cen[s],axis=1);mask=np.maximum(mask,np.clip((r-d)/(0.5*r),0,1))
        g=b.vertex_groups.new(name='_cs_'+key)
        for i in np.nonzero(mask)[0]: g.add([int(i)],float(mask[i]),'REPLACE')
        m=b.modifiers.new('cs','CORRECTIVE_SMOOTH');m.factor=0.6;m.iterations=18;m.smooth_type='LENGTH_WEIGHTED';m.rest_source='ORCO';m.vertex_group=g.name;m.use_pin_boundary=False
        m.show_viewport=False;bpy.context.view_layer.update();A=_eval_co(b)
        m.show_viewport=True;bpy.context.view_layer.update();Bc=_eval_co(b)
        b.modifiers.remove(m);b.vertex_groups.remove(g)
        M=_skin_mats(b,a);dl=np.linalg.solve(M,(Bc-A)[:,:,None])[:,:,0]
        for s,sg in SIDES:
            kb=b.shape_key_add(name='%s_%s'%(key,s[0]),from_mix=False)
            co=R0+dl*((R0[:,0]*sg)>0)[:,None]
            kb.data.foreach_set('co',co.ravel());kb.value=0
    reset(a)
def ang(u,v): return math.degrees(u.angle(v)) if u.length and v.length else 0
def corrective_values(a):
    pb=lambda n:a.pose.bones[B(n)]
    out={}
    down=(pb('Hips').head-pb('Spine2').head).normalized()
    for s,_ in SIDES:
        ua=pb(s+'ForeArm').head-pb(s+'Arm').head;fa=pb(s+'Hand').head-pb(s+'ForeArm').head
        th=pb(s+'Leg').head-pb(s+'UpLeg').head
        out['shoulder_up_'+s[0]]=float(ss(100,170,ang(ua,down)))
        out['elbow_flex_'+s[0]]=float(ss(70,145,ang(ua,fa)))
        out['hip_flex_'+s[0]]=float(ss(60,115,ang(th,down)))
    return out
def drive_correctives(a,b):
    ks=b.data.shape_keys
    if not ks: return
    for k,v in corrective_values(a).items():
        if k in ks.key_blocks: ks.key_blocks[k].value=v
