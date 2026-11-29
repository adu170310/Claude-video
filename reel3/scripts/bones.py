import bpy
arm=bpy.data.objects['CharacterArmature']; mw=arm.matrix_world
for n in ['Root','Hips','Chest','Neck','Head','UpperArm.L','Wrist.L','UpperLeg.L','LowerLeg.L','Foot.L','UpperArm.R']:
    b=arm.data.bones[n]; print("B", n, tuple(round(v,3) for v in mw@b.head_local), tuple(round(v,3) for v in mw@b.tail_local), arm.pose.bones[n].rotation_mode)
print("ARMROT", tuple(arm.rotation_euler), tuple(arm.location))
