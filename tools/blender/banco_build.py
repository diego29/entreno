# Banco ajustable (plano / inclinado / 90°), como la foto de referencia: respaldo 90×27 cm, asiento 40 cm, base de 113 cm, pata delantera de 62 cm. Coordenadas three: x a lo largo de la barra, y arriba, z al frente.
# Cada barra va centrada en el origen, igual que los grupos EQ.barbell / EQ.ez / EQ.fbar del visor.
# Los discos NO van aquí: el visor los pone según el peso de la serie (plateMesh). 'clip' es el seguro rojo que el visor coloca tras los discos.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/banco.glb'
RENDER = os.environ.get('RENDER')
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
V = lambda x, y, z: Vector((x, y, z))
X = (1, 0, 0)

def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
SATIN = mat('acero_satinado', (.62, .64, .67), .28, 1.0)   # eje: acero con acabado satinado
KNURL = mat('moleteado', (.34, .35, .37), .72, 1.0)         # zonas de agarre: más oscuras y ásperas
CHROME = mat('cromo', (.92, .93, .95), .1, 1.0)             # mangas y collarines
DARK = mat('negro', (.03, .032, .035), .45, .3)
URE = mat('uretano_negro', (.02, .021, .023), .55, 0.0)     # cabezas de la barra fija
RED = mat('rojo_app', (.67, .045, .025), .4, .05)           # rojo de la app (#d63a2b)

def obj_from_bm(bm, part, material, M3, smooth=True):
    me = bpy.data.meshes.new(part); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(part, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(material); o.matrix_world = C @ M3
    for p in me.polygons: p.use_smooth = smooth
    o.modifiers.new('ws', 'WEIGHTED_NORMAL'); o['part'] = part; return o

def cyl(part, m, x0, x1, r, seg=32, r2=None, y=0, z=0):
    """cilindro (o cono) sobre el eje x, de x0 a x1"""
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=abs(x1 - x0))
    q = Vector((0, 0, 1)).rotation_difference(Vector(X))
    return obj_from_bm(bm, part, m, Matrix.Translation(V((x0 + x1) / 2, y, z)) @ q.to_matrix().to_4x4())

