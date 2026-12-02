# Jalón al pecho tipo Life Fitness (foto de Diego): torre con marco en "∩" (esquina de atrás-arriba muy redondeada),
# viga sobre el usuario con caja de polea, placa negra de instrucciones sin imágenes, pila de placas, rodillos para los muslos,
# asiento, riel al piso y pata trasera en diagonal.
# Coordenadas three: x a lo ancho, y arriba, z hacia la torre (el usuario se sienta en z≈0 viendo a +z).
# Piezas:
#   lat_marco    : torre, viga, caja de polea, placa de instrucciones, patas, riel, poste del asiento, poste de ajuste de rodillos.
#                  Origen en el piso bajo la cadera del usuario. Pila centrada en z = TZ. Polea del frente en (0, PY, PZ).
#   lat_placa    : una placa de la pila (origen al centro).   lat_tapa : placa de arriba con ojo del cable (origen en su base).
#   lat_asiento  : cojín del asiento (origen al centro de la cara de arriba).
#   lat_rodillos : eje con dos rodillos y su poste corto hacia abajo (origen al centro del eje).
#   lat_brazo    : brazo de los rodillos, tubo de 1 m a lo largo de +z (el visor lo estira con scale.z).
#   lat_collar   : collarín del brazo sobre el poste de ajuste, con perilla roja (origen al centro).
#   lat_barra    : barra larga con puntas dobladas y puños negros en las puntas (origen al centro, ojo arriba).
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/lat.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (y arriba) -> blender (z arriba)
V = lambda x, y, z: Vector((x, y, z))
TOP = 2.30                 # altura total
TZ = .75                   # centro de la pila
ZF, ZB = .55, .95          # postes de la torre: frente (lado del usuario) y atrás
SX = .165                  # marcos laterales en x = ±SX
PZ, PY = .10, 2.095        # polea del frente (centro en PY + .045)

def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
FRAME = mat('marco_titanio', (.60, .61, .62), .4, .7)     # plata/titanio claro de la foto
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

# ======================= MARCO =======================
P = 'lat_marco'
XD = (1, 0, 0); ZD = (0, 0, 1)
T2 = .0375                      # medio ancho del tubo plano de los marcos (en su plano)
yT = TOP - T2
for sd in (-1, 1):
    x = sd * SX
    # marco en "∩": poste de atrás, esquina redondeada grande arriba-atrás, travesaño de arriba y poste del frente
    sweep(P, FRAME, [(x, .05, ZB), (x, yT, ZB), (x, yT, ZF), (x, .05, ZF)], T2, .025, .008, XD, fil=[0, .28, .03, 0])
    # placa negra de instrucciones (sin imágenes): llena la parte de arriba del marco y sigue la curva
    ri = .28 - T2 + .012; zi, yi = ZB - T2 + .008, yT - T2 + .008; za = ZF + T2 - .008; yb = TOP - .5
    corner = [Vector((0, yi, zi - ri)), Vector((0, yi, zi)), Vector((0, yi - ri, zi))]
    arc = [(1 - s) ** 2 * corner[0] + 2 * (1 - s) * s * corner[1] + s * s * corner[2] for s in [k / 12 for k in range(13)]]
    slab_zy(P, BLACK, [(za, yb), (za, yi)] + [(v.z, v.y) for v in arc] + [(zi, yb)], .012, x)
    # patas: regatones de hule bajo cada poste
    for zz in (ZF, ZB): rbox(P, RUBBER, (x, .012, zz), (.06, .024, .09), .006)
