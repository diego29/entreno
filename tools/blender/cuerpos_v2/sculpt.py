import bpy, numpy as np, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def nz(v): v=np.array(v,float); return v/np.linalg.norm(v)
F=(0,-1,0);B=(0,1,0)
def spec():
    S=[]  # (type, ...)
    bump=lambda p,d,ax,ra,rb,amp,rd=0.06: S.append(('b',p,d,ax,ra,rb,amp,rd))
    groove=lambda pts,d,w,amp: S.append(('g',pts,d,w,amp))
    X=(1,0,0);Z=(0,0,1)
    # pecho
    bump((0.09,0,1.322),F,X,0.09,0.058,0.021)
    bump((0.07,0,1.395),F,X,0.06,0.03,0.004)
    bump((0.15,0,1.36),(0.5,-0.85,0.1),(0.6,0.2,0.8),0.05,0.035,0.005)
    groove([(0.015,0,1.282),(0.06,0,1.257),(0.11,0,1.262),(0.15,0,1.29),(0.175,0,1.34)],F,0.013,-0.006)
    bump((0.09,0,1.292),F,X,0.075,0.022,0.006)
    # abdomen
    for z in (1.225,1.165,1.105): bump((0.042,0,z),F,Z,0.024,0.03,0.006)
    bump((0.035,0,1.035),F,Z,0.04,0.026,0.003)
    for z in (1.195,1.135,1.075): groove([(0.004,0,z),(0.075,0,z+0.005)],F,0.007,-0.0035)
    groove([(0.086,0,1.25),(0.078,0,1.04)],F,0.010,-0.003)
    groove([(0.13,0,1.06),(0.06,0,0.935)],(0.4,-1,0),0.012,-0.0035)
    bump((0.125,0,1.10),(0.6,-0.8,0),Z,0.06,0.035,0.004)
    for z in (1.29,1.25,1.21): bump((0.14,0,z),(0.8,-0.6,0),(0.3,-0.2,1),0.016,0.022,0.0025)
    # hombro (3 cabezas del deltoides + separaciones)
    bump((0.21,-0.018,1.38),(0.3,-0.9,0.3),Z,0.055,0.04,0.019,0.08)
    bump((0.245,-0.018,1.38),(0.5,0,0.85),X,0.07,0.045,0.021,0.08)
    bump((0.21,-0.018,1.38),(0.3,0.9,0.3),Z,0.055,0.04,0.015,0.08)
    groove([(0.215,-0.018,1.381),(0.29,-0.018,1.381)],(0.25,-0.62,0.75),0.010,-0.0025)
    groove([(0.215,-0.018,1.381),(0.29,-0.018,1.381)],(0.25,0.62,0.75),0.010,-0.002)
    groove([(0.19,-0.018,1.381),(0.30,-0.018,1.381)],(0.1,-1,-0.1),0.012,-0.0035)
    groove([(0.19,-0.018,1.381),(0.30,-0.018,1.381)],(0.1,1,-0.1),0.012,-0.003)
    # trapecio y espalda
    bump((0.08,0.01,1.47),(0,0.3,1),X,0.075,0.045,0.013,0.08)
    bump((0.06,0,1.38),B,Z,0.07,0.045,0.007)
    bump((0.12,0,1.24),(0.5,0.85,0),Z,0.11,0.06,0.012)
    bump((0.15,0,1.22),(1,0.3,0),Z,0.09,0.04,0.009)
    bump((0.035,0,1.12),B,Z,0.10,0.024,0.008)
    S.append(('g',[(0,0,1.42),(0,0,1.0)],B,0.010,-0.004,True))
    S.append(('g',[(0,0,1.42),(0,0,1.28)],F,0.010,-0.003,True))
    S.append(('g',[(0,0,1.27),(0,0,0.99)],F,0.008,-0.003,True))
    bump((0.085,0,1.36),B,Z,0.045,0.04,0.007)
    bump((0.125,0,1.31),(0.4,0.9,0),X,0.04,0.025,0.007)
    bump((0.085,0,0.885),B,Z,0.095,0.085,0.013)
    bump((0.13,0,0.90),(0.8,0.6,0),Z,0.07,0.05,0.006)
    # brazos (pose T, palmas abajo: biceps -y, triceps +y, lateral +z)
    bump((0.355,-0.018,1.381),(0,-1,0.25),X,0.06,0.03,0.021)
    groove([(0.31,-0.018,1.381),(0.42,-0.018,1.381)],(0,-1,0.0),0.006,-0.0022)
    bump((0.43,-0.018,1.381),(0,-1,0),X,0.018,0.03,-0.005)
    bump((0.375,-0.018,1.381),(0,-0.3,0.95),X,0.05,0.02,0.008)
    bump((0.31,-0.018,1.381),(0,0.7,-0.7),X,0.07,0.03,0.016)
    bump((0.30,-0.018,1.381),(0,0.7,0.7),X,0.055,0.028,0.018)
    groove([(0.27,-0.018,1.381),(0.37,-0.018,1.381)],(0,1,0.05),0.006,-0.004)
    bump((0.405,-0.018,1.381),(0,1,0),X,0.035,0.03,-0.007)
    groove([(0.29,-0.018,1.381),(0.44,-0.018,1.381)],(0,-0.2,1),0.008,-0.0045)
    groove([(0.29,-0.018,1.381),(0.44,-0.018,1.381)],(0,-0.2,-1),0.008,-0.004)
    # antebrazo
    bump((0.505,-0.018,1.381),(0,-0.9,0.4),X,0.06,0.024,0.016)
    bump((0.535,-0.018,1.381),(0,0.1,1),X,0.07,0.026,0.012)
    bump((0.53,-0.018,1.381),(0,-0.3,-0.95),X,0.07,0.026,0.012)
    groove([(0.48,-0.018,1.381),(0.62,-0.018,1.381)],(0,-0.95,-0.3),0.006,-0.0035)
    groove([(0.48,-0.018,1.381),(0.62,-0.018,1.381)],(0,-0.2,0.98),0.006,-0.003)
    groove([(0.47,-0.018,1.381),(0.60,-0.018,1.381)],(0,0.8,-0.6),0.007,-0.003)
    # piernas
    bump((0.12,0,0.74),F,Z,0.14,0.03,0.010)
    bump((0.155,0,0.70),(0.85,-0.5,0),Z,0.14,0.04,0.014)
    bump((0.075,0,0.565),(-0.55,-0.83,0),Z,0.05,0.035,0.018)
    bump((0.06,0,0.80),(-1,-0.2,0),Z,0.09,0.035,0.008)
    groove([(0.06,0,0.53),(0.075,0,0.60),(0.10,0,0.63)],(-0.3,-0.95,0),0.009,-0.004)
    groove([(0.15,0,0.86),(0.145,0,0.72),(0.13,0,0.60)],(0.4,-0.9,0),0.010,-0.004)
    groove([(0.155,0,0.9),(0.115,0,0.75),(0.075,0,0.62)],(-0.2,-1,0),0.016,-0.0022)
    bump((0.135,0,0.70),(0.4,0.9,0),Z,0.12,0.03,0.008)
    bump((0.085,0,0.70),(-0.3,0.95,0),Z,0.12,0.03,0.008)
    groove([(0.11,0,0.78),(0.11,0,0.62)],B,0.013,-0.0022)
    groove([(0.04,0,0.84),(0.09,0,0.83),(0.15,0,0.85)],(0.2,1,-0.4),0.025,-0.002)
    bump((0.09,0,0.37),(-0.4,0.9,0),Z,0.08,0.035,0.016)
    bump((0.13,0,0.39),(0.4,0.9,0),Z,0.07,0.032,0.012)
    groove([(0.11,0,0.30),(0.11,0,0.45)],B,0.008,-0.004)
    bump((0.14,0,0.25),(0.9,0.3,0),Z,0.06,0.02,0.005)
    bump((0.08,0,0.25),(-0.9,0.3,0),Z,0.06,0.02,0.005)
    bump((0.125,0,0.33),F,Z,0.10,0.02,0.005)
    inflate=lambda a,b,R,amp: S.append(('i',a,b,R,amp))
    inflate((0.215,-0.018,1.381),(0.46,-0.018,1.381),0.09,0.008)
    inflate((0.62,-0.018,1.381),(0.72,-0.018,1.381),0.06,-0.004)
    inflate((0.47,-0.018,1.381),(0.70,-0.018,1.381),0.07,0.006)
    inflate((0.109,0.007,0.86),(0.109,0.007,0.53),0.11,0.007)
    inflate((0.109,0.007,0.48),(0.109,0.007,0.15),0.09,0.005)
    S.append(('w',))
    return S
