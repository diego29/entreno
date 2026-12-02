# Silla de capitán (VKR), como la foto: marco gris, postes traseros que se curvan hacia adelante en los rieles de los brazos, patas delanteras en arco,
# agarres para fondos, manerales de lagartijas abajo, cojines negros con costura roja. Coordenadas three: x a lo largo de la barra, y arriba, z al frente.
# Cada barra va centrada en el origen, igual que los grupos EQ.barbell / EQ.ez / EQ.fbar del visor.
# Los discos NO van aquí: el visor los pone según el peso de la serie (plateMesh). 'clip' es el seguro rojo que el visor coloca tras los discos.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/capitan.glb'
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




# Coordenadas three: x a lo ancho, y arriba, z al frente (hacia donde mira quien hace sentadilla con la espalda en la barra no importa: la máquina es simétrica al frente/atrás salvo los porta-discos, que van atrás en -z).
# Guías en x = ±.66, z = 0 (la barra corre en z = 0). Partes: smith_base (fija) y smith_barra (barra con carros; origen en el centro de la barra).
def beam(part, m, a, b, w, h, up=(0, 1, 0), bev=.006):
    """viga rectangular de a a b; w = ancho (perpendicular a 'up'), h = alto (sobre 'up')"""
    A, Bv = Vector(a), Vector(b); d = Bv - A; L = d.length; zt = d.normalized(); xt = Vector(up).cross(zt).normalized(); yt = zt.cross(xt)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector((w, h, L)), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, affect='EDGES', profile=.5)
    M = Matrix(((xt.x, yt.x, zt.x, 0), (xt.y, yt.y, zt.y, 0), (xt.z, yt.z, zt.z, 0), (0, 0, 0, 1)))
    return obj_from_bm(part and part, m, Matrix.Translation((A + Bv) / 2) @ M) if False else obj_from_bm(bm, part, m, Matrix.Translation((A + Bv) / 2) @ M)

def bez(p0, p1, p2, n):
    return [Vector(p0) * (1 - t) ** 2 + Vector(p1) * 2 * (1 - t) * t + Vector(p2) * t * t for t in [k / n for k in range(n + 1)]]

def tube3(part, m, pts, r, fillet=.12):
    """tubo redondo liso (curva con bisel) por una polilínea 3D con esquinas redondeadas"""
    P = [Vector(p) for p in pts]; path = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]; d1 = (a - b).normalized(); d2 = (c - b).normalized()
        t = min(fillet, (a - b).length * .45, (c - b).length * .45); p1, p2 = b + d1 * t, b + d2 * t
        path += bez(p1, b, p2, 14)
    path.append(P[-1])
    cu = bpy.data.curves.new(part, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(path) - 1)
    for i, p in enumerate(path): sp.points[i].co = (p.x, p.y, p.z, 1)
    o = bpy.data.objects.new(part, cu); bpy.context.scene.collection.objects.link(o); o.matrix_world = C.copy()
    cu.materials.append(m); o['part'] = part; return o


def slab(part, m, poly, axis, a0, a1, bev=.004):
    """placa gruesa: polígono 2D extruido. axis 'x': poly en (y, z), de x=a0 a x=a1. axis 'z': poly en (x, y), de z=a0 a z=a1"""
    bm = bmesh.new()
    vs = [bm.verts.new((a0, p[0], p[1]) if axis == 'x' else (p[0], p[1], a0)) for p in poly]
    f = bm.faces.new(vs); r = bmesh.ops.extrude_face_region(bm, geom=[f])
    dv = Vector((a1 - a0, 0, 0)) if axis == 'x' else Vector((0, 0, a1 - a0))
    bmesh.ops.translate(bm, vec=dv, verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > .6], offset=bev, segments=2, affect='EDGES', profile=.5)
    return obj_from_bm(bm, part, m, Matrix.Identity(4), smooth=False)


