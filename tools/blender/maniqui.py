# Cabeza de maniquí (solo silueta) y pecho sin pezones, sobre el FBX ya rigueado. Mismos vértices y pesos.
# Cabeza: se ajusta una superficie suave (armónicos esféricos de grado bajo) a la forma del cráneo/cara, ignorando
# lo que sobresale (nariz, labios, orejas), y la cara se proyecta sobre ella.
import bpy, sys, math
import numpy as np
from math import factorial
src, dst = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
body = [o for o in bpy.data.objects if o.type == 'MESH'][0]
mw = arm.matrix_world
bp = lambda n: np.array(mw @ arm.data.bones['mixamorig:' + n].head_local)
me = body.data; M = np.array(body.matrix_world); Mi = np.linalg.inv(M)
nv = len(me.vertices)
co = np.array([v.co for v in me.vertices]); P = (np.c_[co, np.ones(nv)] @ M.T)[:, :3]
gi = {g.name: g.index for g in body.vertex_groups}; H = gi['mixamorig:Head']
hw = np.zeros(nv)
for v in me.vertices:
    for g in v.groups:
        if g.group == H: hw[v.index] = g.weight

def legendre(l, m, x):
    pmm = np.ones_like(x)
    if m > 0:
        s = np.sqrt(np.clip(1 - x * x, 0, None)); f = 1.0
        for i in range(m): pmm = -pmm * f * s; f += 2
    if l == m: return pmm
    pm1 = x * (2 * m + 1) * pmm
    if l == m + 1: return pm1
    for ll in range(m + 2, l + 1):
        pll = ((2 * ll - 1) * x * pm1 - (ll + m - 1) * pmm) / (ll - m); pmm, pm1 = pm1, pll
    return pm1

def sh_basis(d, L):
    th = np.arccos(np.clip(d[:, 2], -1, 1)); ph = np.arctan2(d[:, 1], d[:, 0]); cols = []
    for l in range(L + 1):
        for m in range(-l, l + 1):
            am = abs(m); k = math.sqrt((2 * l + 1) / (4 * math.pi) * factorial(l - am) / factorial(l + am))
            cols.append(k * legendre(l, am, np.cos(th)) * (np.cos(m * ph) if m >= 0 else np.sin(am * ph)))
    return np.stack(cols, 1)

head, neck = bp('Head'), bp('Neck')
sel = hw > .02
top = P[sel][:, 2].max()
c = np.array([head[0], P[sel][:, 1].mean(), head[2] + (top - head[2]) * .42])   # centro del cráneo
R = P - c; r = np.linalg.norm(R, axis=1); D = R / r[:, None]
fit = sel & (hw > .5) & (P[:, 2] > neck[2] + .03)
B = sh_basis(D, 5); use = fit.copy()
for it in range(6):                                     # ajuste robusto: ignora lo que sobresale o se hunde
    coef, *_ = np.linalg.lstsq(B[use], r[use], rcond=None)
    res = r - B @ coef; use = fit & (np.abs(res) < (.012 if it < 3 else .008))
rf = B @ coef
k = np.clip((P[:, 2] - (neck[2] + .01)) / .06, 0, 1) * np.clip(hw * 2.5, 0, 1)   # transición suave al cuello
newr = rf                                              # todo sobre la superficie: las caras de cavidades quedan volteadas y no se ven
# borra las caras de cavidades (interior de boca, ojos, orejas: miran hacia adentro) y cierra los huecos
import bmesh
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
Mr = M[:3, :3]
bad = []
for f in bm.faces:
    ids = [v.index for v in f.verts]
    if min(k[ids]) <= .5: continue
    pc = P[ids].mean(0); nrm = Mr @ np.array(f.normal); nrm /= (np.linalg.norm(nrm) + 1e-9)
    dd = (pc - c) / np.linalg.norm(pc - c)
    if nrm @ dd < .25 or np.linalg.norm(pc - c) < (rf[ids].mean() - .006): bad.append(f)
bmesh.ops.delete(bm, geom=bad, context='FACES_ONLY')
bnd = [e for e in bm.edges if e.is_boundary]
bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
bm.to_mesh(me); bm.free(); me.update()
print('caras borradas', len(bad), 'huecos cerrados', len(bnd))
newP = P.copy(); m = k > 0
newP[m] = (1 - k[m])[:, None] * P[m] + k[m][:, None] * (c + D[m] * newr[m][:, None])

