# Prensa 45° de discos — modelo detallado para el visor (coordenadas three.js del grupo EQ.m45)
# three (x, y arriba, z) -> Blender (x, -z, y). El glTF exportado con +Y arriba regresa a three tal cual.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/m45.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
V = lambda x, y, z: Vector((x, y, z))
S2 = math.sqrt(0.5)
u = V(0, S2, -S2); n = V(0, S2, S2); DY = .27
r0 = V(0, .44 - DY, .6); L = 1.95; xr = .32
rp = lambda s: r0 + u * s

def mat(name, col, rough, metal, extra=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
FRAME = mat('frame_negro', (.028, .03, .034), .42, .55)      # pintura electrostática grafito
FRAME2 = mat('frame_gris', (.16, .17, .18), .38, .6)        # piezas en gris acero
CHROME = mat('cromo', (.92, .93, .95), .12, 1.0)
UPH = mat('vinil_negro', (.018, .018, .02), .62, 0.0)
RUB = mat('hule', (.012, .012, .014), .85, 0.0)
RED = mat('acento_rojo', (.70, .07, .04), .35, .1)
PLATE = mat('disco', (.02, .02, .022), .55, .2)
mats = {}

def obj_from_bm(bm, name, material, parent, M3, bevel=0, seg=2, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(material)
    o.matrix_world = C @ M3
    if bevel > 0:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = seg; md.limit_method = 'ANGLE'; md.harden_normals = True
    if smooth:
        for p in me.polygons: p.use_smooth = True
        if bevel <= 0:
            o.modifiers.new('ws', 'WEIGHTED_NORMAL')
    o['part'] = parent
    return o

def basis(ey, hint=V(1, 0, 0)):
    ey = ey.normalized(); ex = hint - ey * hint.dot(ey)
    if ex.length < 1e-4: ex = V(0, 0, 1) - ey * ey.z
    ex.normalize(); ez = ex.cross(ey).normalized()
    M = Matrix.Identity(4)
    for i in range(3): M[i][0], M[i][1], M[i][2] = ex[i], ey[i], ez[i]
    return M

def box(part, m, size, center, M_rot=None, bevel=.006, seg=2):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    M3 = Matrix.Translation(center) @ (M_rot or Matrix.Identity(4))
    return obj_from_bm(bm, 'box', m, part, M3, bevel, seg)

def sq(part, m, a, b, w, h=None, hint=V(1, 0, 0), bevel=.007):
    """tubo rectangular de a a b (w ancho en x-local, h en z-local)"""
    d = b - a; Ln = d.length
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector((w, Ln, h or w)), verts=bm.verts)
    M3 = Matrix.Translation((a + b) / 2) @ basis(d, hint)
    return obj_from_bm(bm, 'tubo', m, part, M3, bevel, 2)

def cyl(part, m, a, b, r, seg=24, bevel=0.0, cap=True):
    d = b - a; Ln = d.length
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=cap, segments=seg, radius1=r, radius2=r, depth=Ln)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 4, 'X'), verts=bm.verts)  # eje z -> eje y
    M3 = Matrix.Translation((a + b) / 2) @ basis(d)
    o = obj_from_bm(bm, 'cil', m, part, M3, bevel, 2)
    return o

def plate(part, center, axis, R=.225, t=.055):
    """disco olímpico: aro exterior grueso, alma delgada, maza con cromo"""
    cyl(part, PLATE, center - axis * t / 2, center + axis * t / 2, R, 48, .006)
    cyl(part, PLATE, center - axis * (t / 2 + .004), center + axis * (t / 2 + .004), R * .55, 40, .004)
    cyl(part, CHROME, center - axis * (t / 2 + .006), center + axis * (t / 2 + .006), .032, 24, .002)

# ================= MARCO (fijo) =================
F = 'frame'
for sd in (-1, 1):
    X = V(sd * xr, 0, 0)
    a, b = rp(-.08) + X, rp(L) + X
    sq(F, FRAME, a, b, .085, .11, hint=V(1, 0, 0))                                  # riel principal (tubo 3x4")
    cyl(F, CHROME, rp(.0) + X + n * .068 + V(sd * -.012, 0, 0), rp(L - .06) + X + n * .068 + V(sd * -.012, 0, 0), .016, 20)  # guía cromada del carro
    top = rp(L) + X
    sq(F, FRAME, V(sd * xr, .03, top.z), top + V(0, .02, 0), .09, .09, hint=V(1, 0, 0))   # poste trasero
    box(F, FRAME2, (.12, .02, .14), top + V(0, .08, 0))                                    # tapa del poste
    fr = rp(-.08) + X
    sq(F, FRAME, V(sd * xr, .03, fr.z), fr, .085, .085)                                   # pata frontal
    sq(F, FRAME, V(sd * xr, .045, top.z - .06), V(sd * xr, .045, 1.62), .085, .07, hint=V(1, 0, 0))   # riel de piso
    br0 = rp(.75) + X; sq(F, FRAME, br0, V(sd * xr, .06, br0.z + .55), .07, .07)         # tirante diagonal
    for z in (top.z - .06, 1.6):
        box(F, RUB, (.14, .03, .14), V(sd * xr, .015, z), bevel=.008)                       # patas de hule
    # cuernos para guardar discos (con discos)
    for y, np_ in ((.32, 2), (.95, 1)):
        p0 = V(sd * (xr + .045), y, top.z); p1 = V(sd * (xr + .33), y, top.z)
        cyl(F, FRAME, p0, p0 + V(sd * .04, 0, 0), .045, 28, .004)
        cyl(F, CHROME, p0 + V(sd * .04, 0, 0), p1, .025, 24, .002)
        for k in range(np_):
            plate(F, p0 + V(sd * (.11 + k * .065), 0, 0), V(1, 0, 0))
    # topes de seguridad (palanca roja)
    stop = rp(.25) + X + n * .02
    box(F, FRAME2, (.05, .09, .05), stop, basis(u))
