import bpy
print("ACTIONS:", sorted(a.name for a in bpy.data.actions))
for o in bpy.data.objects: print("OBJ", o.type, o.name, "hide" if o.hide_render else "")
