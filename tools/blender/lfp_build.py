# Prensa horizontal Life Fitness — piezas detalladas. Cada pieza va centrada en su origen con las mismas
# medidas que la caja que reemplaza en el visor (coordenadas three: x, y arriba, z hacia el frente).
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/lfp.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
V = lambda x, y, z: Vector((x, y, z))

def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
TITAN = mat('gris_titanio', (.30, .315, .33), .38, .7)    # gris Life Fitness
DARK = mat('gris_oscuro', (.05, .052, .056), .45, .5)
CHROME = mat('cromo', (.92, .93, .95), .12, 1.0)
UPH = mat('vinil_negro', (.018, .018, .02), .62, 0.0)
RUB = mat('hule', (.014, .014, .016), .88, 0.0)
RED = mat('acento_rojo', (.70, .07, .04), .35, .1)

def obj_from_bm(bm, part, material, M3, bevel=0, seg=2):
    me = bpy.data.meshes.new(part); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(part, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(material); o.matrix_world = C @ M3
    if bevel > 0:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = seg; md.limit_method = 'ANGLE'; md.harden_normals = True
    for p in me.polygons: p.use_smooth = True
    if bevel <= 0: o.modifiers.new('ws', 'WEIGHTED_NORMAL')
    o['part'] = part; return o

def box(part, m, size, center, rot=None, bevel=.006, seg=2):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    return obj_from_bm(bm, part, m, Matrix.Translation(center) @ (rot or Matrix.Identity(4)), bevel, seg)

def cyl(part, m, center, axis, r, length, seg=24, bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=length)
    q = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized())
    return obj_from_bm(bm, part, m, Matrix.Translation(center) @ q.to_matrix().to_4x4(), bevel, 2)

def plate_profile(part, m, pts, thick, x, rad=.03, bevel=.004):
    """placa recortada: perfil en el plano (y, z) con esquinas redondeadas, grosor en x"""
    P = [Vector((0, p[0], p[1])) for p in pts]; n = len(P); out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        d1 = (a - b).normalized(); d2 = (c - b).normalized()
        ang = math.acos(max(-1, min(1, d1.dot(d2)))); t = rad / math.tan(ang / 2)
        p1 = b + d1 * t; p2 = b + d2 * t
        bis = (d1 + d2).normalized(); ctr = b + bis * (rad / math.sin(ang / 2))
        v1 = p1 - ctr; v2 = p2 - ctr
        a1 = math.atan2(v1.z, v1.y); a2 = math.atan2(v2.z, v2.y)
        da = a2 - a1
        while da > math.pi: da -= 2 * math.pi
        while da < -math.pi: da += 2 * math.pi
        for k in range(7):
            aa = a1 + da * k / 6; out.append(ctr + Vector((0, math.cos(aa) * rad, math.sin(aa) * rad)))
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in out]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); ev = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Vector((thick, 0, 0)), verts=ev); bmesh.ops.translate(bm, vec=Vector((-thick / 2, 0, 0)), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(bm, part, m, Matrix.Translation(V(x, 0, 0)), bevel, 2)

# --- placa de pies (.56 x .6 x .05); la cara de los pies mira a -z ---
box('foot', TITAN, (.56, .60, .03), V(0, 0, .01), bevel=.008)
box('foot', RUB, (.50, .54, .012), V(0, 0, -.009), bevel=.004)
for i in range(13):
    box('foot', DARK, (.46, .012, .006), V(0, -.24 + i * .04, -.017), bevel=.002, seg=1)
box('foot', TITAN, (.56, .04, .05), V(0, -.31, 0), bevel=.008)      # talonera
for sd in (-1, 1):
    box('foot', TITAN, (.03, .60, .05), V(sd * .265, 0, 0), bevel=.006)
box('foot', RED, (.12, .025, .004), V(0, .27, -.016), bevel=.002)

# --- asiento (.42 x .07 x .4): cojín arriba, concha gris abajo ---
box('seat', UPH, (.42, .055, .40), V(0, .008, 0), bevel=.022, seg=4)
box('seat', TITAN, (.36, .018, .34), V(0, -.027, 0), bevel=.005)
# --- respaldo (.4 x .78 x .08): cojín al frente (+z), concha atrás ---
box('back', UPH, (.40, .78, .06), V(0, 0, .01), bevel=.024, seg=4)
box('back', TITAN, (.34, .72, .022), V(0, 0, -.03), bevel=.006)
box('back', RED, (.006, .2, .004), V(0, .25, -.042), bevel=.001, seg=1)
# --- placa lateral del carro (.03 x .24 x .46): perfil Life Fitness ---
pts = [(-.10, -.23), (-.10, .23), (.03, .23), (.12, .08), (.12, -.05), (.02, -.20)]
plate_profile('side', TITAN, pts, .022, 0, rad=.035)
for (yy, zz) in ((-.05, -.15), (-.05, .15), (.06, .0)):
    cyl('side', CHROME, V(0, yy, zz), (1, 0, 0), .012, .03, 16)          # tornillería
cyl('side', DARK, V(0, .0, .1), (1, 0, 0), .035, .026, 28)               # pivote
# --- patín lineal (.09 x .09 x .16) ---
box('slide', DARK, (.09, .07, .16), V(0, .01, 0), bevel=.01, seg=2)
for zz in (-.085, .085):
    cyl('slide', CHROME, V(0, 0, zz), (0, 0, 1), .036, .012, 28)
cyl('slide', RED, V(0, .047, -.03), (0, 1, 0), .012, .01, 16)
# --- agarradera (cilindro .02 x .14 en y) ---
cyl('grip', RUB, V(0, 0, 0), (0, 1, 0), .021, .13, 24, .005)
for sy in (-1, 1):
    cyl('grip', DARK, V(0, sy * .068, 0), (0, 1, 0), .024, .012, 24, .002)

for o in bpy.data.objects: o.select_set(False)
for part in ('foot', 'seat', 'back', 'side', 'slide', 'grip'):
    objs = [o for o in bpy.data.objects if o.get('part') == part]
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = part
    # origen de la pieza en (0,0,0) three para que el visor la coloque igual que la caja
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    for o in bpy.data.objects: o.select_set(False)
print('TRIS', [(o.name, len(o.data.polygons)) for o in bpy.data.objects])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('OUT', OUT, os.path.getsize(OUT))