# pezones: punto más adelantado del pecho de cada lado (frente = -Y) y suavizado local
zlo, zhi = bp('Spine2')[2] - .06, bp('LeftShoulder')[2] - .07
nb = [[] for _ in range(nv)]
for e in me.edges:
    a, b = e.vertices; nb[a].append(b); nb[b].append(a)
wn = np.zeros(nv)
front = P[:, 1] < bp('Spine2')[1]
for sd in (-1, 1):
    z2 = bp('Spine2')[2]
    cand = np.where(front & (sd * P[:, 0] > .06) & (sd * P[:, 0] < .14) & (P[:, 2] > z2 - .13) & (P[:, 2] < z2 + .01))[0]
    near = np.where(front & (sd * P[:, 0] > .02) & (sd * P[:, 0] < .2) & (P[:, 2] > zlo - .12) & (P[:, 2] < zhi + .06))[0]
    best, bi = -1, cand[0]
    for i in cand:                                       # punta local: más adelante que su vecindario de 3.5 cm
        dd = np.linalg.norm(P[near] - P[i], axis=1); ring = near[(dd > .015) & (dd < .035)]
        if len(ring) < 6: continue
        sc = P[ring, 1].mean() - P[i, 1]
        if sc > best: best, bi = sc, i
    # superficie cuadrática ajustada al anillo de 2.5-5 cm alrededor del pezón; dentro de 4 cm se reemplaza por ella
    d = np.linalg.norm(P - P[bi], axis=1)
    ring = np.where(front & (d > .025) & (d < .05))[0]
    X, Z = P[ring, 0] - P[bi, 0], P[ring, 2] - P[bi, 2]
    A = np.c_[np.ones_like(X), X, Z, X * X, X * Z, Z * Z]
    cf, *_ = np.linalg.lstsq(A, newP[ring, 1], rcond=None)
    ins = np.where(front & (d < .04))[0]
    xi, zi = P[ins, 0] - P[bi, 0], P[ins, 2] - P[bi, 2]
    yf = np.c_[np.ones_like(xi), xi, zi, xi * xi, xi * zi, zi * zi] @ cf
    w = np.clip((.04 - d[ins]) / .018, 0, 1); w = w * w * (3 - 2 * w)
    newP[ins, 1] = (1 - w) * newP[ins, 1] + w * yf
    print('pezon', sd, np.round(P[bi], 3), 'altura quitada', round(float((newP[bi, 1] - P[bi, 1])), 4))
loc = (np.c_[newP, np.ones(nv)] @ Mi.T)[:, :3]
me.vertices.foreach_set('co', loc.ravel()); me.update()
# limpieza: después de proyectar, borra caras volteadas o encimadas de la cabeza y cierra huecos (2 pasadas)
cl = (Mi @ np.r_[c, 1])[:3]
for it in range(3):
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.normal_update()
    bad = []
    for f in bm.faces:
        ids = [v.index for v in f.verts]
        if ids and min(k[i] if i < nv else 1 for i in ids) <= .5: continue
        pc = np.array(f.calc_center_median()); dd = (pc - cl) / (np.linalg.norm(pc - cl) + 1e-9)
        if (it == 0 and np.array(f.normal) @ dd < .15) or f.calc_area() < 1e-9: bad.append(f)
    if bad: bmesh.ops.delete(bm, geom=bad, context='FACES_ONLY')
    bnd = [e for e in bm.edges if e.is_boundary]
    if bnd:
        bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
        bnd = [e for e in bm.edges if e.is_boundary]
        if bnd: bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bnd)
    bm.normal_update(); flip = []
    for f in bm.faces:                                   # tapas nuevas que quedaron al revés: se voltean en vez de borrarse
        ids = [v.index for v in f.verts]
        if ids and min(k[i] if i < nv else 1 for i in ids) <= .5: continue
        pc = np.array(f.calc_center_median()); dd = (pc - cl) / (np.linalg.norm(pc - cl) + 1e-9)
        if np.array(f.normal) @ dd < -.05: flip.append(f)
    if flip: bmesh.ops.reverse_faces(bm, faces=flip)
    left = sum(1 for e in bm.edges if e.is_boundary)
    bm.to_mesh(me); bm.free(); me.update()
    print('limpieza', it, 'borradas', len(bad), 'bordes abiertos', left)
print('cabeza', int(m.sum()), 'vertices;', 'usados en ajuste', int(use.sum()), 'de', int(fit.sum()))
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(filepath=dst, use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
print('OUT', dst)
