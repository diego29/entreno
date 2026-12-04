# Jalón unilateral Nautilus Nitro (fotos de Diego, dic 2026): máquina blanca con torre abierta de dos postes (pila de placas
# entre el poste del frente y el de atrás, varillas guía cromadas), travesaño arriba con placa plateada de instrucciones sin
# imágenes, guarda blanca abajo de la pila, poleas arriba, leva blanca atrás dentro de un arco en "C", poste trasero con el eje
# de las dos palancas (iso-laterales, cada una con su contrapeso atrás y su varilla con agarre en "J" colgando de la punta),
# asiento con poste inclinado y perno amarillo, tirante curvo del poste del frente al riel, y base en espina con tres pies.
# Coordenadas three del visor (el usuario se sienta en z≈0 viendo a +z). Piezas:
#   nau_marco    : todo lo fijo (origen del visor).
#   nau_placa / nau_tapa : placa de la pila y tapa (placas.py), frente a -z; el visor las gira para que el frente vea a -x.
#   nau_palanca  : palanca: origen en el eje, tubo hacia +z (punta en z = R), contrapeso atrás.
#   nau_varilla  : varilla de 1 m hacia -y (el visor la estira).   nau_agarre : agarre en "J", origen en el centro del puño
#                  (puño a lo largo de z); la varilla entra en (0, .10, .12).
#   nau_rodillos : rodillos de los muslos (origen en el eje).   nau_poste : tubo de 1 m hacia +y.   nau_leva : leva (eje en x).
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix
OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/nau.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
V = lambda x, y, z: Vector((x, y, z))
def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
FRAME = mat('marco_blanco', (.80, .81, .81), .32, .05)      # pintura blanca Nautilus
CHROME = mat('cromo', (.92, .93, .95), .1, 1.0)
BLACK = mat('negro', (.025, .026, .028), .5, .2)
UPH = mat('vinil_negro', (.018, .018, .02), .62, 0.0)
FOAM = mat('espuma', (.02, .02, .022), .9, 0.0)
RUBBER = mat('hule', (.012, .012, .013), .8, 0.0)
GREY = mat('gris_oscuro', (.12, .125, .13), .45, .5)
YEL = mat('amarillo', (.85, .6, .04), .5, .05)
RED = mat('rojo_app', (.67, .045, .025), .4, .05)
def link(bm, part, material, smooth=True, M3=None):
    me = bpy.data.meshes.new(part); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(part, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(material); o.matrix_world = C @ (M3 or Matrix.Identity(4))
    for p in me.polygons: p.use_smooth = smooth
    o.modifiers.new('wn', 'WEIGHTED_NORMAL'); o['part'] = part; return o

def rrect(a, b, r, n=4):
    """contorno de rectángulo redondeado (medio ancho a, medio alto b, radio r)"""
    pts = []
    for cx, cy, a0 in ((a - r, b - r, 0), (-a + r, b - r, 90), (-a + r, -b + r, 180), (a - r, -b + r, 270)):
        for k in range(n + 1):
            t = math.radians(a0 + 90 * k / n); pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts

def fillet_path(P, fil, steps=10):
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]; d1 = (a - b).normalized(); d2 = (c - b).normalized()
        ang = math.acos(max(-1, min(1, d1.dot(d2)))); f = fil[i] if isinstance(fil, (list, tuple)) else fil
        t = min(f / math.tan(ang / 2), (a - b).length * .49, (c - b).length * .49)
        p1, p2 = b + d1 * t, b + d2 * t
        for k in range(steps + 1):
            s = k / steps; out.append((1 - s) ** 2 * p1 + 2 * (1 - s) * s * b + s * s * p2)
    out.append(P[-1]); return out

