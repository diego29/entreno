# Pila de placas Life Fitness (fotos de Diego, dic 2026), para todas las máquinas Life Fitness:
#   placas de 15 lb (la de arriba marca 10: 10, 25, 40 …), grises (un solo gris para placas, tapa y microcargas), rectángulo
#   largo y angosto de 27 x 15 cm y 2.1 cm de alto, etiqueta blanca con el número a la derecha del frente, bujes de las varillas y ranura del selector;
#   tapa gris con bujes rojos, vástago cromado con barrenos y ojo del cable; perno rojo aparte (va en la placa elegida);
#   dos microcargas de 5 lb fijas arriba; al usarse se sueltan y caen sobre la tapa de la pila.
# Coordenadas three: frente de la pila hacia -z (lado del usuario), x a lo ancho, y arriba. Piezas:
#   lfp_placa (origen al centro) · lfp_tapa (origen en su base) · lfp_vastago (1 m hacia -y) · lfp_perno (origen en la punta, entra en +z)
#   lfp_micro (una microcarga, origen al centro) · lfp_n10 … lfp_n400, lfp_n5 (números en relieve, origen al centro, frente a -z)
#   lfp_torre (solo para ver la pila: marcos Life Fitness, varillas, base, placa de instrucciones sin imágenes)
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix
OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/lf_pila.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
V = lambda x, y, z: Vector((x, y, z))
def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
FRAME = mat('marco_titanio', (.60, .61, .62), .4, .7)
CHROME = mat('cromo', (.92, .93, .95), .1, 1.0)
BLACK = mat('negro', (.025, .026, .028), .5, .2)
UPH = mat('vinil_negro', (.018, .018, .02), .62, 0.0)
RUBBER = mat('hule', (.012, .012, .013), .8, 0.0)
PLATE = mat('gris_pila', (.07, .073, .078), .55, .25)      # un solo gris: placas, tapa y microcargas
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

WHITE = mat('etiqueta', (.85, .86, .86), .5, 0.0)
XD = (1, 0, 0); ZD = (0, 0, 1)
W, T, D, RODS, N, PIT = .27, .021, .15, .09, 27, .023   # N: números hasta 400 lb (pila más grande)
# ---------- placa ----------
P = 'lfp_placa'
rbox(P, PLATE, (0, 0, 0), (W, T, D), .004)
for dx in (-RODS, RODS):
    cyl(P, CHROME, (dx, -T / 2 - .0006, 0), (dx, T / 2 + .0006, 0), .013, 16)
    cyl(P, PLATE, (dx, T / 2 - .0006, 0), (dx, T / 2 + .0006, 0), .021, 20)
rbox(P, BLACK, (0, 0, -D / 2 + .028), (.024, T + .0012, .05), .002)                # ranura del vástago
cyl(P, BLACK, (0, 0, -D / 2 - .0005), (0, 0, -D / 2 + .004), .0055, 12)            # barreno del perno al frente
rbox(P, WHITE, (-.075, 0, -D / 2 - .0004), (.05, .0145, .0015), .0007)                # etiqueta blanca
# ---------- tapa ----------
P = 'lfp_tapa'
rbox(P, PLATE, (0, .021, 0), (W, .042, D), .006)
rbox(P, PLATE, (0, .043, 0), (W - .05, .004, D - .05), .002)
for dx in (-RODS, RODS):
    cyl(P, CHROME, (dx, -.0005, 0), (dx, .045, 0), .013, 16)
    cyl(P, RED, (dx, .042, 0), (dx, .05, 0), .024, 24); cyl(P, PLATE, (dx, .05, 0), (dx, .0505, 0), .016, 20)
