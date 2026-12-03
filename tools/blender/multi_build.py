# Estación doble que se pega a cada torre del crossover (como la Tayga de 5 estaciones de la foto de Diego):
# bloque de dos pilas espalda con espalda, unido al poste exterior de la torre por arriba y por el piso.
#   - Jalón al pecho al frente (+z): viga sobre el usuario con caja de polea, riel con poste de asiento y poste de ajuste de rodillos.
#     El usuario se sienta en z = JZ viendo hacia el bloque (-z). Mismas medidas que lat.glb (LTB) para reusar su asiento,
#     rodillos, brazo, collarín, placas y tapa: pila a .75 del usuario, polea del frente a .10 de la cadera, PY = 2.095.
#   - Remo bajo atrás (-z): polea baja que sale por la espalda del bloque, apoyo de pies con dos pisaderas inclinadas
#     y banco largo con riel. El usuario se sienta en z ≈ -1.26 viendo al bloque (+z).
# Coordenadas three del crossover: x a lo ancho (entre torres), y arriba, z al frente. Este archivo arma solo el bloque DERECHO
# (x > 0); el visor refleja la pieza (scale.x = -1) para el izquierdo.
# Piezas (origen = origen del crossover: piso, al centro entre torres), separadas para que el visor muestre solo lo que se usa:
#   multi_bloque : bloque con las dos pilas (postes, láminas, zócalos, varillas y poleas de arriba de cada pila).
#   multi_union  : vigas que lo unen al poste exterior de la torre del crossover.
#   multi_jalon  : viga sobre el usuario con caja de polea, riel, poste del asiento y poste de ajuste de rodillos.
#   multi_remo   : extensión atrás con polea de regreso, poste vertical con barrenos para el carro, apoyo de pies y banco.
#   multi_carro  : carro que sube y baja por el poste del remo con su polea (origen en el centro de la polea).
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/multi.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
V = lambda x, y, z: Vector((x, y, z))
def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
FRAME = mat('marco_plata', (.50, .52, .55), .38, .85)      # misma plata texturizada del crossover
CHROME = mat('cromo', (.92, .93, .95), .1, 1.0)
BLACK = mat('negro', (.025, .026, .028), .5, .2)
UPH = mat('vinil_negro', (.018, .018, .02), .62, 0.0)
RUBBER = mat('hule', (.012, .012, .013), .8, 0.0)
GREY = mat('gris_oscuro', (.12, .125, .13), .45, .5)
RED = mat('rojo_app', (.67, .045, .025), .4, .05)
DIAM = mat('lamina_antiderrapante', (.06, .062, .066), .55, .6)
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

# ======================= MEDIDAS =======================
TOP = 2.31
TXO = 1.5 + .27 + .03          # cara exterior del poste exterior del crossover
XB = 2.27                      # centro del bloque
HX, HZ = .22, .30              # medio ancho / medio fondo del bloque (centro de los postes)
T = .035                       # medio grueso del tubo cuadrado
JZ = .90; SJ = JZ - .75; PJ = JZ - .10; PY = 2.095; ZP = JZ - .565      # jalón (ver lat.glb)
SR = -.15                      # pila del remo
CZ = -.37                      # poste del carro del remo
WZ = -.47                      # polea del carro y polea de regreso de arriba (el cable baja por z = WZ + .05)
FZ = -.66                      # apoyo de pies (centro de las pisaderas)
BZ0, BZ1, BY = -.92, -2.15, .46   # banco: punta, cola y altura de la cara de arriba
XD = (1, 0, 0); ZD = (0, 0, 1)
x0, x1 = XB - HX, XB + HX

# ======================= BLOQUE =======================
P = 'multi_bloque'
for xx in (x0, x1):
    for zz in (-HZ, HZ):
        sweep(P, FRAME, [(xx, .06, zz), (xx, TOP - T, zz)], T, T, .008, ZD)
        rbox(P, FRAME, (xx, .03, zz), (.13, .02, .13), .004)
        rbox(P, RUBBER, (xx, .008, zz), (.11, .016, .11), .004)
