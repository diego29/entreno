# Curl femoral sentado Life Fitness (fotos de Diego, dic 2026: Signature blanca y Pro2 champaña). Coordenadas three del visor:
# el usuario mira a +z, su derecha es -x. Rodilla en el eje PV (el visor recorre el cuerpo para que quede ahí, como el respaldo
# ajustable de la máquina real). Torre Life Fitness a la derecha del usuario (la pone el visor con lf_pila.glb, frente hacia +x),
# eje con caja y leva del lado izquierdo, cojín de muslos con su barra y dos agarres verticales, palanca que baja del eje con el
# rodillo de tobillos (se recorre según el largo de la pierna) y cable por el piso hasta la leva.
# Piezas:
#   scf_marco    : todo lo fijo (base, asiento, riel del respaldo, caja del eje, cojín de muslos y agarres, poleas). Origen del visor.
#   scf_respaldo : cojín del respaldo; origen al centro de su cara de enfrente, apoyado en el riel (el visor lo pega a la espalda).
#   scf_palanca  : palanca; origen en el eje, apunta a -y (el visor la gira en x).
#   scf_rodillo  : carro y rodillo de tobillos; origen en el eje del rodillo junto a la palanca, el rodillo va hacia -x.
#   scf_leva     : leva con origen en el eje, por fuera de la caja.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/scf.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (y arriba) -> blender (z arriba)
V = lambda x, y, z: Vector((x, y, z))
def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
FRAME = mat('marco_titanio', (.60, .61, .62), .4, .7)     # plata/titanio claro de la foto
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



XD = (1, 0, 0); YD = (0, 1, 0); ZD = (0, 0, 1)
PV = V(.0, .565, .42)                    # eje (rodilla), x del centro del usuario
HX = .36                                 # plano de la caja del eje (lado izquierdo del usuario)
LXA = .29                                # plano de la palanca
ST = .50                                 # cara de arriba del asiento
TX, TZ = -.58, -.06                      # torre (centro), a la derecha del usuario
P = 'scf_marco'
# ---------- base: travesaño de atrás, espina bajo el asiento, riel del lado del eje hasta el frente y travesaño del frente ----------
ZR, ZFR = -.52, .98
sweep(P, FRAME, [(-.3, .035, ZR), (HX, .035, ZR)], .035, .04, .01, ZD)
sweep(P, FRAME, [(0, .04, ZR), (0, .04, .14)], .045, .04, .01, XD)
sweep(P, FRAME, [(HX, .04, ZR), (HX, .04, ZFR)], .04, .04, .01, XD)
sweep(P, FRAME, [(-.26, .035, ZFR), (HX, .035, ZFR)], .035, .04, .01, ZD)
sweep(P, FRAME, [(TX + .16, .035, TZ), (HX, .035, TZ)], .035, .04, .01, ZD)          # de la torre al riel (pasa bajo el asiento)
for x, z in ((-.3, ZR), (HX, ZR), (-.26, ZFR), (HX, ZFR)):
    rbox(P, FRAME, (x, .006, z), (.1, .012, .12), .003); rbox(P, RUBBER, (x, .016, z), (.07, .01, .09), .003)
