import bpy
A=bpy.data.objects['Maya']
for t in A.animation_data.nla_tracks:
    for s in t.strips:
        a=s.action; print("STRIP", t.name, s.name, s.frame_start, s.frame_end, a.name, len(a.fcurves) if hasattr(a,'fcurves') else '-', getattr(s,'action_slot',None) and s.action_slot.identifier, s.mute, s.influence)
for n in ['P_Sit','P_Leap','Run']:
    a=bpy.data.actions[n]; print("ACT", n, a.frame_range[:], [sl.identifier for sl in a.slots] if hasattr(a,'slots') else '', len(a.layers) if hasattr(a,'layers') else '')
    try:
        fc=list(a.fcurves)[:3]; print("  fc", [(f.data_path, f.array_index, len(f.keyframe_points)) for f in fc])
    except Exception as e: print("  err", e)
S=bpy.context.scene
for f in (50,209):
    S.frame_set(f); pb=A.pose.bones['UpperLeg.L']; print("F",f, tuple(round(v,2) for v in pb.rotation_quaternion), tuple(round(v,2) for v in A.pose.bones['UpperArm.L'].rotation_quaternion))
