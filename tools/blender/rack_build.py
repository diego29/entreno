# Rack de pared (tipo Exceler), como la foto: dos postes azules de 7.5 cm con barrenos, placas al piso, brazos negros a la pared con barra de dominadas y ganchos en J. Coordenadas three: x a lo largo de la barra, y arriba, z al frente.
# Cada barra va centrada en el origen, igual que los grupos EQ.barbell / EQ.ez / EQ.fbar del visor.
# Los discos NO van aquí: el visor los pone según el peso de la serie (plateMesh). 'clip' es el seguro rojo que el visor coloca tras los discos.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/rack.glb'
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



# Coordenadas three: x a lo ancho, y arriba. Postes en x = ±.6, z = 0; la pared queda en +z (z = .62); los ganchos salen hacia -z (lado del usuario).
# Partes: rack_base (todo lo fijo) y rack_j (un gancho en J; origen en el eje del poste, a la altura donde descansa la barra; el visor lo clona y lo sube/baja).
BLUE = mat('azul_rack', (.006, .045, .52), .42, .3)
X0, HT, W, ZW, HB = .6, 2.42, .075, .62, 2.28
P = 'rack_base'
for sd in (-1, 1):
    x = sd * X0
    box(P, BLUE, W, HT, W, x, HT / 2, 0, bev=.004)
    box(P, BLUE, .2, .012, .2, x, .006, 0, bev=.002)                       # placa al piso
    for (dx, dz) in ((-.075, -.075), (.075, -.075), (-.075, .075), (.075, .075)):
        rod(P, CHROME, (x + dx, .012, dz), (x + dx, .022, dz), .008, 12)  # taquetes
    for k in range(40):                                                   # barrenos al frente y a los lados
        y = .3 + k * .05
        box(P, DARK, .012, .016, .002, x, y, -W / 2 - .0005)
        if k % 2 == 0: box(P, DARK, .002, .016, .012, x + sd * (W / 2 + .0005), y, 0)
    box(P, BLUE, W + .002, .004, W + .002, x, HT, 0)
    # brazos a la pared (dos alturas) con placa de montaje y tornillos
    for y in (2.05, 2.30):
        box(P, FRAME, .06, .06, ZW - W / 2, x, y, (W / 2 + ZW) / 2, bev=.004)
        box(P, FRAME, .07, .07, .012, x, y, -W / 2 - .006, bev=.002)
        for dy in (-.02, .02): rod(P, CHROME, (x, y + dy, -W / 2 - .012), (x, y + dy, -W / 2 - .02), .009, 12)
    box(P, FRAME, .12, .4, .012, x, 2.18, ZW + .006, bev=.003)
    for (dx, dy) in ((-.035, .15), (.035, .15), (-.035, -.15), (.035, -.15)):
        rod(P, CHROME, (x + dx, 2.18 + dy, ZW), (x + dx, 2.18 + dy, ZW - .01), .009, 12)
# barra de dominadas entre los postes (adelante) y travesaño atrás contra la pared
rod(P, FRAME, (-X0, HB, 0), (X0, HB, 0), .016, 28)
rod(P, FRAME, (-X0, 2.05, ZW - .1), (X0, 2.05, ZW - .1), .016, 28)

# ---------------- GANCHO EN J ----------------
P = 'rack_j'
# abrazadera de 3 lados alrededor del poste, charola al frente con uña levantada y tope de plástico
box(P, FRAME, W + .024, .13, .008, 0, .0, -W / 2 - .004 - .002, bev=.002)
for sd in (-1, 1): box(P, FRAME, .008, .13, W + .02, sd * (W / 2 + .006), 0, -.004, bev=.002)
box(P, FRAME, .06, .008, .12, 0, -.004, -W / 2 - .06, bev=.002)
box(P, FRAME, .06, .05, .008, 0, .02, -W / 2 - .116, bev=.002)
box(P, DARK, .05, .006, .09, 0, .003, -W / 2 - .055, bev=.002)
rod(P, CHROME, (0, -.04, -W / 2 - .008), (0, -.04, -W / 2 - .016), .01, 12)
for o in bpy.data.objects: o.select_set(False)
for part in ('rack_base', 'rack_j'):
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
