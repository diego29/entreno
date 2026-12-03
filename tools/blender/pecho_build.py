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

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/pecho.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (y arriba) -> blender (z arriba)
PRE = Matrix.Identity(4)                                                # transformación extra (torre girada)
V = lambda x, y, z: Vector((x, y, z))
SEAT = .48                                    # altura del asiento (visor: ex.body.seat)
# --- Life Fitness ---
L_PY, L_PZ, L_XL, L_R0 = .30, .31, .36, .645   # pivote de las palancas y largo de palanca de referencia
L_TX, L_TZ, L_TOP = -.80, -.22, 1.95           # centro de la pila y altura de la torre
# --- Nautilus ---
N_PY, N_PZ, N_XL, N_R0 = 1.80, .10, .36, .87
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

def stack_tower(P, FR, TX, TZ, TOP, curved, place_mat):
    """torre con pila. Se arma como la del jalón (marcos en el plano z-y, pila en z=.75) y se gira para que la pila quede en (TX, TZ),
       los marcos queden al frente y atrás (z = TZ ± .165) y el poste de afuera en x = TX - .2."""
    global PRE
    PRE = Matrix.Translation((TX + .75, 0, TZ)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y')   # local z -> -x (afuera), local x -> +z
    ZF, ZB, SX, TZl = .55, .95, .165, .75; XD = (1, 0, 0)
    T2 = .0375; yT = TOP - T2
    for sd in (-1, 1):
        x = sd * SX
        if curved:   # Life Fitness: "∩" con la esquina de afuera muy redondeada
            sweep(P, FR, [(x, .05, ZB), (x, yT, ZB), (x, yT, ZF), (x, .05, ZF)], T2, .025, .008, XD, fil=[0, .28, .03, 0])
            ri = .28 - T2 + .012; zi, yi = ZB - T2 + .008, yT - T2 + .008; za = ZF + T2 - .008; yb = TOP - .5
            corner = [Vector((0, yi, zi - ri)), Vector((0, yi, zi)), Vector((0, yi - ri, zi))]
            arc = [(1 - s) ** 2 * corner[0] + 2 * (1 - s) * s * corner[1] + s * s * corner[2] for s in [k / 12 for k in range(13)]]
            slab_zy(P, place_mat, [(za, yb), (za, yi)] + [(v.z, v.y) for v in arc] + [(zi, yb)], .012, x)
        else:        # Nautilus: marco recto con esquinas cerradas y tubo ovalado
            sweep(P, FR, [(x, .05, ZB), (x, yT, ZB), (x, yT, ZF), (x, .05, ZF)], T2 + .004, .028, .02, XD, fil=[0, .06, .06, 0])
            zi, za, yi, yb = ZB - T2 - .004, ZF + T2 + .004, yT - T2 - .004, TOP - .44
            slab_zy(P, place_mat, [(za, yb), (za, yi), (zi, yi), (zi, yb)], .01, x)
        for zz in (ZF, ZB): rbox(P, RUBBER, (x, .012, zz), (.06, .024, .09), .006)
    rbox(P, FR, (0, .12, TZl), (2 * SX, .14, ZB - ZF - .06), .01)                       # zócalo de la pila
    rbox(P, BLACK, (0, .195, TZl), (2 * SX - .06, .012, ZB - ZF - .09), .004)
    for dz in (-.09, .09): cyl(P, RUBBER, (dz, .2, TZl), (dz, .225, TZl), .026, 20)
    for dz in (-.09, .09): cyl(P, CHROME, (dz, .2, TZl), (dz, TOP - .09, TZl), .0115, 20)   # varillas guía
    rbox(P, FR, (0, TOP - .045, TZl), (2 * SX, .08, ZB - ZF + .075), .008)              # travesaño de arriba
    for sx in (-1, 1): rbox(P, FR, (sx * .03, TOP - .14, TZl - .05), (.01, .14, .14), .004)
    wheel(P, (0, TOP - .16, TZl - .05), .05, .024, XD)                                  # polea de arriba de la pila
    rbox(P, FR, (0, .02, TZl), (2 * SX + .1, .04, ZB - ZF + .14), .008)                 # placa de piso
    # guía negra del selector al frente de la pila (lado del asiento)
    rbox(P, BLACK, (0, .62, ZF + .045), (.05, .9, .01), .003)
    PRE = Matrix.Identity(4)

def plates(pre, PP, TP, FR):
    """placa y tapa de la pila (ya giradas como la torre)"""
    global PRE
    PRE = Matrix.Rotation(-math.pi / 2, 4, 'Y')
    rbox(PP, PLATE, (0, 0, 0), (.27, .03, .17), .005)
    for dx in (-.09, .09): cyl(PP, CHROME, (dx, .0152, 0), (dx, .0158, 0), .019, 20)
    rbox(PP, RED, (0, 0, -.0852), (.03, .011, .002), .001)
    cyl(PP, BLACK, (0, 0, -.087), (0, 0, -.084), .005, 10)
    rbox(TP, FR, (0, .02, 0), (.27, .04, .17), .006)
    for dx in (-.09, .09): cyl(TP, CHROME, (dx, .04, 0), (dx, .046, 0), .022, 20)
    cyl(TP, CHROME, (0, .04, 0), (0, .075, 0), .012, 16)
    torus(TP, CHROME, (0, .09, 0), .016, .004)
    rbox(TP, RED, (0, -.15, -.09), (.024, .022, .05), .004)
    cyl(TP, CHROME, (0, -.15, -.06), (0, -.15, .0), .005, 10)
    PRE = Matrix.Identity(4)

def seat_part(P, FR, red=True):
    rbox(P, UPH, (0, -.035 + .045, 0), (.40, .09, .38), .03)                   # cojín (origen al centro)
    rbox(P, GREY, (0, -.044, 0), (.32, .016, .30), .004)                       # charola
    sweep(P, FR, [(0, -.05, 0), (0, -(SEAT - .045) + .045, 0)], .04, .04, .01, (1, 0, 0))   # poste al riel
    rbox(P, GREY, (0, -.2, 0), (.1, .08, .1), .006)                            # collarín de ajuste
    cyl(P, CHROME, (.05, -.2, 0), (.075, -.2, 0), .006, 12)
    if red: cyl(P, RED, (.075, -.2, 0), (.105, -.2, 0), .018, 24)

def back_part(P, FR, h=.8, w=.36):
    rbox(P, UPH, (0, 0, 0), (w, h, .09), .03)
    rbox(P, GREY, (0, 0, -.052), (w - .06, h - .08, .014), .004)
    rbox(P, FR, (0, -.05, -.1), (.1, .3, .09), .01)                           # soporte hacia la columna

def grip(P, a, b, r=.022):
    a, b = Vector(a), Vector(b); d = (b - a).normalized()
    cyl(P, RUBBER, a, b, r, 28)
    cyl(P, BLACK, b, b + d * .014, r + .004, 28)

# =========================================================================================
# ============================ LIFE FITNESS (lfc_) ========================================
# =========================================================================================
P = 'lfc_marco'; XD, ZD = (1, 0, 0), (0, 0, 1)
stack_tower(P, TITAN, L_TX, L_TZ, L_TOP, True, BLACK)
# riel central al piso (de atrás del respaldo al eje de las palancas) y travesaño hacia la torre
sweep(P, TITAN, [(0, .04, -.52), (0, .04, L_PZ + .1)], .04, .045, .01, XD)
sweep(P, TITAN, [(L_TX + .2, .04, L_TZ), (0, .04, L_TZ)], .04, .045, .01, ZD)
sweep(P, TITAN, [(-.3, .035, -.52), (.3, .035, -.52)], .035, .04, .01, ZD)
for sx in (-1, 1): rbox(P, RUBBER, (sx * .31, .012, -.52), (.07, .024, .09), .006)
# base del frente: travesaño ancho con las dos torres del eje
sweep(P, TITAN, [(-L_XL - .1, .045, L_PZ), (L_XL + .1, .045, L_PZ)], .045, .05, .012, ZD)
for sx in (-1, 1):
    rbox(P, RUBBER, (sx * (L_XL + .08), .012, L_PZ), (.09, .024, .12), .006)
    x = sx * L_XL
    sweep(P, TITAN, [(x - sx * .055, .08, L_PZ), (x - sx * .055, L_PY + .03, L_PZ)], .04, .035, .01, ZD)   # oreja del eje (por dentro)
    cyl(P, GREY, (x - sx * .09, L_PY, L_PZ), (x - sx * .02, L_PY, L_PZ), .045, 28)                          # chumacera
cyl(P, CHROME, (-L_XL + .09, L_PY, L_PZ), (L_XL - .09, L_PY, L_PZ), .022, 24)                               # eje
# columna del respaldo (sale del riel, inclinada como el respaldo)
sweep(P, TITAN, [(0, .07, -.44), (0, .62, -.345), (0, .98, -.31)], .04, .04, .01, XD, fil=.08)
rbox(P, TITAN, (0, .07, -.44), (.13, .02, .13), .004)
# cable estático: de la leva baja al piso, corre hacia la torre por dentro del travesaño y sube a la pila
for a, b in (((0, L_PY - .09, L_PZ + .0), (0, .09, L_PZ)), ((0, .075, L_PZ), (0, .075, L_TZ)), ((0, .075, L_TZ), (L_TX + .05, .075, L_TZ))):
    cyl(P, CABLE, a, b, .0065, 10)
for c, ax in (((0, .075, L_PZ), XD), ((0, .075, L_TZ), (0, 1, 0)), ((L_TX + .05, .075, L_TZ), ZD)):
    wheel(P, c, .04, .022, ax)
cyl(P, CABLE, (L_TX + .05, .09, L_TZ), (L_TX, .2, L_TZ), .0065, 10)

# --- asiento, respaldo ---
seat_part('lfc_asiento', TITAN); back_part('lfc_respaldo', TITAN)
# --- palanca derecha (origen en el pivote, apunta arriba; empuñadura hacia +x) ---
P = 'lfc_palanca'; R = L_R0
cyl(P, TITAN, (-.04, 0, 0), (.05, 0, 0), .05, 28)                                  # maza del pivote
tube(P, TITAN, [(0, -.02, 0), (0, R * .5, -.13), (0, R * .9, -.06), (.06, R, 0)], .032, .09)
cyl(P, TITAN, (.03, R, 0), (.065, R, 0), .035, 24)                                  # casquillo de la empuñadura
grip(P, (.065, R, 0), (.19, R, 0), .023)
rbox(P, BLACK, (0, R * .5, -.13), (.072, .05, .02), .006)                           # tope de hule
# --- leva central (gira con el eje) ---
P = 'lfc_leva'
cyl(P, BLACK, (-.018, 0, 0), (.018, 0, 0), .09, 40); cyl(P, CHROME, (-.022, 0, 0), (.022, 0, 0), .03, 24)
rbox(P, BLACK, (0, -.07, .04), (.03, .06, .1), .006)
plates(None, 'lfc_placa', 'lfc_tapa', GREY)

# =========================================================================================
# ============================ NAUTILUS (nvc_) ============================================
# =========================================================================================
P = 'nvc_marco'
def slab_xy(part, m, pts, thick, z):
    """placa plana con contorno en el plano (x, y) y grosor en z"""
    bm = bmesh.new(); a = [bm.verts.new((x, y, z - thick / 2)) for (x, y) in pts]; b = [bm.verts.new((x, y, z + thick / 2)) for (x, y) in pts]
    bm.faces.new(a); bm.faces.new(list(reversed(b))); n = len(pts)
    for k in range(n): bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, part, m, smooth=False)

