# Crossover tipo Body-Solid Pro Clubline (foto de Diego) + tapete sencillo.
# Coordenadas three: x a lo ancho (entre torres), y arriba, z al frente.
# Piezas:
#   cross_marco : las dos torres (marco en U con esquinas curvas, patas, varillas guía, poleas de arriba) y la viga con agarres de dominadas.
#                 Origen en el piso, al centro entre torres; el centro de cada pila queda en x = ±TX, z = 0.
#   cross_placa : una placa de la pila (el visor la repite y sube las de arriba).  Origen al centro de la placa.
#   cross_tapa  : placa superior con el ojo del cable.  Origen en su base.
#   cross_carro : carro ajustable con polea, hecho para la torre derecha (la polea mira hacia -x). Origen en el centro de la polea.
#                 Para la torre izquierda el visor lo refleja (scale.x = -1).
#   tapete      : tapete negro de 1.90 × 0.62 m, 1.5 cm, esquinas redondeadas. Origen al centro.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/cross.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (y arriba) -> blender (z arriba)
V = lambda x, y, z: Vector((x, y, z))
TX, INN = 1.5, .27        # centro de pila y separación del poste interior/exterior respecto a él
TOP = 2.31                 # altura total (Pro Clubline: 231 cm)

def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
FRAME = mat('marco_plata', (.50, .52, .55), .38, .85)      # pintura plata texturizada de Body-Solid
CHROME = mat('cromo', (.92, .93, .95), .1, 1.0)
BLACK = mat('negro', (.025, .026, .028), .5, .2)
RUBBER = mat('hule', (.012, .012, .013), .8, 0.0)
PLATE = mat('placa', (.035, .036, .04), .42, .35)
GREY = mat('gris_oscuro', (.12, .125, .13), .45, .5)
RED = mat('rojo_app', (.67, .045, .025), .4, .05)
MATM = mat('tapete', (.022, .023, .026), .9, 0.0)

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

# ======================= MARCO =======================
P = 'cross_marco'
ZD = (0, 0, 1)
for sd in (-1, 1):
    X = sd * TX; xo, xi = X + sd * INN, X - sd * INN
    # marco en U: poste exterior, arco arriba, poste interior (por donde corre el carro)
    sweep(P, FRAME, [(xo, .07, 0), (xo, TOP - .03, 0), (xi, TOP - .03, 0), (xi, .07, 0)], .03, .055, .01, ZD, fil=[0, .22, .14, 0])
    # patas a lo largo de z bajo cada poste, con regatones de hule
    for xx in (xo, xi):
        sweep(P, FRAME, [(xx, .035, -.5), (xx, .035, .5)], .035, .032, .01, (1, 0, 0))
        for zz in (-1, 1): rbox(P, RUBBER, (xx, .036, zz * .515), (.07, .075, .03), .008)
        rbox(P, FRAME, (xx, .085, 0), (.11, .03, .15), .006)          # placa de unión poste-pata
    # base de la pila y travesaño de abajo
    sweep(P, FRAME, [(xo, .1, 0), (xi, .1, 0)], .025, .04, .008, ZD)
    for dx in (-.1, .1): cyl(P, RUBBER, (X + dx, .125, 0), (X + dx, .155, 0), .03, 20)   # topes de hule
    # varillas guía cromadas
    for dx in (-.1, .1): cyl(P, CHROME, (X + dx, .12, 0), (X + dx, TOP - .06, 0), .0125, 20)
    sweep(P, FRAME, [(xo, 2.1, 0), (xi, 2.1, 0)], .022, .04, .008, ZD)      # travesaño que sujeta varillas y polea
    # poleas de arriba: una sobre la pila y otra junto al poste interior; cable entre ellas
    # (la segunda polea sale del poste interior hacia el centro, justo encima de donde baja el cable al carro)
    p2 = xi - sd * .12
    wheel(P, (X, 2.19, 0), .055, .024)
    for zz in (-1, 1): rbox(P, FRAME, (X, 2.205, zz * .022), (.13, .1, .006), .002)
    wheel(P, (p2, 2.08, 0), .055, .024)
    for zz in (-1, 1): rbox(P, FRAME, ((p2 + xi) / 2, 2.08, zz * .022), (.17, .12, .006), .002)
    cyl(P, CHROME, (X, 2.245, 0), (p2, 2.135, 0), .0035, 8)
    # agujeros de ajuste en la cara frontal del poste interior
    for k in range(34):
        y = .3 + k * .05
        cyl(P, BLACK, (xi, y, .053), (xi, y, .0565), .007, 12)
