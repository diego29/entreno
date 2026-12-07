# Extensión de tríceps Nautilus Nitro (fotos de Diego, dic 2026): el mismo marco del curl Nitro (ncb_build.py), con los brazos
# ARRIBA en los cojines de codo; cada palanca gira en el eje del codo y el antebrazo se extiende de junto a la cabeza hacia afuera
# y al frente. Como la foto: la pila va al costado derecho del usuario, al frente, baja (guarda negra con el frente hacia adelante).
# Basado en el curl de bíceps Nautilus Nitro (fotos y video de Diego, dic 2026). Coordenadas three del visor: el usuario mira a +z, su derecha
# es -x. Se sienta con la espalda en el respaldo alto y los brazos ARRIBA a los lados: los codos sobre los cojines de codo, a la
# altura de los hombros, y cada palanca (independiente) gira en el eje del codo; el antebrazo sube de afuera hacia la cabeza.
# Máquina blanca: dos marcos laterales en "Y" con el cabezal del eje arriba, cojín de codo negro, leva blanca detrás del codo,
# palanca blanca con puño negro y tapa blanca; respaldo alto negro, asiento negro en poste que se recorre (la máquina real ajusta
# el asiento hacia adelante y arriba), torre de placas detrás a la derecha del usuario con la placa Nautilus (placas.py, de nau.glb)
# y viga blanca curva del marco derecho a la torre.
# Marco de cada lado: P = eje del codo, u = brazo (hacia el codo, afuera y al frente), w = arriba (en el plano del curl),
# b = atrás (a lo largo del eje, hacia afuera y atrás). Piezas:
#   ntx_marco    : todo lo fijo (origen del visor).
#   ntx_cabezal_i / ntx_cabezal_d : eje, chumacera, tapa de la leva y cojín de codo; origen en el eje (el visor lo pone en el codo).
#   ntx_asiento  : asiento y carro; origen al centro de la cara de arriba.   ntx_poste: poste de 1 m hacia -y desde el asiento.
#   ntx_respaldo : respaldo; origen al centro de su cara de enfrente.
#   ntx_brazo_i / ntx_brazo_d : leva y tubo de afuera de la palanca, en ejes propios: x = antebrazo (radial), y = palma,
#                  z = eje (atrás = -z en la izquierda, +z en la derecha); origen en el eje.
#   ntx_mango_i / ntx_mango_d : tubo de adentro y puño (a lo largo de z), origen en el centro del puño, mismos ejes.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/ntx.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (y arriba) -> blender (z arriba)
V = lambda x, y, z: Vector((x, y, z))
def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
FRAME = mat('marco_blanco', (.80, .81, .81), .32, .05)      # pintura blanca Nautilus
CHROME = mat('cromo', (.92, .93, .95), .1, 1.0)
BLACK = mat('negro', (.025, .026, .028), .5, .2)
UPH = mat('vinil_negro', (.018, .018, .02), .62, 0.0)
RUBBER = mat('hule', (.012, .012, .013), .8, 0.0)
GREY = mat('gris_oscuro', (.12, .125, .13), .45, .5)
LIGHT = mat('placa_plata', (.62, .63, .65), .3, .7)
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