def anchor(bvh,p,d):
    p=Vector(p);d=Vector(nz(d))
    if p.y==0 and abs(d.y)>0.5: p.y=0.0
    o=p+d*0.6
    hit=bvh.ray_cast(o,-d,2.0)
    if hit[0] is None: return np.array(p)
    return np.array(hit[0])
FEM=False
def displace(obj, scale=1.0):
    me=obj.data
    bvh=BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get(),deform=False)
    n=len(me.vertices);P=np.empty(n*3);N=np.empty(n*3)
    me.vertices.foreach_get('co',P);me.vertices.foreach_get('normal',N);P=P.reshape(-1,3);N=N.reshape(-1,3)
    D=np.zeros(n)
    for f in (fem_spec(spec()) if FEM else spec()):
        if f[0]=='w':
            # cintura: estrechar costados
            zc=np.exp(-((P[:,2]-1.10)/0.07)**2); side=np.clip(np.abs(N[:,0]),0,1)**2
            torso=(np.abs(P[:,0])<0.2)&(P[:,2]>0.95)&(P[:,2]<1.25)
            D+=-0.005*scale*zc*side*torso; continue
        if f[0]=='i':
            _,a0,b0,R,amp=f
            for s in (1,-1):
                m=np.array([s,1,1.0]);a=np.array(a0)*m;b=np.array(b0)*m;ab=b-a
                t=((P-a)@ab)/(ab@ab);q=a+np.clip(t,0,1)[:,None]*ab;r=np.linalg.norm(P-q,axis=1)
                w=np.where((t>0)&(t<1),np.sin(np.clip(t,0,1)*np.pi)**0.7,0)*np.clip((R-r)/(0.35*R),0,1)**2*np.clip((P[:,0]*s-0.03)/0.03,0,1)
                D+=amp*scale*w
            continue
        mirror=not (f[0]=='g' and len(f)>5)
        for s in ((1,-1) if mirror else (1,)):
            m=np.array([s,1,1.0])
            if f[0]=='b':
                _,p,d,ax,ra,rb,amp,rd=f
                d=nz(np.array(d)*m);ax=nz(np.array(ax)*m)
                c=anchor(bvh,np.array(p)*m,d)
                ax=nz(ax-d*np.dot(ax,d));bx=np.cross(d,ax)
                v=P-c;da=v@ax;db=v@bx;dn=v@d
                r2=(da/ra)**2+(db/rb)**2
                w=np.exp(-r2**1.3-(dn/rd)**2)*np.clip(N@d,0,1)
                D+=amp*scale*w
            else:
                pts=f[1];d=nz(np.array(f[2])*m);wd=f[3];amp=f[4]
                A=[anchor(bvh,np.array(q)*m,d) for q in pts]
                best=np.full(n,9.0)
                for a,b in zip(A[:-1],A[1:]):
                    ab=b-a;t=np.clip(((P-a)@ab)/(ab@ab),0,1)
                    q=a+t[:,None]*ab;best=np.minimum(best,np.linalg.norm(P-q,axis=1))
                D+=amp*scale*np.exp(-(best/wd)**2)*np.clip(N@d,0,1)
    D=smooth_field(me,D,6)
    P=P+N*D[:,None];me.vertices.foreach_set('co',P.ravel());me.update()
    return D
