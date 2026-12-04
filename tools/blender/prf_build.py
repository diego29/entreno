# Predicador de bíceps Life Fitness Pro2 (fotos de Diego, dic 2026). Coordenadas three del visor: el usuario mira a +z, su derecha es -x.
# Codos en el eje PV (el visor recorre el cuerpo para que queden ahí; en la máquina real se sube o baja el asiento).
# Torre Life Fitness a la derecha del usuario, junto al asiento (la pone el visor con lf_pila.glb, frente hacia +x).
# Cojín de brazos inclinado a 40° con el cojín de pecho arriba entre los brazos (la caja de la foto), columna del frente que baja al travesaño,
# poste del eje del lado izquierdo con la leva por fuera, palanca de un solo lado y barra con dos puños; cable por el piso a la torre.
# Piezas:
#   prf_marco   : todo lo fijo (base, funda del asiento, columna, viga y cojín de brazos, poste y caja del eje, poleas). Origen del visor.
#   prf_asiento : cojín y poste del asiento; origen al centro de la cara de arriba (el visor lo pone bajo la cadera).
#   prf_palanca : palanca; origen en el eje, apunta a -y (el visor la gira en x).
#   prf_barra   : carro y barra de agarre; origen en la palanca a la altura de las manos, la barra va hacia -x.
#   prf_leva    : leva con origen en el eje, por fuera del poste.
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
FRAME = mat('champana', (.50, .46, .38), .45, .35)          # champaña Life Fitness (foto de Diego)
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
PS = PV - NP * .045                      # cara de arriba del cojín bajo el codo (brazo de 4.5 cm de radio)
S0, S1, TP = -.045, .10, .085            # cojín: desde 4.5 cm más allá del codo hasta 10 cm hacia el hombro; 8.5 cm de grueso
XP = .44                                 # poste del eje (lado izquierdo del usuario)
XL = .33                                 # plano de la palanca
XC = .52                                 # leva y cable
TX, TZ = -.60, -.02                      # torre Life Fitness a la derecha del usuario (la pone el visor)
ZS, ZF = -.01, 1.10                      # travesaño de atrás (bajo el asiento) y del frente
P = 'prf_marco'
# ---------- base: travesaño de atrás (de la torre al riel), riel izquierdo y travesaño del frente ----------
sweep(P, FRAME, [(TX + .13, .035, ZS), (XP, .035, ZS)], .035, .04, .01, ZD)
sweep(P, FRAME, [(XP, .04, ZS), (XP, .04, ZF)], .04, .045, .01, XD)
sweep(P, FRAME, [(-.32, .035, ZF), (XP, .035, ZF)], .035, .04, .01, ZD)
for x, z in ((XP, ZS), (XP, ZF), (-.32, ZF), (TX + .14, ZS)):
    rbox(P, FRAME, (x, .006, z), (.1, .012, .12), .003); rbox(P, RUBBER, (x, .016, z), (.07, .01, .09), .003)
