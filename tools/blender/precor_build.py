# Generado a partir de las funciones base de pecho_build.py
# Press de pecho en máquina: dos versiones (fotos de Diego).
#   lfc_* : Life Fitness Pro2 — torre en "∩" a la derecha del usuario (esquina de arriba-afuera redondeada, placa negra sin imágenes),
#           base al piso, columna del respaldo, palancas que pivotean ABAJO al frente (eje con leva al centro), color titanio.
#   nvc_* : Nautilus Nitro vertical — torre blanca recta a la derecha, columna trasera alta, viga sobre el usuario con el eje de las
#           palancas ARRIBA; las palancas cuelgan hasta las empuñaduras. Marco blanco, cojines y pila negros.
# Coordenadas three: x a lo ancho (derecha del usuario = -x), y arriba, z al frente (el usuario ve a +z). Origen en el piso bajo la cadera.
# Piezas (las dos máquinas):
#   *_marco    : todo lo fijo (torre, base, columnas, eje/viga, cable estático).
#   *_asiento  : cojín + poste al piso (origen al centro del cojín; el asiento está a .48 m).
#   *_respaldo : cojín del respaldo + soporte hacia atrás (origen al centro del cojín, sin inclinar; el visor lo inclina).
#   *_palanca  : palanca DERECHA (en x = -XL), origen en el pivote; empuñadura hacia adentro (+x). El visor la refleja para la izquierda.
#                lfc: apunta hacia arriba (empuñadura en y = +R0).  nvc: cuelga (empuñadura en y = -R0).
#   lfc_leva   : leva al centro del eje de abajo (gira con las palancas).
#   *_placa    : una placa de la pila (origen al centro).   *_tapa : placa de arriba con ojo del cable (origen en su base).
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/precor.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (y arriba) -> blender (z arriba)
PRE = Matrix.Identity(4)                                                # transformación extra (torre girada)
V = lambda x, y, z: Vector((x, y, z))
SEAT = .48                                    # altura del asiento (visor: ex.body.seat)
# --- Life Fitness ---
L_PY, L_PZ, L_XL, L_R0 = .30, .31, .36, .645   # pivote de las palancas y largo de palanca de referencia
L_TX, L_TZ, L_TOP = -.80, -.22, 1.95           # centro de la pila y altura de la torre
# --- Nautilus ---
N_PY, N_PZ, N_XL, N_R0 = 1.82, .08, .20, .89     # foto de Diego: palancas frente a los hombros, T a la altura del pecho
N_TX, N_TZ, N_TOP = -.78, -.18, 2.02

def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
TITAN = mat('marco_titanio', (.58, .555, .50), .38, .7)     # titanio/champaña de la Life Fitness
WHITE = mat('marco_blanco', (.80, .81, .81), .32, .15)      # blanco Nautilus
CHROME = mat('cromo', (.92, .93, .95), .1, 1.0)
BLACK = mat('negro', (.025, .026, .028), .5, .2)
UPH = mat('vinil_negro', (.018, .018, .02), .62, 0.0)
RUBBER = mat('hule', (.012, .012, .013), .8, 0.0)
PLATE = mat('placa', (.035, .036, .04), .42, .35)
GREY = mat('gris_oscuro', (.12, .125, .13), .45, .5)
LIGHT = mat('placa_clara', (.55, .56, .57), .5, .1)         # placa de instrucciones Nautilus (sin imágenes)
RED = mat('rojo_app', (.67, .045, .025), .4, .05)
CABLE = mat('cable', (.03, .03, .033), .5, .3)

def link(bm, part, material, smooth=True, M3=None):
    me = bpy.data.meshes.new(part); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(part, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(material); o.matrix_world = C @ PRE @ (M3 or Matrix.Identity(4))
    for p in me.polygons: p.use_smooth = smooth
    o.modifiers.new('wn', 'WEIGHTED_NORMAL'); o['part'] = part; return o

def rrect(a, b, r, n=4):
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
        if ang > math.pi - 1e-3: out.append(b); continue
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
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=3, affect='EDGES', profile=.5)
    bmesh.ops.translate(bm, vec=Vector(c), verts=bm.verts)
    return link(bm, part, m, smooth)

def wheel(part, c, R, t, axis=(0, 0, 1)):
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
    bm = bmesh.new(); a = [bm.verts.new((x - thick / 2, y, z)) for (z, y) in pts]; b = [bm.verts.new((x + thick / 2, y, z)) for (z, y) in pts]
    bm.faces.new(a); bm.faces.new(list(reversed(b))); n = len(pts)
    for k in range(n): bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, part, m, smooth=False)