for zz in (-HZ, HZ): sweep(P, FRAME, [(x0, TOP - T, zz), (x1, TOP - T, zz)], T, T, .008, ZD)
for xx in (x0, x1): sweep(P, FRAME, [(xx, TOP - T, -HZ), (xx, TOP - T, HZ)], T, T, .008, XD)
for zz in (-HZ, HZ): sweep(P, FRAME, [(x0, .1, zz), (x1, .1, zz)], T, .03, .008, ZD)
for xx in (x0, x1): sweep(P, FRAME, [(xx, .1, -HZ), (xx, .1, HZ)], .03, T, .008, XD)
for zz in (-HZ, HZ): sweep(P, FRAME, [(x0, 1.2, zz), (x1, 1.2, zz)], T, .03, .008, ZD)
sweep(P, FRAME, [(x0, 2.2, -HZ), (x0, 2.2, HZ)], .03, .03, .006, XD)
rbox(P, BLACK, (x1 + .005, 1.17, 0), (.006, 1.95, 2 * HZ - .08), .003)
rbox(P, BLACK, (x0 - .005, 1.17, 0), (.006, 1.95, 2 * HZ - .08), .003)
rbox(P, BLACK, (XB, 1.17, 0), (2 * HX - .08, 1.95, .006), .003)
rbox(P, GREY, (XB, TOP - .005, 0), (2 * HX + .06, .012, 2 * HZ + .06), .004)
for sz in (SJ, SR):
    rbox(P, FRAME, (XB, .14, sz), (2 * HX - .06, .05, .2), .008)
    for dx in (-.09, .09):
        cyl(P, RUBBER, (XB + dx, .165, sz), (XB + dx, .2, sz), .026, 20)
        cyl(P, CHROME, (XB + dx, .165, sz), (XB + dx, TOP - .09, sz), .0115, 20)
    rbox(P, FRAME, (XB, TOP - .09, sz), (2 * HX - .04, .04, .06), .006)
for sx in (-1, 1): rbox(P, FRAME, (XB + sx * .03, TOP - .14, SJ + .05), (.01, .14, .14), .004)
wheel(P, (XB, TOP - .16, SJ + .05), .05, .024, XD)
for sx in (-1, 1): rbox(P, FRAME, (XB + sx * .03, TOP - .14, SR), (.01, .14, .14), .004)
wheel(P, (XB, TOP - .16, SR), .05, .024, XD)

# ======================= UNIÓN AL CROSSOVER =======================
P = 'multi_union'
sweep(P, FRAME, [(TXO, 2.2, 0), (x0 - T, 2.2, 0)], .035, .05, .01, ZD)
rbox(P, FRAME, (TXO + .01, 2.2, 0), (.02, .14, .12), .004); rbox(P, FRAME, (x0 - T - .01, 2.2, 0), (.02, .14, .12), .004)
sweep(P, FRAME, [(TXO, .035, 0), (x0, .035, 0)], .035, .032, .01, ZD)

# ======================= JALÓN =======================
P = 'multi_jalon'
sweep(P, FRAME, [(XB, TOP - .055, HZ - .03), (XB, TOP - .055, PJ + .07)], .05, .05, .01, XD)
rbox(P, GREY, (XB, TOP - .055, PJ + .072), (.1, .1, .008), .003)
sweep(P, FRAME, [(XB, 1.85, HZ + .03), (XB, TOP - .1, HZ + .33)], .022, .022, .006, XD)
for sx in (-1, 1): rbox(P, BLACK, (XB + sx * .03, PY + .07, PJ), (.01, .17, .16), .004)
rbox(P, BLACK, (XB, PY + .135, PJ), (.07, .03, .16), .004)
wheel(P, (XB, PY + .045, PJ), .05, .024, XD)
sweep(P, FRAME, [(XB, .04, HZ), (XB, .04, JZ + .34)], .04, .045, .01, XD)
sweep(P, FRAME, [(XB - .3, .035, JZ + .34), (XB + .3, .035, JZ + .34)], .035, .04, .01, ZD)
for sx in (-1, 1): rbox(P, RUBBER, (XB + sx * .31, .012, JZ + .34), (.07, .024, .09), .006)
sweep(P, FRAME, [(XB, .07, JZ - .02), (XB, .40, JZ - .02)], .045, .045, .01, XD)
rbox(P, FRAME, (XB, .07, JZ - .02), (.13, .02, .13), .004)
rbox(P, GREY, (XB, .30, JZ - .02), (.11, .08, .11), .006)
cyl(P, CHROME, (XB, .30, JZ + .035), (XB, .30, JZ + .06), .006, 12); cyl(P, RED, (XB, .30, JZ + .06), (XB, .30, JZ + .09), .018, 24)
sweep(P, FRAME, [(XB, .07, ZP), (XB, 1.0, ZP)], .03, .03, .008, XD)
rbox(P, FRAME, (XB, .09, ZP), (.2, .05, .1), .006)
for k in range(10): cyl(P, BLACK, (XB, .42 + k * .05, ZP + .029), (XB, .42 + k * .05, ZP + .032), .006, 12)