# ---------- funda del poste del asiento con su perno ----------
sweep(P, FRAME, [(0, .07, ZS), (0, .34, ZS)], .045, .045, .012, XD)
rbox(P, FRAME, (0, .07, ZS), (.16, .04, .14), .006)
cyl(P, RED, (.045, .30, ZS), (.08, .30, ZS), .016, 20)
# ---------- columna del frente: sube del travesaño del frente y llega bajo el extremo del cojín ----------
PL = PS + TU * S0 - NP * TP                               # esquina de abajo de la orilla del frente del cojín
sweep(P, FRAME, [(0, .07, ZF), (0, .56, ZF - .34), (0, .70, .54)], .045, .05, .012, XD, fil=[0, .14, 0])
sweep(P, FRAME, [(0, .70, .56), (0, .70, .50), (0, PL.y + .01, PL.z + .02)], .04, .045, .01, XD, fil=[0, .05, 0])   # ménsula bajo el frente del cojín (pasa bajo los antebrazos)
# viga bajo el cojín (a lo largo), placa y unión con el poste del eje
L = S1 - S0 - .04; c = PS + TU * ((S0 + S1) / 2) - NP * (TP + .035)
obox(P, FRAME, c, (.16, .05, L), RP, .012)
c0 = PS + TU * (S0 + .03) - NP * (TP + .035)
sweep(P, FRAME, [(0, c0.y, c0.z), (XP, c0.y, c0.z)], .035, .04, .01, ZD)
# ---------- poste del eje (izquierda): del riel a la caja del eje ----------
sweep(P, FRAME, [(XP, .07, PV.z), (XP, PV.y - .07, PV.z)], .045, .045, .012, XD)
rbox(P, FRAME, (XP, PV.y, PV.z), (.1, .17, .17), .022)
cyl(P, CHROME, (XL + .02, PV.y, PV.z), (XC + .02, PV.y, PV.z), .022, 20)
cyl(P, GREY, (XP - .05, PV.y, PV.z), (XP - .056, PV.y, PV.z), .045, 24)
cyl(P, RED, (XP + .05, PV.y - .06, PV.z + .05), (XP + .08, PV.y - .06, PV.z + .05), .016, 20)   # perno de rango
# ---------- cojín de brazos (como la foto: grueso, orillas redondas, cara de abajo gris) ----------
c = PS + TU * ((S0 + S1) / 2) - NP * (TP / 2)
obox(P, UPH, c, (.56, TP, S1 - S0), RP, .032)
obox(P, GREY, c - NP * (TP / 2 + .006), (.50, .012, S1 - S0 - .03), RP, .004)
c = PS + TU * (S1 - .035) + NP * .03                    # cojín de pecho: caja que sale arriba del cojín, entre los brazos, frente al pecho
obox(P, UPH, c, (.22, .10, .075), RP, .026)
# ---------- poleas del cable: pie de la torre, esquina del riel y pie del poste ----------
BX = TX - .09
wheel(P, (BX, .1, TZ), .04, .02, ZD)
for sd in (-1, 1): rbox(P, FRAME, (BX, .07, TZ + sd * .022), (.07, .07, .008), .003)
wheel(P, (XC, .1, ZS), .04, .02, YD); rbox(P, FRAME, (XC - .03, .05, ZS), (.13, .03, .09), .004)
wheel(P, (XC, .1, PV.z), .04, .02, XD)
for sd in (-1, 1): rbox(P, FRAME, (XC + sd * .022, .07, PV.z), (.008, .07, .07), .003)
rbox(P, FRAME, (XC - .04, .03, PV.z), (.14, .02, .09), .004)
# cubierta del cable junto al poste (lámina delgada por fuera)
rbox(P, LIGHT, (XC + .025, (PV.y - .12 + .16) / 2, PV.z), (.006, PV.y - .12 - .16, .09), .003)
# ---------- asiento (sube y baja con el cuerpo) ----------
P = 'prf_asiento'
rbox(P, UPH, (0, -.035, 0), (.40, .07, .36), .026)
rbox(P, GREY, (0, -.072, 0), (.34, .012, .30), .004)
rbox(P, FRAME, (0, -.09, 0), (.2, .025, .2), .006)
sweep(P, CHROME, [(0, -.1, ZS), (0, -.5, ZS)], .032, .032, .008, XD)
rbox(P, FRAME, (0, -.095, ZS / 2), (.07, .02, abs(ZS) + .07), .004)
# ---------- palanca: origen en el eje, apunta a -y (el visor la gira en x) ----------
P = 'prf_palanca'
cyl(P, GREY, (XL - .035, 0, 0), (XL + .035, 0, 0), .06, 32)
sweep(P, FRAME, [(XL, .05, 0), (XL, -.38, 0)], .03, .035, .008, XD)
for k in range(5): cyl(P, BLACK, (XL - .034, -.17 - k * .042, 0), (XL - .031, -.17 - k * .042, 0), .008, 12)
cyl(P, UPH, (XL, -.38, 0), (XL, -.41, 0), .02, 16)
# ---------- barra de agarre: carro sobre la palanca, barra hacia -x con dos puños ----------
P = 'prf_barra'
rbox(P, GREY, (XL, 0, 0), (.09, .1, .09), .01)
cyl(P, RED, (XL + .04, .03, 0), (XL + .07, .03, 0), .015, 20)
cyl(P, CHROME, (XL - .04, 0, 0), (-.34, 0, 0), .016, 20)
for sd in (-1, 1):
    cyl(P, UPH, (sd * .08, 0, 0), (sd * .29, 0, 0), .021, 28)
cyl(P, GREY, (-.34, 0, 0), (-.355, 0, 0), .026, 24)
# ---------- leva (por fuera del poste) ----------
P = 'prf_leva'
cyl(P, FRAME, (-.012, 0, 0), (.012, 0, 0), .105, 48)
cyl(P, GREY, (-.016, 0, 0), (.016, 0, 0), .04, 32)
cyl(P, BLACK, (-.009, 0, 0), (.009, 0, 0), .11, 48)
rbox(P, LIGHT, (.014, .045, 0), (.004, .05, .09), .002)          # etiqueta de la leva
rbox(P, RED, (.016, .045, -.025), (.003, .03, .02), .001)
for k in range(6):
    a = 2 * math.pi * k / 6; y, z = .07 * math.sin(a), .07 * math.cos(a)
    cyl(P, GREY, (-.014, y, z), (.014, y, z), .01, 14)

PARTS = ('prf_marco', 'prf_asiento', 'prf_palanca', 'prf_barra', 'prf_leva')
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
