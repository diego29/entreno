# Cuerpos v4 (dic 2026): dirección "stylized premium anatomical".
# Parte de los .blend maestros de cuerpos_v3 (misma malla, UV, rig, pesos y correctivos) y solo mueve vértices:
#   - cabeza de maniquí lisa (sin boca, nariz, orejas ni cuencas)
#   - relieve muscular re-esculpido: volúmenes más presentes, transiciones suaves, surcos anchos y poco profundos
#   - manos intactas (dimensiones de agarre), pies con dedos suavizados
# El mismo desplazamiento se suma a todos los shape keys, así los correctivos siguen funcionando igual.
# Uso:  python3.11 estilizar.py hombre SALIDA [RES]    (bpy 5.0; ver LEEME.md)
import bpy,sys,os,numpy as np
from mathutils import Vector
who=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else sys.argv[1]
OUT=sys.argv[sys.argv.index('--')+2] if '--' in sys.argv else sys.argv[2]
RES=int(os.environ.get('RES','2048'))
E=lambda k,d:float(os.environ.get(k,d))
STYLE=E('STYLE','1')
HERE=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE,'..','cuerpos_v3',who+'_maestro.blend'))
b=bpy.data.objects['Human'];a=bpy.data.objects['Human.rig'];me=b.data;vl=bpy.context.view_layer
for pb in a.pose.bones: pb.matrix_basis.identity()
# caras con el sentido invertido (orejas, nariz y ojos del MPFB): se reorientan igual que el resto.
# Solo cambia el orden de los vértices en esas caras (misma malla, mismos UV); eran las marcas oscuras de la oreja.
if os.environ.get('FIXWIND','1')=='1':
    bpy.ops.object.select_all(action='DESELECT');b.select_set(True);vl.objects.active=b
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
kb=me.shape_keys.key_blocks;n=len(me.vertices)
def kco(k):x=np.empty(n*3);k.data.foreach_get('co',x);return x.reshape(-1,3)
P0=kco(kb['Basis'])
Ed=np.empty(len(me.edges)*2,int);me.edges.foreach_get('vertices',Ed);Ed=Ed.reshape(-1,2)
deg=np.bincount(Ed.ravel(),minlength=n).astype(float)
def lap(X):
    acc=np.zeros_like(X);np.add.at(acc,Ed[:,0],X[Ed[:,1]]);np.add.at(acc,Ed[:,1],X[Ed[:,0]])
    m=(deg>0)
    return ((acc/np.maximum(deg,1)[:,None]-X)*m[:,None]) if X.ndim>1 else (acc/np.maximum(deg,1)-X)*m
def sfield(D,it,k=.5):
    for _ in range(it): D=D+k*lap(D)
    return D
def taubin(X,it,w=None,lam=.5,mu=-.53):
    w=np.ones(len(X)) if w is None else w
    for _ in range(it):
        X=X+lam*w[:,None]*lap(X);X=X+mu*w[:,None]*lap(X)
    return X
def vnormals(X):
    tri=[];
    for p in me.polygons:
        vs=list(p.vertices)
        for i in range(1,len(vs)-1): tri.append((vs[0],vs[i],vs[i+1]))
    T=np.array(tri);fn=np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]]);N=np.zeros_like(X)
    for c in range(3): np.add.at(N,T[:,c],fn)
    return N/np.maximum(np.linalg.norm(N,axis=1),1e-12)[:,None]
# pesos por región (grupos de vértices del rig)
gi={g.index:g.name.replace('mixamorig:','') for g in b.vertex_groups}
def wsum(pred):
    w=np.zeros(n)
    for v in me.vertices:
        for g in v.groups:
            if pred(gi[g.group]): w[v.index]+=g.weight
    return np.clip(w,0,1)