def subdivide(obj,levels=2):
    bpy.context.view_layer.objects.active=obj
    m=obj.modifiers.new('sub','SUBSURF');m.levels=levels;m.render_levels=levels
    bpy.ops.object.modifier_move_to_index(modifier='sub',index=0)
    bpy.ops.object.modifier_apply(modifier='sub')

def adjacency(me):
    e=np.empty(len(me.edges)*2,int);me.edges.foreach_get('vertices',e);return e.reshape(-1,2)
def smooth_field(me,D,it):
    E=adjacency(me);n=len(D);deg=np.bincount(E.ravel(),minlength=n).astype(float)
    for _ in range(it):
        acc=np.zeros(n);np.add.at(acc,E[:,0],D[E[:,1]]);np.add.at(acc,E[:,1],D[E[:,0]])
        D=0.5*D+0.5*acc/np.maximum(deg,1)
    return D
RAMP=0.04
def mannequin_head(obj,it=40,z0=1.525):
    me=obj.data;n=len(me.vertices);P=np.empty(n*3);me.vertices.foreach_get('co',P);P=P.reshape(-1,3)
    E=adjacency(me);deg=np.bincount(E.ravel(),minlength=n).astype(float)
    w=np.clip((P[:,2]-z0)/RAMP,0,1)[:,None]
    for k in range(it):
        for lam in (0.5,-0.53):
            acc=np.zeros((n,3));np.add.at(acc,E[:,0],P[E[:,1]]);np.add.at(acc,E[:,1],P[E[:,0]])
            L=(acc/np.maximum(deg,1)[:,None]-P)*(deg>0)[:,None];P=P+lam*w*L
    me.vertices.foreach_set('co',P.ravel());me.update()

