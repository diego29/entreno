# Predicador de bíceps Life Fitness Pro2, plateado como el del gym de Diego (fotos dic 2026). Coordenadas three del visor:
# el usuario mira a +z, su derecha es -x. Codos en el eje PV (el visor recorre el cuerpo para que queden ahí; en la máquina
# real se sube o baja el asiento). Torre Life Fitness a la derecha del usuario (la pone el visor con lf_pila.glb, frente hacia +x).
# Frente como las fotos: cojín grande a 40° sobre un bastidor con placas laterales y chumaceras; yugo en "U" que gira en los dos
# lados del cojín, con la leva (bajo su cubierta) del lado de la torre y un cubo acojinado arriba del eje del otro lado; manerales
# con puños en "V" que cuelgan de un perno al fondo del yugo; poste central del piso a la altura del asiento (unido a la pata del frente con un travesaño bajo, no llega al cojín) y base en
# "L" con esquina redonda que sale de la torre. Asiento de silla en un carro sobre el poste central.
# Piezas:
#   prf_marco     : todo lo fijo (base, poste y pata, bastidor, placas, chumaceras, cojín, cubierta de la leva, poleas). Origen del visor.
#   prf_asiento   : asiento y su carro; origen al centro de la cara de arriba (el visor lo sube o baja con la cadera).
#   prf_yugo      : yugo con leva y cubo; origen en el eje, apunta a -y (el visor lo gira en x).
#   prf_manerales : manerales; origen en el perno del yugo, apuntan a -y hacia las manos (el visor los gira en x).
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/prf.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (y arriba) -> blender (z arriba)
V = lambda x, y, z: Vector((x, y, z))
def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
FRAME = mat('marco_titanio', (.60, .61, .62), .4, .7)     # plateado, como el de tu gym
LIGHT = mat('placa_clara', (.55, .56, .57), .5, .1)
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