import re
WH=wsum(lambda s:s=='Head');WN=wsum(lambda s:s=='Neck')
WHAND=wsum(lambda s:re.search(r'Hand|Thumb|Index|Middle|Ring|Pinky',s) is not None and 'ForeArm' not in s)
WFOOT=wsum(lambda s:re.search(r'Foot',s) is not None);WTOE=wsum(lambda s:'Toe' in s)
# componentes: cuerpo principal, piezas internas de la boca (dientes/lengua) y vértices sueltos
par=np.arange(n)
def fr(x):
    while par[x]!=x: par[x]=par[par[x]];x=par[x]
    return x
for u,v in Ed:
    ru,rv=fr(u),fr(v)
    if ru!=rv: par[ru]=rv
root=np.array([fr(i) for i in range(n)]);uu,cc=np.unique(root,return_counts=True);MAIN=root==uu[cc.argmax()]
hb=(a.matrix_world@a.data.bones['mixamorig:Head'].head_local)
# zonas con ajuste propio (coordenadas de la escultura del hombre; la mujer las mapea igual):
# abdomen y trapecio con más definición, antebrazo con menos volumen (su zona roja es angosta)
def zona(f):
    t=f[0]
    if t not in ('b','g','i'): return (1.0,1.0)
    p=f[1][0] if t=='g' else f[1];d=np.array(f[2]) if t in ('b','g') else np.zeros(3)
    x,y,z=abs(p[0]),p[1],p[2]
    if x>0.45 and abs(z-1.381)<0.03: return (E('FAK','0.3'),E('FAG','2.0'))
    if x<0.14 and 0.93<z<1.26 and t!='i' and d[1]<-0.3: return (E('ABK','1.5'),E('ABG','2.2'))
    if z>1.36 and x<0.19 and t!='i' and (d[1]>0.2 or d[2]>0.5): return (E('TRK','1.8'),E('TRG','2.4'))
    return (1.0,1.0)
