# Agarres para polea (fotos de Diego): 5 barras planas tipo Centurfit, soga de tríceps y agarre doble D paralelo.
# Coordenadas three: x a lo ancho, y arriba, z al frente. Cada pieza con origen en el ojo donde se engancha el mosquetón.
#   ag_ancha, ag_media, ag_angosta : barras planas en "M" con repisas de agarre y tope en las puntas (prono)
#   ag_neutro   : agarre cerrado neutro (palmas encontradas) con dos asas en "V" y topes redondos
#   ag_prono    : agarre cerrado prono con dos palas anchas inclinadas
#   ag_soga     : soga de tríceps trenzada con collarín cromado y tapones negros
#   ag_doble_d  : agarre doble D paralelo cromado con puños moleteados
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix
OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/agarres.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
V = lambda x, y, z: Vector((x, y, z))
def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
COAT = mat('negro_texturizado', (.016, .017, .019), .82, .1)   # recubrimiento negro mate de las Centurfit
CHROME = mat('cromo', (.92, .93, .95), .1, 1.0)
BLACK = mat('negro', (.025, .026, .028), .5, .2)
RUBBER = mat('hule', (.014, .014, .016), .85, 0.0)
ROPE = mat('soga', (.02, .02, .022), .7, 0.0)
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

ZD = (0, 0, 1)
def eye(part, y=0.0):
    """ojo del enganche: ojal cromado en la placa"""
    cyl(part, CHROME, (0, y, -.009), (0, y, .009), .012, 24); cyl(part, BLACK, (0, y, -.0095), (0, y, .0095), .006, 16)

def flat_bar(part, half, slope_x, drop, shelf, ang=0.0):
    """barra plana en M: pico con ojo, bajadas, tramo recto, repisa de agarre hacia el frente y tope redondo en la punta.
    ang: inclinación de la repisa (rad) hacia abajo en las puntas"""
    y0 = -.035
    sweep(part, COAT, [(-.035, -.012, 0), (0, y0 + .055 - .03, 0), (.035, -.012, 0)], .022, .006, .004, ZD, fil=.03)   # pico
    eye(part, -.0)
    for sd in (-1, 1):
        pts = [(sd * .02, -.02, 0), (sd * slope_x, y0 - drop, 0), (sd * (half - shelf), y0 - drop, 0)]
        sweep(part, COAT, pts, .02, .006, .004, ZD, fil=.05)
        # repisa de agarre: placa ancha hacia el frente, ligeramente inclinada
        a = V(sd * (half - shelf), y0 - drop, 0); b = V(sd * half, y0 - drop - math.sin(ang) * shelf, 0)
        d = (b - a); L = d.length; d.normalize(); c = (a + b) / 2 + V(0, -.012, .022)
        q = Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z')
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=V(L + .01, .012, .062), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=.005, segments=3, affect='EDGES', profile=.5)
        link(bm, part, COAT, M3=Matrix.Translation(c) @ q)
        sweep(part, COAT, [tuple(a + V(0, -.006, 0)), tuple(b + V(0, -.006, 0))], .02, .006, .004, ZD)        # orilla de atrás (sigue la banda)
        # tope en la punta: cilindro corto hacia arriba, redondeado
        # parte lateral: poste donde se toma la barra con la mano en neutro (alto para que quepa la mano)
        cyl(part, COAT, tuple(b + V(0, -.02, .022)), tuple(b + V(0, .085, .022)), .017, 24)
        cyl(part, COAT, tuple(b + V(0, .085, .022)), tuple(b + V(0, .093, .022)), .017, 24, r2=.011)

P = 'ag_ancha';   flat_bar(P, .50, .26, .07, .11)
P = 'ag_media';   flat_bar(P, .42, .26, .09, .09)
P = 'ag_angosta'; flat_bar(P, .36, .16, .075, .13, ang=.35)

# agarre cerrado neutro: placa en V con ojo y dos asas inclinadas (palmas encontradas), topes redondos arriba
P = 'ag_neutro'
sweep(P, COAT, [(-.075, -.08, 0), (0, -.025, 0), (.075, -.08, 0)], .022, .006, .004, ZD, fil=.04); eye(P, -.0)
sweep(P, COAT, [(0, -.03, 0), (0, .0, 0)], .02, .006, .004, ZD)
for sd in (-1, 1):
    a, b = V(sd * .07, -.02, .03), V(sd * .1, -.19, .03)
    d = (b - a); L = d.length; d.normalize(); q = Vector((0, 1, 0)).rotation_difference(d)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=V(.016, L, .07), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=.006, segments=3, affect='EDGES', profile=.5)
    link(bm, P, COAT, M3=Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4())
    cyl(P, COAT, tuple(a + V(0, .005, -.005)), tuple(a + V(0, .005, .075)), .019, 24)        # tope redondo arriba
    sweep(P, COAT, [(sd * .06, -.075, 0), (sd * .085, -.1, .0)], .018, .006, .004, ZD)        # unión placa-asa

