# Predicador de bíceps TKO Achieve (fotos y video de Diego, dic 2026). Coordenadas three del visor: el usuario mira a +z,
# su derecha es -x. Codos en el eje PV (el visor recorre el cuerpo para que queden ahí; en la máquina real se sube o baja el asiento).
# Como la foto: torre TKO a la IZQUIERDA del usuario con el frente (ranura del selector) hacia el asiento; columnas grises en las
# esquinas, protectores de acrílico (claro y ámbar al frente, ámbar atrás con el logo TKO) y tapa negra en "D" con su placa blanca
# (sin imágenes). Cojín de brazos grande a 40°; un solo brazo del lado de la torre que gira en el eje con la leva por fuera
# (cable a la polea del pie de la torre) y el contrapeso negro arriba del eje; el brazo es telescópico ("auto adjust": el tramo
# de abajo se recorre al largo del antebrazo) y abajo tiene la barra que cruza por delante de las manos con dos vástagos y
# estribos con puño giratorio. Asiento de silla gris en su poste, base en "T" con pies redondos.
# Piezas:
#   tko_marco  : todo lo fijo (base, poste del cojín, bastidor, cojín, chumacera, polea, torre completa). Origen del visor.
#   tko_asiento: asiento y su poste; origen al centro de la cara de arriba (el visor lo sube o baja con la cadera).
#   tko_brazo  : maza, leva, contrapeso y tubo de arriba; origen en el eje, apunta a -y (el visor lo gira en x).
#   tko_mango  : tubo de abajo, barra, vástagos, estribos y puños; origen en el eje de los puños (x=0), el tubo sube hacia +y
#                al eje (el visor lo pone a la distancia de las manos y lo gira igual que el brazo).
# La pila (placas que suben) la pone el visor con lf_pila.glb dentro de la torre, frente hacia el usuario.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/tko.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (y arriba) -> blender (z arriba)
V = lambda x, y, z: Vector((x, y, z))
def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
FRAME = mat('marco_titanio', (.62, .63, .64), .38, .7)     # gris plata de la TKO
LIGHT = mat('placa_clara', (.70, .71, .72), .45, .3)       # columnas y costados de la torre (gris claro)
CHROME = mat('cromo', (.92, .93, .95), .1, 1.0)
BLACK = mat('negro', (.025, .026, .028), .5, .2)
CAP = mat('tapa_negra', (.03, .032, .036), .35, .1)        # tapa de la torre (plástico negro brillante)
UPH = mat('vinil_negro', (.018, .018, .02), .55, 0.0)
SEATM = mat('vinil_gris', (.09, .093, .1), .6, 0.0)       # asiento gris oscuro de la foto
RUBBER = mat('hule', (.012, .012, .013), .8, 0.0)
GREY = mat('gris_oscuro', (.12, .125, .13), .45, .5)
WHITE = mat('placa_blanca', (.86, .86, .85), .5, 0.0)
ORANGE = mat('etiqueta_naranja', (.9, .38, .05), .5, 0.0)
AMBER = mat('acrilico_ambar', (.85, .55, .12), .15, 0.0)   # el visor lo hace translúcido
CLEAR = mat('acrilico_claro', (.72, .74, .68), .15, 0.0)   # el visor lo hace translúcido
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