# ---------- asiento: poste central, bastidor y cojín ----------
Z0, Z1 = -.17, PV.z - .13
sweep(P, FRAME, [(0, .06, -.02), (0, ST - .09, -.02)], .05, .045, .01, XD)
rbox(P, FRAME, (0, ST - .075, (Z0 + Z1) / 2), (.24, .03, Z1 - Z0 - .04), .006)
rbox(P, UPH, (0, ST - .03, (Z0 + Z1) / 2), (.42, .06, Z1 - Z0), .024)
rbox(P, GREY, (0, ST - .065, (Z0 + Z1) / 2), (.36, .012, Z1 - Z0 - .05), .004)
# asiento a la caja del eje y a la torre (barras a la altura del asiento)
sweep(P, FRAME, [(.1, ST - .1, .12), (HX - .03, ST - .1, .12)], .035, .035, .008, ZD)
sweep(P, FRAME, [(-.1, ST - .1, -.02), (TX + .17, ST - .1, -.02)], .035, .035, .008, ZD)
# ---------- riel del respaldo: inclinado 24° detrás de la espalda, sale de atrás del asiento ----------
RA = math.radians(24); RD = V(0, math.cos(RA), -math.sin(RA))
R0 = V(0, .41, -.166); R1 = R0 + RD * .62                 # 12 cm detrás de la espalda (cuerpo hombre); el carro del respaldo cubre la diferencia
sweep(P, FRAME, [(0, .05, ZR + .02), (0, .2, -.3), R0, R1], .04, .045, .01, XD, fil=[0, .08, .05, 0])
for k in range(7): c = R0 + RD * (.22 + k * .055); cyl(P, BLACK, (.045, c.y, c.z), (.049, c.y, c.z), .007, 12)
c = R0 + RD * .14; cyl(P, RED, (.045, c.y, c.z), (.075, c.y, c.z), .016, 20)   # perno del respaldo
# ---------- caja del eje (lado izquierdo): poste desde el riel del piso, caja con el eje y la columna del cojín de muslos ----------
sweep(P, FRAME, [(HX + .02, .05, PV.z - .02), (HX + .02, PV.y - .07, PV.z - .02)], .045, .04, .01, XD)
rbox(P, FRAME, (HX + .02, PV.y, PV.z - .01), (.09, .16, .17), .02)
cyl(P, CHROME, (LXA + .02, PV.y, PV.z), (HX - .02, PV.y, PV.z), .022, 20)
cyl(P, GREY, (HX - .025, PV.y, PV.z), (HX - .03, PV.y, PV.z), .04, 24)
cyl(P, RED, (HX + .065, PV.y + .05, PV.z - .05), (HX + .095, PV.y + .05, PV.z - .05), .016, 20)   # perno de rango
# ---------- cojín de muslos: columna desde la caja, barra sobre los muslos, cojín abajo y dos agarres verticales ----------
TP = V(0, PV.y + .115, PV.z - .16); YB = TP.y + .07
sweep(P, FRAME, [(HX + .02, PV.y + .07, PV.z - .05), (HX + .02, YB, TP.z + .02), (-.25, YB, TP.z + .02)], .04, .04, .01, ZD, fil=.07)
rbox(P, FRAME, (0, YB - .035, TP.z), (.32, .015, .1), .004)
rbox(P, UPH, (0, TP.y, TP.z), (.44, .07, .24), .025)
rbox(P, GREY, (0, TP.y + .04, TP.z), (.38, .012, .2), .004)
GX = .24
for sd in (-1, 1):
    x = sd * GX
    cyl(P, FRAME, (x, YB, TP.z + .02), (x, YB + .06, TP.z + .02), .018, 16)
    cyl(P, UPH, (x, YB + .06, TP.z + .02), (x, YB + .19, TP.z + .02), .022, 24)
    cyl(P, GREY, (x, YB + .19, TP.z + .02), (x, YB + .2, TP.z + .02), .024, 24)
# ---------- poleas del cable: atrás al pie de la torre, en la esquina del riel y al pie del poste del eje ----------
CX = TX - .09; WX = HX + .1
wheel(P, (CX, .1, TZ), .04, .02, ZD)
for sd in (-1, 1): rbox(P, FRAME, (CX, .07, TZ + sd * .022), (.07, .07, .008), .003)
wheel(P, (WX, .1, TZ), .04, .02, YD); rbox(P, FRAME, (WX - .03, .05, TZ), (.12, .03, .09), .004)
wheel(P, (WX, .1, PV.z), .04, .02, XD)
for sd in (-1, 1): rbox(P, FRAME, (WX + sd * .022, .07, PV.z), (.008, .07, .07), .003)
rbox(P, FRAME, (WX - .03, .03, PV.z), (.12, .02, .09), .004)
# ---------- respaldo ----------
P = 'scf_respaldo'
rbox(P, UPH, (0, 0, -.03), (.40, .62, .06), .024)
rbox(P, GREY, (0, 0, -.068), (.34, .56, .016), .005)
rbox(P, FRAME, (0, -.1, -.115), (.13, .1, .09), .008)                     # carro sobre el riel
# ---------- palanca ----------
P = 'scf_palanca'
cyl(P, GREY, (-.035, 0, 0), (.035, 0, 0), .06, 32)
sweep(P, FRAME, [(0, .04, 0), (0, -.47, 0)], .03, .035, .008, XD)
for k in range(5): cyl(P, BLACK, (-.034, -.24 - k * .05, 0), (-.031, -.24 - k * .05, 0), .008, 12)
cyl(P, UPH, (0, -.47, 0), (0, -.5, 0), .02, 16)
# ---------- carro y rodillo de tobillos ----------
P = 'scf_rodillo'
rbox(P, GREY, (0, 0, 0), (.1, .1, .09), .01)
cyl(P, RED, (.045, .03, 0), (.075, .03, 0), .015, 20)
cyl(P, CHROME, (0, 0, 0), (-.5, 0, 0), .016, 16)
cyl(P, UPH, (-.05, 0, 0), (-.5, 0, 0), .065, 36)
cyl(P, GREY, (-.5, 0, 0), (-.512, 0, 0), .055, 32)
# ---------- leva (por fuera de la caja) ----------
P = 'scf_leva'
cyl(P, FRAME, (-.012, 0, 0), (.012, 0, 0), .095, 48)
cyl(P, GREY, (-.016, 0, 0), (.016, 0, 0), .04, 32)
cyl(P, BLACK, (-.009, 0, 0), (.009, 0, 0), .1, 48)
for k in range(6):
    a = 2 * math.pi * k / 6; y, z = .066 * math.sin(a), .066 * math.cos(a)
    cyl(P, GREY, (-.014, y, z), (.014, y, z), .01, 14)

PARTS = ('scf_marco', 'scf_respaldo', 'scf_palanca', 'scf_rodillo', 'scf_leva')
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
