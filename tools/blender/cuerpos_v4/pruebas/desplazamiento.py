import bpy,numpy as np,re,sys
def load(f):
    bpy.ops.wm.open_mainfile(filepath=f);o=bpy.data.objects['Human'];me=o.data;n=len(me.vertices)
    P=np.empty(n*3);me.shape_keys.key_blocks['Basis'].data.foreach_get('co',P);return o,P.reshape(-1,3)
for w in ['hombre','mujer']:
    o,P0=load(f'/home/claude/entreno/tools/blender/cuerpos_v3/{w}_maestro.blend')
    me=o.data;N0=np.array([v.normal[:] for v in me.vertices])
    gi={g.index:g.name.replace('mixamorig:','') for g in o.vertex_groups}
    dom=[]
    for v in me.vertices:
        g=max(v.groups,key=lambda g:g.weight) if len(v.groups) else None;dom.append(gi[g.group] if g else '')
    dom=np.array(dom)
    _,P1=load(f'/home/claude/work/final5/{w}_v4.blend')
    d=((P1-P0)*N0).sum(1)*1000
    reg={'manos':r'Hand|Thumb|Index|Middle|Ring|Pinky','antebrazo':r'ForeArm','brazo':r'^(Left|Right)Arm|ArmTwist|ShoulderHelper|ElbowHelper','hombro/clavícula':r'Shoulder$','pecho/espalda alta':r'Spine2','abdomen/espalda baja':r'^Spine1?$','cadera/glúteo':r'^Hips$','muslo':r'UpLeg','pierna':r'^(Left|Right)Leg$','pie':r'Foot|Toe','cuello':r'Neck','cabeza':r'^Head$'}
    print('==',w,'desplazamiento hacia afuera (mm): p50 / p95 / max  ·  hacia adentro p5')
    for k,r in reg.items():
        m=np.array([bool(re.search(r,x)) for x in dom])&(np.linalg.norm(P0,axis=1)>0.01)
        if m.sum(): print(f'  {k:22s} n={m.sum():5d}  {np.percentile(d[m],50):6.1f} {np.percentile(d[m],95):6.1f} {d[m].max():6.1f}   {np.percentile(d[m],5):6.1f}')
    m=np.array([x=='Head' for x in dom]);i=np.where(m)[0][np.argsort(-d[m])[:8]]
    print('  cabeza max afuera en (rel. hueso):',[(round(float(d[j]),1),np.round(P0[j],3).tolist()) for j in i[:5]])
    back=m&(P0[:,1]>0.03);print('  nuca/atrás p95/max',round(float(np.percentile(d[back],95)),1),round(float(d[back].max()),1))
