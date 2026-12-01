import bpy, numpy as np
from mathutils import Vector
from sculpt import adjacency
def weights(b):
    me=b.data;n=len(me.vertices);G=len(b.vertex_groups);W=np.zeros((n,G))
    for v in me.vertices:
        for g in v.groups: W[v.index,g.group]=g.weight
    return W
def set_weights(b,W,maxinf=4):
    me=b.data
    for i in range(W.shape[0]):
        row=W[i].copy();idx=np.argsort(row)[::-1][:maxinf];idx=idx[row[idx]>1e-4];s=row[idx].sum()
        for g in b.vertex_groups: g.remove([i]) if False else None
        W[i]=0
        if s>0: W[i,idx]=row[idx]/s
    for g in b.vertex_groups:
        col=W[:,g.index];nz=np.nonzero(col)[0];z=np.nonzero(col==0)[0]
        g.remove(z.tolist())
        for i in nz: g.add([int(i)],float(col[i]),'REPLACE')
def smooth_w(W,E,deg,mask,it):
    for _ in range(it):
        acc=np.zeros_like(W);np.add.at(acc,E[:,0],W[E[:,1]]);np.add.at(acc,E[:,1],W[E[:,0]])
        avg=acc/np.maximum(deg,1)[:,None];W=W+0.5*mask[:,None]*(deg>0)[:,None]*(avg-W)
    return W
def head(a,n): return np.array(a.matrix_world@a.data.bones['mixamorig:'+n].head_local)
def fix_rig(b,a,helpers=True):
    me=b.data;n=len(me.vertices);P=np.empty(n*3);me.vertices.foreach_get('co',P);P=P.reshape(-1,3)
    E=adjacency(me);deg=np.bincount(E.ravel(),minlength=n).astype(float)
    W=weights(b)
    def ball(c,r): d=np.linalg.norm(P-c,axis=1);return np.clip((r-d)/(0.5*r),0,1)
    mask=np.zeros(n)
    for s in ('Left','Right'):
        mask=np.maximum(mask,ball(head(a,s+'Arm'),0.13))
        mask=np.maximum(mask,ball(head(a,s+'ForeArm'),0.08))
        mask=np.maximum(mask,ball(head(a,s+'UpLeg'),0.15))
    zh=head(a,'Hips')[2];zs=head(a,'Spine2')[2]
    sp=np.clip(1-np.abs(P[:,2]-(zh+zs)/2)/((zs-zh)/2+0.04),0,1)*(np.abs(P[:,0])<0.2)
    mask=np.maximum(mask,np.clip(sp*1.5,0,1))
    W=smooth_w(W,E,deg,mask,12)
    if helpers:
        bpy.context.view_layer.objects.active=a;bpy.ops.object.mode_set(mode='EDIT')
        eb=a.data.edit_bones
        specs=[]
        for s in ('Left','Right'):
            for name,parent,src,joint,r in (('%sShoulderHelper'%s,'mixamorig:%sShoulder'%s,'mixamorig:%sArm'%s,'%sArm'%s,0.10),
                                            ('%sElbowHelper'%s,'mixamorig:%sArm'%s,'mixamorig:%sForeArm'%s,'%sForeArm'%s,0.06)):
                j=eb['mixamorig:'+joint];nb=eb.new('mixamorig:'+name);nb.head=j.head;nb.tail=j.head+(j.tail-j.head).normalized()*0.05
                nb.roll=j.roll;nb.parent=eb[parent];nb.use_deform=True;specs.append((name,src,joint,r))
        bpy.ops.object.mode_set(mode='POSE')
        for name,src,joint,r in specs:
            pb=a.pose.bones['mixamorig:'+name];c=pb.constraints.new('COPY_ROTATION');c.target=a;c.subtarget=src;c.influence=0.5
            c.target_space='LOCAL';c.owner_space='LOCAL'
        bpy.ops.object.mode_set(mode='OBJECT')
        for name,src,joint,r in specs:
            g=b.vertex_groups.new(name='mixamorig:'+name)
            W=np.hstack([W,np.zeros((n,1))])
            gi=g.index;si=b.vertex_groups[src].index
            parent_name=a.data.bones['mixamorig:'+name].parent.name;pi=b.vertex_groups[parent_name].index
            w=ball(head(a,joint),r)*0.6
            move=W[:,si]*w*0.5+W[:,pi]*w*0.5
            W[:,si]-=W[:,si]*w*0.5;W[:,pi]-=W[:,pi]*w*0.5;W[:,gi]+=move
    set_weights(b,W)