def tube(part, m, pts, r, fil=.05, seg=20):
    """tubo redondo doblado (malla, con codos suaves)"""
    P = [Vector(p) for p in pts]; path = fillet_path(P, fil, 12) if len(P) > 2 and fil else P
    bm = bmesh.new(); rings = []; N = None
    for i, p in enumerate(path):
        if i == 0: T = path[1] - path[0]
        elif i == len(path) - 1: T = path[-1] - path[-2]
        else: T = path[i + 1] - path[i - 1]
        T.normalize()
        if N is None: N = T.cross(Vector((1, 0, 0)) if abs(T.x) < .9 else Vector((0, 1, 0))).normalized()
        N = (N - T * N.dot(T)).normalized(); Bn = T.cross(N).normalized()   # marco transportado: el anillo no se tuerce
        rings.append([bm.verts.new(p + (N * math.cos(2 * math.pi * k / seg) + Bn * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
    for A, Bb in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((A[k], A[(k + 1) % seg], Bb[(k + 1) % seg], Bb[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, part, m)

def torus(part, m, c, R, r, rot=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=(0, 0, 0))
    t = bpy.context.object; t.matrix_world = C @ PRE @ Matrix.Translation(c) @ (rot or Matrix.Identity(4)); t.data.materials.append(m); t['part'] = part


# =========================================================================================
# Rear delt / pec fly Precor Discovery (foto de Diego). Una sola máquina para pec fly, apertura posterior y apertura a una mano:
# el visor la arma alrededor del usuario y solo cambia dónde queda el agarre. Kit de piezas (coordenadas de la MÁQUINA:
# columna en x = z = 0, el asiento hacia +z, y arriba). Piezas que el visor estira van con largo 1 en su eje.
#   pr_col     : columna ovalada plata, de y = 0 a y = 1 (scale.y = altura)
#   pr_viga    : viga de arriba, de z = 0 a z = 1 (scale.z = distancia columna→pivotes)
#   pr_trav    : travesaño de los pivotes, de x = -.5 a .5 (scale.x = ancho)
#   pr_cabeza  : cabeza de un pivote (disco negro de ajuste, perno naranja, caja), origen en el pivote
#   pr_maza    : maza del brazo bajo la cabeza (gira con el brazo), origen en el pivote
#   pr_bh      : tubo horizontal del brazo, de x = 0 a x = 1   ·   pr_codo : codo de (0,0,0) hacia +x a (.1,-.1,0) hacia -y
#   pr_bv      : tubo vertical del brazo, de y = 0 a y = -1     ·   pr_puno : puño vertical negro (origen al centro) con tapas
#   pr_cojin   : cojín alto (origen al centro, alto .48: scale.y para otro alto) · pr_soporte : brazo del cojín a la columna, de z = 0 a z = 1
#   pr_asiento : asiento con charola, poste al piso y perno naranja (origen al centro del cojín; asiento a .48 m)
#   pr_pata    : pata de la base, de z = 0 a z = 1  ·  pr_pie : regatón de hule
#   pr_torre   : torre con base y tapa gris azulado, postes plata, vidrios y placa de instrucciones (origen en el piso, centro de la pila)
#   pr_placa / pr_tapa : placas detalladas (placas.py), 14 placas cada .036 desde y = .38; la tapa baja el perno a la placa 10
SILVER = mat('plata_precor', (.74, .75, .77), .28, .85)
BGREY = mat('gris_azulado', (.20, .23, .26), .5, .3)
ORANGE = mat('naranja_precor', (.95, .38, .03), .4, .05)
GLASS = mat('vidrio', (.75, .8, .85), .05, 0.0)
GLASS.blend_method = 'BLEND' if hasattr(GLASS, 'blend_method') else None
b = GLASS.node_tree.nodes['Principled BSDF']; b.inputs['Alpha'].default_value = .18
XD, YD, ZD = (1, 0, 0), (0, 1, 0), (0, 0, 1)

def oval(part, m, a, b2, ax_len, axis, rr):
    """tubo ovalado recto de largo 1 en 'axis'"""
    p0 = Vector((0, 0, 0)); p1 = Vector(axis)
    Bax = (0, 0, 1) if axis != (0, 0, 1) else (1, 0, 0)
    sweep(part, m, [p0, p1], a, b2, rr, Bax)

oval('pr_col', SILVER, .065, .045, 1, (0, 1, 0), .03)
rbox('pr_col', BGREY, (0, .5, .047), (.08, .5, .004), .002)                          # franja gris al frente de la columna
oval('pr_viga', SILVER, .05, .075, 1, (0, 0, 1), .025)
P = 'pr_trav'; sweep(P, SILVER, [(-.5, 0, 0), (.5, 0, 0)], .065, .085, .03, ZD)
for sx in (-1, 1): rbox(P, SILVER, (sx * .5, 0, 0), (.01, .13, .17), .004)
P = 'pr_cabeza'
cyl(P, SILVER, (0, .06, 0), (0, .13, 0), .055, 28)                                     # caja del pivote
cyl(P, BLACK, (0, .14, 0), (0, .18, 0), .13, 48)                                       # disco negro de ajuste
for k in range(12):
    a = 2 * math.pi * k / 12; cyl(P, GREY, (.1 * math.cos(a), .181, .1 * math.sin(a)), (.1 * math.cos(a), .184, .1 * math.sin(a)), .009, 10)
cyl(P, ORANGE, (0, .18, 0), (0, .23, 0), .026, 20)                                     # perilla naranja
cyl(P, SILVER, (0, .0, 0), (0, .06, 0), .03, 20)
P = 'pr_maza'
cyl(P, SILVER, (0, -.05, 0), (0, .03, 0), .045, 28); cyl(P, BLACK, (0, -.055, 0), (0, -.05, 0), .047, 28)
rbox(P, SILVER, (.06, -.02, 0), (.12, .06, .06), .02)
P = 'pr_bh'; cyl(P, SILVER, (0, 0, 0), (1, 0, 0), .025, 24)
P = 'pr_codo'; tube(P, SILVER, [(-.005, 0, 0), (.1, 0, 0), (.1, -.105, 0)], .025, .09, 24)
P = 'pr_bv'; cyl(P, SILVER, (0, 0, 0), (0, -1, 0), .025, 24)
P = 'pr_puno'
cyl(P, RUBBER, (0, -.09, 0), (0, .09, 0), .026, 28)
for y in (-.09, .09): cyl(P, BLACK, (0, y - .004, 0), (0, y + .004, 0), .03, 28)
cyl(P, SILVER, (0, -.094, 0), (0, -.11, 0), .028, 24); cyl(P, BLACK, (0, -.11, 0), (0, -.118, 0), .02, 20)
P = 'pr_cojin'
rbox(P, UPH, (0, 0, 0), (.27, .48, .09), .035); rbox(P, GREY, (0, 0, -.052), (.2, .4, .014), .004)
P = 'pr_soporte'; oval(P, SILVER, .04, .035, 1, (0, 0, 1), .015)
P = 'pr_asiento'
rbox(P, UPH, (0, 0, 0), (.38, .08, .33), .03); rbox(P, GREY, (0, -.048, 0), (.3, .016, .26), .004)
rbox(P, BLACK, (0, -.1, 0), (.12, .09, .14), .01)                                      # caja negra del ajuste
sweep(P, SILVER, [(0, -.14, 0), (0, -(SEAT - .04) + .05, 0)], .04, .04, .012, XD)
cyl(P, SILVER, (.06, -.2, 0), (.085, -.2, 0), .006, 12); cyl(P, ORANGE, (.085, -.2, 0), (.12, -.2, 0), .02, 24)
rbox(P, ORANGE, (-.08, -.09, .06), (.06, .02, .03), .006)                               # palanca naranja del asiento
P = 'pr_pata'; sweep(P, SILVER, [(0, 0, 0), (0, 0, 1)], .045, .035, .015, XD)
P = 'pr_pie'; rbox(P, RUBBER, (0, .02, 0), (.13, .04, .13), .012)
# --- torre ---
P = 'pr_torre'; tw, td, th = .52, .38, 1.62
rbox(P, BGREY, (0, .19, 0), (tw, .34, td), .03)                                         # base gris azulado
rbox(P, BGREY, (0, th - .07, 0), (tw, .18, td), .03)                                   # tapa
rbox(P, BLACK, (0, th - .08, td / 2 + .002), (tw - .12, .1, .004), .002)              # placa de instrucciones (sin imágenes)
for k in range(3): rbox(P, GREY, (.06, th - .06 - k * .022, td / 2 + .005), (.2, .006, .002), .001)
rbox(P, ORANGE, (-.16, th - .08, td / 2 + .005), (.04, .04, .002), .001)
for sx in (-1, 1):
    for fz in (-1, 1):
        sweep(P, SILVER, [(sx * tw / 2, .02, fz * (td / 2 - .04)), (sx * tw / 2, th, fz * (td / 2 - .04))], .035, .035, .015, XD)
for fz in (-1, 1): rbox(P, GLASS, (0, (th + .36) / 2 - .02, fz * (td / 2 - .02)), (tw - .08, th - .52, .008), .002)
for sx in (-1, 1): cyl(P, CHROME, (sx * .1, .36, 0), (sx * .1, th - .16, 0), .01, 16)
rbox(P, RUBBER, (0, .35, 0), (.3, .02, .2), .004)
wheel(P, (0, th - .2, 0), .05, .024, XD)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import placas
placas.build(rbox, cyl, lambda p, m, c: torus(p, m, c, .016, .004), dict(PLATE=PLATE, CHROME=CHROME, GREY=GREY, BLACK=BLACK, LIGHT=LIGHT, RED=ORANGE),
             'pr_placa', 'pr_tapa', .3, .032, .2, 1, 4 * .036 + .016, .1)

PARTS = ('pr_col', 'pr_viga', 'pr_trav', 'pr_cabeza', 'pr_maza', 'pr_bh', 'pr_codo', 'pr_bv', 'pr_puno', 'pr_cojin', 'pr_soporte',
         'pr_asiento', 'pr_pata', 'pr_pie', 'pr_torre', 'pr_placa', 'pr_tapa')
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
