import bpy
from mathutils import Vector
A=bpy.data.objects['Maya']; S=bpy.context.scene
for f in (50,209,345,505):
    S.frame_set(f)
    out=[]
    for b in ('Chest','UpperLeg.L','UpperLeg.R','LowerLeg.L','UpperArm.L'):
        pb=A.pose.bones[b]; d=(A.matrix_world.to_3x3()@(pb.tail-pb.head)).normalized(); out.append(f"{b}:{d.x:+.2f},{d.y:+.2f},{d.z:+.2f}")
    print("F",f, tuple(round(r,2) for r in A.rotation_euler), " ".join(out))
for t in A.animation_data.nla_tracks:
    for s in t.strips:
        if 170<s.frame_start<260 or 170<s.frame_end<260: print("S", t.name, s.name, s.frame_start, s.frame_end, s.blend_in, s.blend_out, s.repeat, s.scale)