def nautilus_tower(P, TX, TZ, TOP):
    """torre Nautilus como la foto: marcos al frente y atrás con la esquina de arriba-afuera redondeada, pila DE FRENTE (placas anchas
       hacia el usuario), placa de instrucciones clara arriba, caja guarda abajo, varillas, polea y tapa negra."""
    XO, XI, ZF, ZB = TX - .215, TX + .215, TZ + .17, TZ - .17; T2 = .0375; yT = TOP - T2
    for z in (ZF, ZB):
        sweep(P, WHITE, [(XI, .05, z), (XI, yT, z), (XO, yT, z), (XO, .05, z)], T2, .03, .014, ZD, fil=[0, .04, .24, 0])
        for x in (XO, XI): rbox(P, RUBBER, (x, .012, z), (.09, .024, .07), .006)
    # largueros de los lados (arriba y abajo) que unen frente y atrás
    for x in (XO, XI):
        for y in (.09, TOP - .06): sweep(P, WHITE, [(x, y, ZB), (x, y, ZF)], .03, .03, .01, XD)
    # placa de instrucciones clara (sin imágenes) al frente, sigue la curva de arriba-afuera
    ri = .24 - T2 + .01; xi, yi = XO + T2 - .006, yT - T2 + .006; xa = XI - T2 + .006; yb = TOP - .52
    c3 = [Vector((xi + ri, yi, 0)), Vector((xi, yi, 0)), Vector((xi, yi - ri, 0))]
    arc = [(1 - s) ** 2 * c3[0] + 2 * (1 - s) * s * c3[1] + s * s * c3[2] for s in [k / 12 for k in range(13)]]
    slab_xy(P, LIGHT, [(xa, yb), (xa, yi)] + [(v.x, v.y) for v in arc] + [(xi, yb)], .008, ZF)
    rbox(P, BLACK, (TX + .02, TOP - .2, ZF + .006), (.2, .035, .003), .001)            # franja negra del logo
    rbox(P, RED, (TX - .09, TOP - .2, ZF + .007), (.035, .035, .003), .001)
    for k in range(4): rbox(P, GREY, (TX + .07, TOP - .29 - k * .035, ZF + .006), (.13, .008, .002), .001)   # renglones de texto
    rbox(P, BLACK, (TX, TOP + .012, TZ), (.48, .025, .40), .008)                       # tapa negra de arriba
    # piso de la torre, zócalo de la pila con topes de hule, varillas guía
    rbox(P, WHITE, (TX, .025, TZ), (.5, .05, .42), .01)
    rbox(P, BLACK, (TX, .11, TZ), (.32, .12, .2), .008)
    for dx in (-.09, .09):
        cyl(P, RUBBER, (TX + dx, .17, TZ), (TX + dx, .2, TZ), .028, 20)
        cyl(P, CHROME, (TX + dx, .17, TZ), (TX + dx, TOP - .09, TZ), .0115, 20)
        rbox(P, BLACK, (TX + dx, TOP - .1, TZ), (.05, .03, .05), .006)                  # bujes de arriba
    # caja guarda abajo, al frente de la pila (blanca, abierta arriba) como en la foto
    rbox(P, WHITE, (TX, .2, ZF - .03), (.4, .3, .012), .004)
    for sx in (-1, 1): rbox(P, WHITE, (TX + sx * .195, .2, TZ + .05), (.012, .3, .24), .004)
    rbox(P, BLACK, (TX, .2, ZF - .022), (.36, .26, .003), .001)
    # riel negro del perno selector (cuelga de la tapa) y polea de arriba
    for sx in (-1, 1): rbox(P, WHITE, (TX + .05, TOP - .16, TZ + sx * .03), (.14, .14, .01), .004)
    wheel(P, (TX + .05, TOP - .16, TZ), .05, .024, ZD)

