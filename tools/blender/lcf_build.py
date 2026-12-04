# Curl femoral acostado Life Fitness (fotos de Diego, dic 2026): banco en "V" (cojín de muslos y cojín de pecho que se juntan
# en el quiebre), torre Life Fitness en la cabecera (marco en "∩" con la esquina redondeada del lado del usuario, placa negra
# sin imágenes, pila de placas con varillas cromadas), agarres bajo el frente del cojín de pecho, marco cuadrado bajo el pecho,
# poste bajo el quiebre, poste del eje a la altura de la rodilla con leva gris por fuera y palanca de un lado con un rodillo largo.
# Coordenadas three del visor: el quiebre del banco en (0, .80, 0), muslos hacia -z, cabeza hacia +z (torre).
# Piezas:
#   lcf_marco    : todo lo fijo (incluye cojines, agarres y torre). Origen del visor.
#   lcf_placa / lcf_tapa : placa de la pila y tapa (placas.py), frente a -z.
#   lcf_palanca  : palanca con su ajuste; origen en el eje, apunta a -z (el visor la gira en x).
#   lcf_rodillo  : carro y rodillo largo; origen en el eje del rodillo a la altura de la palanca, el rodillo va hacia +x.
#   lcf_leva     : leva (disco gris) con origen en el eje, plano y-z.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/lcf.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (y arriba) -> blender (z arriba)
V = lambda x, y, z: Vector((x, y, z))
def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
FRAME = mat('marco_titanio', (.60, .61, .62), .4, .7)     # plata/titanio claro de la foto
LIGHT = mat('placa_clara', (.55, .56, .57), .5, .1)
CHROME = mat('cromo', (.92, .93, .95), .1, 1.0)
BLACK = mat('negro', (.025, .026, .028), .5, .2)
UPH = mat('vinil_negro', (.018, .018, .02), .62, 0.0)
RUBBER = mat('hule', (.012, .012, .013), .8, 0.0)
PLATE = mat('placa', (.035, .036, .04), .42, .35)
GREY = mat('gris_oscuro', (.12, .125, .13), .45, .5)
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


XD = (1, 0, 0); YD = (0, 1, 0); ZD = (0, 0, 1)
A = V(0, .80, 0); ANG = math.radians(15)
TD = V(0, -math.sin(ANG), -math.cos(ANG)); CD = V(0, -math.sin(ANG), math.cos(ANG))
TL, CL = .40, .56                       # largo de los cojines (muslos / pecho) desde el quiebre
PV = V(-.26, .864, -.40)                # eje de la palanca (rodilla)
TOP, ZF, ZB, SX = 1.72, .72, 1.06, .165
TZ = (ZF + ZB) / 2
GP = [V(sd * .25, .40, .60) for sd in (-1, 1)]   # centro de los puños
P = 'lcf_marco'
# ---------- cojines ----------
def pad(c0, d, L, w):
    n = V(0, d.z, -d.y) if d.z > 0 else V(0, -d.z, d.y)        # normal hacia arriba
    if n.y < 0: n = -n
    c = c0 + d * (L / 2) - n * .045
    ang = math.atan2(-d.y, abs(d.z)) * (1 if d.z > 0 else -1)
    M3 = Matrix.Translation(c) @ Matrix.Rotation(ang, 4, 'X')
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector((w, .09, L)), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=.03, segments=4, affect='EDGES', profile=.5)
    link(bm, P, UPH, M3=M3)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector((w - .04, .025, L - .04)), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=.006, segments=2, affect='EDGES', profile=.5)
    link(bm, P, GREY, M3=M3 @ Matrix.Translation((0, -.055, 0)))
    return c
pad(A, TD, TL, .40); pad(A, CD, CL, .38)
tEnd = A + TD * TL; cEnd = A + CD * CL
# ---------- base: espina al piso, pies, marco cuadrado bajo el pecho, poste del quiebre ----------
sweep(P, FRAME, [(0, .04, -.62), (0, .04, ZB + .02)], .045, .04, .01, XD)
for z, w in ((-.62, .34), (.50, .28)):
    sweep(P, FRAME, [(-w, .035, z), (w, .035, z)], .035, .04, .01, ZD)
    for sx in (-1, 1): rbox(P, FRAME, (sx * w, .006, z), (.1, .012, .12), .003); rbox(P, RUBBER, (sx * w, .016, z), (.07, .01, .09), .003)
