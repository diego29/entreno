# Funciones comunes de las máquinas de Blender (las mismas de tko_build.py): materiales, tubos, cajas, poleas, torre TKO y exportar.
# Se cargan con exec(open(.../comun.py).read()) desde cada *_build.py.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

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


def rboxM(part, m, M3, s, r=.006):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=3, affect='EDGES', profile=.5)
    return link(bm, part, m, True, M3=M3)

def exportar(PARTS, OUT):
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

def torre_tko(P, TX, TZ, DX=.18, DZ=.25, H=1.22):
    """torre TKO con el frente (ranura del selector) hacia -x, como en tko_build.py"""
    XF = TX - DX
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