# Coordenadas three: x a lo ancho, y arriba, z al frente (hacia donde mira el usuario). Origen: piso, z = 0 en la cara del cojín de espalda.
# Partes: capitan_base (todo lo fijo) y capitan_agarre (un agarre vertical; origen en el centro del hule; el visor lo clona y lo pone donde va la mano).
GREY = mat('gris_marco', (.2, .21, .22), .42, .55)
XS, ZU, YR = .23, -.14, 1.195                                   # x de cada lado, z de los postes traseros, y del riel de brazos
P = 'capitan_base'
def sqt(a, b, w=.055): return beam(P, GREY, a, b, w, w, up=(1, 0, 0) if abs(b[0] - a[0]) < 1e-6 else (0, 0, 1), bev=.005)
for sd in (-1, 1):
    x = sd * XS
    # pata al piso con regatones
    sqt((x, .03, -.48), (x, .03, .58), .06)
    for z in (-.5, .6): box(P, RUB, .07, .06, .05, x, .03, z, bev=.008)
    # poste trasero que se curva al frente en el riel del brazo
    tube3(P, GREY, [(x, .06, ZU), (x, YR, ZU), (x, YR, .40)], .03, fillet=.2)
    box(P, GREY, .061, .061, .03, x, YR, .40, bev=.004)
    # tirante diagonal poste-riel
    sqt((x, .84, ZU), (x, YR - .02, .14), .04)
    # pata delantera en arco
    tube3(P, GREY, [(x, .06, .40), (x, .72, .40), (x, .72, ZU)], .028, fillet=.18)
    # cojín del brazo
    box(P, VINYL, .11, .06, .42, x, YR + .055, .13, bev=.018, seg=3)
    box(P, BOARD, .1, .012, .4, x, YR + .028, .13, bev=.002, seg=1)
    for z in (-.07, .33): box(P, RED, .112, .0015, .0015, x, YR + .05, z)
    # agarre de fondos: baja del riel al frente y sale hacia afuera
    tube3(P, GREY, [(x, YR - .02, .3), (x, 1.06, .46), (sd * (XS + .17), 1.06, .46)], .016, fillet=.06)
    rod(P, DARK, (sd * (XS + .05), 1.06, .46), (sd * (XS + .19), 1.06, .46), .022, 20)
    # manerales de lagartijas sobre la pata
    tube3(P, GREY, [(x, .06, .3), (x, .2, .3), (x, .2, .5), (x, .06, .5)], .014, fillet=.04)
    rod(P, DARK, (x, .2, .33), (x, .2, .47), .022, 20)
    # tornillos
    for (y, z) in ((.03, .1), (.03, .3), (.84, ZU), (.72, ZU), (.95, ZU)):
        rod(P, DARK, (x + sd * .03, y, z), (x + sd * .036, y, z), .007, 10)
# travesaños: piso, a media altura con el poste del respaldo
sqt((-XS, .03, ZU), (XS, .03, ZU), .055); sqt((-XS, .03, .2), (XS, .03, .2), .05)
sqt((-XS, .95, ZU), (XS, .95, ZU), .05)
sqt((-XS, YR - .06, ZU), (XS, YR - .06, ZU), .045)
sqt((0, .95, -.075), (0, 1.45, -.075), .05)
# cojín del respaldo (casi vertical) con línea roja
box(P, VINYL, .34, .6, .075, 0, 1.3, -.0375, bev=.025, seg=4)
box(P, BOARD, .32, .58, .012, 0, 1.3, -.081, bev=.002, seg=1)
for sd in (-1, 1): box(P, RED, .0015, .56, .0015, sd * .171, 1.3, -.02)

# ---------------- AGARRE VERTICAL (se mueve con la mano) ----------------
P = 'capitan_agarre'
rod(P, DARK, (0, -.07, 0), (0, .075, 0), .022, 20)
rod(P, GREY, (0, -.07, 0), (0, -.16, 0), .014, 16)
tube3(P, GREY, [(0, -.12, 0), (0, -.16, 0), (0, -.16, -.25)], .014, fillet=.02)
for o in bpy.data.objects: o.select_set(False)
for part in ('capitan_base', 'capitan_agarre'):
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