# marco cuadrado bajo el cojín de pecho (dos postes y travesaño), unido al pie de adelante
for sx in (-1, 1): sweep(P, FRAME, [(sx * .17, .05, .50), (sx * .17, cEnd.y - .1, .50)], .035, .03, .008, XD)
sweep(P, FRAME, [(-.17, cEnd.y - .1, .50), (.17, cEnd.y - .1, .50)], .035, .03, .008, ZD)
rbox(P, FRAME, (0, cEnd.y - .085, .42), (.2, .03, .3), .006)                                   # soporte del cojín de pecho
# poste bajo el quiebre y tirante al marco del pecho
sweep(P, FRAME, [(0, .06, 0), (0, A.y - .12, 0)], .05, .045, .01, XD)
rbox(P, FRAME, (0, A.y - .11, -.02), (.22, .03, .3), .006)
sweep(P, FRAME, [(0, .42, .03), (0, cEnd.y - .1, .46)], .03, .03, .008, XD)
# ---------- agarres: salen bajo el frente del cojín de pecho y bajan con puño negro casi vertical ----------
for g in GP:
    sd = 1 if g.x > 0 else -1
    tube_curve(P, FRAME, [(sd * .1, cEnd.y - .11, .44), (sd * .24, cEnd.y - .11, .52), (g.x, g.y + .13, g.z), (g.x, g.y + .07, g.z)], .02, .06)
    cyl(P, UPH, (g.x, g.y + .075, g.z), (g.x, g.y - .065, g.z), .025, 24)
    cyl(P, GREY, (g.x, g.y - .065, g.z), (g.x, g.y - .078, g.z), .027, 24)
# ---------- poste del eje (lado derecho del usuario): sube a la rodilla, caja del eje, brazo bajo el cojín de muslos ----------
X = PV.x - .07
sweep(P, FRAME, [(X, .05, PV.z + .02), (X, PV.y - .06, PV.z + .02)], .04, .035, .01, XD)
sweep(P, FRAME, [(X, .04, PV.z + .02), (0, .04, PV.z + .02)], .035, .035, .008, ZD)
cyl(P, FRAME, (X - .045, PV.y, PV.z), (PV.x - .03, PV.y, PV.z), .055, 32)
cyl(P, CHROME, (PV.x - .03, PV.y, PV.z), (PV.x + .02, PV.y, PV.z), .022, 20)
sweep(P, FRAME, [(X, PV.y - .1, PV.z + .05), (-.08, tEnd.y - .1, tEnd.z + .1)], .03, .03, .008, XD)
cyl(P, RED, (X - .045, PV.y - .12, PV.z + .1), (X - .075, PV.y - .12, PV.z + .1), .016, 20)   # perno del ajuste de rango
# ---------- torre Life Fitness en la cabecera ----------
P = 'lcf_torre'   # torre aparte: el visor pone la pila Life Fitness
T2 = .0375; yT = TOP - T2
for sd in (-1, 1):
    x = sd * SX
    sweep(P, FRAME, [(x, .05, ZF), (x, yT, ZF), (x, yT, ZB), (x, .05, ZB)], T2, .025, .008, XD, fil=[0, .26, .03, 0])
    ri = .26 - T2 + .012; zi, yi = ZF + T2 - .008, yT - T2 + .008; za = ZB - T2 + .008; yb = TOP - .46
    corner = [Vector((0, yi, zi + ri)), Vector((0, yi, zi)), Vector((0, yi - ri, zi))]
    arc = [(1 - s) ** 2 * corner[0] + 2 * (1 - s) * s * corner[1] + s * s * corner[2] for s in [k / 12 for k in range(13)]]
    slab_zy(P, BLACK, [(za, yb), (za, yi)] + [(v.z, v.y) for v in arc] + [(zi, yb)], .012, x)
    rbox(P, LIGHT, (x + sd * .007, TOP - .33, TZ + .02), (.002, .02, .16), .001)                # franja clara (sin imágenes)
    for zz in (ZF, ZB): rbox(P, RUBBER, (x, .012, zz), (.06, .024, .09), .006)