# travesaño de arriba (donde nace la viga) y caja de la polea de arriba de la pila
rbox(P, FRAME, (0, TOP - .045, (ZF + TZ) / 2 + .02), (2 * SX, .08, .2), .008)
# base de la pila: zócalo entre marcos y topes de hule
rbox(P, FRAME, (0, .12, TZ), (2 * SX - .04, .14, ZB - ZF - .06), .01)
rbox(P, BLACK, (0, .195, TZ), (2 * SX - .06, .012, ZB - ZF - .09), .004)
for dx in (-.09, .09): cyl(P, RUBBER, (dx, .2, TZ), (dx, .225, TZ), .026, 20)
# varillas guía cromadas y polea de arriba de la pila
for dx in (-.09, .09): cyl(P, CHROME, (dx, .2, TZ), (dx, TOP - .09, TZ), .0115, 20)
for sx in (-1, 1): rbox(P, FRAME, (sx * .03, TOP - .14, TZ - .05), (.01, .14, .14), .004)     # cachetes de la polea de la pila
wheel(P, (0, TOP - .16, TZ - .05), .05, .024, XD)                                       # el cable sube por z = TZ
# viga sobre el usuario: sale del travesaño de arriba hacia el frente
sweep(P, FRAME, [(0, TOP - .055, ZF + .08), (0, TOP - .055, PZ - .07)], .05, .05, .01, XD)
rbox(P, GREY, (0, TOP - .055, PZ - .072), (.1, .1, .008), .003)                          # tapa del extremo
# caja de la polea del frente (cuelga de la viga)
for sx in (-1, 1): rbox(P, BLACK, (sx * .03, PY + .07, PZ), (.01, .17, .16), .004)
rbox(P, BLACK, (0, PY + .135, PZ), (.07, .03, .16), .004)
wheel(P, (0, PY + .045, PZ), .05, .024, XD)
# riel al piso hacia el frente, pata de adelante y poste del asiento
sweep(P, FRAME, [(0, .04, ZF + .02), (0, .04, -.34)], .04, .045, .01, XD)
sweep(P, FRAME, [(-.3, .035, -.34), (.3, .035, -.34)], .035, .04, .01, ZD)
for sx in (-1, 1): rbox(P, RUBBER, (sx * .31, .012, -.34), (.07, .024, .09), .006)
sweep(P, FRAME, [(0, .07, .02), (0, .40, .02)], .045, .045, .01, XD)
rbox(P, FRAME, (0, .07, .02), (.13, .02, .13), .004)                                     # placa del poste sobre el riel
rbox(P, GREY, (0, .30, .02), (.11, .08, .11), .006)                                      # collarín de ajuste del asiento
cyl(P, CHROME, (0, .30, -.035), (0, .30, -.06), .006, 12); cyl(P, RED, (0, .30, -.06), (0, .30, -.09), .018, 24)
# pata trasera en diagonal (desde el travesaño de atrás hasta el piso)
rbox(P, FRAME, (0, .95, ZB), (2 * SX, .07, .07), .008)
sweep(P, FRAME, [(0, .95, ZB + .03), (0, .04, ZB + .5)], .035, .04, .01, XD)
sweep(P, FRAME, [(-.3, .035, ZB + .5), (.3, .035, ZB + .5)], .035, .04, .01, ZD)
for sx in (-1, 1): rbox(P, RUBBER, (sx * .31, .012, ZB + .5), (.07, .024, .09), .006)
rbox(P, FRAME, (0, .02, TZ), (2 * SX + .1, .04, ZB - ZF + .14), .008)                    # placa de piso de la torre
# poste de ajuste de los rodillos (frente de la torre) con agujeros
sweep(P, FRAME, [(0, .2, ZF + .015), (0, 1.0, ZF + .015)], .03, .03, .008, XD)
rbox(P, FRAME, (0, .17, ZF + .03), (.2, .06, .08), .006)
for k in range(10): cyl(P, BLACK, (0, .42 + k * .05, ZF - .016), (0, .42 + k * .05, ZF - .013), .006, 12)