# ---------- adaptación a la mujer ----------
MZ=[0.065,0.51,0.932,1.07,1.276,1.381,1.482,1.524]
FZ=[0.063,0.442,0.815,0.979,1.203,1.263,1.346,1.405]
def _mz(z): return float(np.interp(z,MZ,FZ,left=z-0.002,right=z-0.119))
def _arm(p): return abs(p[0])>0.19 and abs(p[2]-1.381)<0.02
def mapP(p):
    x,y,z=p
    if _arm(p):
        s=np.sign(x) or 1
        return (s*float(np.interp(abs(x),[0.207,0.462,0.728],[0.154,0.386,0.597])),y-0.003,1.263+(z-1.381))
    if z<0.95:
        s=np.sign(x)
        if abs(x)>0.03: return (s*(0.095+(abs(x)-0.109)*0.9),y,_mz(z))
        return (x*0.87,y,_mz(z))
    r=float(np.interp(z,[1.0,1.25],[0.87,0.8]))
    return (x*r,y,_mz(z))
def femFactor(f):
    t=f[0]
    if t=='b':
        p,d,amp=f[1],f[2],f[6]
    elif t=='g':
        p,d,amp=f[1][0],f[2],f[4]
    else: return 1
    x,y,z=p;front=d[1]<-0.5
    if _arm(p): return 0.4
    if z>1.40: return 0.15
    if t=='b' and amp>0 and front and 1.25<z<1.42 and abs(x)<0.19: return 0.0   # pectoral -> busto natural
    if t=='g' and front and 1.25<z<1.42: return 0.0
    if front and 0.98<z<1.28: return 0.5
    if 0.80<z<0.96 and d[1]>0.3: return 1.1
    if z<0.95: return 0.8
    return 0.6
def fem_spec(base):
    out=[]
    for f in base:
        k=femFactor(f)
        if f[0]=='b':
            _,p,d,ax,ra,rb,amp,rd=f
            if k==0: continue
            out.append(('b',mapP(p),d,ax,ra*0.88,rb*0.88,amp*k,rd))
        elif f[0]=='g':
            if k==0: continue
            g=('g',[mapP(q) for q in f[1]],f[2],f[3]*0.9,f[4]*k)+(f[5:] if len(f)>5 else ())
            out.append(g)
        elif f[0]=='i':
            _,a,b,R,amp=f
            kk=0.5 if _arm(a) else 0.8
            if amp<0: kk=1
            out.append(('i',mapP(a),mapP(b),R*0.88,amp*kk))
        elif f[0]=='w':
            continue
    return out
def smooth_region(obj,cx,cz,r,it=25,front=True,mu=-0.53):
    me=obj.data;n=len(me.vertices);P=np.empty(n*3);me.vertices.foreach_get('co',P);P=P.reshape(-1,3)
    E=adjacency(me);deg=np.bincount(E.ravel(),minlength=n).astype(float)
    for s in (1,-1):
        d=np.sqrt((P[:,0]-s*cx)**2+(P[:,2]-cz)**2)
        w=(np.clip((r-d)/(0.5*r),0,1)*(P[:,1]<0))[:,None] if front else np.clip((r-d)/(0.5*r),0,1)[:,None]
        for k in range(it):
            for lam in (0.5,mu):
                acc=np.zeros((n,3));np.add.at(acc,E[:,0],P[E[:,1]]);np.add.at(acc,E[:,1],P[E[:,0]])
                P=P+lam*w*(deg>0)[:,None]*(acc/np.maximum(deg,1)[:,None]-P)
    me.vertices.foreach_set('co',P.ravel());me.update()