def obox(part, m, c, s, R, r=.006, smooth=True):
    """caja redondeada con giro R (matriz 3x3 en coordenadas three)"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=4, affect='EDGES', profile=.5)
    return link(bm, part, m, smooth, M3=Matrix.Translation(Vector(c)) @ R.to_4x4())

XD = (1, 0, 0); YD = (0, 1, 0); ZD = (0, 0, 1)

def rboxM(part, m, M3, s, r=.006):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=3, affect='EDGES', profile=.5)
    return link(bm, part, m, True, M3=M3)

def basis(o, X, Y, Z):
    """matriz 4x4 (coordenadas three) con origen o y ejes X, Y, Z"""
    M = Matrix.Identity(4)
    for i, v in enumerate((X, Y, Z)):
        for k in range(3): M[k][i] = v[k]
    M[0][3], M[1][3], M[2][3] = o
    return M

XD = (1, 0, 0); YD = (0, 1, 0); ZD = (0, 0, 1)
XP, YP, ZP = .36, 1.10, .25            # ejes de los codos (±XP)
def frame(sd):
    u = V(sd * .68, .08, .73).normalized(); w = (V(0, 1, 0) - u * u.y).normalized()
    A = u.cross(w); b = -A if sd > 0 else A
    return V(sd * XP, YP, ZP), u, w, b
TXS, TZS = -.56, -.04                  # pila integrada en el marco derecho del usuario, frente hacia adelante
TOPT = .80
P = 'ntx_marco'
# ---------- base: rieles laterales, travesaño de atrás, riel central (el poste del asiento corre en él) ----------
XR, ZF, ZBK = .56, .52, -.42
for sd in (-1, 1):
    sweep(P, FRAME, [(sd * XR, .035, ZBK), (sd * XR, .035, ZF)], .035, .035, .008, XD)
    for z in (ZBK, ZF): rbox(P, RUBBER, (sd * XR, .006, z), (.1, .012, .1), .003)
sweep(P, FRAME, [(-XR - .1, .035, ZBK), (XR, .035, ZBK)], .035, .035, .008, ZD)
sweep(P, FRAME, [(0, .035, ZBK), (0, .035, .30)], .04, .03, .008, XD)
rbox(P, BLACK, (0, .036, .31), (.085, .07, .012), .003)
# ---------- marcos laterales en "Y" hasta una barra arriba (el cabezal de cada lado se monta en ella) ----------
TOPY = .86
for sd in (-1, 1):
    Pv, u, w, b = frame(sd)
    zt = (Pv + b * .19).z
    sweep(P, FRAME, [(sd * XR, .05, ZF - .06), (sd * .50, TOPY - .03, zt + .03)], .04, .03, .008, XD)                # pata del frente
    if sd > 0:
        sweep(P, FRAME, [(sd * XR, .05, ZBK + .08), (sd * .52, .74, zt - .07)], .035, .03, .008, XD)                 # pata de atrás
        sweep(P, FRAME, [(sd * (XR - .02), .45, ZBK + .25), (sd * (XR - .03), .45, ZF - .2)], .025, .025, .006, XD)   # travesaños
        sweep(P, FRAME, [(sd * (XR - .04), .70, -.05), (sd * (XR - .04), .70, zt)], .025, .025, .006, XD)
    else:                                                                       # lado de la pila: pata de atrás por detrás de la pila
        sweep(P, FRAME, [(sd * XR, .05, ZBK + .08), (sd * .55, TOPY - .03, TZS - .25), (sd * .52, TOPY - .03, zt - .03)], .035, .03, .008, XD, fil=[0, .06, 0])
    sweep(P, FRAME, [(sd * .38, TOPY, zt), (sd * .58, TOPY, zt)], .035, .03, .008, ZD)                               # barra del cabezal
    for x in (.38, .58): rbox(P, BLACK, (sd * (x + .002 * sd), TOPY, zt), (.008, .058, .068), .002)
# ---------- cabezal de cada lado (va en el eje del codo; el visor lo pone donde cae el codo de cada cuerpo) ----------
for nm, sd in (('i', 1), ('d', -1)):
    Pc = 'ntx_cabezal_' + nm
    Pv, u, w, b = frame(sd); O = V(0, 0, 0)
    Bh = O + b * .19
    rbox(Pc, FRAME, (Bh.x, TOPY - YP + .035, Bh.z), (.09, .05, .08), .008)                                      # abrazadera sobre la barra
    sweep(Pc, FRAME, [(Bh.x, TOPY - YP + .05, Bh.z), (Bh.x, -.05, Bh.z)], .04, .04, .01, XD)                     # poste del cabezal
    cyl(Pc, FRAME, Bh - b * .02, Bh + b * .05, .055, 32)                                                           # chumacera
    cyl(Pc, GREY, Bh + b * .05, Bh + b * .06, .035, 24)
    cyl(Pc, CHROME, O + b * .1, Bh, .02, 20)                                                                       # eje
    cyl(Pc, YEL, Bh + V(0, .05, 0), Bh + V(0, .09, 0), .012, 14)                                                    # perilla del rango
    # cojín del codo: abajo del codo, a lo largo del brazo, cara de arriba hacia w (7.5 cm abajo del eje: el brazo descansa encima)
    c = O - w * .125 - u * .02
    rboxM(Pc, UPH, basis(c, u, w, b), (.14, .08, .12), .03)
    rboxM(Pc, FRAME, basis(c - w * .055, u, w, b), (.10, .03, .08), .005)
    cs = c - w * .07; ys = TOPY - YP + .035                                                                         # soporte del cojín: baja recto y va a la abrazadera
    sweep(Pc, FRAME, [tuple(cs), (cs.x, ys, cs.z), (Bh.x, ys, Bh.z)], .022, .022, .006, YD if abs(b.x) > .5 else XD, fil=.03)
    cyl(Pc, FRAME, O + b * .158, O + b * .168, .16, 48)                                                            # tapa de la leva
# travesaño de arriba detrás del respaldo con la placa plateada (sin imágenes), de barra a barra
ZT0 = (frame(1)[0] + frame(1)[3] * .19).z
sweep(P, FRAME, [(.50, TOPY, ZT0 - .03), (.47, TOPY + .12, -.30), (-.47, TOPY + .12, -.30), (-.50, TOPY, ZT0 - .03)], .035, .035, .008, YD, fil=.08)
rbox(P, LIGHT, (0, TOPY + .2, -.31), (.34, .16, .006), .004)
for x in (-.12, .12): sweep(P, FRAME, [(x, TOPY + .12, -.30), (x, TOPY + .13, -.31)], .01, .01, .003, ZD)
# ---------- pila integrada en el marco derecho (como la foto): entre las patas del marco, frente hacia adelante ----------
# (la pila la pone el visor con la placa Nautilus); postes, varillas, zócalo, tapa negra arriba, guarda negra abajo con el logo
for dx in (-1, 1):
    sweep(P, FRAME, [(TXS, .03, TZS + dx * .19), (TXS, TOPT, TZS + dx * .19)], .03, .035, .007, XD)
    cyl(P, CHROME, (TXS, .12, TZS + dx * .09), (TXS, TOPT - .03, TZS + dx * .09), .012, 16)
rbox(P, BLACK, (TXS, TOPT + .02, TZS), (.26, .05, .44), .01)                  # tapa de arriba
rbox(P, BLACK, (TXS, .08, TZS), (.24, .1, .36), .006)                          # zócalo
wheel(P, (TXS, TOPT - .07, TZS), .045, .02, ZD)
rbox(P, BLACK, (TXS, .25, TZS + .185), (.24, .36, .012), .006)                 # guarda de abajo (frente)
rbox(P, BLACK, (TXS, .25, TZS - .185), (.24, .36, .012), .006)                 # guarda de abajo (atrás)
rbox(P, YEL, (TXS + .06, .39, TZS + .192), (.07, .04, .003), .002)               # etiqueta amarilla
cu = bpy.data.curves.new('nitro', 'FONT'); cu.body = 'NITRO'; cu.size = .04; cu.extrude = .002; cu.align_x = 'CENTER'
lo = bpy.data.objects.new('nitro', cu); bpy.context.scene.collection.objects.link(lo); cu.materials.append(FRAME); lo['part'] = P
lo.matrix_world = C @ Matrix(((1, 0, 0, TXS - .02), (0, 1, 0, .17), (0, 0, 1, TZS + .192), (0, 0, 0, 1)))
CBR = frame(-1)[0] + frame(-1)[3] * .19
cyl(P, BLACK, (CBR.x, TOPY - .03, CBR.z - .05), (TXS, TOPT + .03, TZS), .0045, 8)   # cable de la leva derecha a la pila
# cable de la leva izquierda: baja atrás de su cabezal al pie del marco y va por el piso a la pila
for sd in (1,):
    Pv, u, w, b = frame(sd); cb = Pv + b * .19
    cyl(P, BLACK, (cb.x, TOPY - .03, cb.z - .05), (cb.x, .12, cb.z - .05), .0045, 8)
    wheel(P, (cb.x, .1, cb.z - .01), .04, .02, XD)
    cyl(P, BLACK, (cb.x, .06, cb.z - .01), (cb.x, .06, TZS), .0045, 8)
    cyl(P, BLACK, (cb.x, .06, TZS), (TXS, .06, TZS), .0045, 8)
# ---------- asiento (sigue a la cadera) y su poste ----------
P = 'ntx_asiento'
rbox(P, UPH, (0, -.04, -.1), (.40, .08, .26), .04)                            # asiento corto y atrás: los muslos bajan libres al frente
rbox(P, GREY, (0, -.085, -.1), (.3, .012, .2), .004)
rbox(P, FRAME, (0, -.11, -.02), (.12, .04, .2), .006)
P = 'ntx_poste'
sweep(P, BLACK, [(0, 0, -.02), (0, -.6, -.02)], .045, .045, .008, XD)
sweep(P, FRAME, [(0, -1.0, -.02), (0, -.6, -.02)], .05, .05, .01, XD)
rbox(P, FRAME, (0, -1.0 + .02, -.02), (.14, .04, .16), .006)
cyl(P, YEL, (.05, -.55, -.02), (.09, -.55, -.02), .016, 18)
# ---------- respaldo alto (dos cojines, tabla y soporte) ----------
P = 'ntx_respaldo'
rbox(P, UPH, (0, .12, -.04), (.40, .42, .08), .03)
rbox(P, UPH, (0, -.2, -.04), (.40, .2, .08), .03)
rbox(P, GREY, (0, 0, -.085), (.34, .68, .012), .004)
sweep(P, FRAME, [(0, .15, -.11), (0, -.45, -.11)], .05, .03, .008, XD)
# ---------- palancas: leva, tubo de afuera (brazo) y tubo de adentro con el puño (mango) ----------
ZT = -.095                                                           # el tubo va 9.5 cm atrás del antebrazo
for nm, f in (('i', 1), ('d', -1)):
    P = 'ntx_brazo_' + nm
    cyl(P, FRAME, (0, 0, f * -.12), (0, 0, f * -.15), .12, 48)                    # leva blanca
    cyl(P, GREY, (0, 0, f * -.112), (0, 0, f * -.158), .035, 24)
    cyl(P, BLACK, (0, 0, f * -.13), (0, 0, f * -.14), .123, 48)
    tube_curve(P, FRAME, [(0, 0, f * -.13), (.05, 0, f * ZT), (.18, 0, f * ZT)], .022, .04)
    cyl(P, FRAME, (.17, 0, f * ZT), (.2, 0, f * ZT), .027, 24)                   # collarín
    cyl(P, YEL, (.185, .02, f * ZT), (.185, .04, f * ZT), .009, 12)              # perilla del ajuste
    P = 'ntx_mango_' + nm
    tube_curve(P, FRAME, [(-.16, 0, f * ZT), (0, 0, f * ZT), (0, 0, f * (ZT + .03))], .018, .025)
    cyl(P, RUBBER, (0, 0, f * (ZT + .02)), (0, 0, f * .06), .018, 24)            # puño negro
    cyl(P, FRAME, (0, 0, f * .06), (0, 0, f * .08), .024, 24)                    # tapa blanca

PARTS = ('ntx_marco', 'ntx_cabezal_i', 'ntx_cabezal_d', 'ntx_asiento', 'ntx_poste', 'ntx_respaldo', 'ntx_brazo_i', 'ntx_brazo_d', 'ntx_mango_i', 'ntx_mango_d')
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