def nautilus_plates(PP, TP):
    """placa ancha hacia el frente: etiqueta blanca con número a la derecha, ranura del selector, bujes; tapa con vástago y perno"""
    rbox(PP, PLATE, (0, 0, 0), (.28, .03, .17), .005)
    for dx in (-.09, .09):
        cyl(PP, CHROME, (dx, -.0158, 0), (dx, .0158, 0), .0135, 16)
        cyl(PP, GREY, (dx, .0152, 0), (dx, .0162, 0), .02, 20)
    rbox(PP, GREY, (0, 0, .07), (.03, .031, .06), .002)                                # ranura del selector (frente)
    cyl(PP, BLACK, (0, 0, .0852), (0, 0, .088), .006, 12)                              # agujero del perno
    rbox(PP, LIGHT, (.1, 0, .0858), (.05, .02, .002), .001)                            # etiqueta con el número
    for k, w in enumerate((.008, .014)): rbox(PP, BLACK, (.088 + k * .016, 0, .0872), (w, .011, .001), .0003)
    # tapa: placa gruesa, vástago selector que baja por el centro de la pila, ojo del cable y perno rojo
    rbox(TP, BLACK, (0, .025, 0), (.28, .05, .17), .006)
    rbox(TP, GREY, (0, .051, 0), (.2, .003, .1), .001)
    for dx in (-.09, .09): cyl(TP, CHROME, (dx, .0, 0), (dx, .056, 0), .014, 16)
    cyl(TP, CHROME, (0, .05, 0), (0, .085, 0), .012, 16)
    torus(TP, CHROME, (0, .1, 0), .016, .004)
    cyl(TP, CHROME, (0, 0, 0), (0, -.19, 0), .009, 12)                                  # vástago (baja hasta la placa 13 de 18)
    for k in range(4): rbox(TP, GREY, (0, -.03 - k * .042, 0), (.016, .006, .016), .001)  # barrenos del vástago
    cyl(TP, CHROME, (0, -.175, .03), (0, -.175, .1), .005, 10); rbox(TP, RED, (0, -.175, .115), (.03, .028, .03), .006)   # perno rojo
    cyl(TP, BLACK, (0, -.175, .13), (0, -.175, .16), .012, 16)

