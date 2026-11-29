import bpy, time
s=bpy.context.scene; s.render.engine='BLENDER_EEVEE_NEXT'
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1080,1920,50
s.eevee.taa_render_samples=16
bpy.ops.mesh.primitive_uv_sphere_add(radius=1); bpy.ops.object.light_add(type='SUN')
cam=bpy.data.objects.get('Camera') or None
if cam is None:
    bpy.ops.object.camera_add(location=(0,-6,1)); cam=bpy.context.object
cam.location=(0,-6,1); cam.rotation_euler=(1.45,0,0); s.camera=cam
s.render.filepath='/tmp/claude-0/-home-user-Claude-video/0f7e6fc4-ccc4-56c1-b854-2283ff598eac/scratchpad/eevee_test.png'
t=time.time(); bpy.ops.render.render(write_still=True); print("RENDER_SECONDS", round(time.time()-t,1))