def obox(part, m, c, s, R, r=.006, smooth=True):
    """caja redondeada con giro R (matriz 3x3 en coordenadas three)"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=4, affect='EDGES', profile=.5)
    return link(bm, part, m, smooth, M3=Matrix.Translation(Vector(c)) @ R.to_4x4())


XD = (1, 0, 0); YD = (0, 1, 0); ZD = (0, 0, 1)
def prism(part, m, pts, y0, y1, bev=0.0, seg=3):
    """sólido con contorno pts [(x, z), ...] (antihorario visto desde arriba) entre las alturas y0 y y1; bev = orillas redondeadas"""
    bm = bmesh.new(); a = [bm.verts.new((x, y0, z)) for (x, z) in pts]; b = [bm.verts.new((x, y1, z)) for (x, z) in pts]
    bm.faces.new(a); bm.faces.new(list(reversed(b))); n = len(pts)
    for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev:
        ed = [e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6]
        bmesh.ops.bevel(bm, geom=ed, offset=bev, segments=seg, affect='EDGES', profile=.5)
    return link(bm, part, m, smooth=True)

def rpoly(cx, cz, a, b, r, n=5):
    """contorno de rectángulo redondeado en (x, z): centro, medio ancho en x, medio ancho en z, radio"""
    return [(cx + u, cz + v) for (u, v) in rrect(a, b, r, n)]

def arc_shell(part, m, cx, cz, R, a0, a1, t, y0, y1, n=16):
    """panel curvo: arco de radio R con centro (cx, cz) entre los ángulos a0..a1 (radianes, desde +x hacia +z), grueso t"""
    A = [a0 + (a1 - a0) * k / n for k in range(n + 1)]
    pts = [(cx + R * math.cos(a), cz + R * math.sin(a)) for a in A] + [(cx + (R - t) * math.cos(a), cz + (R - t) * math.sin(a)) for a in reversed(A)]
    return prism(part, m, pts, y0, y1)

PV = V(0, .86, .40)                      # eje del codo
TH = math.radians(40)                    # cojín de brazos a 40°
NP = V(0, math.cos(TH), math.sin(TH))    # normal del cojín
TU = V(0, math.sin(TH), -math.cos(TH))   # a lo largo del cojín, hacia el usuario
RP = Matrix.Rotation(TH, 3, 'X')
PS = PV - NP * .08                       # cara de arriba del cojín bajo el codo
S0, S1, TP, WP = -.06, .12, .13, .66     # cojín: 6 cm más allá del codo, 12 cm hacia el hombro, 13 de grueso, 66 de ancho
XA = .40                                 # brazo móvil (lado de la torre, izquierda del usuario)
XL = .47                                 # leva
TX, TZ, DX, DZ, H = .80, .18, .18, .25, 1.22   # torre: centro, medio fondo (x), medio ancho (z), alto hasta la tapa
XF = TX - DX                             # frente de la torre (mira al asiento)
GX = .175                                # puños (centro) a cada lado
P = 'tko_marco'
# ---------- base en "T": riel al centro (del asiento al frente) y travesaño a la torre, pies redondos ----------
ZB0, ZB1 = -.30, .80
sweep(P, FRAME, [(0, .04, ZB0), (0, .04, ZB1)], .045, .035, .01, XD)
sweep(P, FRAME, [(.04, .04, 0), (XF + .01, .04, 0)], .04, .035, .01, ZD)
for z in (ZB0 + .02, ZB1 - .02):
    cyl(P, GREY, (0, .0, z), (0, .028, z), .055, 28); cyl(P, RUBBER, (0, -.001, z), (0, .006, z), .06, 28)
# ---------- poste del asiento (fijo, el del asiento corre adentro) y poste del cojín (entre las piernas) ----------
sweep(P, FRAME, [(0, .06, 0), (0, .36, 0)], .04, .038, .008, XD)
rbox(P, BLACK, (0, .363, 0), (.088, .008, .084), .003)
cyl(P, RED, (.04, .30, 0), (.075, .30, 0), .014, 18)                              # perno del asiento
def under(s):
    """punto de la cara de abajo del bastidor del cojín a la distancia s (a lo largo del cojín)"""
    return PS + TU * s - NP * (TP + .03)
UM = under((S0 + S1) / 2)
sweep(P, FRAME, [(0, .06, .30), (0, UM.y + .02, UM.z)], .045, .04, .01, XD)
rbox(P, FRAME, (0, .045, .30), (.1, .03, .12), .006)
# ---------- bastidor bajo el cojín, travesaño a la chumacera y placa del eje (lado de la torre) ----------
obox(P, FRAME, PS + TU * ((S0 + S1) / 2) - NP * (TP + .015), (.46, .03, S1 - S0 - .02), RP, .006)
sweep(P, FRAME, [(0, UM.y + .015, UM.z), (.345, UM.y + .015, UM.z)], .025, .025, .006, ZD)
A1, A2 = under(S0 + .01), under(S1 - .02)
slab_zy(P, FRAME, [(PV.z + .055, PV.y + .045), (PV.z - .06, PV.y + .05), (A2.z, A2.y + .02), (A1.z + .02, A1.y - .03), (A1.z + .08, A1.y)], .014, .345)
cyl(P, GREY, (.335, PV.y, PV.z), (.37, PV.y, PV.z), .05, 28)                     # chumacera
cyl(P, CHROME, (.30, PV.y, PV.z), (XL + .03, PV.y, PV.z), .018, 20)               # eje
cyl(P, GREY, (XL + .03, PV.y, PV.z), (XL + .045, PV.y, PV.z), .03, 20)            # tuerca del eje
# ---------- cojín de brazos (grande, negro, orillas muy redondas) ----------
c = PS + TU * ((S0 + S1) / 2) - NP * (TP / 2)
obox(P, UPH, c, (WP, TP, S1 - S0), RP, .05)
obox(P, GREY, c - NP * (TP / 2 + .004), (WP - .08, .01, S1 - S0 - .05), RP, .003)
# ---------- polea del cable al pie de la torre (la leva baja el cable aquí y entra a la torre) ----------
WY = .25
wheel(P, (XL + .04, WY, PV.z), .04, .02, ZD)
for sd in (-1, 1): rbox(P, FRAME, (XL + .05, WY, PV.z + sd * .021), (.09, .07, .006), .002)
sweep(P, FRAME, [(XL + .09, WY, PV.z), (XF + .005, WY, PV.z)], .02, .02, .005, ZD)
cyl(P, BLACK, (XL, PV.y - .15, PV.z), (XL, WY, PV.z), .0045, 8)                   # cable: de la leva a la polea
cyl(P, BLACK, (XL + .04, WY - .04, PV.z), (XF + .01, WY - .04, PV.z), .0045, 8)    # y a la torre
# ---------- torre TKO: columnas grises, costados, acrílico claro y ámbar al frente (ranura del selector), ámbar atrás ----------
for sx in (-1, 1):
    for sz in (-1, 1):
        prism(P, LIGHT, rpoly(TX + sx * (DX - .035), TZ + sz * (DZ - .04), .035, .04, .015), .0, H, .006)
    for sz in (-1, 1): rbox(P, RUBBER, (TX + sx * (DX - .035), .004, TZ + sz * (DZ - .04)), (.09, .008, .1), .002)
for sz in (-1, 1):                                                                 # costados (lámina gris)
    prism(P, LIGHT, rpoly(TX, TZ + sz * (DZ - .008), DX - .06, .007, .003, 2), .03, H)
SG, RF = .45, .03                                                                  # media cuerda del arco y flecha (abombado)
RA = ((DZ - .07) ** 2 + RF ** 2) / (2 * RF)
hz = math.asin((DZ - .07) / RA); hs = math.asin(.032 / RA)
arc_shell(P, CLEAR, XF + .035 + RA - RF, TZ, RA, math.pi + hz, math.pi + hs, .006, .05, H - .01)        # frente: claro (lado de atrás)
arc_shell(P, AMBER, XF + .035 + RA - RF, TZ, RA, math.pi - hs, math.pi - hz, .006, .05, H - .01)        # frente: ámbar (lado del cojín)
arc_shell(P, AMBER, TX + DX - .035 - RA + RF, TZ, RA, -hz, hz, .006, .05, H - .01)                       # atrás: ámbar con el logo
for sz in (-1, 1): rbox(P, BLACK, (XF + .03, (H + .05) / 2, TZ + sz * .035), (.012, H - .06, .008), .002)   # guías de la ranura
# logo TKO (letras negras) en el acrílico de atrás
cu = bpy.data.curves.new('tko_logo', 'FONT'); cu.body = 'TKO'; cu.size = .16; cu.extrude = .003; cu.align_x = 'CENTER'; cu.shear = .25
lo = bpy.data.objects.new('tko_logo', cu); bpy.context.scene.collection.objects.link(lo); cu.materials.append(BLACK); lo['part'] = P
XB = TX + DX - .035 + RF - .003                                                    # cara de afuera del acrílico (se lee desde atrás)
bpy.context.view_layer.update(); bb = [Vector(c) for c in lo.bound_box]; cxl = (min(v.x for v in bb) + max(v.x for v in bb)) / 2; cyl_ = (min(v.y for v in bb) + max(v.y for v in bb)) / 2
lo.matrix_world = Matrix(((0, 0, 1, XB), (1, 0, 0, -TZ), (0, 1, 0, .45), (0, 0, 0, 1))) @ Matrix.Translation((-cxl, -cyl_, 0))   # centrado en el acrílico
# zócalo de la pila, guías, polea de arriba y perilla de las 5 lb
rbox(P, BLACK, (TX, .075, TZ), (DX * 2 - .1, .09, DZ * 2 - .12), .006)
for sz in (-1, 1): cyl(P, CHROME, (TX, .12, TZ + sz * .09), (TX, H - .03, TZ + sz * .09), .011, 16)
rbox(P, GREY, (TX, H - .04, TZ), (.24, .03, .3), .004)
wheel(P, (TX, H - .09, TZ), .045, .02, ZD)
cyl(P, CHROME, (XF + .01, H - .07, TZ), (XF - .025, H - .07, TZ), .02, 20)
rbox(P, BLACK, (XF + .02, H - .07, TZ - .045), (.004, .03, .03), .002)
# ---------- tapa negra en "D" con la placa blanca al frente ----------
cap = rpoly(TX + .005, TZ, DX + .025, DZ + .03, .09, 6)
cap = [(x - .03 * max(0, 1 - ((z - TZ) / (DZ + .03)) ** 2) if x < TX else x, z) for (x, z) in cap]   # frente abombado
prism(P, CAP, cap, H, H + .15, .035, 4)
rbox(P, WHITE, (XF - .052, H + .075, TZ + .03), (.004, .1, .26), .03)
rbox(P, ORANGE, (XF - .055, H + .045, TZ + .11), (.003, .02, .07), .004)
# ---------- asiento de silla gris (ancho atrás, angosto al frente) con su poste ----------
P = 'tko_asiento'
sp = [(-.19, -.15), (.19, -.15), (.2, -.07), (.09, .05), (.08, .16), (-.08, .16), (-.09, .05), (-.2, -.07)]
pts = fillet_path([Vector((x, 0, z)) for (x, z) in sp + sp[:2]], .05, 6)[1:-1]
prism(P, SEATM, [(p.x, p.z) for p in pts], -.075, 0, .028, 4)
prism(P, GREY, [(p.x * .85, p.z * .85) for p in pts], -.09, -.075)
sweep(P, FRAME, [(0, -.09, 0), (0, -.55, 0)], .032, .03, .006, XD)
rbox(P, FRAME, (0, -.11, 0), (.12, .03, .12), .004)
# ---------- brazo móvil: maza, leva por fuera, contrapeso arriba y tubo de arriba (origen en el eje, apunta a -y) ----------
P = 'tko_brazo'
cyl(P, FRAME, (XA - .035, 0, 0), (XA + .035, 0, 0), .05, 28)
ZT = -.10                                                                          # el brazo corre 10 cm por el lado del dorso de las manos
tube_curve(P, FRAME, [(XA, 0, 0), (XA, -.07, ZT), (XA, -.255, ZT)], .024, .05)
cyl(P, FRAME, (XA, -.245, ZT), (XA, -.285, ZT), .029, 24)                        # collarín del telescopio
cyl(P, CHROME, (XA + .028, -.265, ZT), (XA + .045, -.265, ZT), .008, 12)          # tornillo del collarín
rbox(P, ORANGE, (XA, -.16, ZT + .024), (.026, .05, .003), .002)                        # etiqueta naranja
cyl(P, FRAME, (XL - .011, 0, 0), (XL + .011, 0, 0), .15, 56)                      # leva
cyl(P, BLACK, (XL - .006, 0, 0), (XL + .006, 0, 0), .154, 56)
cyl(P, GREY, (XL - .02, 0, 0), (XL + .02, 0, 0), .04, 28)
sweep(P, FRAME, [(XA, 0, 0), (XA, .08, -.02), (XA, .15, -.03)], .02, .03, .006, XD, fil=.04)   # brazo del contrapeso
cyl(P, BLACK, (XA - .025, .17, -.03), (XA + .055, .17, -.03), .06, 36)           # contrapeso (por fuera de la placa del eje)
cyl(P, CHROME, (XA + .055, .17, -.03), (XA + .057, .17, -.03), .016, 16)
# ---------- tramo de abajo: tubo, barra que cruza, vástagos, estribos y puños (origen en el eje de los puños) ----------
P = 'tko_mango'
# La barra cruza del lado del dorso de las manos (abajo al empezar, al frente al terminar: no llega a la cara) y los estribos
# rodean el puño por ese lado; cada estribo gira en su vástago.
ZT = -.10
tube_curve(P, FRAME, [(XA, .14, ZT), (XA, 0, ZT), (-GX - .04, 0, ZT)], .019, .05)
cyl(P, GREY, (-GX - .04, 0, ZT), (-GX - .055, 0, ZT), .021, 20)                   # tapón
for sd in (-1, 1):
    x = sd * GX
    cyl(P, FRAME, (x, 0, ZT), (x, 0, -.066), .013, 16)                           # vástago (el estribo gira en él)
    cyl(P, GREY, (x, 0, -.062), (x, 0, -.075), .017, 16)
    sweep(P, FRAME, [(x - .078, 0, .012), (x - .078, 0, -.035), (x, 0, -.062), (x + .078, 0, -.035), (x + .078, 0, .012)], .006, .014, .002, YD, fil=[0, .03, .05, .03, 0])
    for e in (-1, 1): cyl(P, CHROME, (x + e * .066, 0, 0), (x + e * .084, 0, 0), .02, 20)   # tapas del puño
    cyl(P, RUBBER, (x - .066, 0, 0), (x + .066, 0, 0), .016, 24)                  # puño

PARTS = ('tko_marco', 'tko_asiento', 'tko_brazo', 'tko_mango')
for part in PARTS:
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
