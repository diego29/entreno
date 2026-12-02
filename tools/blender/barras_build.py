# Barras: olímpica (20 kg IWF), Z (EZ) olímpica y barra de peso fijo. Coordenadas three: x a lo largo de la barra, y arriba, z al frente.
# Cada barra va centrada en el origen, igual que los grupos EQ.barbell / EQ.ez / EQ.fbar del visor.
# Los discos NO van aquí: el visor los pone según el peso de la serie (plateMesh). 'clip' es el seguro rojo que el visor coloca tras los discos.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/barras.glb'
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

# ---------------- 1) BARRA OLÍMPICA 20 kg (IWF): 2.20 m, eje 28 mm, mangas 50 mm × 41.5 cm, 1.31 m entre collarines ----------------
P = 'olimpica'
cyl(P, SATIN, -.655, .655, .014, 32)
knurl(P, -.06, .06, .0142)                                   # moleteado central
for sd in (-1, 1):
    knurl(P, sd * .20, sd * .45, .0142); knurl(P, sd * .46, sd * .62, .0142)   # anillo liso a 91 cm (marca de agarre)
    xs = sd * .655
    # collarín interior (brida) + buje
    lathe(P, CHROME, [(xs, .0145), (xs + sd * .004, .03), (xs + sd * .004, .036), (xs + sd * .024, .036), (xs + sd * .03, .028), (xs + sd * .03, .0255)][:: sd] if sd > 0 else
          [(xs + sd * .03, .0255), (xs + sd * .03, .028), (xs + sd * .024, .036), (xs + sd * .004, .036), (xs + sd * .004, .03), (xs, .0145)])
    # manga (50 mm) con dos ranuras finas y tapa
    x0, x1 = xs + sd * .03, sd * 1.10
    lo, hi = min(x0, x1), max(x0, x1)
    cyl(P, CHROME, lo, hi - .012 if sd > 0 else hi, .025, 40) if sd > 0 else cyl(P, CHROME, lo + .012, hi, .025, 40)
    for g in (.05, .10):
        cyl(P, SATIN, xs + sd * (.03 + g) - .002, xs + sd * (.03 + g) + .002, .0252, 40)
    end = sd * 1.10
    lathe(P, CHROME, [(end - sd * .012, .025), (end - sd * .004, .025), (end, .021), (end, .0)] if sd > 0 else
          [(end, .0), (end, .021), (end - sd * .004, .025), (end - sd * .012, .025)])
    cyl(P, RED, end - .0005, end + .0012, .011, 24) if sd > 0 else cyl(P, RED, end - .0012, end + .0005, .011, 24)

# ---------------- 2) BARRA Z (EZ) olímpica: 1.20 m, eje 28 mm, mangas 50 mm × 20 cm ----------------
P = 'ez'
pts = [(-.38, 0), (-.27, 0), (-.21, .035), (-.15, 0), (-.09, .035), (.09, .035), (.15, 0), (.21, .035), (.27, 0), (.38, 0)]
tube(P, SATIN, pts, .014, fillet=.02)
for (a, b) in ((pts[1], pts[2]), (pts[2], pts[3]), (pts[6], pts[7]), (pts[7], pts[8])):   # moleteado en los tramos de agarre
    A, Bv = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1])); d = (Bv - A); L = d.length
    o = knurl(P, -L * .32, L * .32, .0143)
    q = Vector((1, 0, 0)).rotation_difference(d.normalized())
    o.matrix_world = C @ Matrix.Translation((A + Bv) / 2) @ q.to_matrix().to_4x4()
for sd in (-1, 1):
    xs = sd * .38
    prof = [(xs, .0145), (xs + sd * .004, .03), (xs + sd * .004, .034), (xs + sd * .02, .034), (xs + sd * .026, .0255)]
    lathe(P, CHROME, prof if sd > 0 else prof[::-1])
    end = sd * .60
    if sd > 0: cyl(P, CHROME, xs + .026, end - .01, .025, 40)
    else: cyl(P, CHROME, end + .01, xs - .026, .025, 40)
    pr = [(end - sd * .01, .025), (end - sd * .003, .025), (end, .021), (end, 0)]
    lathe(P, CHROME, pr if sd > 0 else pr[::-1])
    cyl(P, RED, min(end, end + sd * .0012) - (.0005 if sd > 0 else 0), max(end, end + sd * .0012) + (0 if sd > 0 else .0005), .011, 24)

# ---------------- 3) BARRA DE PESO FIJO (20 kg): 1.30 m, mango 28 mm cromado, cabezas de uretano Ø 26 cm ----------------
P = 'fija'
cyl(P, CHROME, -.43, .43, .014, 32)
knurl(P, -.36, -.12, .0142); knurl(P, .12, .36, .0142)
for sd in (-1, 1):
    a = sd * .43
    pr = [(a - sd * .02, .0145), (a - sd * .016, .024), (a - sd * .002, .024), (a, .032)]   # tope cromado
    lathe(P, CHROME, pr if sd < 0 else pr)
    # cabeza: discos de uretano con orilla redondeada, cara con escalón y anillo rojo de la app
    h0, h1 = sd * .43, sd * .555
    prof = [(h0, .032), (h0 + sd * .004, .118), (h0 + sd * .012, .13), (h1 - sd * .012, .13), (h1 - sd * .004, .118), (h1, .07), (h1, .032)]
    lathe(P, URE, prof if sd > 0 else prof[::-1], 56)
    rr = [(h0 + sd * .0005, .095), (h0 + sd * .0005, .1)]
    cyl(P, RED, min(h0, h0 - sd * .0015), max(h0, h0 - sd * .0015), .1, 56)
    cyl(P, URE, min(h0, h0 - sd * .0025), max(h0, h0 - sd * .0025), .095, 56)
    # tapa cromada con la placa negra del peso
    t0, t1 = h1, sd * .585
    pr = [(t0, .045), (t0 + sd * .02, .045), (t1, .038), (t1, 0)]
    lathe(P, CHROME, pr if sd > 0 else pr[::-1])
    cyl(P, DARK, min(t1, t1 + sd * .0012), max(t1, t1 + sd * .0012), .028, 32)
    cyl(P, RED, min(t1, t1 + sd * .0018), max(t1, t1 + sd * .0018), .008, 20)

# ---------------- seguro rojo (tipo lock-jaw) para mangas de 50 mm, centrado en el origen, 4.5 cm de ancho ----------------
P = 'clip'
lathe(P, RED, [(-.0225, .0252), (-.0225, .04), (-.019, .045), (.019, .045), (.0225, .04), (.0225, .0252)], 40)
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector((.03, .035, .016)), verts=bm.verts)
obj_from_bm(bm, P, RED, Matrix.Translation(V(0, .052, 0)), smooth=False)
cyl(P, DARK, -.017, .017, .006, 16, y=.068)

for o in bpy.data.objects: o.select_set(False)
for part in ('olimpica', 'ez', 'fija', 'clip'):
    objs = [o for o in bpy.data.objects if o.get('part') == part]
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = part
    for o in bpy.data.objects: o.select_set(False)
print('TRIS', [(o.name, len(o.data.polygons)) for o in bpy.data.objects])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('OUT', OUT, os.path.getsize(OUT))