cyl(P, CHROME, (0, .042, 0), (0, .1, 0), .011, 16)                                  # cuello del vástago
cyl(P, GREY, (0, .1, 0), (0, .125, 0), .015, 16)
bpy.ops.mesh.primitive_torus_add(major_radius=.016, minor_radius=.004, location=(0, 0, 0))
t = bpy.context.object; t.matrix_world = C @ Matrix.Translation((0, .14, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'); t.data.materials.append(CHROME); t['part'] = P
P = 'lfp_vastago'                                                                    # vástago: 1 m hacia abajo, el visor lo corta al largo de la pila
cyl(P, CHROME, (0, 0, 0), (0, -1, 0), .009, 12)
P = 'lfp_tapa'
rbox(P, WHITE, (-.075, .021, -D / 2 - .0004), (.05, .02, .0015), .0007)
# ---------- perno ----------
P = 'lfp_perno'
cyl(P, CHROME, (0, 0, 0), (0, 0, -.03), .005, 10)
rbox(P, RED, (0, 0, -.042), (.028, .026, .026), .006)
cyl(P, BLACK, (0, 0, -.055), (0, 0, -.085), .012, 16)
# ---------- microcarga de 5 lb (bloque en "C" que abraza el vástago, con su perilla) ----------
P = 'lfp_micro'
for sx in (-1, 1): rbox(P, PLATE, (sx * .045, 0, .0), (.06, .045, .11), .008)
rbox(P, PLATE, (0, 0, .035), (.15, .045, .04), .008)
rbox(P, WHITE, (-.045, 0, -.0556), (.024, .02, .0015), .0007)
cyl(P, GREY, (.045, 0, -.055), (.045, 0, -.065), .016, 20); cyl(P, BLACK, (.045, 0, -.065), (.045, 0, -.085), .019, 24)
# ---------- números (texto de Blender en relieve) ----------
def num(txt, h):
    bpy.ops.object.text_add(); o = bpy.context.object; o.data.body = txt; o.data.align_x = 'CENTER'; o.data.align_y = 'CENTER'
    o.data.size = h; o.data.extrude = .0004
    bpy.ops.object.convert(target='MESH'); o = bpy.context.object
    o.matrix_world = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # se lee de frente (desde -z three)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.materials.clear(); o.data.materials.append(BLACK); o['part'] = 'lfp_n' + txt
for k in range(N): num(str(10 + 15 * k), .0115)          # 10, 25, 40, 55 …
num('5', .0145)
# ---------- torre Life Fitness (como la de la foto de Diego, vista de frente) ----------
# Marco en "∩" de frente: dos postes planos y anchos a los lados de la pila (cubren todo el costado, sin hueco: 7 cm de ancho y
# 21 cm de fondo), con 5 cm de holgura entre la placa y el poste de cada lado; esquina de arriba a la izquierda muy redondeada
# (izquierda de quien ve la pila = +x) y la derecha casi recta. Placa de instrucciones negra (sin imágenes) arriba, al frente.
def slab_xy(part, m, pts, thick, z):
    bm = bmesh.new(); a = [bm.verts.new((x, y, z - thick / 2)) for (x, y) in pts]; b = [bm.verts.new((x, y, z + thick / 2)) for (x, y) in pts]
    bm.faces.new(a); bm.faces.new(list(reversed(b))); n = len(pts)
    for k in range(n): bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, part, m, smooth=False)
GAP, TW, TD2 = .05, .035, .105                 # holgura por lado, medio ancho del tubo (x), medio fondo del tubo (z)
X = W / 2 + GAP + TW                           # centro de cada poste
STD = 1.72                                     # alto de la torre normal (la pila y la repisa de microcargas quedan igual en la alta)
def torre(P, TOP, beam=0.0):
    """beam > 0: el travesaño de arriba sigue derecho por la esquina recta (-x) como viga (torre de jalón Life Fitness)"""
    yT = TOP - .04
    if beam:
        sweep(P, FRAME, [(X, .05, 0), (X, yT, 0), (-X - beam, yT, 0)], TW, TD2, .012, ZD, fil=[0, .26, 0])
        sweep(P, FRAME, [(-X, .05, 0), (-X, yT - TW, 0)], TW, TD2, .012, ZD)
        rbox(P, GREY, (-X - beam - .002, yT, 0), (.008, 2 * TW + .01, 2 * TD2 + .01), .003)
    else:
        sweep(P, FRAME, [(X, .05, 0), (X, yT, 0), (-X, yT, 0), (-X, .05, 0)], TW, TD2, .012, ZD, fil=[0, .26, .05, 0])
    for sx in (-1, 1): rbox(P, RUBBER, (sx * X, .012, 0), (.08, .024, 2 * TD2 + .02), .006)
    xi = X - TW; yi = yT - .04; R0 = .26 - .04
    cx0, cy0 = X - .26, yT - .26
    arc = [(cx0 + R0 * math.cos(a), cy0 + R0 * math.sin(a)) for a in [math.radians(d) for d in range(0, 91, 6)]]
    pts = [(xi, TOP - .36)] + arc + [(-xi, yi), (-xi, TOP - .36)]
    slab_xy(P, BLACK, pts, .01, -TD2 - .004)
    rbox(P, WHITE, (-.06, TOP - .33, -TD2 - .0095), (.16, .012, .001), .0005)
    rbox(P, FRAME, (0, .12, 0), (2 * xi, .14, 2 * TD2 - .02), .01)
    rbox(P, FRAME, (0, .02, 0), (2 * X + .08, .04, 2 * TD2 + .1), .008)
    for dx in (-RODS, RODS):
        cyl(P, RUBBER, (dx, .19, 0), (dx, .2, 0), .026, 20); cyl(P, CHROME, (dx, .19, 0), (dx, yT - .03, 0), .0115, 20)
    for sx in (-1, 1): rbox(P, FRAME, (sx * .03, TOP - .14, .03), (.01, .14, .14), .004)
    wheel(P, (0, TOP - .16, .045), .045, .024, XD)
    for sx in (-1, 1): rbox(P, FRAME, (sx * (xi - .05), STD - .48, 0), (.1, .02, .12), .004)
torre('lfp_torre', STD)
# torre de jalón (foto Life Fitness de Diego): 2.31 m, la viga sale de la esquina recta hacia el usuario hasta la polea
torre('lfp_torre_j', 2.31, beam=.55)
PARTS = sorted({o.get('part') for o in bpy.data.objects if o.get('part')})
for part in PARTS:
    for o in bpy.data.objects: o.select_set(False)
    objs = [o for o in bpy.data.objects if o.get('part') == part]
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = part
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
print('PARTS', [(o.name, len(o.data.polygons)) for o in bpy.data.objects])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('OUT', OUT, os.path.getsize(OUT))
