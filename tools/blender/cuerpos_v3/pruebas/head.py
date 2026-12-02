import bpy,sys,math
from mathutils import Vector
f,out=sys.argv[-2],sys.argv[-1]
[bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
bpy.ops.import_scene.fbx(filepath=f)
a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];h=a.matrix_world@a.pose.bones['mixamorig:Head'].head
sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='STUDIO';sc.display.shading.color_type='SINGLE';sc.display.shading.single_color=(.55,.56,.58);sc.render.resolution_x=sc.render.resolution_y=300
sc.world=bpy.data.worlds.new('w')
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=85
t=h+Vector((0,0,0.08));fr=t+Vector((0.35,-1.0,0.1));cam.location=fr;cam.rotation_euler=(t-fr).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=out;bpy.ops.render.render(write_still=True)