def sweep(part, m, pts, a, b, r, Bax, fil=0.0, caps=True):
    """tubo rectangular redondeado por una polilínea; 'a' va en el plano del camino, 'b' a lo largo de Bax"""
    P = [Vector(p) for p in pts]; path = fillet_path(P, fil) if fil else P
    prof = rrect(a, b, r); Bv = Vector(Bax).normalized(); bm = bmesh.new(); rings = []
    for i, p in enumerate(path):
        if i == 0: T = path[1] - path[0]
        elif i == len(path) - 1: T = path[-1] - path[-2]
        else: T = path[i + 1] - path[i - 1]
        T.normalize(); N = Bv.cross(T).normalized()
        rings.append([bm.verts.new(p + N * u + Bv * v) for (u, v) in prof])
    n = len(prof)
    for A, Bb in zip(rings, rings[1:]):
        for k in range(n): bm.faces.new((A[k], A[(k + 1) % n], Bb[(k + 1) % n], Bb[k]))
    if caps: bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, part, m)

def cyl(part, m, a, b, r, seg=24, r2=None):
    a, b = Vector(a), Vector(b); d = b - a
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return link(bm, part, m, M3=Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4())

def rbox(part, m, c, s, r=.006, smooth=True):
    """caja con orillas redondeadas (bevel)"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=3, affect='EDGES', profile=.5)
    bmesh.ops.translate(bm, vec=Vector(c), verts=bm.verts)
    return link(bm, part, m, smooth)

def wheel(part, c, R, t, axis=(0, 0, 1)):
    """polea: rueda negra con canal y maza cromada"""
    ax = Vector(axis).normalized(); c = Vector(c)
    bm = bmesh.new(); seg = 36; prof = [(-t / 2, .012), (-t / 2, R), (-t / 4, R - .01), (t / 4, R - .01), (t / 2, R), (t / 2, .012)]
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)] for (z, r) in prof]
    for A, Bb in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((A[k], A[(k + 1) % seg], Bb[(k + 1) % seg], Bb[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    q = Vector((0, 0, 1)).rotation_difference(ax)
    link(bm, part, BLACK, M3=Matrix.Translation(c) @ q.to_matrix().to_4x4())
    cyl(part, CHROME, c - ax * (t / 2 + .004), c + ax * (t / 2 + .004), .013, 20)

def slab_zy(part, m, pts, thick, x=0.0):
    """placa plana con contorno en el plano (z, y) y grosor en x"""
    bm = bmesh.new(); a = [bm.verts.new((x - thick / 2, y, z)) for (z, y) in pts]; b = [bm.verts.new((x + thick / 2, y, z)) for (z, y) in pts]
    bm.faces.new(a); bm.faces.new(list(reversed(b))); n = len(pts)
    for k in range(n): bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, part, m, smooth=False)

def tube_curve(part, m, pts, r, fil=.03):
    """tubo redondo doblado (curva con bevel)"""
    path = fillet_path([Vector(p) for p in pts], fil) if len(pts) > 2 else [Vector(p) for p in pts]
    cu = bpy.data.curves.new(part, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(path) - 1)
    for i, p in enumerate(path): sp.points[i].co = (p.x, p.y, p.z, 1)
    o = bpy.data.objects.new(part, cu); bpy.context.scene.collection.objects.link(o); o.matrix_world = C.copy(); cu.materials.append(m); o['part'] = part
    return o


def rboxM(part, m, M3, s, r=.006):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=3, affect='EDGES', profile=.5)
    return link(bm, part, m, M3=M3)
def sq(part, m, a, b, t, ax=None, fil=0.0, mid=None):
    """tubo cuadrado de lado t con esquinas redondeadas entre a y b (o por mid)"""
    pts = [V(*a)] + ([V(*mid)] if mid else []) + [V(*b)]
    d = pts[-1] - pts[0]
    if ax is None:
        ax = Vector((1, 0, 0)) if abs(d.normalized().x) < .9 else Vector((0, 0, 1))
        if mid: n = (pts[1] - pts[0]).cross(pts[2] - pts[1]); ax = n.normalized() if n.length > 1e-6 else ax
    ax = Vector(ax); ax = (ax - d.normalized() * ax.dot(d.normalized())).normalized()
    sweep(part, m, pts, t / 2, t / 2, t * .18, ax, fil=fil)
    # tapas negras en las puntas abiertas
def cap(part, c, d, t):
    d = Vector(d).normalized(); c = Vector(c)
    cyl(part, BLACK, c - d * .004, c + d * .006, t * .42, 4)

P0 = V(0, .16, -.74)                     # pivote (TBM.P)
PC, PT = V(0, 1.0, -.06), .75            # cojín (TBPAD)
LIGHT = mat('placa_plata', (.62, .63, .65), .3, .7)
RNG = lambda a: [a]
TF, TB, TT = .72, 1.06, 1.62          # postes de la torre (frente / atrás) y altura (NZ del visor)
ZC = (TF + TB) / 2
PV = V(0, 1.22, 1.42)                 # eje de las palancas (NAU.py, NAU.pz)
R = 1.32                              # largo de la palanca del eje a la punta
CAM = V(0, .74, 1.30); CR = .14       # leva
ST = .47                              # altura del asiento
XD, YD, ZD = (1, 0, 0), (0, 1, 0), (0, 0, 1)
P = 'nau_marco'
# ---------- torre: poste del frente y de atrás, travesaño, placas plateadas ----------
for z in (TF, TB):
    sweep(P, FRAME, [(0, .06, z), (0, TT - .02, z)], .05, .04, .012, XD)
    cap(P, (0, TT - .02, z), (0, 1, 0), .08)
rbox(P, FRAME, (0, TT - .045, ZC), (.10, .09, TB - TF + .10), .014)
for sd in (-1, 1):
    rbox(P, FRAME, (sd * .04, TT - .2, ZC), (.02, .22, TB - TF - .06), .004)                 # paneles del travesaño
    rbox(P, LIGHT, (sd * .052, TT - .2, ZC), (.004, .19, TB - TF - .1), .002)                # placa de instrucciones (sin imágenes)
    rbox(P, GREY, (sd * .0545, TT - .27, ZC + .06), (.002, .012, .1), .0005)
    for k in range(3): rbox(P, GREY, (sd * .0545, TT - .15 - k * .03, ZC - .04), (.002, .008, .14 - k * .03), .0005)
# varillas guía, base de la pila con topes de hule, guarda blanca abajo
for dz in (-.09, .09): cyl(P, CHROME, (0, .1, ZC + dz), (0, TT - .09, ZC + dz), .012, 20)
rbox(P, FRAME, (0, .07, ZC), (.2, .06, TB - TF - .08), .008)
for dz in (-.09, .09): cyl(P, RUBBER, (0, .1, ZC + dz), (0, .13, ZC + dz), .028, 20)
for sd in (-1, 1):
    slab_zy(P, FRAME, [(TF + .04, .05), (ZC + .06, .05), (ZC + .06, .2), (ZC - .02, .3), (TF + .04, .3)], .008, sd * .118)
rbox(P, FRAME, (0, .175, TF + .045), (.24, .25, .008), .003)
# poleas de arriba: la de la pila y la de atrás (el cable baja a la leva)
for sx in (-1, 1): rbox(P, FRAME, (sx * .035, TT - .095, ZC + .03), (.008, .09, .14), .003)
wheel(P, (0, TT - .1, ZC + .05), .05, .024, XD)
for sx in (-1, 1): rbox(P, FRAME, (sx * .035, TT - .095, TB + .07), (.008, .09, .14), .003)
wheel(P, (0, TT - .1, TB + .06), .05, .024, XD)
# ---------- parte de atrás: viga de arriba que baja al eje, poste trasero, tirante y arco de la leva ----------
sq(P, FRAME, (0, TT - .045, TB + .04), (0, PV.y + .05, PV.z), .08, XD, fil=.16, mid=(0, TT - .045, PV.z - .02))
sq(P, FRAME, (0, .06, 1.66), (0, PV.y - .03, PV.z + .02), .09, XD)
sq(P, FRAME, (0, .98, TB + .04), (0, .98, 1.47), .06, XD)
for sd in (-1, 1):
    sweep(P, FRAME, [(sd * .07, .06, 1.10), (sd * .07, .70, 1.10), (sd * .07, .985, CAM.z), (sd * .07, .70, 1.52), (sd * .07, .06, 1.54)],
          .028, .022, .008, XD, fil=[0, .16, .2, .16, 0])
cyl(P, CHROME, (-.1, CAM.y, CAM.z), (.1, CAM.y, CAM.z), .016, 16)
for sd in (-1, 1): cyl(P, BLACK, (sd * .088, CAM.y, CAM.z), (sd * .1, CAM.y, CAM.z), .035, 20)
# eje de las palancas: caja blanca, eje cromado y tapas
cyl(P, FRAME, (-.2, PV.y, PV.z), (.2, PV.y, PV.z), .04, 32)
cyl(P, CHROME, (-.36, PV.y, PV.z), (.36, PV.y, PV.z), .02, 16)
for sd in (-1, 1): cyl(P, BLACK, (sd * .2, PV.y, PV.z), (sd * .212, PV.y, PV.z), .034, 24); cyl(P, CHROME, (sd * .36, PV.y, PV.z), (sd * .375, PV.y, PV.z), .03, 20)
# ---------- base en espina con tres pies ----------
sq(P, FRAME, (0, .04, -.40), (0, .04, 1.70), .08, XD)
for z, w in ((-.40, .33), (ZC, .28), (1.66, .40)):
    sq(P, FRAME, (-w, .035, z), (w, .035, z), .07, ZD)
    for sd in (-1, 1): rbox(P, RUBBER, (sd * w, .012, z), (.08, .024, .1), .006); cap(P, (sd * (w + .035), .035, z), (sd, 0, 0), .07)
rbox(P, FRAME, (0, .02, ZC), (.26, .03, TB - TF + .18), .008)
# tirante curvo: del poste del frente baja al riel pasando entre las piernas
sq(P, FRAME, (0, .56, TF - .04), (0, .07, .36), .055, XD, fil=.12, mid=(0, .44, .60))
# ---------- asiento: poste inclinado (exterior blanco, interior negro con perno amarillo), soporte y cojín ----------
sq(P, FRAME, (0, .07, .27), (0, .30, .10), .075, XD)
sq(P, BLACK, (0, .24, .145), (0, ST - .11, .03), .055, XD)
rbox(P, GREY, (0, .27, .125), (.1, .07, .1), .008)
cyl(P, CHROME, (.05, .27, .125), (.08, .27, .125), .006, 12); cyl(P, YEL, (.08, .27, .125), (.11, .27, .125), .02, 24)
Rs = Matrix.Rotation(-.08, 4, 'X')
rboxM(P, FRAME, Matrix.Translation((0, ST - .1, .03)) @ Rs, (.22, .03, .3), .006)              # soporte del asiento
rboxM(P, FRAME, Matrix.Translation((0, ST - .1, .15)) @ Rs, (.1, .06, .05), .006)              # base del poste de los rodillos
rboxM(P, UPH, Matrix.Translation((0, ST - .04, .02)) @ Rs, (.37, .075, .35), .03)
rboxM(P, GREY, Matrix.Translation((0, ST - .081, .02)) @ Rs, (.3, .012, .28), .003)
tube_curve(P, YEL, [(.08, ST - .1, -.06), (.2, ST - .14, -.14)], .012); cyl(P, YEL, (.2, ST - .14, -.14), (.2, ST - .14, -.141), .024, 16)

# ---------- placa de la pila y tapa (diseño compartido) ----------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import placas
def _ring(part, m, c):
    bpy.ops.mesh.primitive_torus_add(major_radius=.016, minor_radius=.004, location=(0, 0, 0))
    t = bpy.context.object; t.matrix_world = C @ Matrix.Translation(c); t.data.materials.append(m); t['part'] = part
PLATE = mat('placa', (.035, .036, .04), .42, .35)
placas.build(rbox, cyl, _ring, dict(PLATE=PLATE, CHROME=CHROME, GREY=GREY, BLACK=BLACK, LIGHT=LIGHT, RED=RED),
             'nau_placa', 'nau_tapa', .30, .026, .20, -1, 4 * .03 + .013, .09)

# ---------- palanca ----------
P = 'nau_palanca'
sweep(P, FRAME, [(0, 0, -.27), (0, 0, R + .03)], .035, .028, .01, XD)
cyl(P, BLACK, (-.05, 0, 0), (.05, 0, 0), .065, 32); cyl(P, CHROME, (-.055, 0, 0), (.055, 0, 0), .025, 20)
rbox(P, FRAME, (0, 0, -.27), (.07, .1, .07), .012)                       # contrapeso blanco
rbox(P, RUBBER, (0, -.06, -.27), (.05, .02, .05), .006)                  # tope de hule
rbox(P, FRAME, (0, 0, R), (.065, .085, .1), .014)                        # cabeza de la punta
cyl(P, CHROME, (-.05, 0, R), (.05, 0, R), .013, 16)                      # perno de la varilla
for sx in (-1, 1): cyl(P, BLACK, (sx * .033, 0, R), (sx * .05, 0, R), .022, 16)
cyl(P, CHROME, (0, -.03, .32), (0, -.06, .32), .01, 12)                  # ojo del cable a la leva
# ---------- varilla y agarre en "J" ----------
P = 'nau_varilla'
sweep(P, FRAME, [(0, 0, 0), (0, -1, 0)], .02, .02, .006, XD)
P = 'nau_agarre'
tube_curve(P, FRAME, [(0, 0, .055), (0, 0, .125), (0, .1, .125)], .019, .06)
cyl(P, FOAM, (0, 0, -.065), (0, 0, .06), .024, 28)
cyl(P, BLACK, (0, 0, -.078), (0, 0, -.064), .027, 28)
sweep(P, FRAME, [(0, .09, .125), (0, .13, .125)], .021, .021, .006, XD)  # casquillo donde entra la varilla
# ---------- rodillos, poste, leva ----------
P = 'nau_rodillos'
cyl(P, CHROME, (-.225, 0, 0), (.225, 0, 0), .014, 16)
for sx in (-1, 1):
    cyl(P, UPH, (sx * .04, 0, 0), (sx * .2, 0, 0), .056, 32)
    cyl(P, GREY, (sx * .2, 0, 0), (sx * .214, 0, 0), .048, 28)
rbox(P, FRAME, (0, 0, 0), (.07, .07, .07), .008)
cyl(P, YEL, (0, 0, -.035), (0, 0, -.06), .022, 20)
P = 'nau_poste'
sweep(P, FRAME, [(0, 0, 0), (0, 1, 0)], .025, .025, .007, XD)
P = 'nau_leva'
cyl(P, FRAME, (-.025, 0, 0), (.025, 0, 0), CR, 48)
cyl(P, BLACK, (-.012, 0, 0), (.012, 0, 0), CR + .006, 48)
cyl(P, BLACK, (-.03, 0, 0), (.03, 0, 0), .04, 24)
for k in range(5):
    a = 2 * math.pi * k / 5; y, z = .085 * math.sin(a), .085 * math.cos(a)
    for sx in (-1, 1): cyl(P, GREY, (sx * .025, y, z), (sx * .028, y, z), .022, 18)

PARTS = ('nau_marco', 'nau_placa', 'nau_tapa', 'nau_palanca', 'nau_varilla', 'nau_agarre', 'nau_rodillos', 'nau_poste', 'nau_leva')
for part in PARTS:
    for o in bpy.data.objects: o.select_set(False)
    objs = [o for o in bpy.data.objects if o.get('part') == part]
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = part
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
print('TRIS', [(o.name, len(o.data.polygons)) for o in bpy.data.objects])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('OUT', OUT, os.path.getsize(OUT))