nautilus_tower(P, N_TX, N_TZ, N_TOP)
# base: riel central, travesaño trasero a la torre, pie del frente
sweep(P, WHITE, [(0, .04, -.55), (0, .04, .42)], .045, .045, .015, XD)
sweep(P, WHITE, [(N_TX + .2, .04, -.42), (.3, .04, -.42)], .045, .045, .015, ZD)
sweep(P, WHITE, [(-.32, .04, .42), (.32, .04, .42)], .045, .045, .015, ZD)
for sx in (-1, 1): rbox(P, RUBBER, (sx * .32, .012, .42), (.08, .024, .1), .006)
rbox(P, RUBBER, (.3, .012, -.42), (.08, .024, .1), .006)
# columna trasera alta (detrás del respaldo) que sube y se dobla al frente como viga sobre el usuario
CZ = -.33
sweep(P, WHITE, [(0, .08, -.40), (0, 1.0, CZ), (0, N_TOP - .02, CZ - .02), (0, N_TOP - .02, N_PZ + .1)], .05, .045, .015, XD, fil=[0, .3, .22, 0])
rbox(P, WHITE, (0, .07, -.40), (.15, .02, .15), .004)
# arco del lado de la torre: de la parte alta de la torre hacia la viga (como el tubo curvo de la foto)
tube(P, WHITE, [(N_TX + .215, N_TOP - .35, N_TZ + .12), (-.42, N_TOP - .1, -.05), (-.1, N_TOP - .02, N_PZ - .02)], .036, .25)
# travesaño del eje arriba con cuelgas a cada lado
sweep(P, WHITE, [(-N_XL - .02, N_TOP - .02, N_PZ), (N_XL + .02, N_TOP - .02, N_PZ)], .04, .045, .015, ZD)
for sx in (-1, 1):
    x = sx * N_XL
    rbox(P, WHITE, (x - sx * .06, (N_PY + N_TOP) / 2 - .01, N_PZ), (.02, N_TOP - N_PY + .08, .12), .006)   # placa que baja al eje
    cyl(P, BLACK, (x - sx * .08, N_PY, N_PZ), (x - sx * .045, N_PY, N_PZ), .05, 28)                       # tapa negra del eje
    cyl(P, CHROME, (x - sx * .045, N_PY, N_PZ), (x + sx * .0, N_PY, N_PZ), .02, 20)
