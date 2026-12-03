# Remo T con apoyo de pecho (misma estructura del visor que Diego aprobó, ahora con tubos de verdad):
# marco en "A" con columna trasera del pivote al cojín, dos patas al frente con quiebre y zapatas, cuna amarilla,
# plataforma ranurada partida en dos con tope de talón, guarda negra y palanca con horquilla de soleras, agarre abierto
# (puños de espuma con tapas cromadas), agarre cerrado neutro, brida y cuerno cromado.
# Coordenadas three del visor (el usuario mira a +z). Piezas:
#   tbr_marco   : todo lo fijo (origen en el origen del visor).
#   tbr_palanca : palanca en reposo hacia +z (origen en el pivote P). Los discos los pone el visor.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix
OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/tbr.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
V = lambda x, y, z: Vector((x, y, z))
def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
FRAME = mat('marco_plata', (.42, .44, .47), .35, .8)       # mismo gris plata del visor (#a7abb1)
CHROME = mat('cromo', (.92, .93, .95), .1, 1.0)
BLACK = mat('negro', (.025, .026, .028), .5, .2)
UPH = mat('vinil_negro', (.018, .018, .02), .62, 0.0)
FOAM = mat('espuma', (.02, .02, .022), .9, 0.0)
RUBBER = mat('hule', (.012, .012, .013), .8, 0.0)
GREY = mat('gris_oscuro', (.12, .125, .13), .45, .5)
YEL = mat('amarillo', (.85, .6, .04), .5, .05)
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


def rboxM(part, m, M3, s, r=.006):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=3, affect='EDGES', profile=.5)
    return link(bm, part, m, M3=M3)
def sq(part, m, a, b, t, ax=None, fil=0.0, mid=None):
    """tubo cuadrado de lado t con esquinas redondeadas entre a y b (o por mid)"""
    pts = [V(*a)] + ([V(*mid)] if mid else []) + [V(*b)]
    d = pts[-1] - pts[0]
    if ax is None:
        ax = Vector((1, 0, 0)) if abs(d.normalized().x) < .9 else Vector((0, 0, 1))
        if mid: n = (pts[1] - pts[0]).cross(pts[2] - pts[1]); ax = n.normalized() if n.length > 1e-6 else ax
    ax = Vector(ax); ax = (ax - d.normalized() * ax.dot(d.normalized())).normalized()
    sweep(part, m, pts, t / 2, t / 2, t * .18, ax, fil=fil)
    # tapas negras en las puntas abiertas
def cap(part, c, d, t):
    d = Vector(d).normalized(); c = Vector(c)
    cyl(part, BLACK, c - d * .004, c + d * .006, t * .42, 4)

P0 = V(0, .16, -.74)                     # pivote (TBM.P)
PC, PT = V(0, 1.0, -.06), .75            # cojín (TBPAD)
YZ, H, HZ = 1.22, .3, 1.55               # horquilla y cuerno (TBM)
U = V(0, PC.y - .125, PC.z - .035)       # cabezal
Rp = Matrix.Rotation(-PT, 4, 'X')
P = 'tbr_marco'
# ---------- cojín, placa y cabezal ----------
rboxM(P, UPH, Matrix.Translation((0, PC.y - .01, PC.z + .03)) @ Rp, (.32, .09, .3), .03)
rboxM(P, GREY, Matrix.Translation((0, PC.y - .061, PC.z + .03)) @ Rp, (.26, .012, .24), .003)
rboxM(P, FRAME, Matrix.Translation((0, PC.y - .075, PC.z)) @ Rp, (.25, .028, .25), .006)
rboxM(P, FRAME, Matrix.Translation(tuple(U)) @ Rp, (.34, .1, .13), .012)
for sd in (-1, 1): rboxM(P, BLACK, Matrix.Translation((sd * .171, U.y, U.z)) @ Rp, (.004, .07, .1), .002)
# ---------- columna trasera ----------
cb = V(0, P0.y + .09, P0.z + .085); sq(P, FRAME, cb, U + V(0, -.02, -.03), .085)
# ---------- pivote: soleras, tapas amarillas, eje y caja ----------
for sd in (-1, 1):
    rbox(P, FRAME, (sd * .062, P0.y + .02, P0.z + .02), (.016, .2, .17), .004)
    cyl(P, YEL, (sd * .07, P0.y, P0.z), (sd * .084, P0.y, P0.z), .045, 28)
    cyl(P, CHROME, (sd * .084, P0.y, P0.z), (sd * .09, P0.y, P0.z), .018, 16)
rbox(P, FRAME, (0, P0.y + .12, P0.z + .03), (.15, .05, .2), .006)
# ---------- travesaño trasero en el piso y postes del pivote ----------
zb = P0.z - .02
sq(P, FRAME, (-.4, .035, zb), (.4, .035, zb), .075, (0, 0, 1))
for sd in (-1, 1):
    rbox(P, RUBBER, (sd * .4, .015, zb), (.1, .03, .13), .006); cap(P, (sd * .4375, .035, zb), (sd, 0, 0), .075)
    sq(P, FRAME, (sd * .062, .07, zb), (sd * .062, P0.y - .06, P0.z), .05, (1, 0, 0))
# ---------- patas delanteras con quiebre y zapatas ----------
def legAt(sd, z):
    t = (z - U.z) / (.74 - U.z); return V(sd * (.14 + .17 * t), U.y - .01 + (.12 - U.y) * t, z)
