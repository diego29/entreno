# Extensión de tríceps Hammer Strength Select (foto de Diego, dic 2026; la marca es de Life Fitness: torre Life Fitness con la
# pila de lf_pila.glb que pone el visor). Coordenadas three del visor: el usuario mira a +z, su derecha es -x. Se sienta inclinado
# al frente con el pecho en el cojín de pecho y los brazos sobre el cojín de brazos (sube un poco hacia el frente); codos en el
# eje PV. Una sola palanca del lado izquierdo (fuera de la torre): arriba del eje sube el tubo y una barra cruza por delante de
# las manos con dos puños neutros; abajo del eje baja el contrapeso negro. La leva va pegada a la palanca, por fuera.
# Torre a la derecha del usuario, frente hacia el asiento. Base en "U" al frente con la barra de pies, columna del cojín y riel
# de la torre al asiento. Piezas:
#   trx_marco   : todo lo fijo (base, columna, cojín de brazos, placa del eje, poleas). Origen del visor.
#   trx_pecho   : cojín de pecho; origen al centro de su cara de enfrente (el visor lo pega al pecho).
#   trx_asiento : asiento; origen al centro de la cara de arriba.   trx_lumbar: cojín lumbar, origen en su cara de enfrente.   trx_poste: poste de 1 m hacia -y.
#   trx_brazo   : maza, leva, tubo de arriba y contrapeso; ejes propios: x = antebrazo (radial), y = hacia el frente de las manos,
#                 z = x del mundo; origen en el eje.
#   trx_mango   : tubo de adentro, barra y puños neutros (a lo largo de y); origen entre los puños, mismos ejes.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/trx.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (y arriba) -> blender (z arriba)
V = lambda x, y, z: Vector((x, y, z))
def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
FRAME = mat('marco_titanio', (.60, .61, .62), .4, .7)     # gris plata Hammer Strength / Life Fitness
CHROME = mat('cromo', (.92, .93, .95), .1, 1.0)
BLACK = mat('negro', (.025, .026, .028), .5, .2)
UPH = mat('vinil_negro', (.018, .018, .02), .62, 0.0)
RUBBER = mat('hule', (.012, .012, .013), .8, 0.0)
GREY = mat('gris_oscuro', (.12, .125, .13), .45, .5)
LIGHT = mat('placa_clara', (.55, .56, .57), .5, .1)
ORANGE = mat('etiqueta_naranja', (.9, .38, .05), .5, 0.0)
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