def obox(part, m, c, s, R, r=.006, smooth=True):
    """caja redondeada con giro R (matriz 3x3 en coordenadas three)"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=4, affect='EDGES', profile=.5)
    return link(bm, part, m, smooth, M3=Matrix.Translation(Vector(c)) @ R.to_4x4())

XD = (1, 0, 0); YD = (0, 1, 0); ZD = (0, 0, 1)
PV = V(0, .85, .43)                      # eje del codo (el visor recorre el cuerpo para que los codos queden aquí)
TH = math.radians(40)                    # cojín de brazos a 40° (sube hacia el usuario)
NP = V(0, math.cos(TH), math.sin(TH))    # normal del cojín (arriba y al frente)
TU = V(0, math.sin(TH), -math.cos(TH))   # a lo largo del cojín, hacia el usuario
RP = Matrix.Rotation(TH, 3, 'X')         # local y -> NP, local z -> -TU
PS = PV - NP * .07                      # cara de arriba del cojín bajo el codo (brazo de ~6 cm de radio: el brazo descansa encima, no se hunde)
S0, S1, TP = -.05, .09, .11              # cojín: 5 cm más allá del codo hasta 9 cm hacia el hombro (no se mete en la axila); 11 cm de grueso
XY = .375                                # brazos del yugo (por fuera del cojín)
XB = .315                                # placas laterales del cojín con las chumaceras
XC = -.43                                # leva (lado derecho del usuario, junto a la torre)
RB, LH = .28, .22                        # perno de los manerales en el yugo y largo de los manerales
TX, TZ = -.60, .15                       # torre Life Fitness a la derecha del usuario (la pone el visor)
ZC, ZF, ZL, ZV = .32, .76, .33, .40     # poste central (entre las piernas), travesaño del frente (delante de las puntas de los pies), arranque de la pata bajo el bastidor y bajada de la pata (atrás de las manijas)
P = 'prf_marco'
# ---------- base: riel del lado de la torre con esquina redonda y travesaño del frente hasta el centro (como tu foto) ----------
sweep(P, FRAME, [(TX, .035, TZ + .2), (TX, .035, ZF), (.07, .035, ZF)], .045, .04, .01, YD, fil=[0, .16, 0])
rbox(P, BLACK, (.075, .035, ZF), (.012, .07, .08), .003)                        # tapón del extremo
for x, z in ((TX, ZF - .02), (-.15, ZF + .055), (TX + .06, TZ + .3)):
    rbox(P, FRAME, (x, .004, z), (.1, .008, .07), .002)                         # placas de anclaje al piso
# ---------- poste central (el asiento corre en él) y pata del frente en "A" con su travesaño bajo ----------
def under(z):
    """punto de la cara de abajo del bastidor del cojín a la profundidad z"""
    s = (z - (PS.z - NP.z * (TP + .03))) / TU.z
    return PS + TU * s - NP * (TP + .03)
UC = under(ZC); YR = .15                                   # YR: altura del travesaño bajo que une el poste con la pata
# pata del frente (como la marcó Diego): sale de abajo del bastidor casi horizontal hacia el frente, dobla 90° con esquina redonda y baja al travesaño del frente
FT = under(ZL) + NP * .012                                # arriba: metida en el bastidor (ya no flota)
FB = V(0, .04, ZV)                                           # pie, sobre el riel central del piso
LEG = fillet_path([FT, V(0, FT.y - .03, FB.z), FB], [0, .09, 0], 12)
sweep(P, FRAME, [(p.x, p.y, p.z) for p in LEG], .04, .045, .01, XD)
rbox(P, FRAME, (0, FT.y + .005, FT.z), (.1, .012, .09), .003)                     # placa donde la pata se atornilla al bastidor
ZR = next(p.z for p in LEG if p.y <= YR)                     # donde la pata pasa a la altura del travesaño bajo
sweep(P, FRAME, [(0, .03, ZC), (0, .60, ZC)], .04, .045, .01, XD)               # poste del asiento: del piso a la altura del asiento (como lo marcó Diego), no llega al cojín
rbox(P, BLACK, (0, .603, ZC), (.08, .01, .09), .003)                              # tapón de arriba
rbox(P, FRAME, (0, .004, ZC), (.12, .008, .12), .002)                             # placa de anclaje al piso
for k in range(9): cyl(P, BLACK, (-.042, .3 + k * .035, ZC), (-.046, .3 + k * .035, ZC), .006, 12)   # barrenos del asiento
sweep(P, FRAME, [(0, .03, ZC - .04), (0, .03, ZF)], .045, .04, .01, YD)         # riel central del piso: del pie del poste a la pata y al travesaño del frente (entre los pies)
# ---------- bastidor bajo el cojín y placas laterales con las chumaceras del eje ----------
c = PS + TU * ((S0 + S1) / 2) - NP * (TP + .015)
obox(P, FRAME, c, (.44, .03, S1 - S0 - .02), RP, .006)
for sd in (-1, 1):
    x = sd * XB
    A, Bf = PS + TU * (S0 + .01), PS + TU * (S0 + .01) - NP * (TP + .03)
    slab_zy(P, FRAME, [(PV.z + .06, PV.y + .03), (PV.z - .05, PV.y + .03), (A.z - .1, A.y - .06), (Bf.z - .02, Bf.y - .01), (Bf.z + .07, Bf.y + .02)], .012, x)
    cyl(P, GREY, (x + sd * .006, PV.y, PV.z), (x + sd * .014, PV.y, PV.z), .05, 4)          # chumacera de brida (cuadrada)
    cyl(P, BLACK, (x + sd * .014, PV.y, PV.z), (x + sd * .02, PV.y, PV.z), .032, 24)
    cyl(P, CHROME, (x, PV.y, PV.z), (x + sd * .07, PV.y, PV.z), .02, 20)                   # muñón del eje
# placa del rango con perno rojo (lado izquierdo) y cubierta de la leva (lado derecho, junto a la torre)
slab_zy(P, LIGHT, [(PV.z + .09, PV.y + .05), (PV.z - .05, PV.y + .07), (PV.z - .07, PV.y - .06), (PV.z + .06, PV.y - .08)], .008, XB + .008)
cyl(P, RED, (XB + .016, PV.y + .02, PV.z - .03), (XB + .04, PV.y + .02, PV.z - .03), .016, 20)
cyl(P, LIGHT, (XC - .035, PV.y, PV.z), (XC - .04, PV.y, PV.z), .17, 48)
tube_curve(P, LIGHT, [(XC - .03, PV.y + .16 * math.cos(a), PV.z + .16 * math.sin(a)) for a in [math.radians(t) for t in range(-60, 241, 10)]], .02, 0)
rbox(P, LIGHT, (XC - .043, PV.y - .02, PV.z), (.004, .05, .07), .002)                     # etiqueta
rbox(P, RED, (XC - .046, PV.y + .01, PV.z), (.002, .015, .05), .001)
sweep(P, FRAME, [(XC - .04, PV.y - .12, PV.z), (XC - .04, .07, PV.z), (TX + .03, .07, PV.z)], .025, .03, .008, ZD, fil=.04)   # soporte de la cubierta al riel
# ---------- cojín de brazos (grande, negro, orillas muy redondas) ----------
c = PS + TU * ((S0 + S1) / 2) - NP * (TP / 2)
obox(P, UPH, c, (.62, TP, S1 - S0), RP, .045)
obox(P, GREY, c - NP * (TP / 2 + .004), (.54, .01, S1 - S0 - .05), RP, .003)
# ---------- cojín de pecho vertical: con el de brazos forma una "V" invertida (el pecho se recarga aquí) ----------
TOP = PS + TU * S1                                         # orilla de arriba del cojín de brazos (lado del usuario)
ZP, HP, TPC, WP = TOP.z - .075, .20, .07, .40              # cara del pecho, alto (no baja hasta los muslos), grueso y ancho
YP = TOP.y - .005                                          # arriba: se junta con la orilla del cojín de brazos
rbox(P, UPH, (0, YP - HP / 2, ZP + TPC / 2), (WP, HP, TPC), .03)
rbox(P, GREY, (0, YP - HP / 2, ZP + TPC + .006), (WP - .05, HP - .04, .012), .003)    # tabla del respaldo
YK = FT.y - .01; ZK = FT.z + .01
sweep(P, FRAME, [(0, YK, ZP + TPC + .01), (0, YK, ZK)], .05, .03, .006, YD)        # escuadra: del respaldo del cojín de pecho a la pata
# ---------- poleas del cable: pie de la torre, bajo la leva y esquina ----------
BX = TX - .09
wheel(P, (BX, .1, TZ), .04, .02, ZD)
for sd in (-1, 1): rbox(P, FRAME, (BX, .07, TZ + sd * .022), (.07, .07, .008), .003)
wheel(P, (XC, .1, TZ), .04, .02, YD); rbox(P, FRAME, (XC - .04, .05, TZ), (.16, .03, .09), .004)
wheel(P, (XC, .1, PV.z), .04, .02, XD)
for sd in (-1, 1): rbox(P, FRAME, (XC + sd * .022, .07, PV.z), (.008, .07, .07), .003)
# ---------- asiento de silla (ancho atrás, angosto al frente) con su carro en el poste ----------
P = 'prf_asiento'
rbox(P, UPH, (0, -.04, -.06), (.38, .075, .22), .034)
rbox(P, UPH, (0, -.037, .04), (.2, .07, .12), .03)                           # punta del asiento corta: los muslos bajan hacia las rodillas
rbox(P, GREY, (0, -.082, 0), (.24, .012, .3), .004)
sweep(P, FRAME, [(0, -.1, -.02), (0, -.1, ZC - .06)], .03, .025, .008, XD)
rbox(P, FRAME, (0, -.13, ZC), (.11, .17, .11), .008)
cyl(P, RED, (0, -.1, ZC + .055), (0, -.1, ZC + .09), .016, 20)
# ---------- yugo en "U": origen en el eje, apunta a -y (el visor lo gira en x). Lleva la leva (derecha) y el cubo acojinado (izquierda) ----------
P = 'prf_yugo'
sweep(P, FRAME, [(-XY, .04, 0), (-XY, -.1, 0), (-.09, -RB + .04, 0), (.09, -RB + .04, 0), (XY, -.1, 0), (XY, .1, 0)], .03, .035, .009, ZD, fil=[0, .06, .05, .05, .06, 0])
for sd in (-1, 1):
    rbox(P, FRAME, (sd * .035, -RB + .01, 0), (.01, .09, .07), .003)            # orejas del perno de los manerales
    cyl(P, GREY, (sd * XY, 0, 0), (sd * (XY - .025), 0, 0), .04, 24)             # mazas en el eje
cyl(P, CHROME, (-.05, -RB, 0), (.05, -RB, 0), .012, 16)
rbox(P, UPH, (XY + .05, .16, 0), (.15, .13, .15), .03)                          # cubo acojinado arriba del eje (izquierda)
rbox(P, FRAME, (XY + .05, .09, 0), (.08, .012, .08), .003)
sweep(P, FRAME, [(-XY, 0, 0), (XC, 0, 0)], .02, .03, .006, YD)
cyl(P, GREY, (XC - .012, 0, 0), (XC + .012, 0, 0), .125, 48)                    # leva
cyl(P, BLACK, (XC - .008, 0, 0), (XC + .008, 0, 0), .13, 48)
cyl(P, CHROME, (XC - .02, 0, 0), (XC + .02, 0, 0), .03, 24)
# ---------- manerales: origen en el perno del yugo, apuntan a -y hacia las manos (el visor los gira) ----------
P = 'prf_manerales'
cyl(P, GREY, (-.03, 0, 0), (.03, 0, 0), .02, 20)
for sd in (-1, 1):
    tube_curve(P, CHROME, [(sd * .025, 0, 0), (sd * .03, -.07, 0), (sd * .09, -LH + .03, 0), (sd * .11, -LH + .025, 0)], .013, .03)
    tube_curve(P, UPH, [(sd * .11, -LH + .025, 0), (sd * .25, -LH - .025, 0)], .019, 0)
    a = Vector((sd * .14, -.05, 0)).normalized()
    cyl(P, LIGHT, (sd * .25, -LH - .025, 0), (sd * .25 + a.x * .02, -LH - .025 + a.y * .02, 0), .021, 20)   # tapón plateado

PARTS = ('prf_marco', 'prf_asiento', 'prf_yugo', 'prf_manerales')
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