# ======================= REMO =======================
P = 'multi_remo'
# extensión de arriba hacia atrás con la polea de regreso; el cable baja de ahí al carro
sweep(P, FRAME, [(XB, TOP - .055, -HZ + .03), (XB, TOP - .055, WZ - .08)], .05, .05, .01, XD)
rbox(P, GREY, (XB, TOP - .055, WZ - .082), (.1, .1, .008), .003)
for sx in (-1, 1): rbox(P, BLACK, (XB + sx * .03, TOP - .13, WZ), (.01, .15, .16), .004)
wheel(P, (XB, TOP - .16, WZ), .05, .024, XD)
cyl(P, CHROME, (XB, TOP - .11, SR), (XB, TOP - .11, WZ), .0035, 8)
# poste vertical del carro con barrenos (la polea sube a la altura de las manos y el cable va en línea recta)
sweep(P, FRAME, [(XB, .1, CZ), (XB, 1.5, CZ)], .03, .03, .008, XD)
for yy in (1.2, .1): sweep(P, FRAME, [(XB, yy, -HZ), (XB, yy, CZ)], .025, .025, .006, XD)
sweep(P, FRAME, [(XB, 1.5, CZ), (XB, TOP - .1, -HZ + .02)], .022, .022, .006, XD)
for k in range(24): cyl(P, BLACK, (XB, .35 + k * .045, CZ - .029), (XB, .35 + k * .045, CZ - .032), .006, 12)
# riel largo al piso bajo el apoyo de pies y el banco
sweep(P, FRAME, [(XB, .04, -HZ), (XB, .04, BZ1 - .05)], .045, .045, .01, XD)
sweep(P, FRAME, [(XB - .3, .035, BZ1 - .05), (XB + .3, .035, BZ1 - .05)], .035, .04, .01, ZD)
for sx in (-1, 1): rbox(P, RUBBER, (XB + sx * .31, .012, BZ1 - .05), (.07, .024, .09), .006)
# apoyo de pies: dos pisaderas antiderrapantes inclinadas (hueco al centro para el cable)
tilt = math.radians(28)
sweep(P, FRAME, [(XB, .06, FZ + .1), (XB, .22, FZ + .03)], .03, .03, .008, XD)
sweep(P, FRAME, [(XB - .19, .22, FZ + .03), (XB + .19, .22, FZ + .03)], .022, .022, .006, ZD)
for sx in (-1, 1):
    cx = XB + sx * .14
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector((.15, .32, .012)), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=.004, segments=2, affect='EDGES', profile=.5)
    link(bm, P, DIAM, M3=Matrix.Translation((cx, .30, FZ)) @ Matrix.Rotation(tilt, 4, 'X'))
    for k in range(7):
        y = -.13 + k * .043
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector((.11, .008, .004)), verts=bm.verts)
        link(bm, P, GREY, M3=Matrix.Translation((cx, .30, FZ)) @ Matrix.Rotation(tilt, 4, 'X') @ Matrix.Translation((0, y, -.008)))
    sweep(P, FRAME, [(cx, .22, FZ + .03), (cx, .30 + .15 * math.cos(tilt) - .02, FZ + .15 * math.sin(tilt) + .02)], .012, .012, .004, XD)
# banco largo con franja roja
L = BZ0 - BZ1; zc = (BZ0 + BZ1) / 2
rbox(P, UPH, (XB, BY - .04, zc), (.30, .08, L), .025)
rbox(P, GREY, (XB, BY - .085, zc), (.25, .014, L - .03), .003)
for sx in (-1, 1): rbox(P, RED, (XB + sx * .1502, BY - .062, zc), (.0015, .005, L - .06), .0005)
sweep(P, FRAME, [(XB, BY - .115, BZ0 - .08), (XB, BY - .115, BZ1 + .08)], .03, .03, .008, XD)
sweep(P, FRAME, [(XB, .08, BZ0 - .12), (XB, BY - .13, BZ0 - .12)], .035, .035, .008, XD)
sweep(P, FRAME, [(XB, .08, BZ1 + .3), (XB, BY - .13, BZ1 + .12)], .035, .035, .008, XD)
for zz in (BZ0 - .12, BZ1 + .3): rbox(P, FRAME, (XB, .07, zz), (.12, .02, .12), .004)

# ======================= CARRO (origen = centro de la polea) =======================
P = 'multi_carro'
dz = CZ - WZ                                                         # del centro de la polea al poste
rbox(P, GREY, (0, .05, dz), (.1, .16, .1), .008)                     # manga sobre el poste
for sx in (-1, 1): rbox(P, BLACK, (sx * .032, .02, dz / 2), (.01, .14, dz + .1), .004)   # cachetes
wheel(P, (0, 0, 0), .05, .024, XD)
cyl(P, CHROME, (.05, .08, dz), (.075, .08, dz), .006, 12); cyl(P, RED, (.075, .08, dz), (.105, .08, dz), .018, 24)   # perno con perilla roja

# ---------- unir y exportar ----------
PARTS = ('multi_bloque', 'multi_union', 'multi_jalon', 'multi_remo', 'multi_carro')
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