def obox(part, m, c, s, R, r=.006, smooth=True):
    """caja redondeada con giro R (matriz 3x3 en coordenadas three)"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=4, affect='EDGES', profile=.5)
    return link(bm, part, m, smooth, M3=Matrix.Translation(Vector(c)) @ R.to_4x4())

XD = (1, 0, 0); YD = (0, 1, 0); ZD = (0, 0, 1)

def rboxM(part, m, M3, s, r=.006):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=3, affect='EDGES', profile=.5)
    return link(bm, part, m, True, M3=M3)

XD = (1, 0, 0); YD = (0, 1, 0); ZD = (0, 0, 1)
PV = V(0, 1.03, .55)                     # eje de los codos
UA = math.radians(10)                    # brazo: al frente, 10° arriba
U = V(0, math.sin(UA), math.cos(UA)); NU = V(0, math.cos(UA), -math.sin(UA))   # a lo largo del brazo / normal del cojín
RU = Matrix(((1, 0, 0), (0, NU.y, U.y), (0, NU.z, U.z)))    # local x -> x, y -> NU, z -> U
XL = .40                                 # palanca (lado izquierdo del usuario)
TX, TZ = -.62, .18                       # torre (la pone el visor)
P = 'trx_marco'
# ---------- base: "U" al frente con la barra de pies, riel central a la torre y travesaño de atrás ----------
ZU0, ZU1, XU = .30, .98, .37
sweep(P, FRAME, [(-XU, .035, ZU0), (-XU, .035, ZU1), (XU, .035, ZU1), (XU, .035, ZU0)], .04, .035, .008, YD, fil=[0, .12, .12, 0])
sweep(P, FRAME, [(-XU - .02, .035, ZU0), (TX + .1, .035, ZU0 - .05)], .035, .035, .008, YD)
sweep(P, FRAME, [(0, .035, -.32), (0, .035, ZU1 - .03)], .04, .03, .008, XD)
sweep(P, FRAME, [(TX + .2, .035, -.32), (.25, .035, -.32)], .035, .035, .008, ZD)
for x, z in ((-XU, ZU1), (XU, ZU1), (.25, -.32), (TX + .2, -.32)): rbox(P, RUBBER, (x, .005, z), (.09, .01, .09), .003)
cyl(P, CHROME, (-.12, .08, ZU1 - .02), (.12, .08, ZU1 - .02), .014, 16)                 # barra de pies
for sd in (-1, 1): cyl(P, RUBBER, (sd * .03, .08, ZU1 - .02), (sd * .12, .08, ZU1 - .02), .024, 24)
for sd in (-1, 1): cyl(P, FRAME, (sd * .12, .035, ZU1 - .02), (sd * .12, .08, ZU1 - .02), .012, 12)
# ---------- cojín de brazos: bajo los brazos, del codo hacia los hombros, sube 10° al frente ----------
S0, S1, TP = .02, -.13, .085                                             # 2 cm más allá del codo, 13 cm hacia el hombro (no llega al pecho)
PS = PV - NU * .1
c = PS + U * ((S0 + S1) / 2) - NU * (TP / 2)
rboxM(P, UPH, Matrix.Translation(c) @ RU.to_4x4(), (.50, TP, S0 - S1), .035)
rboxM(P, GREY, Matrix.Translation(c - NU * (TP / 2 + .006)) @ RU.to_4x4(), (.42, .012, S0 - S1 - .04), .003)
cb = PS + U * ((S0 + S1) / 2) - NU * (TP + .03)
rboxM(P, FRAME, Matrix.Translation(cb) @ RU.to_4x4(), (.24, .03, .1), .006)
# columna del cojín: del frente de la "U" sube en ángulo hasta el bastidor; brazo al eje del lado de la palanca
sweep(P, FRAME, [(0, .05, .80), (0, .45, .62), (0, cb.y - .03, cb.z)], .05, .045, .01, XD, fil=[0, .12, 0])
sweep(P, FRAME, [(0, .45, .62), (0, .05, .36)], .04, .04, .01, XD)                     # tirante en "A"
sweep(P, FRAME, [(.1, cb.y - .01, cb.z), (XL - .06, cb.y - .01, cb.z)], .025, .025, .006, ZD)
slab_zy(P, FRAME, [(PV.z + .07, PV.y + .06), (PV.z - .08, PV.y + .05), (cb.z - .1, cb.y - .04), (cb.z + .1, cb.y - .05)], .016, XL - .05)
cyl(P, GREY, (XL - .075, PV.y, PV.z), (XL - .04, PV.y, PV.z), .05, 28)                 # chumacera
cyl(P, CHROME, (XL - .08, PV.y, PV.z), (XL + .13, PV.y, PV.z), .018, 20)                # eje
rbox(P, ORANGE, (XL - .04, PV.y - .1, PV.z - .02), (.002, .06, .04), .001)
# poleas y cable: de la leva al piso y a la torre
CX = XL + .06; WY = .12
wheel(P, (CX, WY, PV.z - .05), .04, .02, XD); rbox(P, FRAME, (CX, .06, PV.z - .05), (.06, .05, .1), .004)
cyl(P, BLACK, (CX, PV.y - .13, PV.z - .09), (CX, WY, PV.z - .09), .0045, 8)
cyl(P, BLACK, (CX, WY - .04, PV.z - .05), (CX, WY - .04, ZU0 - .05), .0045, 8)
cyl(P, BLACK, (CX, WY - .04, ZU0 - .05), (TX + .12, WY - .04, ZU0 - .05), .0045, 8)
# ---------- cojín de pecho (se pega al pecho) ----------
P = 'trx_pecho'
rbox(P, UPH, (0, .02, .035), (.32, .2, .07), .03)
rbox(P, GREY, (0, .02, .076), (.26, .15, .012), .004)
sweep(P, FRAME, [(0, -.02, .085), (0, -.02, .16), (0, -.06, .3)], .03, .03, .008, XD, fil=.05)
# ---------- asiento con el cojín lumbar curvo ----------
P = 'trx_asiento'
rbox(P, UPH, (0, -.04, .0), (.38, .08, .32), .035)
rbox(P, GREY, (0, -.085, 0), (.3, .012, .26), .004)
rbox(P, FRAME, (0, -.11, 0), (.12, .04, .2), .006)
P = 'trx_lumbar'                                                          # respaldo curvo: origen en su cara de enfrente (el visor lo pone atrás del asiento)
rbox(P, UPH, (0, 0, -.035), (.3, .2, .07), .03)
rbox(P, GREY, (0, 0, -.076), (.24, .15, .012), .004)
sweep(P, FRAME, [(0, 0, -.085), (0, -.06, -.11), (0, -.3, -.04), (0, -.36, .04)], .022, .022, .006, XD, fil=.05)
P = 'trx_poste'
sweep(P, FRAME, [(0, 0, 0), (0, -1.0, 0)], .045, .045, .01, XD)
rbox(P, FRAME, (0, -.98, 0), (.14, .04, .16), .006)
cyl(P, RED, (.045, -.3, 0), (.08, -.3, 0), .016, 18)
# ---------- palanca: brazo (maza, leva, tubo y contrapeso) ----------
P = 'trx_brazo'
YT = .14                                                                  # el tubo va 14 cm por delante de las manos
cyl(P, FRAME, (0, 0, XL - .03), (0, 0, XL + .03), .05, 28)
cyl(P, FRAME, (0, 0, XL + .05), (0, 0, XL + .07), .13, 48)               # leva (por fuera)
cyl(P, BLACK, (0, 0, XL + .056), (0, 0, XL + .064), .134, 48)
cyl(P, GREY, (0, 0, XL + .03), (0, 0, XL + .08), .035, 24)
sweep(P, FRAME, [(0, 0, XL), (.07, YT, XL), (.2, YT, XL)], .028, .035, .008, (0, 0, 1), fil=.05)
rbox(P, FRAME, (.19, YT, XL), (.04, .07, .08), .006)                     # collarín
cyl(P, RED, (.19, YT, XL + .04), (.19, YT, XL + .07), .014, 16)          # perno del ajuste
sweep(P, FRAME, [(0, 0, XL), (-.36, -.03, XL)], .028, .035, .008, (0, 0, 1))
rbox(P, BLACK, (-.4, -.03, XL), (.12, .16, .1), .012)                    # contrapeso
rbox(P, ORANGE, (-.25, -.03, XL + .036), (.06, .03, .002), .001)
# ---------- palanca: mango (tubo de adentro, barra y puños neutros) ----------
P = 'trx_mango'
GX = .17
sweep(P, FRAME, [(-.16, YT, XL), (0, YT, XL)], .022, .028, .006, (0, 0, 1))
sweep(P, FRAME, [(0, YT, XL + .02), (0, YT, -GX - .04)], .022, .024, .006, (1, 0, 0))
rbox(P, GREY, (0, YT, -GX - .045), (.05, .055, .012), .004)
for sd in (-1, 1):
    z = sd * GX
    cyl(P, FRAME, (0, YT, z), (0, .06, z), .016, 20)
    cyl(P, RUBBER, (0, .062, z), (0, -.065, z), .018, 24)                # puño neutro (a lo largo de y)
    cyl(P, GREY, (0, -.065, z), (0, -.075, z), .022, 24)

PARTS = ('trx_marco', 'trx_pecho', 'trx_asiento', 'trx_lumbar', 'trx_poste', 'trx_brazo', 'trx_mango')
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