WFORE=wsum(lambda s:'ForeArm' in s)
P=P0.copy()
if STYLE:
    # ---------- 1) relieve muscular ----------
    keep=np.clip(1-sfield(np.clip(WHAND*1.6,0,1),3),0,1)          # manos: 0 = no se tocan
    body=keep*np.clip(1-WH,0,1)*(1-(1-E('FAM','0.0'))*sfield(WFORE,2))   # antebrazo: la mitad del cambio
    B=taubin(P,int(E('BASEIT','60')),lam=.6,mu=-.62)                 # forma base (sin relieve, sin encoger)
    NB=vnormals(B)
    D=((P-B)*NB).sum(1)                                               # relieve actual (+ volumen, - surco)
    print('relieve p5/p50/p95 mm',np.percentile(D[body>.5],[5,50,95]).round(4)*1000)
    D1=sfield(D,int(E('RSM','3')))                                     # transiciones más suaves, surcos más anchos
    Dn=E('GPOS','1.5')*np.maximum(D1,0)+E('GNEG','0.8')*np.minimum(D1,0)
    P=P+NB*((Dn-D)*body)[:,None]
    # volúmenes esculpidos: se vuelven a aplicar los vientres musculares de la escultura v2/v3 (mismos lugares anatómicos)
    # sobre la malla de la app, y los surcos se aplican más anchos y menos profundos
    if E('BUMPK','1.1')>0:
        sys.path.insert(0,os.path.join(HERE,'..','cuerpos_v2'));import sculpt
        sculpt.FEM=(who=='mujer')
        base_spec=sculpt.spec
        def spec2():
            out=[]
            for f in base_spec():
                k=zona(f)
                if f[0]=='b':
                    if f[6]>0: out.append(f[:6]+(f[6]*E('BUMPK','1.1')*k[0],f[7]))
                elif f[0]=='g': out.append(('g',f[1],f[2],f[3]*E('GW','1.6'),f[4]*E('GA','0.6')*k[1])+tuple(f[5:]))
                elif f[0]=='i': out.append(f[:4]+(f[4]*E('INFK','0.6')*k[0],))
            return out
        sculpt.spec=spec2
        tm=me.copy();tm.shape_keys and None;tmp=bpy.data.objects.new('tmp',tm);bpy.context.scene.collection.objects.link(tmp)
        tmp.shape_key_clear() if tm.shape_keys else None
        tm.vertices.foreach_set('co',P.ravel());tm.update()
        Dsc=sculpt.displace(tmp,E('DISP','1.0')*(0.85 if who=='mujer' else 1.0))
        Q=np.empty(n*3);tm.vertices.foreach_get('co',Q);Q=Q.reshape(-1,3)
        P=P+(Q-P)*body[:,None];bpy.data.objects.remove(tmp)
        print('escultura p5/p95 mm',np.percentile(Dsc[body>.5],[5,95]).round(4)*1000)
    # ruido escultórico fino (lo que no es músculo): pasa-banda suave sobre el resultado
    P=P+(taubin(P,int(E('DENO','3')))-P)*body[:,None]
    Bq=taubin(P,int(E('BASEIT','60')),lam=.6,mu=-.62);print('relieve final p5/p50/p95 mm',np.percentile(((P-Bq)*vnormals(Bq)).sum(1)[body>.5],[5,50,95]).round(4)*1000)
    # mismo grosor general: el volumen nuevo se reparte (vientre arriba, transición abajo) sin engordar brazos ni pecho.
    # Así las medidas que usa el visor para colocar el cuerpo en las máquinas y las zonas musculares quedan casi iguales.
    N0=vnormals(P0);Dt=((P-P0)*N0).sum(1);Tt=(P-P0)-N0*Dt[:,None]
    Dlp=sfield(Dt,int(E('KEEPIT','60')))
    P=P0+Tt+N0*(Dt-E('KEEP','1.0')*Dlp)[:,None]
    print('engrosamiento medio removido p5/p95 mm',np.percentile(Dlp[body>.5],[5,95]).round(4)*1000)
    # pies: dedos fundidos en una punta limpia, sin cambiar el largo
    wt=np.clip(WTOE*1.2,0,1);P=P+(taubin(P,25)-P)*(wt*keep)[:,None]
    # ---------- 2) cabeza de maniquí ----------
    H=(WH>0.6)&MAIN&(P[:,2]>hb.z-0.07)
    z=P[:,2];top=z[H].max()
    yb=np.percentile(P[H,1],99);yf=np.percentile(P[H&(z>hb.z+0.03),1],1)     # nuca / frente (la cara mira a -Y)
    chin=np.percentile(z[H&(P[:,1]<(yb+yf)/2-0.02)],0.5)                      # punta de la barbilla
    cz=hb.z+E('HCZ','0.09');Rt=top-cz;Rb=cz-chin
    c=np.array([0.0,(yb+yf)/2,cz])
    Rx=np.percentile(np.abs(P[H&(z>cz-0.02)&(z<cz+0.04),0]),90)*E('HWID','1.0')   # ancho del cráneo (sin orejas)
    Ry=(yb-yf)/2*E('HDEPTH','0.97')
    # orejas: antes de proyectar se aplastan contra un plano lateral (sin doblar la malla), luego el huevo las absorbe
    ez=np.clip(1-np.abs(P[:,2]-(cz+E('EARZ','-0.02')))/0.06,0,1);ey=np.clip(1-np.abs(P[:,1]-(c[1]+E('EARY','0.01')))/0.055,0,1)
    ex_=np.clip((np.abs(P[:,0])-Rx*0.55)/(Rx*0.2),0,1)
    we=np.clip(ez*ey*ex_*2,0,1)*(WH>0.3)*MAIN
    P[:,0]=P[:,0]+(np.sign(P[:,0])*Rx*0.9-P[:,0])*we
    V=P-c;Rz=np.where(V[:,2]>0,Rt,Rb)
    zc=np.clip(-V[:,2]/Rb,0,1)                                              # 0 arriba del centro .. 1 en la barbilla
    jaw=zc**1.6
    Rxv=Rx*(1-E('JAWX','0.30')*jaw);Ryv=Ry*(1-E('JAWY','0.12')*jaw)
    S=np.stack([np.full(n,1.0)*Rxv,Ryv,Rz],1)
    e=np.sqrt(((V/S)**2).sum(1))+1e-9;T=c+V/e[:,None]
    front=np.clip((c[1]-P[:,1])/0.02+0.5,0,1)
    wfade=np.maximum(np.clip((z-(hb.z-0.005))/0.04,0,1),front*np.clip((z-(chin-0.012))/0.02,0,1))
    sp=front*np.clip((z-(chin-0.015))/0.015,0,1)*np.clip((Rx*1.05-np.abs(P[:,0]))/0.015,0,1)*(z<cz)   # cara baja: boca y barbilla
    wh=sfield(np.maximum(np.clip(WH*1.3,0,1)*wfade,sp)*MAIN,6)
    print('head c',c.round(3),'Rx Ry Rt Rb',round(Rx,3),round(Ry,3),round(Rt,3),round(Rb,3),'chin',round(chin,3))
    wh=wh*MAIN;e0=e.copy()
    inside=(~MAIN)&(deg>0)&(WH>0.5)                                     # piezas de la boca: adentro de la cabeza
    P[inside]=c+(P[inside]-c)*0.7
    hs=sfield(np.maximum((WH>0.3).astype(float)*np.clip(1-WN,0,1),(wh>0.5).astype(float)),4)*MAIN
    P=P+(T-P)*wh[:,None]
    # nudo de la oreja: aristas con más de 2 caras (caras encimadas). Sus vértices se juntan en un punto del huevo.
    import collections
    ec_=collections.defaultdict(list)
    for p_ in me.polygons:
        for ek in p_.edge_keys: ec_[ek].append(p_.index)
    knot=np.zeros(n,bool)
    for e_,ps_ in ec_.items():
        if len(ps_)>2:
            for q_ in ps_: knot[list(me.polygons[q_].vertices)]=True
    for _ in range(int(E('KNOTR','1'))): knot[Ed[knot[Ed].any(1)].ravel()]=True
    knot&=(wh>0.5)
    for sd in (1,-1):
        g_=knot&(np.sign(P[:,0])==sd)
        if g_.any():
            q=P[g_].mean(0);V_=q-c;Sq=S[g_].mean(0);P[g_]=c+V_/np.sqrt(((V_/Sq)**2).sum())
    print('cabeza: vértices de nudo',int(knot.sum()))
    if os.environ.get('HTUTTE'):
      # Re-mallado de la cabeza sin cambiar la topología (embebido de Tutte): la cabeza (cara, orejas, cráneo) es un disco
      # con borde en el cuello; se aplana con pesos uniformes (garantiza cero pliegues) y se envuelve sobre el huevo.
      # Las 4 caras triangulares encimadas de la oreja (aristas con más de 2 caras) se ignoran al armar el disco.
      import collections, scipy.sparse as sp_, scipy.sparse.linalg as spl
      def Sfun(X):
          V_=X-c;Rz_=np.where(V_[:,2]>0,Rt,Rb);j_=np.clip(-V_[:,2]/Rb,0,1)**1.6
          return np.stack([Rx*(1-E('JAWX','0.30')*j_),Ry*(1-E('JAWY','0.12')*j_),Rz_],1)
      def eggp(X):
          for _ in range(4):
              V_=X-c;X=c+V_/(np.sqrt(((V_/Sfun(X))**2).sum(1))+1e-9)[:,None]
          return X
      reg=(wh>E('HFREE','0.6'))&MAIN
      ec0=collections.defaultdict(list)
      for p_ in me.polygons:
          for ek in p_.edge_keys: ec0[ek].append(p_)
      drop=set(q.index for l in ec0.values() if len(l)>2 for q in l if len(q.vertices)==3)
      fin=[p_ for p_ in me.polygons if all(reg[v] for v in p_.vertices) and p_.index not in drop]
      ec=collections.Counter()
      for p_ in fin:
          for ek in p_.edge_keys: ec[ek]+=1
      vin=np.zeros(n,bool);vin[list(set(v for e_ in ec for v in e_))]=True
      be=[e_ for e_,k in ec.items() if k==1];adj=collections.defaultdict(list)
      for u_,v_ in be: adj[u_].append(v_);adj[v_].append(u_)
      seen=set();loops=[]
      for st in adj:
          if st in seen: continue
          lp=[st];seen.add(st);prev=None;cur=st
          while True:
              nx=[x for x in adj[cur] if x!=prev and x not in seen]
              if not nx: break
              prev,cur=cur,nx[0];lp.append(cur);seen.add(cur)
          loops.append(lp)
      loops.sort(key=len);outer=loops[-1];holes=loops[:-1]
      gE=set(ec.keys())
      for h_ in holes:
          for i in range(len(h_)):
              for j in range(i+1,len(h_)): gE.add(tuple(sorted((h_[i],h_[j]))))
      # borde en el disco: ángulo = azimut real en el huevo (sentido de la vuelta)
      Ub=(P[outer]-c)/Sfun(P[outer]);Ub/=np.linalg.norm(Ub,axis=1)[:,None]
      th=np.unwrap(np.arctan2(Ub[:,1],Ub[:,0]));ph=np.arccos(np.clip(Ub[:,2],-1,1))
      if th[-1]<th[0]: outer=outer[::-1];th=th[::-1];ph=ph[::-1]
      span=th[-1]-th[0];print('cabeza: borde',len(outer),'vuelta',round(float(np.degrees(span)),1),'huecos',[len(h_) for h_ in holes],'monótono',bool((np.diff(th)>0).all()))
      isb=np.zeros(n,bool);isb[outer]=True
      inner=np.where(vin&~isb)[0];idx=-np.ones(n,int);idx[inner]=np.arange(len(inner))
      L_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[outer],axis=0),axis=1))];L_=L_/(L_[-1]+np.linalg.norm(P[outer[-1]]-P[outer[0]]))*2*np.pi
      pos2=np.zeros((n,2));pos2[outer,0]=np.cos(L_);pos2[outer,1]=np.sin(L_)
      thm=np.maximum.accumulate(th)                                           # azimut monótono para envolver
      nbs=collections.defaultdict(list)
      for u_,v_ in gE: nbs[u_].append(v_);nbs[v_].append(u_)
      rows=[];cols=[];vals=[];bx=np.zeros(len(inner));by=np.zeros(len(inner))
      for k_,i in enumerate(inner):
          rows.append(k_);cols.append(k_);vals.append(float(len(nbs[i])))
          for j in nbs[i]:
              if idx[j]>=0: rows.append(k_);cols.append(idx[j]);vals.append(-1.0)
              else: bx[k_]+=pos2[j,0];by[k_]+=pos2[j,1]
      A_=sp_.csr_matrix((vals,(rows,cols)),shape=(len(inner),len(inner)))
      pos2[inner,0]=spl.spsolve(A_,bx);pos2[inner,1]=spl.spsolve(A_,by)
      T2=[];[T2.extend([(q.vertices[0],q.vertices[i],q.vertices[i+1]) for i in range(1,len(q.vertices)-1)]) for q in fin];T2=np.array(T2)
      ar2=(pos2[T2[:,1],0]-pos2[T2[:,0],0])*(pos2[T2[:,2],1]-pos2[T2[:,0],1])-(pos2[T2[:,1],1]-pos2[T2[:,0],1])*(pos2[T2[:,2],0]-pos2[T2[:,0],0])
      print('cabeza: disco + / -',int((ar2>0).sum()),int((ar2<0).sum()))
      # disco -> huevo (centro = coronilla). El radio del disco se reparte en ángulo polar con una curva suave
      r_=np.linalg.norm(pos2[inner],axis=1);a_=np.mod(np.arctan2(pos2[inner,1],pos2[inner,0]),2*np.pi)
      Lp=np.r_[L_,2*np.pi];thx=np.r_[thm,th[0]+2*np.pi];phx=np.r_[ph,ph[0]]
      t_=np.interp(a_,Lp,thx);phb=np.interp(a_,Lp,phx);phi=np.clip(r_,0,1)**E('HRP','1.0')*phb
      d_=np.stack([np.sin(phi)*np.cos(t_),np.sin(phi)*np.sin(t_),np.cos(phi)],1)
      P[inner]=eggp(c+d_*np.array([Rx,Ry,Rt]))
      TRI=[]
      for p_ in me.polygons:
          if p_.index in drop: continue
          vs=list(p_.vertices)
          for i in range(1,len(vs)-1): TRI.append((vs[0],vs[i],vs[i+1]))
      TRI=np.array(TRI);fn=np.cross(P[TRI[:,1]]-P[TRI[:,0]],P[TRI[:,2]]-P[TRI[:,0]]);rad=P[TRI].mean(1)-c
      print('cabeza: triángulos volteados (3D)',int((((fn*rad).sum(1)<0)&vin[TRI].all(1)).sum()))
    # normales de la cabeza: las del huevo (analíticas). Así los pliegues que deja la oreja al aplanarse no se ven:
    # la superficie se sombrea como un óvalo continuo.
    HEADN=wh.copy();HC=c.copy();HS=S.copy()
    P=P+(taubin(P,int(E('HSM','20')))-P)*hs[:,None]
    P=P+(taubin(P,8)-P)*(sfield(((WN>0.3)|(WH>0.2)).astype(float),3)*np.clip((P[:,2]-(hb.z-0.05))/0.04,0,1))[:,None]*0.6   # cuello/mandíbula sin escalón (sin tocar el trapecio)