for sd in (-1, 1):
    a = V(sd * .14, U.y - .01, U.z + .03); kq = legAt(sd, .74); f = V(sd * .335, .045, .83)
    sq(P, FRAME, a, f, .09, mid=kq + V(0, .02, -.015), fil=.12)
    rbox(P, RUBBER, (f.x, .0175, f.z + .01), (.1, .035, .17), .008)
    rbox(P, FRAME, (f.x, .04, f.z + .01), (.11, .012, .15), .004)
# travesaño entre patas con cuna amarilla
c0, c1 = legAt(-1, .37), legAt(1, .37); sq(P, FRAME, c0, c1, .06, (0, 0, 1))
for sd in (-1, 1): rbox(P, YEL, (sd * .042, c0.y + .06, .37), (.016, .085, .05), .004)
rbox(P, YEL, (0, c0.y + .028, .37), (.1, .016, .05), .004)
rbox(P, RUBBER, (0, c0.y + .04, .37), (.068, .008, .046), .003)
# ---------- plataforma de pies: dos mitades ranuradas inclinadas con tope de talón ----------
FC, TILT = V(0, .2, -.55), .42
for sd in (-1, 1):
    Mp = Matrix.Translation((sd * .2, FC.y, FC.z)) @ Matrix.Rotation(TILT, 4, 'X')
    rboxM(P, FRAME, Mp, (.31, .022, .44), .005)
    for i in range(-3, 4):
        for c in (-1, 1):
            rboxM(P, BLACK, Mp @ Matrix.Translation((c * .07, .0115, i * .055 + (.027 if c > 0 else 0))), (.1, .003, .02), .002)
    rboxM(P, FRAME, Mp @ Matrix.Translation((0, .02, .22)), (.31, .05, .016), .004)
    rboxM(P, RUBBER, Mp @ Matrix.Translation((sd * .158, .0, 0)), (.008, .026, .44), .003)
    sq(P, FRAME, (sd * .2, .07, zb), (sd * .2, FC.y + .05, P0.z), .05, (1, 0, 0))
    sq(P, FRAME, (sd * .2, .05, FC.z + .14), (sd * .2, FC.y - .07, FC.z + .12), .05, (1, 0, 0))
    rbox(P, RUBBER, (sd * .2, .015, FC.z + .14), (.09, .03, .1), .006)
# guarda negra curva bajo la plataforma (cuarto de cilindro r .17, largo .72 en x)
bm = bmesh.new(); n = 16; R = .17; gz = P0.z + .03
ring = lambda x: [bm.verts.new((x, FC.y + R * math.cos(math.pi + .5 * math.pi * k / n), gz + R * math.sin(math.pi + .5 * math.pi * k / n))) for k in range(n + 1)]
A, B = ring(-.36), ring(.36)
for k in range(n): bm.faces.new((A[k], A[k + 1], B[k + 1], B[k]))
bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.004)
link(bm, P, RUBBER)

# ---------- palanca (origen en el pivote) ----------
L = 'tbr_palanca'
cyl(L, FRAME, (-.05, 0, 0), (.05, 0, 0), .05, 28)
sq(L, FRAME, (0, 0, .04), (0, 0, HZ - .16), .06, (1, 0, 0))
cyl(L, FRAME, (0, 0, HZ - .175), (0, 0, HZ - .155), .06, 32)          # brida
cyl(L, CHROME, (0, 0, HZ - .16), (0, 0, HZ + .16), .025, 28)          # cuerno
cyl(L, BLACK, (0, 0, HZ + .16), (0, 0, HZ + .172), .027, 28)
rbox(L, FRAME, (0, .005, YZ), (.1, .07, .16), .008)                    # abrazadera de la horquilla
for sd in (-1, 1):
    a, b = V(sd * .045, .02, YZ), V(sd * .2, H, YZ); d = b - a
    rboxM(L, FRAME, Matrix.Translation(tuple((a + b) / 2)) @ Matrix.Rotation(math.atan2(-d.x, d.y), 4, 'Z'), (.02, d.length + .04, .07), .005)
    cyl(L, CHROME, (sd * .17, H, YZ), (sd * .205, H, YZ), .03, 24)       # agarre abierto: puño de espuma con tapas cromadas
    cyl(L, FOAM, (sd * .205, H, YZ), (sd * .405, H, YZ), .025, 28)
    for k in range(5): cyl(L, BLACK, (sd * (.22 + k * .04), H, YZ), (sd * (.222 + k * .04), H, YZ), .0262, 28)
    cyl(L, CHROME, (sd * .405, H, YZ), (sd * .425, H, YZ), .03, 24)
    cyl(L, FOAM, (sd * .05, H * .55, YZ - .07), (sd * .05, H * .55, YZ + .07), .024, 28)   # agarre cerrado neutro
    cyl(L, CHROME, (sd * .05, H * .55, YZ + .07), (sd * .05, H * .55, YZ + .082), .027, 24)
    cyl(L, CHROME, (sd * .05, H * .55, YZ - .082), (sd * .05, H * .55, YZ - .07), .027, 24)
sq(L, FRAME, (0, .04, YZ), (0, H * .55, YZ), .04, (0, 0, 1))
sq(L, FRAME, (-.07, H * .55, YZ), (.07, H * .55, YZ), .036, (0, 0, 1))

for part in ('tbr_marco', 'tbr_palanca'):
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
