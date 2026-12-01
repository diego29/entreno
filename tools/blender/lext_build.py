# Prensa horizontal Life Fitness — piezas detalladas. Cada pieza va centrada en su origen con las mismas
# medidas que la caja que reemplaza en el visor (coordenadas three: x, y arriba, z hacia el frente).
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/lext.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
V = lambda x, y, z: Vector((x, y, z))

def mat(name, col, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
TITAN = mat('gris_titanio', (.26, .27, .285), .5, .3)    # gris Life Fitness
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


CHAMP = mat('champana', (.50, .46, .38), .45, .35)       # champaña Life Fitness

def prof_xz(part, m, pts, thick, rad=.03, bevel=.004):
    """placa con perfil en el plano (x, z) y grosor en y, esquinas redondeadas"""
    P = [Vector((p[0], 0, p[1])) for p in pts]; n = len(P); out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        d1 = (a - b).normalized(); d2 = (c - b).normalized()
        ang = math.acos(max(-1, min(1, d1.dot(d2)))); t = rad / math.tan(ang / 2)
        p1 = b + d1 * t; p2 = b + d2 * t; bis = (d1 + d2).normalized(); ctr = b + bis * (rad / math.sin(ang / 2))
        v1 = p1 - ctr; v2 = p2 - ctr; a1 = math.atan2(v1.z, v1.x); a2 = math.atan2(v2.z, v2.x); da = a2 - a1
        while da > math.pi: da -= 2 * math.pi
        while da < -math.pi: da += 2 * math.pi
        for k in range(7):
            aa = a1 + da * k / 6; out.append(ctr + Vector((math.cos(aa) * rad, 0, math.sin(aa) * rad)))
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in out]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); ev = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Vector((0, thick, 0)), verts=ev); bmesh.ops.translate(bm, vec=Vector((0, -thick / 2, 0)), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(bm, part, m, Matrix.Identity(4), bevel, 2)

# asiento (.42 x .08 x .5): cojín negro y base gris oscuro
box('seat', UPH, (.42, .06, .50), V(0, .01, 0), bevel=.024, seg=4)
box('seat', DARK, (.34, .02, .42), V(0, -.03, 0), bevel=.005)
# respaldo (.4 x .62 x .08)
box('back', UPH, (.40, .62, .06), V(0, 0, .01), bevel=.024, seg=4)
box('back', DARK, (.34, .56, .022), V(0, 0, -.03), bevel=.006)
# rodillo (cilindro .055 x .42 en y): hule espuma negro con tapas grises
cyl('roll', UPH, V(0, 0, 0), (0, 1, 0), .056, .40, 32, .01)
for sy in (-1, 1):
    cyl('roll', DARK, V(0, sy * .203, 0), (0, 1, 0), .05, .012, 32, .002)
cyl('roll', CHROME, V(0, 0, 0), (0, 1, 0), .014, .44, 16)
# leva de la palanca (disco .15 en el plano x-z, grosor en y): placa en gota champaña, lóbulo hacia -x (la palanca)
prof_xz('cam', CHAMP, [(.13, -.08), (.13, .08), (-.06, .13), (-.24, .05), (-.24, -.05), (-.06, -.13)], .026, rad=.06)
for (xx, zz) in ((.06, .06), (.06, -.06), (-.17, 0)):
    cyl('cam', CHROME, V(xx, 0, zz), (0, 1, 0), .011, .034, 14)
# eje de la palanca (cilindro .045 x .09 en y)
cyl('hub', DARK, V(0, 0, 0), (0, 1, 0), .045, .09, 28, .004)
cyl('hub', CHROME, V(0, .048, 0), (0, 1, 0), .018, .01, 16)
cyl('hub', RED, V(0, -.046, 0), (0, 1, 0), .02, .006, 16)
# agarradera
cyl('grip', RUB, V(0, 0, 0), (0, 1, 0), .021, .12, 24, .005)
for sy in (-1, 1):
    cyl('grip', DARK, V(0, sy * .063, 0), (0, 1, 0), .024, .012, 24, .002)

for o in bpy.data.objects: o.select_set(False)
for part in ('seat', 'back', 'roll', 'cam', 'hub', 'grip'):
    objs = [o for o in bpy.data.objects if o.get('part') == part]
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = part
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    for o in bpy.data.objects: o.select_set(False)
print('TRIS', [(o.name, len(o.data.polygons)) for o in bpy.data.objects])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('OUT', OUT, os.path.getsize(OUT))