# agarre cerrado prono: dos palas anchas inclinadas hacia afuera
P = 'ag_prono'
sweep(P, COAT, [(-.06, -.07, 0), (0, -.02, 0), (.06, -.07, 0)], .022, .006, .004, ZD, fil=.04); eye(P, -.0)
for sd in (-1, 1):
    c = V(sd * .12, -.085, .035); q = Matrix.Rotation(-sd * .65, 4, 'Z')
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=V(.15, .014, .085), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=.006, segments=3, affect='EDGES', profile=.5)
    link(bm, P, COAT, M3=Matrix.Translation(c) @ q)
    tip = c + Matrix.Rotation(-sd * .65, 3, 'Z') @ V(sd * .075, 0, 0)                      # pestaña hacia arriba en la orilla de afuera
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=V(.014, .05, .085), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=.006, segments=3, affect='EDGES', profile=.5)
    link(bm, P, COAT, M3=Matrix.Translation(tip + Matrix.Rotation(-sd * .65, 3, 'Z') @ V(0, .02, 0)) @ q)
    sweep(P, COAT, [(sd * .05, -.06, 0), (sd * .085, -.05, 0)], .02, .006, .004, ZD)

# soga de tríceps: tres cabos trenzados en arco, collarín cromado con lengüeta y tapones negros
P = 'ag_soga'
def arc(t):  # t en [-1, 1]: arco tipo U invertida de .40 de ancho y .44 de alto, desde el collarín hacia abajo
    a = t * math.pi / 2; return V(.2 * math.sin(a), -.035 - .44 * (1 - math.cos(a)) * .5 - .2 * abs(t) ** 2.4, 0)
N = 160
for k in range(3):
    pts = []
    for i in range(N + 1):
        t = -1 + 2 * i / N; p = arc(t); p2 = arc(min(1, t + .01)) if t < 1 else arc(t) + (arc(t) - arc(t - .01))
        T = (p2 - p).normalized(); Nn = V(0, 0, 1); B = T.cross(Nn)
        ph = 2 * math.pi * k / 3 + t * 26; pts.append(p + Nn * (.009 * math.cos(ph)) + B * (.009 * math.sin(ph)))
    cu = bpy.data.curves.new(P, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .0085; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p.x, p.y, p.z, 1)
    o = bpy.data.objects.new(P, cu); bpy.context.scene.collection.objects.link(o); o.matrix_world = C.copy(); cu.materials.append(ROPE); o['part'] = P
rbox(P, CHROME, (0, -.035, 0), (.07, .045, .04), .008)
rbox(P, CHROME, (0, .0, 0), (.022, .05, .008), .004); cyl(P, BLACK, (0, .012, -.005), (0, .012, .005), .006, 14)
for sd in (-1, 1):
    e = arc(sd); cyl(P, RUBBER, tuple(e + V(0, .03, 0)), tuple(e + V(0, -.035, 0)), .03, 28, r2=.032)

# agarre doble D paralelo: placa cromada con ojo, cuatro patas y dos puños moleteados
P = 'ag_doble_d'
rbox(P, CHROME, (0, -.01, 0), (.035, .008, .17), .003); cyl(P, BLACK, (0, -.015, 0), (0, -.005, 0), .009, 16)
for sd in (-1, 1):
    for sz in (-1, 1): cyl(P, CHROME, (sd * .012, -.012, sz * .075), (sd * .07, -.16, sz * .075), .0065, 14)
    cyl(P, CHROME, (sd * .072, -.165, -.1), (sd * .072, -.165, .1), .012, 20)
    cyl(P, RUBBER, (sd * .072, -.165, -.06), (sd * .072, -.165, .06), .019, 28)
    for k in range(-5, 6): cyl(P, BLACK, (sd * .072, -.165, k * .01 - .002), (sd * .072, -.165, k * .01 + .002), .0198, 28)
    for sz in (-1, 1): cyl(P, CHROME, (sd * .072, -.165, sz * .088), (sd * .072, -.165, sz * .102), .02, 24)

# v129: piezas sueltas de la misma soga para los ejercicios donde la soga se mueve con las manos (tríceps, curl martillo, face pull):
#   soga_tramo : 1 m de soga trenzada a lo largo de +y, centrado (el visor lo estira entre dos puntos)
#   soga_tapon : tapón negro, abertura hacia +y (origen al centro)      soga_collar : collarín cromado con lengüeta hacia +y (origen al centro)
P = 'soga_tramo'
for k in range(3):
    pts = [V(.0085 * math.cos(2 * math.pi * k / 3 + y * 25), y, .0085 * math.sin(2 * math.pi * k / 3 + y * 25)) for y in [-.5 + i / 120 for i in range(121)]]
    cu = bpy.data.curves.new(P, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .008; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p.x, p.y, p.z, 1)
    o = bpy.data.objects.new(P, cu); bpy.context.scene.collection.objects.link(o); o.matrix_world = C.copy(); cu.materials.append(ROPE); o['part'] = P
P = 'soga_tapon'
cyl(P, RUBBER, (0, -.03, 0), (0, .025, 0), .032, 28, r2=.03); cyl(P, BLACK, (0, .025, 0), (0, .027, 0), .024, 24)
P = 'soga_collar'
rbox(P, CHROME, (0, 0, 0), (.045, .06, .045), .008); rbox(P, CHROME, (0, .05, 0), (.022, .05, .008), .004); cyl(P, BLACK, (0, .058, -.005), (0, .058, .005), .006, 14)
PARTS = ('ag_ancha', 'ag_media', 'ag_angosta', 'ag_neutro', 'ag_prono', 'ag_soga', 'ag_doble_d', 'soga_tramo', 'soga_tapon', 'soga_collar')
for o in bpy.data.objects: o.select_set(False)
for part in PARTS:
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
