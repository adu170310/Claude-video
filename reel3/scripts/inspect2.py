import bpy
arm=bpy.data.objects['CharacterArmature']
print("BONES", [b.name for b in arm.data.bones])
for o in bpy.data.objects:
    if o.type=='MESH': print("MESH", o.name, [m.name for m in o.data.materials], len(o.data.vertices), o.data.shape_keys and [k.name for k in o.data.shape_keys.key_blocks])
for m in bpy.data.materials:
    n=m.node_tree and [x.type for x in m.node_tree.nodes]
    bc=None
    if m.node_tree:
        for x in m.node_tree.nodes:
            if x.type=='BSDF_PRINCIPLED': bc=tuple(round(v,2) for v in x.inputs['Base Color'].default_value)
    print("MAT", m.name, bc, [i.image.name for i in m.node_tree.nodes if i.type=='TEX_IMAGE'] if m.node_tree else None)
print("DIM", arm.dimensions, arm.scale, [ (o.name, tuple(round(d,2) for d in o.dimensions)) for o in bpy.data.objects if o.type=='MESH'])
for a in bpy.data.actions: print("ACT", a.name, tuple(int(x) for x in a.frame_range))