rbox(P, FRAME, (0, .12, TZ), (2 * SX - .04, .14, ZB - ZF - .06), .01)
rbox(P, BLACK, (0, .195, TZ), (2 * SX - .06, .012, ZB - ZF - .09), .004)
for dx in (-.09, .09): cyl(P, RUBBER, (dx, .2, TZ), (dx, .225, TZ), .026, 20); cyl(P, CHROME, (dx, .2, TZ), (dx, TOP - .09, TZ), .0115, 20)
rbox(P, FRAME, (0, TOP - .045, TZ), (2 * SX, .08, .2), .008)
for sx in (-1, 1): rbox(P, FRAME, (sx * .03, TOP - .14, TZ - .05), (.01, .14, .14), .004)
wheel(P, (0, TOP - .16, TZ - .05), .05, .024, XD)
rbox(P, FRAME, (0, .02, TZ), (2 * SX + .1, .04, ZB - ZF + .14), .008)
P = 'lcf_marco'
# polea de abajo (frente de la torre) y polea del eje
for sx in (-1, 1): rbox(P, FRAME, (sx * .03, .1, ZF - .06), (.01, .1, .1), .004)
wheel(P, (0, .1, ZF - .06), .045, .022, XD)

# ---------- placa de la pila y tapa ----------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import placas

def _ring(part, m, c):
    bpy.ops.mesh.primitive_torus_add(major_radius=.016, minor_radius=.004, location=(0, 0, 0))
    t = bpy.context.object; t.matrix_world = C @ Matrix.Translation(c); t.data.materials.append(m); t['part'] = part
placas.build(rbox, cyl, _ring, dict(PLATE=PLATE, CHROME=CHROME, GREY=GREY, BLACK=BLACK, LIGHT=LIGHT, RED=RED),
             'lcf_placa', 'lcf_tapa', .27, .03, .17, -1, 4 * .032 + .015, .09)
# ---------- palanca: brazo hacia los pies con barrenos, ajuste de inicio hacia arriba ----------
P = 'lcf_palanca'
sweep(P, FRAME, [(0, 0, .05), (0, 0, -.58)], .03, .035, .008, XD)
cyl(P, GREY, (-.035, 0, 0), (.035, 0, 0), .06, 32)
for k in range(6): cyl(P, BLACK, (.031, 0, -.25 - k * .055), (.034, 0, -.25 - k * .055), .008, 12)
sweep(P, FRAME, [(0, 0, 0), (0, .2, .1)], .022, .022, .006, XD)
cyl(P, RED, (.02, .2, .1), (.05, .2, .1), .018, 20)
# ---------- carro y rodillo ----------
P = 'lcf_rodillo'
rbox(P, GREY, (0, 0, 0), (.09, .11, .1), .01)
cyl(P, RED, (-.045, .03, 0), (-.075, .03, 0), .015, 20)
cyl(P, CHROME, (0, 0, 0), (.5, 0, 0), .016, 16)
cyl(P, UPH, (.05, 0, 0), (.5, 0, 0), .065, 36)
cyl(P, GREY, (.5, 0, 0), (.512, 0, 0), .055, 32)
# ---------- leva ----------
P = 'lcf_leva'
cyl(P, FRAME, (-.012, 0, 0), (.012, 0, 0), .13, 64)
cyl(P, GREY, (-.016, 0, 0), (.016, 0, 0), .05, 32)
cyl(P, BLACK, (-.009, 0, 0), (.009, 0, 0), .136, 64)
for k in range(8):
    a = 2 * math.pi * k / 8; y, z = .09 * math.sin(a), .09 * math.cos(a)
    cyl(P, GREY, (-.014, y, z), (.014, y, z), .012, 16)

PARTS = ('lcf_marco', 'lcf_torre', 'lcf_placa', 'lcf_tapa', 'lcf_palanca', 'lcf_rodillo', 'lcf_leva')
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