# viga entre torres y agarres de dominadas
xb = TX - INN - .03
sweep(P, FRAME, [(-xb, 2.2, 0), (xb, 2.2, 0)], .035, .05, .01, ZD)
for sd in (-1, 1):
    pts = [(sd * .2, 2.17, 0), (sd * .2, 2.1, 0), (sd * .44, 2.1, 0), (sd * .56, 2.02, 0)]
    path = fillet_path([Vector(p) for p in pts], .03)
    cu = bpy.data.curves.new('h', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .016; cu.bevel_resolution = 4; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(path) - 1)
    for i, p in enumerate(path): sp.points[i].co = (p.x, p.y, p.z, 1)
    o = bpy.data.objects.new('h', cu); bpy.context.scene.collection.objects.link(o); o.matrix_world = C.copy(); cu.materials.append(FRAME); o['part'] = P
    a, b = Vector(pts[2]), Vector(pts[3]); d = (b - a).normalized()
    cyl(P, RUBBER, a + d * .03, b + d * .01, .022, 24)                      # puño de hule
    rbox(P, FRAME, (sd * .2, 2.168, 0), (.06, .012, .08), .003)
    sweep(P, FRAME, [(sd * .2, 2.17, 0), (sd * .2, 2.1, 0)], .02, .02, .006, ZD)

# ======================= PLACA DE LA PILA =======================
P = 'cross_placa'
rbox(P, PLATE, (0, 0, 0), (.30, .034, .15), .006)
for dx in (-.1, .1): cyl(P, CHROME, (dx, .0172, 0), (dx, .0178, 0), .02, 20)       # bujes de las varillas
rbox(P, RED, (0, 0, .0752), (.035, .012, .002), .001)                                # número/etiqueta roja al frente

# ======================= TAPA (placa superior) =======================
P = 'cross_tapa'
rbox(P, GREY, (0, .02, 0), (.30, .04, .15), .006)
for dx in (-.1, .1): cyl(P, CHROME, (dx, .04, 0), (dx, .046, 0), .024, 20)
cyl(P, CHROME, (0, .04, 0), (0, .075, 0), .012, 16)
bpy.ops.mesh.primitive_torus_add(major_radius=.016, minor_radius=.004, location=(0, 0, 0))
t = bpy.context.object; t.matrix_world = C @ Matrix.Translation((0, .09, 0)); t.data.materials.append(CHROME); t['part'] = P

# ======================= CARRO AJUSTABLE (torre derecha, polea hacia -x) =======================
P = 'cross_carro'
up = .11                                           # el poste interior queda a +0.11 m en x
rbox(P, GREY, (up, .07, 0), (.09, .24, .145), .01)                  # manga que abraza el poste
rbox(P, BLACK, (up, -.055, 0), (.1, .012, .155), .004)
rbox(P, BLACK, (up, .195, 0), (.1, .012, .155), .004)
cyl(P, CHROME, (up, .12, .072), (up, .12, .1), .006, 12)           # pasador
cyl(P, RED, (up, .12, .1), (up, .12, .13), .018, 24)                # perilla roja
cyl(P, GREY, (up - .045, 0, 0), (.035, 0, 0), .016, 20)             # brazo giratorio
for zz in (-1, 1): rbox(P, BLACK, (-.005, 0, zz * .021), (.13, .13, .008), .006)   # cachetes de la polea
wheel(P, (0, 0, 0), .045, .024)
sweep(P, GREY, [(up, -.06, .07), (up, -.06, .2)], .01, .012, .004, (1, 0, 0))     # palanca de ajuste
cyl(P, RUBBER, (up, -.06, .15), (up, -.06, .23), .016, 20)

# ======================= TAPETE =======================
P = 'tapete'
prof = rrect(.31, .95, .05, 6)
bm = bmesh.new(); top = [bm.verts.new((x, .0075, z)) for (x, z) in prof]; bot = [bm.verts.new((x, -.0075, z)) for (x, z) in prof]
bm.faces.new(top[::-1]); bm.faces.new(bot)
n = len(prof)
for k in range(n): bm.faces.new((top[k], top[(k + 1) % n], bot[(k + 1) % n], bot[k]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6], offset=.004, segments=2, affect='EDGES', profile=.5)
link(bm, P, MATM)

# ---------- unir y exportar ----------
for o in bpy.data.objects: o.select_set(False)
for part in ('cross_marco', 'cross_placa', 'cross_tapa', 'cross_carro', 'tapete'):
    objs = [o for o in bpy.data.objects if o.get('part') == part]
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = part
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in bpy.data.objects: o.select_set(False)
print('TRIS', [(o.name, len(o.data.polygons)) for o in bpy.data.objects])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('OUT', OUT, os.path.getsize(OUT))