# polea y cable de las palancas a la torre (estático)
cyl(P, CABLE, (0, N_PY + .02, N_PZ), (0, N_TOP - .05, N_PZ - .2), .0065, 10)
cyl(P, CABLE, (0, N_TOP - .05, N_PZ - .2), (N_TX + .05, N_TOP - .11, N_TZ), .0065, 10)
rbox(P, BLACK, (0, N_PY + .02, N_PZ), (.12, .12, .14), .02)                          # caja de la leva arriba
# columna corta del asiento y estribo para los pies (Nitro: barra para empezar empujando con el pie)
sweep(P, WHITE, [(-.22, .045, .3), (.22, .045, .3)], .02, .02, .008, ZD)
seat_part('nvc_asiento', WHITE, red=False)
cyl('nvc_asiento', BLACK, (.05, -.2, 0), (.08, -.2, 0), .02, 24)
back_part('nvc_respaldo', WHITE, h=.82, w=.33)
# --- palanca derecha (origen en el pivote, cuelga). Abajo remata en una "T de lado" (fotos de Diego):
#     · agarre ABIERTO: tubo horizontal hacia AFUERA (-x) a la altura del pivote menos R0 (la mano en x = -(XL + .10))
#     · agarre CERRADO: la palanca sigue derecha hacia abajo y es el agarre neutro vertical (mano en y = -(R0 + .10))
P = 'nvc_palanca'; R = N_R0
cyl(P, WHITE, (-.035, 0, 0), (.045, 0, 0), .056, 28)                                 # maza del eje
cyl(P, BLACK, (-.04, 0, 0), (-.036, 0, 0), .045, 28)
tube(P, WHITE, [(0, .03, 0), (0, -.16, .075), (0, -.42, .06), (0, -R + .04, 0), (0, -R - .03, 0)], .031, .12)   # brazo: sale al frente y baja recto
cyl(P, WHITE, (0, -R - .03, 0), (0, -R - .045, 0), .036, 24)                           # casquillo arriba del agarre vertical
grip(P, (0, -R - .045, 0), (0, -R - .2, 0), .023)                                      # agarre cerrado (neutro)
cyl(P, WHITE, (0, -R, 0), (-.05, -R, 0), .029, 24)                                     # brazo de la T hacia afuera
cyl(P, WHITE, (-.05, -R, 0), (-.06, -R, 0), .034, 24)
grip(P, (-.06, -R, 0), (-.175, -R, 0), .023)                                          # agarre abierto (horizontal)
cyl(P, WHITE, (-.02, -R + .02, 0), (0, -R + .045, 0), .02, 16)                         # cartabón de la T
nautilus_plates('nvc_placa', 'nvc_tapa')

# ---------- unir y exportar ----------
PARTS = ('lfc_marco', 'lfc_asiento', 'lfc_respaldo', 'lfc_palanca', 'lfc_leva', 'lfc_placa', 'lfc_tapa',
         'nvc_marco', 'nvc_asiento', 'nvc_respaldo', 'nvc_palanca', 'nvc_placa', 'nvc_tapa')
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