# ---------- 3) aplicar a todos los shape keys ----------
dP=P-P0
for k in kb:
    X=kco(k)+dP;k.data.foreach_set('co',X.ravel())
me.vertices.foreach_set('co',(P).ravel());me.update()
for p in me.polygons: p.use_smooth=True
NV=vnormals(P)
if STYLE:
    G_=(P-HC)/(HS**2);G_/=np.linalg.norm(G_,axis=1)[:,None]+1e-12        # gradiente del elipsoide = normal del huevo
    hw=np.clip(HEADN*1.2-0.1,0,1)
    NV=NV*(1-hw)[:,None]+G_*hw[:,None];NV/=np.linalg.norm(NV,axis=1)[:,None]+1e-12
me.normals_split_custom_set_from_vertices([tuple(v) for v in NV])
print('mov max',float(np.linalg.norm(dP,axis=1).max()),'mov manos max',float(np.linalg.norm(dP[WHAND>0.5],axis=1).max()) if (WHAND>0.5).any() else 0)
os.makedirs(OUT,exist_ok=True)
# ---------- 4) mapas: normal (separaciones suaves) y cavidad, horneados desde una versión subdividida ----------
if STYLE and not os.environ.get('NOBAKE'):
    def act(o):
        bpy.ops.object.select_all(action='DESELECT');o.select_set(True);vl.objects.active=o
    hm=me.copy();hi=bpy.data.objects.new('High',hm);bpy.context.scene.collection.objects.link(hi)
    act(hi);hi.shape_key_clear()
    hm.vertices.foreach_set('co',P.ravel());hm.update()
    for g in list(hi.vertex_groups): pass
    m=hi.modifiers.new('sub','SUBSURF');m.levels=2;m.render_levels=2;bpy.ops.object.modifier_apply(modifier='sub')
    nh=len(hm.vertices);PH=np.empty(nh*3);hm.vertices.foreach_get('co',PH);PH=PH.reshape(-1,3)
    # separaciones musculares en el detalle: solo surcos, anchos y suaves (la forma ya está en la geometría)
    sys.path.insert(0,os.path.join(HERE,'..','cuerpos_v2'));import sculpt
    sculpt.FEM=(who=='mujer');bs=sculpt.spec.__wrapped__ if hasattr(sculpt.spec,'__wrapped__') else None
    import importlib;importlib.reload(sculpt);sculpt.FEM=(who=='mujer');orig=sculpt.spec
    sculpt.spec=lambda:[('g',f[1],f[2],f[3]*E('GWH','1.7'),f[4]*E('GAH','0.95')*zona(f)[1]*E('ZH','1.0'))+tuple(f[5:]) for f in orig() if f[0]=='g']
    # la cabeza y las manos no reciben surcos
    Dh=sculpt.displace(hi,E('DISP','1.0')*(0.85 if who=='mujer' else 1.0))
    for p_ in hm.polygons: p_.use_smooth=True
    img=bpy.data.images.new('normal_'+who,RES,RES,alpha=False,float_buffer=False);img.colorspace_settings.name='Non-Color'
    mt=me.materials[0] if me.materials else bpy.data.materials.new('MAT_Body')
    mt.use_nodes=True;nt=mt.node_tree;tex=nt.nodes.new('ShaderNodeTexImage');tex.image=img;nt.nodes.active=tex
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=1;sc.cycles.device='CPU'
    bk=sc.render.bake;bk.use_selected_to_active=True;bk.cage_extrusion=0.012;bk.max_ray_distance=0.024;bk.margin=8
    # la ligera en reposo, sin correctivos activos
    for k in kb: k.value=0
    bpy.ops.object.select_all(action='DESELECT');hi.select_set(True);b.select_set(True);vl.objects.active=b
    bpy.ops.object.bake(type='NORMAL',normal_space='TANGENT')
    img.filepath_raw=os.path.join(OUT,who+'_n.png');img.file_format='PNG';img.save()
    # cavidad por curvatura a escala de músculo
    E2=np.empty(len(hm.edges)*2,int);hm.edges.foreach_get('vertices',E2);E2=E2.reshape(-1,2);dg2=np.bincount(E2.ravel(),minlength=nh).astype(float)
    def lap2(X):
        acc=np.zeros_like(X);np.add.at(acc,E2[:,0],X[E2[:,1]]);np.add.at(acc,E2[:,1],X[E2[:,0]]);return (acc/np.maximum(dg2,1)[:,None]-X)*(dg2>0)[:,None]
    PH=np.empty(nh*3);hm.vertices.foreach_get('co',PH);PH=PH.reshape(-1,3);NH=np.empty(nh*3);hm.vertices.foreach_get('normal',NH);NH=NH.reshape(-1,3)
    Ps=PH.copy()
    for _ in range(int(E('CVS','14'))): Ps=Ps+0.5*lap2(Ps)
    K=(lap2(Ps)*NH).sum(1)
    for _ in range(4):
        acc=np.zeros(nh);np.add.at(acc,E2[:,0],K[E2[:,1]]);np.add.at(acc,E2[:,1],K[E2[:,0]]);K=0.5*K+0.5*acc/np.maximum(dg2,1)
    cav=np.clip(K/(np.percentile(np.abs(K),97)+1e-9),0,1);v=1-cav
    ca=hm.color_attributes.new('cav','FLOAT_COLOR','POINT');ca.data.foreach_set('color',np.repeat(v,4).astype(np.float32))
    ao=bpy.data.images.new('ao_'+who,RES,RES,alpha=False,float_buffer=True);ao.colorspace_settings.name='Non-Color';tex.image=ao
    em=bpy.data.materials.new('cavm');em.use_nodes=True;t=em.node_tree;t.nodes.clear()
    at=t.nodes.new('ShaderNodeAttribute');at.attribute_name='cav';es=t.nodes.new('ShaderNodeEmission');mo=t.nodes.new('ShaderNodeOutputMaterial')
    t.links.new(at.outputs['Color'],es.inputs['Color']);t.links.new(es.outputs[0],mo.inputs['Surface'])
    hm.materials.clear();hm.materials.append(em)
    bpy.ops.object.select_all(action='DESELECT');hi.select_set(True);b.select_set(True);vl.objects.active=b
    bpy.ops.object.bake(type='EMIT')
    w_,h_=ao.size;px=np.array(ao.pixels[:]).reshape(h_,w_,4)[::-1,:,0]
    nt.nodes.remove(tex);bpy.data.objects.remove(hi)
    from PIL import Image, ImageFilter
    A=np.asarray(Image.open(os.path.join(OUT,who+'_n.png')).convert('RGB')).astype(np.float32);nn=A/127.5-1
    bad=(nn[...,2]<0.25)|(np.linalg.norm(nn,axis=2)<0.7)
    bad=np.asarray(Image.fromarray((bad*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)))>0
    A[bad]=[128,128,255]
    # cabeza: mapa normal neutro (la forma la dan la geometría y las normales del huevo)
    from PIL import ImageDraw
    mk=Image.new('L',(RES,RES),0);dr=ImageDraw.Draw(mk);uvd=me.uv_layers.active.data
    for p_ in me.polygons:
        if min(HEADN[v] for v in p_.vertices)>0.35:
            dr.polygon([(uvd[l].uv[0]*RES,(1-uvd[l].uv[1])*RES) for l in p_.loop_indices],fill=255)
    mk=np.asarray(mk.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(4)))[...,None]/255.0
    A=A*(1-mk)+np.array([128,128,255])*mk
    # espalda alta/trapecio y antebrazo: se recupera la definición del mapa v3 (sin el ruido fino: desenfocado)
    src=os.path.join(HERE,'fuente_v3',who+'_n.jpg')
    if os.path.exists(src) and E('ZTR','1.0')>0:
        WB=wsum(lambda s_:s_ in ('Spine2','Spine1','LeftShoulder','RightShoulder','Neck'))
        NR=vnormals(P);back=np.clip(NR[:,1]*3,0,1)                         # mira hacia atrás (+Y)
        zw=np.maximum(np.clip(WB*1.3,0,1)*back*E('ZTR','1.0'),np.clip(sfield(WFORE,2)*1.3,0,1)*E('ZFA','1.0'))*(1-np.clip(WH*2,0,1))
        mz=Image.new('L',(RES,RES),0);dz=ImageDraw.Draw(mz)
        for p_ in me.polygons:
            g_=float(np.mean([zw[v] for v in p_.vertices]))
            if g_>0.02: dz.polygon([(uvd[l].uv[0]*RES,(1-uvd[l].uv[1])*RES) for l in p_.loop_indices],fill=int(g_*255))
        mz=np.asarray(mz.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(6)))[...,None]/255.0
        O=np.asarray(Image.open(src).convert('RGB').resize((RES,RES)).filter(ImageFilter.GaussianBlur(E('ZBL','0.6')*RES/2048))).astype(np.float32)
        on=O/127.5-1;on[...,:2]*=E('ZAMP','1.35');on/=np.linalg.norm(on,axis=2,keepdims=True)+1e-6;O=(on+1)*127.5
        A=A*(1-mz)+O*mz
    Image.fromarray(np.clip(A,0,255).astype(np.uint8)).save(os.path.join(OUT,who+'_n.jpg'),quality=95)
    lo=E('AOLO','0.55');cv=lo+(1-lo)*np.clip(px,0,1)**0.8
    cv=np.asarray(Image.fromarray((cv*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)))
    Image.fromarray(cv).save(os.path.join(OUT,who+'_ao.jpg'),quality=92)
    print('mapas',who,'px malos',int(bad.sum()),'cavidad media',round(float(cv.mean())/255,3))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,who+'_v4.blend'),compress=True)
if os.environ.get('NOEXPORT'): sys.exit(0)
bpy.ops.object.select_all(action='DESELECT');a.select_set(True);b.select_set(True);vl.objects.active=a
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,who+'.fbx'),use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=False,path_mode='STRIP',use_armature_deform_only=True,use_mesh_modifiers=False)
print('OK',who,len(me.vertices),[k.name for k in kb])