# travesaños
for z in (rp(L).z - .06, 1.25, .45):
    sq(F, FRAME, V(-xr - .04, .045, z), V(xr + .04, .045, z), .07, .07, hint=V(0, 0, 1))
for s in (1.62, 1.1):
    sq(F, FRAME, rp(s) + V(-xr, -.04, 0) - n * .03, rp(s) + V(xr, -.04, 0) - n * .03, .07, .07, hint=V(0, 0, 1))
# placa logo roja en el travesaño superior
box(F, RED, (.36, .05, .012), rp(1.62) + V(0, -.04, 0) - n * .03 + u * .0 + n * -.04, basis(V(1, 0, 0), V(0, 0, 1)))

# respaldo
ba = 42 * math.pi / 180; b0 = V(0, .56 - DY, 1.04); bd = V(0, math.sin(ba), math.cos(ba)); bn = V(0, math.cos(ba), -math.sin(ba))
Rb = basis(bd, V(1, 0, 0))
box(F, UPH, (.48, .78, .075), b0 + bd * .39, Rb, bevel=.028, seg=4)                     # cojín
box(F, FRAME2, (.40, .72, .02), b0 + bd * .39 - bn * .05, Rb, bevel=.004)                 # tabla del cojín
for sd in (-1, 1):
    top_s = b0 + bd * .6 + V(sd * .16, -.07, .06)
    sq(F, FRAME, V(sd * .16, .04, 1.45), top_s, .06, .06)
    sq(F, FRAME, b0 + bd * .05 + V(sd * .16, -.07, .06), b0 + bd * .7 + V(sd * .16, -.07, .06), .06, .06)
sq(F, FRAME, V(-xr - .04, .045, 1.45), V(xr + .04, .045, 1.45), .07, .07, hint=V(0, 0, 1))
sq(F, FRAME, V(0, .045, .85), V(0, .045, 1.45), .08, .07)

# ================= CARRO (se mueve) — marco local: x, y=u (riel), z=n =================
S = 'sled'
def SL(x, y, z): return V(x, y, z)
for sd in (-1, 1):
    box(S, FRAME, (.14, .34, .12), SL(sd * xr, 0, .03), bevel=.01)                     # bloque de rodamientos
    for yy in (-.11, .11):
        cyl(S, CHROME, SL(sd * (xr - .075), yy, .0), SL(sd * (xr - .055), yy, .0), .035, 24, .003)   # ruedas
    sq(S, FRAME, SL(sd * xr, 0, .06), SL(sd * xr, .08, .55), .07, .07)                   # brazo del carro
    for (yy, zz) in ((.03, .30),):                                                      # un cuerno de carga por lado
        p0 = SL(sd * (xr + .06), yy, zz)
        cyl(S, FRAME, p0, p0 + SL(sd * .035, 0, 0), .045, 28, .004)
        cyl(S, CHROME, p0 + SL(sd * .035, 0, 0), SL(sd * (xr + .43), yy, zz), .025, 24, .002)
        cyl(S, FRAME, SL(sd * xr, yy - .02, zz - .05), p0 + SL(0, 0, 0), .03, 16)              # refuerzo del cuerno
        plate('sledplates', p0 + SL(sd * .085, 0, 0), V(1, 0, 0), R=.155, t=.04)
    lv = SL(sd * (xr + .02), -.15, .1); cyl(S, FRAME2, lv, lv + SL(sd * .09, -.02, 0), .012, 12)  # palanca del tope
    box(S, RED, (.03, .05, .03), lv + SL(sd * .1, -.03, 0), bevel=.008)
sq(S, FRAME, SL(-xr, 0, .06), SL(xr, 0, .06), .08, .07, hint=V(0, 0, 1))
sq(S, FRAME, SL(-xr, .06, .5), SL(xr, .06, .5), .07, .07, hint=V(0, 0, 1))
box(S, FRAME2, (.78, .03, .66), SL(0, -.055, .32), bevel=.012, seg=3)                   # plataforma de acero
for i in range(12):                                                                       # antiderrapante
    box(S, RUB, (.70, .008, .022), SL(0, -.074, .05 + i * .049), bevel=.002, seg=1)
box(S, FRAME, (.78, .06, .02), SL(0, -.03, .64), bevel=.004)                             # borde superior (talonera)

# ================= ASIENTO (lo mueve el visor) =================
box('seat', UPH, (.46, .09, .34), V(0, 0, 0), bevel=.03, seg=4)
box('seat', FRAME2, (.40, .02, .30), V(0, -.052, 0), bevel=.004)
# ================= AGARRADERA (una; el visor la duplica) =================
cyl('grip', RUB, V(0, -.065, 0), V(0, .065, 0), .021, 24, .006)
cyl('grip', RED, V(0, .065, 0), V(0, .075, 0), .024, 24, .002)

# --- unir por parte, aplicar modificadores y exportar ---
for o in bpy.data.objects: o.select_set(False)
roots = {}
dg = bpy.context.evaluated_depsgraph_get()
for part in ('frame', 'sled', 'sledplates', 'seat', 'grip'):
    objs = [o for o in bpy.data.objects if o.get('part') == part]
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target='MESH')         # aplica bevel/normales
    bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = part
    for o in bpy.data.objects: o.select_set(False)
tris = sum(len(p.vertices) - 2 for o in bpy.data.objects for p in o.data.polygons)
print('TRIS', tris, [ (o.name, len(o.data.polygons)) for o in bpy.data.objects])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_draco_mesh_compression_enable=False)
print('OUT', OUT, os.path.getsize(OUT))