# ======================= PLACA DE LA PILA =======================
P = 'lat_placa'
rbox(P, PLATE, (0, 0, 0), (.27, .03, .17), .005)
for dx in (-.09, .09): cyl(P, CHROME, (dx, .0152, 0), (dx, .0158, 0), .019, 20)
rbox(P, RED, (0, 0, -.0852), (.03, .011, .002), .001)                     # etiqueta roja hacia el usuario
cyl(P, BLACK, (0, 0, -.087), (0, 0, -.084), .005, 10)                     # agujero del selector
# ======================= TAPA =======================
P = 'lat_tapa'
rbox(P, GREY, (0, .02, 0), (.27, .04, .17), .006)
for dx in (-.09, .09): cyl(P, CHROME, (dx, .04, 0), (dx, .046, 0), .022, 20)
cyl(P, CHROME, (0, .04, 0), (0, .075, 0), .012, 16)
bpy.ops.mesh.primitive_torus_add(major_radius=.016, minor_radius=.004, location=(0, 0, 0))
t = bpy.context.object; t.matrix_world = C @ Matrix.Translation((0, .09, 0)); t.data.materials.append(CHROME); t['part'] = P
rbox(P, RED, (0, -.15, -.09), (.024, .022, .05), .004)                    # perno selector rojo
cyl(P, CHROME, (0, -.15, -.06), (0, -.15, .0), .005, 10)

# ======================= ASIENTO =======================
P = 'lat_asiento'
rbox(P, UPH, (0, -.035, 0), (.40, .07, .38), .025)
rbox(P, GREY, (0, -.078, 0), (.32, .016, .30), .004)

# ======================= RODILLOS =======================
P = 'lat_rodillos'
cyl(P, CHROME, (-.235, 0, 0), (.235, 0, 0), .014, 16)
for sx in (-1, 1):
    a, b = (sx * .045, 0, 0), (sx * .215, 0, 0)
    cyl(P, UPH, a, b, .056, 32)
    cyl(P, GREY, (sx * .215, 0, 0), (sx * .228, 0, 0), .048, 28)
rbox(P, FRAME, (0, 0, 0), (.09, .06, .06), .006)                            # T del eje
sweep(P, FRAME, [(0, -.02, 0), (0, -.13, 0)], .025, .025, .006, XD)       # poste corto hacia el brazo

# ======================= BRAZO (1 m en +z) =======================
P = 'lat_brazo'
sweep(P, FRAME, [(0, 0, 0), (0, 0, 1)], .025, .025, .006, XD)
# ======================= COLLARÍN =======================
P = 'lat_collar'
rbox(P, GREY, (0, 0, 0), (.09, .1, .09), .006)
cyl(P, CHROME, (.045, 0, 0), (.07, 0, 0), .006, 12); cyl(P, RED, (.07, 0, 0), (.1, 0, 0), .018, 24)

# ======================= BARRA =======================
P = 'lat_barra'
for sx in (-1, 1):
    tube_curve(P, CHROME, [(0, 0, 0), (sx * .30, 0, 0), (sx * .55, -.085, 0)], .0135, .06)
    d = Vector((.25, -.085, 0)).normalized(); d.x *= sx
    a = Vector((sx * .30, 0, 0)) + d * .045; b = Vector((sx * .30, 0, 0)) + d * .255
    cyl(P, RUBBER, a, b, .021, 28)
    for e in (a, b): cyl(P, BLACK, e - d * .004, e + d * .004, .023, 28)
cyl(P, GREY, (0, -.016, 0), (0, .04, 0), .019, 24)
bpy.ops.mesh.primitive_torus_add(major_radius=.016, minor_radius=.0045, location=(0, 0, 0))
t = bpy.context.object; t.matrix_world = C @ Matrix.Translation((0, .058, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'); t.data.materials.append(CHROME); t['part'] = P

# ---------- unir y exportar ----------
PARTS = ('lat_marco', 'lat_placa', 'lat_tapa', 'lat_asiento', 'lat_rodillos', 'lat_brazo', 'lat_collar', 'lat_barra')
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