def lathe(part, m, prof, seg=40):
    """sólido de revolución sobre el eje x; prof = [(x, r), ...]"""
    bm = bmesh.new(); rings = []
    for (x, r) in prof:
        rings.append([bm.verts.new((x, r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg))) for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(bm, part, m, Matrix.Identity(4))

def knurl(part, x0, x1, r):
    """moleteado: cilindro facetado (diamantes) apenas más grueso que el eje"""
    bm = bmesh.new(); seg = 28; n = max(2, int(abs(x1 - x0) / .009)); rings = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n; off = (i % 2) * math.pi / seg
        rings.append([bm.verts.new((x, r * math.cos(2 * math.pi * k / seg + off), r * math.sin(2 * math.pi * k / seg + off))) for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[k])); bm.faces.new((a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(bm, part, KNURL, Matrix.Identity(4), smooth=False)

def tube(part, m, pts, r, fillet=.018, seg=24):
    """tubo redondo por una polilínea en el plano x-z (three) con esquinas redondeadas"""
    P = [Vector((p[0], 0, p[1])) for p in pts]; path = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]; d1 = (a - b).normalized(); d2 = (c - b).normalized()
        ang = math.acos(max(-1, min(1, d1.dot(d2)))); t = min(fillet / math.tan(ang / 2), (a - b).length * .45, (c - b).length * .45)
        p1, p2 = b + d1 * t, b + d2 * t
        for k in range(9):
            s = k / 8; path.append((1 - s) ** 2 * p1 + 2 * (1 - s) * s * b + s * s * p2)
    path.append(P[-1])
    cu = bpy.data.curves.new(part, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = seg // 4 - 1; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(path) - 1)
    for i, p in enumerate(path): sp.points[i].co = (p.x, p.y, p.z, 1)
    o = bpy.data.objects.new(part, cu); bpy.context.scene.collection.objects.link(o); o.matrix_world = C.copy()
    cu.materials.append(m); o['part'] = part; return o


# Partes que exporta (el visor las acomoda):
#   banco_base : marco, patas, escalera de ajuste y asiento. Origen en el piso, centro del banco. Cabeza hacia -z, pies hacia +z.
#   banco_resp : respaldo. Origen en la bisagra (y .45, z -.25 de la base); a 0° queda plano hacia -z, rotation.x sube el respaldo.
#   banco_pata : puntal que apoya el respaldo en la escalera. Origen en su perno del respaldo (y -.11, z -.30 del respaldo), cuelga hacia -y, 46 cm.
FRAME = mat('marco_negro', (.03, .031, .034), .42, .65)      # acero con pintura negra semimate
VINYL = mat('vinil_negro', (.022, .022, .024), .5, 0.0)
BOARD = mat('base_cojin', (.07, .072, .078), .7, .1)
RUB = mat('hule', (.015, .015, .016), .85, 0.0)

def box(part, m, sx, sy, sz, cx, cy, cz, bev=0.0, rx=0.0, seg=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector((sx, sy, sz)), verts=bm.verts)
    if bev > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=seg, affect='EDGES', profile=.5)
    return obj_from_bm(bm, part, m, Matrix.Translation(V(cx, cy, cz)) @ Matrix.Rotation(rx, 4, 'X'), smooth=bev > 0)

def sq(part, m, a, b, w, h=None, x=0.0, bev=.006):
    """tubo cuadrado de a=(y,z) a b=(y,z), en el plano x=cte"""
    h = h or w; A = Vector((x, a[0], a[1])); Bv = Vector((x, b[0], b[1])); d = Bv - A
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector((w, h, d.length)), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, affect='EDGES', profile=.5)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return obj_from_bm(bm, part, m, Matrix.Translation((A + Bv) / 2) @ q.to_matrix().to_4x4())

def pad(part, L, W, T, z0, z1, ytop):
    """cojín: vinil con orillas redondeadas, base dura abajo y una línea roja fina en el costado (como la foto)"""
    zc = (z0 + z1) / 2
    box(part, VINYL, W, T, L, 0, ytop - T / 2, zc, bev=.022, seg=4)
    box(part, BOARD, W - .02, .014, L - .02, 0, ytop - T - .006, zc, bev=.003, seg=1)
    for sd in (-1, 1):
        box(part, RED, .0015, .004, L - .05, sd * (W / 2 + .0002), ytop - T + .012, zc)

# ---------------- BASE ----------------
P = 'banco_base'
R0, R1 = (.07, -.98), (.33, -.17)                              # riel trasero (y, z) de la pata de atrás al bloque de la bisagra
# pata trasera (ancho 50 cm) y delantera (62 cm) con regatones de hule
box(P, FRAME, .50, .06, .07, 0, .04, -.98, bev=.006)
box(P, FRAME, .62, .06, .07, 0, .04, .14, bev=.006)
for (w, z) in ((.50, -.98), (.62, .14)):
    for sd in (-1, 1):
        box(P, RUB, .035, .07, .085, sd * (w / 2 + .012), .036, z, bev=.008)
    for sd in (-1, 1):
        box(P, RUB, .07, .012, .06, sd * (w / 2 - .06), .005, z, bev=.003)
box(P, RED, .2, .002, .012, 0, .0705, -.98)                    # franja roja en la pata trasera
# riel trasero 7×7 con la escalera de ajuste
sq(P, FRAME, (R0[0] - .035, R0[1]), (R1[0] - .035, R1[1]), .07)
dy, dz = R1[0] - R0[0], R1[1] - R0[1]; Ln = math.hypot(dy, dz); ny, nz = dz / Ln, -dy / Ln   # normal hacia arriba del riel
if ny < 0: ny, nz = -ny, -nz
for t in (.06, .11, .2, .33, .5, .7, .89):                     # muescas: plano, 15, 30, 45, 60, 75 y 90°
    y, z = R0[0] + dy * t, R0[1] + dz * t
    o = box(P, RUB, .085, .03, .035, 0, y + ny * .012, z + nz * .012, bev=.008)
    o.matrix_world = C @ Matrix.Translation(V(0, y + ny * .012, z + nz * .012)) @ Matrix.Rotation(math.atan2(dy, dz) * -1 + 0, 4, 'X')
# bloque de la bisagra, pata delantera y escalera del asiento
box(P, FRAME, .09, .1, .16, 0, .34, -.18, bev=.008)
sq(P, FRAME, (.06, .14), (.33, -.1), .07)
for k in range(4):
    t = .25 + k * .17; y, z = .06 + (.33 - .06) * t, .14 + (-.1 - .14) * t
    box(P, RUB, .085, .03, .03, 0, y, z + .035, bev=.008)
# soporte del asiento y bisagra con perilla cromada
box(P, FRAME, .07, .06, .3, 0, .37, -.02, bev=.006)
box(P, FRAME, .2, .012, .34, 0, .385, -.03, bev=.003)
for sd in (-1, 1):
    box(P, FRAME, .012, .09, .09, sd * .05, .41, -.25, bev=.003)
cyl(P, CHROME, -.065, .065, .009, 20, y=.41, z=-.25)
cyl(P, CHROME, .065, .088, .02, 28, y=.41, z=-.25); cyl(P, CHROME, .088, .094, .02, 28, r2=.014, y=.41, z=-.25)
# asiento 40 × 27 cm (se ve más ancho atrás, como la foto)
pad(P, .40, .29, .075, -.23, .17, .45)

# ---------------- RESPALDO (origen en la bisagra) ----------------
P = 'banco_resp'
pad(P, .90, .27, .075, -.92, -.02, 0.0)
sq(P, FRAME, (-.105, -.04), (-.105, -.78), .06, .05)          # canal de acero bajo el cojín
box(P, FRAME, .2, .012, .7, 0, -.09, -.42, bev=.003)
for sd in (-1, 1):
    box(P, FRAME, .012, .08, .08, sd * .04, -.06, -.04, bev=.003)   # orejas de la bisagra
    box(P, FRAME, .012, .07, .06, sd * .045, -.12, -.30, bev=.003)  # orejas del puntal
cyl(P, CHROME, -.06, .06, .008, 16, y=-.11, z=-.30)

# ---------------- PUNTAL (origen en su perno; cuelga hacia -y) ----------------
P = 'banco_pata'
sq(P, FRAME, (0, 0), (-.44, 0), .05, .05)
box(P, FRAME, .1, .025, .05, 0, -.445, 0, bev=.006)            # travesaño que entra en la muesca
cyl(P, CHROME, -.03, .03, .01, 16)
for o in bpy.data.objects: o.select_set(False)
for part in ('banco_base', 'banco_resp', 'banco_pata'):
    objs = [o for o in bpy.data.objects if o.get('part') == part]
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = part
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)   # origen en (0,0,0): la bisagra y el perno quedan en el origen de su parte
    for o in bpy.data.objects: o.select_set(False)
print('TRIS', [(o.name, len(o.data.polygons)) for o in bpy.data.objects])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('OUT', OUT, os.path.getsize(OUT))
