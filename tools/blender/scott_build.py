# Banco Scott (predicador) libre, como la foto: dos postes redondos inclinados con ganchos en J, cojín en cuña con borde redondo, asiento ajustable con perno. Coordenadas three: x a lo largo de la barra, y arriba, z al frente.
# Cada barra va centrada en el origen, igual que los grupos EQ.barbell / EQ.ez / EQ.fbar del visor.
# Los discos NO van aquí: el visor los pone según el peso de la serie (plateMesh). 'clip' es el seguro rojo que el visor coloca tras los discos.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/scott.glb'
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


FRAME = mat('marco_negro', (.03, .031, .034), .42, .65)      # acero con pintura negra semimate
VINYL = mat('vinil_negro', (.022, .022, .024), .5, 0.0)
BOARD = mat('base_cojin', (.07, .072, .078), .7, .1)
RUB = mat('hule', (.015, .015, .016), .85, 0.0)

def box(part, m, sx, sy, sz, cx, cy, cz, bev=0.0, rx=0.0, seg=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector((sx, sy, sz)), verts=bm.verts)
    if bev > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=seg, affect='EDGES', profile=.5)
    return obj_from_bm(bm, part, m, Matrix.Translation(V(cx, cy, cz)) @ Matrix.Rotation(rx, 4, 'X'), smooth=bev > 0)

def rod(part, m, a, b, r, seg=32, r2=None):
    """cilindro de a a b (puntos three x, y, z)"""
    A, Bv = Vector(a), Vector(b); d = Bv - A
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return obj_from_bm(bm, part, m, Matrix.Translation((A + Bv) / 2) @ q.to_matrix().to_4x4())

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


# Coordenadas three: x a lo ancho, y arriba, z hacia el asiento. Origen en el piso, bajo el centro de la cara de pecho del cojín (z = 0 a y .92).
# Partes: scott_base (marco y cojín) y scott_asiento (asiento + poste interior; el visor lo sube o baja según la altura del asiento, tope a y .56).
D = math.radians
P = 'scott_base'
# --- cojín en cuña ---
tc = D(-10)                                                   # cara de pecho: casi vertical, arriba un poco hacia atrás
box(P, VINYL, .56, .42, .07, 0, .92 - .035 * .17, -.035 * .98, bev=.02, rx=tc, seg=4)
box(P, BOARD, .54, .40, .014, 0, .92 - .077 * .17, -.077 * .98, bev=.003, rx=tc, seg=1)
# borde redondo arriba
o = lathe(P, VINYL, [(-.28, .044), (-.276, .053), (-.266, .058), (.266, .058), (.276, .053), (.28, .044)], 48)
o.matrix_world = C @ Matrix.Translation(V(0, 1.085, -.085))
# cara de brazos: 45°, baja hacia atrás
ta = D(-45); ac = (1.085 - .058 * .707 - .25 * .707 + .0, -.085 - .058 * .707 - .25 * .707)
box(P, VINYL, .58, .08, .50, 0, ac[0] - .0, ac[1] + .0, bev=.022, rx=ta, seg=4)
box(P, BOARD, .56, .016, .48, 0, ac[0] - .045 * .707, ac[1] + .045 * .707, bev=.003, rx=ta, seg=1)
# relleno del hueco bajo la cuña (estructura interior)
for sd in (-1, 1):
    box(P, RED, .0015, .004, .46, sd * .2912, ac[0] - .035 * .707, ac[1] + .035 * .707, rx=ta)   # línea roja fina en el costado, como el banco ajustable
# --- postes inclinados con ganchos en J ---
F0, F1 = (.0, -.64), (1.02, -.16)                             # pie y punta del poste (y, z)
uy, uz = F1[0] - F0[0], F1[1] - F0[1]; uL = math.hypot(uy, uz); uy, uz = uy / uL, uz / uL
for sd in (-1, 1):
    X0 = sd * .33
    rod(P, FRAME, (X0, F0[0], F0[1]), (X0, F1[0], F1[1]), .038, 36)
    rod(P, FRAME, (X0, .002, F0[1]), (X0, .014, F0[1]), .07, 36)            # placa al piso
    for t in (.52, .78):                                      # ganchos en J: placa negra con tornillos y uña al frente
        py, pz = F0[0] + uy * uL * t, F0[1] + uz * uL * t
        rot = Matrix.Rotation(math.atan2(uz, uy), 4, 'X')
        for (sx, sy, sz, oy, oz) in ((.012, .22, .05, 0, -.045), (.012, .03, .085, -.095, -.085), (.012, .055, .022, -.07, -.118)):
            b = box(P, FRAME, sx, sy, sz, 0, 0, 0, bev=.003)
            b.matrix_world = C @ Matrix.Translation(V(X0 + sd * .03, py, pz)) @ rot @ Matrix.Translation(V(0, oy, oz))
        for k in (-.06, .04):
            c = Vector((0, py, pz)) + Vector((0, uy, uz)) * k + Vector((0, -uz, uy)) * -.045
            rod(P, CHROME, (X0 + sd * .036, c.y, c.z), (X0 + sd * .04, c.y, c.z), .006, 12)
    rod(P, FRAME, (X0, F1[0], F1[1]), (X0, F1[0] + uy * .006, F1[1] + uz * .006), .04, 36)            # tapa
# travesaño bajo entre postes, tubo central al asiento y poste del cojín
yb = .26; zb = F0[1] + uz / uy * yb
box(P, FRAME, .7, .1, .06, 0, yb, zb, bev=.008)
for x in (-.12, .12): rod(P, CHROME, (x, yb, zb + .03), (x, yb, zb + .034), .007, 12)
SZ = .14                                                     # centro del asiento
sq(P, FRAME, (yb, zb), (yb, SZ), .08, .06)
sq(P, FRAME, (yb, -.22), (.8, -.22), .09, .05)               # poste rectangular detrás del cojín
# poste del asiento (exterior, redondo) con placa al piso y perilla del perno
rod(P, FRAME, (0, .01, SZ), (0, .42, SZ), .045, 36)
rod(P, FRAME, (0, .0, SZ), (0, .012, SZ), .075, 36)
rod(P, FRAME, (.04, .36, SZ), (.095, .36, SZ), .02, 24)
rod(P, CHROME, (.095, .36, SZ), (.125, .36, SZ), .006, 12)
rod(P, CHROME, (.125, .36, SZ), (.14, .36, SZ), .016, 24)

# ---------------- ASIENTO (sube/baja) ----------------
P = 'scott_asiento'
ST = .56
box(P, VINYL, .36, .075, .3, 0, ST - .0375, SZ - .01, bev=.025, seg=4)
box(P, BOARD, .34, .014, .28, 0, ST - .082, SZ - .01, bev=.003, seg=1)
box(P, FRAME, .12, .02, .12, 0, ST - .1, SZ, bev=.004)
box(P, SATIN, .05, .4, .05, 0, ST - .3, SZ, bev=.004)        # poste interior satinado con barrenos
for k in range(5):
    box(P, DARK, .052, .012, .012, 0, ST - .16 - k * .045, SZ + .02)
for o in bpy.data.objects: o.select_set(False)
for part in ('scott_base', 'scott_asiento'):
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
