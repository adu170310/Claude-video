"""Build reel3.blend: "The 11:59pm log" - every shot of the 20 s reel in one scene.
Run:  blender -b --factory-startup -P scripts/build_scene.py
Shots (30 fps): S1 0-90 sofa | S2 90-180 realisation | S3a 180-240 leap | S3b 240-300 sprint |
S3c 300-360 slide + dive | S4 360-450 tap | S5a 450-525 collapse | S5b 525-600 confetti (end card added in assembly)."""
import bpy, math, os, random
from mathutils import Vector, Quaternion, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda *p: os.path.join(ROOT, "assets", *p)
OUT_BLEND = os.path.join(ROOT, "reel3.blend")
FPS, FRAMES = 30, 600
random.seed(11)

# ---------------------------------------------------------------- colour helpers (sRGB hex -> linear)
def lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def hexc(h, a=1.0):
    h = h.lstrip("#"); return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)
ORANGE, PINK, CHAR = hexc("FFAD01"), hexc("FC0464"), hexc("101013")
WHITE, CREAM = hexc("F4F1EC"), hexc("FFE9B8")

def mat(name, color, rough=0.45, metal=0.0, coat=0.25, sss=0.0, emit=None, emit_str=0.0, img=None, nrm=None, rimg=None, scale=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], o.inputs[0])
    b.inputs["Base Color"].default_value = color; b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.25
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.9, 0.35, 0.2); b.inputs["Subsurface Scale"].default_value = 0.03
    if emit:
        b.inputs["Emission Color"].default_value = emit; b.inputs["Emission Strength"].default_value = emit_str
    if img or nrm or rimg:
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale); nt.links.new(tc.outputs["UV"], mp.inputs[0])
        def tex(path, cs):
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True)
            t.image.colorspace_settings.name = cs; nt.links.new(mp.outputs[0], t.inputs[0]); return t
        if img: nt.links.new(tex(img, "sRGB").outputs[0], b.inputs["Base Color"])
        if rimg: nt.links.new(tex(rimg, "Non-Color").outputs[0], b.inputs["Roughness"])
        if nrm:
            nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.6
            nt.links.new(tex(nrm, "Non-Color").outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return m

def emission_mat(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = color; e.inputs[1].default_value = strength; nt.links.new(e.outputs[0], o.inputs[0]); return m

# ---------------------------------------------------------------- geometry helpers (bevelled = premium)
def bevel(o, w=0.03, seg=3):
    md = o.modifiers.new("Bevel", "BEVEL"); md.width = w; md.segments = seg; md.limit_method = "ANGLE"
    md.harden_normals = False
    for p in o.data.polygons: p.use_smooth = True
    sm = o.modifiers.new("Smooth", "NODES") if False else None
    return o

def box(name, size, loc, m, bev=0.03, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.scale = size; bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(m)
    if bev: bevel(o, bev)
    return o

def cyl(name, r, d, loc, m, verts=48, rot=(0, 0, 0), bev=0.01):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(m)
    if bev: bevel(o, bev)
    else:
        for p in o.data.polygons: p.use_smooth = True
    return o

def sphere(name, r, loc, m, scale=(1, 1, 1), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o

def key_vis(o, frames_on):
    """frames_on: list of (start, end) inclusive ranges where o (and its children) render."""
    for ch in o.children: key_vis(ch, frames_on)
    o.hide_render = True; o.keyframe_insert("hide_render", frame=0)
    for s, e in frames_on:
        o.hide_render = False; o.keyframe_insert("hide_render", frame=s)
        o.hide_render = True; o.keyframe_insert("hide_render", frame=e + 1)
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = "CONSTANT"

# ---------------------------------------------------------------- scene setup
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = "BLENDER_EEVEE_NEXT"
S.render.fps = FPS; S.frame_start, S.frame_end = 0, FRAMES - 1
S.render.resolution_x, S.render.resolution_y = 1080, 1920
S.render.use_motion_blur = True; S.render.motion_blur_shutter = 0.5
ev = S.eevee; ev.taa_render_samples = 48
for attr, val in (("use_raytracing", True), ("ray_tracing_method", "SCREEN"), ("use_shadows", True),
                  ("shadow_ray_count", 2), ("shadow_step_count", 8), ("use_gtao", True), ("gtao_distance", 0.6),
                  ("fast_gi_method", "GLOBAL_ILLUMINATION"), ("horizon_quality", 0.5)):
    try: setattr(ev, attr, val)
    except Exception: pass
try: ev.ray_tracing_options.resolution_scale = "2"
except Exception: pass
S.view_settings.view_transform = "AgX"
try: S.view_settings.look = "AgX - Punchy"
except Exception:
    try: S.view_settings.look = "Punchy"
    except Exception: pass
S.view_settings.exposure = 0.2

# world: Poly Haven HDRI, low, for soft reflections
W = bpy.data.worlds.new("World"); S.world = W; W.use_nodes = True; wn = W.node_tree
env = wn.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(A("polyhaven", "studio_small_09_1k.hdr"))
bg = wn.nodes["Background"]; bg.inputs[1].default_value = 0.35; wn.links.new(env.outputs[0], bg.inputs[0])

# ---------------------------------------------------------------- the flat (night)
M = dict(
    floor=mat("Floor", (1, 1, 1, 1), rough=0.35, coat=0.3, img=A("polyhaven", "laminate_floor_02_diff_1k.jpg"),
              nrm=A("polyhaven", "laminate_floor_02_nor_gl_1k.jpg"), rimg=A("polyhaven", "laminate_floor_02_rough_1k.jpg"), scale=2.0),
    wall=mat("Wall", hexc("E9DCCD"), rough=0.8, coat=0.0),
    wall2=mat("WallAccent", hexc("2A2A33"), rough=0.7, coat=0.0),
    sofa=mat("Sofa", CHAR, rough=0.65, coat=0.05, nrm=A("polyhaven", "fabric_pattern_07_nor_gl_1k.jpg"), scale=3.0),
    cush=mat("Cushion", ORANGE, rough=0.6, coat=0.05, nrm=A("polyhaven", "fabric_pattern_07_nor_gl_1k.jpg"), scale=3.0),
    cush2=mat("Cushion2", PINK, rough=0.6, coat=0.05, nrm=A("polyhaven", "fabric_pattern_07_nor_gl_1k.jpg"), scale=3.0),
    wood=mat("Wood", hexc("B07A4F"), rough=0.4, coat=0.4),
    white=mat("Gloss White", WHITE, rough=0.3, coat=0.5),
    black=mat("Gloss Black", CHAR, rough=0.25, coat=0.6),
    metal=mat("Metal", hexc("C9C9C9"), rough=0.25, metal=1.0, coat=0.0),
    rug=mat("Rug", hexc("F2E6D6"), rough=0.9, coat=0.0, nrm=A("polyhaven", "fabric_pattern_07_nor_gl_1k.jpg"), scale=6.0),
    plant=mat("Plant", hexc("2F7D4A"), rough=0.5, coat=0.2),
    pot=mat("Pot", ORANGE, rough=0.35, coat=0.5),
)
box("Floor", (12, 10, 0.1), (0, 1.5, -0.05), M["floor"], bev=0)
box("BackWall", (12, 0.2, 4.0), (0, 5.1, 2.0), M["wall"], bev=0)
box("LeftWall", (0.2, 10, 4.0), (-4.6, 1.5, 2.0), M["wall"], bev=0)
box("RightWall", (0.2, 10, 4.0), (6.0, 1.5, 2.0), M["wall2"], bev=0)
box("Ceiling", (12, 10, 0.1), (0, 1.5, 4.0), M["wall"], bev=0)
# window cut: build back wall around an opening (x 0.9..3.9, z 0.8..3.4)
bpy.data.objects.remove(bpy.data.objects["BackWall"])
for nm, sz, lc in (("BW_L", (5.5, 0.2, 4.0), (-1.85, 5.1, 2.0)), ("BW_R", (2.1, 0.2, 4.0), (4.95, 5.1, 2.0)),
                   ("BW_B", (3.0, 0.2, 0.8), (2.4, 5.1, 0.4)), ("BW_T", (3.0, 0.2, 0.6), (2.4, 5.1, 3.7))):
    box(nm, sz, lc, M["wall"], bev=0)
for nm, sz, lc in (("Frame_B", (3.1, 0.3, 0.08), (2.4, 5.05, 0.8)), ("Frame_T", (3.1, 0.3, 0.08), (2.4, 5.05, 3.4)),
                   ("Frame_L", (0.08, 0.3, 2.66), (0.88, 5.05, 2.1)), ("Frame_R", (0.08, 0.3, 2.66), (3.92, 5.05, 2.1)),
                   ("Frame_M", (0.05, 0.25, 2.6), (2.4, 5.05, 2.1))):
    box(nm, sz, lc, M["black"], bev=0.015)

# mini Dubai skyline outside (stylised, emissive windows)
sky = bpy.data.materials.new("NightSky"); sky.use_nodes = True; nt = sky.node_tree; nt.nodes.clear()
o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); cr = nt.nodes.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].color = hexc("140A2E"); cr.color_ramp.elements[1].color = hexc("4A1C55")
cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[1].position = 0.0
cr.color_ramp.elements[1].position = 0.75; cr.color_ramp.elements[0].position = 0.1
nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs[2], cr.inputs[0])
nt.links.new(cr.outputs[0], e.inputs[0]); e.inputs[1].default_value = 1.0; nt.links.new(e.outputs[0], o.inputs[0])
bpy.ops.mesh.primitive_plane_add(size=1, location=(2.4, 40, 12), rotation=(math.pi / 2, 0, 0)); p = bpy.context.object
p.name = "SkyCard"; p.scale = (90, 40, 1); p.data.materials.append(sky)

def tower_mat(name, base, lit):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    br = nt.nodes.new("ShaderNodeTexBrick"); tc = nt.nodes.new("ShaderNodeTexCoord")
    br.inputs["Scale"].default_value = 9.0; br.inputs["Mortar Size"].default_value = 0.05
    br.inputs["Color1"].default_value = lit; br.inputs["Color2"].default_value = hexc("1A1A26"); br.inputs["Mortar"].default_value = base
    br.offset = 0.0; br.squash = 1.0
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    b.inputs["Base Color"].default_value = base; b.inputs["Roughness"].default_value = 0.35
    nt.links.new(br.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 2.2
    nt.links.new(b.outputs[0], o.inputs[0]); return m
TM1, TM2 = tower_mat("TowerA", hexc("1B1B2B"), hexc("FFC76B")), tower_mat("TowerB", hexc("202033"), hexc("9FD8FF"))
for i in range(26):
    x = -14 + i * 1.25 + random.uniform(-0.3, 0.3); y = random.uniform(18, 30); h = random.uniform(5, 22)
    w = random.uniform(1.2, 2.6)
    box(f"Tower{i}", (w, w, h), (x, y, h / 2), random.choice((TM1, TM2)), bev=0.08)
# needle tower silhouette (generic stylised supertall)
for j, (r, z0, z1) in enumerate(((2.2, 0, 14), (1.6, 14, 24), (1.1, 24, 32), (0.6, 32, 38), (0.18, 38, 46))):
    cyl(f"Spire{j}", r, z1 - z0, (2.6, 26, (z0 + z1) / 2), TM1, verts=6, bev=0.05)
mstr = emission_mat("Moon", hexc("FFF2D6"), 6.0); sphere("Moon", 1.4, (-6, 38, 26), mstr)

# furniture: sofa (facing -Y), coffee table, rug, side table, clock, lamp, plant, TV glow
SOFA_Y, SEAT_Z = 3.4, 0.48
box("Sofa_Base", (2.6, 1.0, 0.42), (-0.3, SOFA_Y, 0.25), M["sofa"], bev=0.08)
box("Sofa_Back", (2.6, 0.28, 0.75), (-0.3, SOFA_Y + 0.42, 0.75), M["sofa"], bev=0.1)
box("Sofa_ArmL", (0.26, 1.0, 0.62), (-1.6, SOFA_Y, 0.4), M["sofa"], bev=0.1)
box("Sofa_ArmR", (0.26, 1.0, 0.62), (1.0, SOFA_Y, 0.4), M["sofa"], bev=0.1)
box("Seat_L", (1.15, 0.78, 0.16), (-0.9, SOFA_Y - 0.05, SEAT_Z), M["sofa"], bev=0.07)
box("Seat_R", (1.15, 0.78, 0.16), (0.3, SOFA_Y - 0.05, SEAT_Z), M["sofa"], bev=0.07)
box("Cushion_A", (0.5, 0.18, 0.45), (-1.2, SOFA_Y + 0.22, 0.85), M["cush"], bev=0.08, rot=(0.25, 0, 0.15))
box("Cushion_B", (0.5, 0.18, 0.45), (0.65, SOFA_Y + 0.22, 0.85), M["cush2"], bev=0.08, rot=(0.25, 0, -0.2))
for x in (-1.5, 0.9):
    for y in (SOFA_Y - 0.4, SOFA_Y + 0.4): cyl("SofaLeg", 0.03, 0.08, (x, y, 0.04), M["wood"], bev=0)
cyl("Rug", 1.9, 0.02, (-0.3, 1.7, 0.01), M["rug"], verts=64, bev=0.008)
box("Table_Top", (1.3, 0.6, 0.06), (-0.3, 1.75, 0.42), M["wood"], bev=0.025)
for x in (-0.85, 0.25):
    for y in (1.5, 2.0): cyl("TableLeg", 0.025, 0.4, (x, y, 0.2), M["black"], bev=0)
# side table with the phone (destination of the sprint)
cyl("Side_Top", 0.32, 0.05, (4.6, 0.9, 0.72), M["white"], bev=0.015)
cyl("Side_Stem", 0.04, 0.7, (4.6, 0.9, 0.35), M["metal"], bev=0)
cyl("Side_Foot", 0.2, 0.03, (4.6, 0.9, 0.015), M["metal"], bev=0.01)
# floor lamp (practical)
cyl("Lamp_Stem", 0.02, 1.5, (-2.3, 4.2, 0.75), M["metal"], bev=0)
cyl("Lamp_Base", 0.18, 0.04, (-2.3, 4.2, 0.02), M["black"], bev=0.01)
shade = emission_mat("LampShade", hexc("FFD49A"), 4.0)
cyl("Lamp_Shade", 0.22, 0.3, (-2.3, 4.2, 1.6), shade, bev=0)
cyl("Pot", 0.2, 0.36, (-3.8, 4.4, 0.18), M["pot"], bev=0.02)
for i in range(7):
    sphere("Leaf", 0.22, (-3.8 + random.uniform(-0.15, 0.15), 4.4 + random.uniform(-0.1, 0.1), 0.55 + i * 0.12),
           M["plant"], scale=(0.6, 1.2, 0.35))

# wall clock (above the sofa, left of the window) - hands keyed to 11:58 -> 11:59
CLK = Vector((-0.9, 4.98, 2.55))
cyl("Clock_Rim", 0.36, 0.06, CLK, M["black"], rot=(math.pi / 2, 0, 0), bev=0.015)
cyl("Clock_Face", 0.32, 0.065, CLK + Vector((0, -0.005, 0)), M["white"], rot=(math.pi / 2, 0, 0), bev=0)
for k in range(12):
    a = k * math.tau / 12; L = 0.07 if k % 3 == 0 else 0.04
    box("Tick", (0.018, 0.01, L), CLK + Vector((0.25 * math.sin(a), -0.04, 0.25 * math.cos(a))), M["black"], bev=0, rot=(0, a, 0))
def hand(name, length, width, m):
    bpy.ops.object.empty_add(location=CLK + Vector((0, -0.05, 0))); piv = bpy.context.object; piv.name = name + "_Pivot"
    h = box(name, (width, 0.012, length), CLK + Vector((0, -0.05, length / 2 - 0.03)), m, bev=0.004)
    h.parent = piv; h.matrix_parent_inverse = piv.matrix_world.inverted(); return piv
red = mat("ClockRed", PINK, rough=0.3)
HR, MN, SC = hand("HourHand", 0.17, 0.03, M["black"]), hand("MinHand", 0.26, 0.02, M["black"]), hand("SecHand", 0.27, 0.008, red)
def set_clock(frame, h, m, s):
    HR.rotation_euler = (0, math.radians((h % 12 + m / 60) * 30), 0); HR.keyframe_insert("rotation_euler", frame=frame)
    MN.rotation_euler = (0, math.radians((m + s / 60) * 6), 0); MN.keyframe_insert("rotation_euler", frame=frame)
    SC.rotation_euler = (0, math.radians(s * 6), 0); SC.keyframe_insert("rotation_euler", frame=frame)
# story clock: 11:58:00 at f0 ... compressed so 11:59:59 lands on the tap (f405)
set_clock(0, 11, 58, 0); set_clock(180, 11, 58, 50); set_clock(405, 11, 59, 59); set_clock(599, 12, 0, 6)
for piv in (HR, MN, SC):
    for fc in piv.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = "LINEAR"

# phone on the side table: plain orange->pink glow + tick only (no invented app UI)
PH = Vector((4.6, 0.9, 0.755))
phone = box("Phone", (0.08, 0.16, 0.012), PH, M["black"], bev=0.005)
scr = bpy.data.materials.new("PhoneScreen"); scr.use_nodes = True; nt = scr.node_tree; nt.nodes.clear()
o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); cr = nt.nodes.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].color = ORANGE; cr.color_ramp.elements[1].color = PINK
nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs[1], cr.inputs[0]); nt.links.new(cr.outputs[0], e.inputs[0])
e.inputs[1].default_value = 0.4; nt.links.new(e.outputs[0], o.inputs[0])
e.inputs[1].keyframe_insert("default_value", frame=395); e.inputs[1].default_value = 6.0; e.inputs[1].keyframe_insert("default_value", frame=402)
bpy.ops.mesh.primitive_plane_add(size=1, location=PH + Vector((0, 0, 0.0065))); s = bpy.context.object
s.name = "PhoneScreen"; s.scale = (0.072, 0.15, 1); s.data.materials.append(scr)
# tick mark: two bevelled bars, pops in at 11:59:59
tickm = emission_mat("Tick", (1, 1, 1, 1), 8.0)
bpy.ops.object.empty_add(location=PH + Vector((0, 0, 0.01))); TK = bpy.context.object; TK.name = "TickPivot"
def bar(name, p0, p1, th=0.007):
    p0, p1 = Vector(p0), Vector(p1); mid = (p0 + p1) / 2; d = p1 - p0
    b = box(name, (d.length + th, th, 0.003), PH + Vector((mid.x, mid.y, 0.01)), tickm, bev=0.0015, rot=(0, 0, math.atan2(d.y, d.x)))
    b.parent = TK; b.matrix_parent_inverse = TK.matrix_world.inverted(); return b
bar("Tick1", (-0.022, 0.002, 0), (-0.008, -0.014, 0)); bar("Tick2", (-0.008, -0.014, 0), (0.024, 0.026, 0))
TK.scale = (0.001,) * 3; TK.keyframe_insert("scale", frame=402)
TK.scale = (1.3,) * 3; TK.keyframe_insert("scale", frame=407); TK.scale = (1,) * 3; TK.keyframe_insert("scale", frame=411)

# ---------------------------------------------------------------- Maya (Quaternius Ultimate Modular Women - Casual, CC0)
with bpy.data.libraries.load(A("quaternius", "Casual.blend"), link=False) as (src, dst):
    dst.objects = [n for n in src.objects]; dst.actions = list(src.actions)
for ob in dst.objects:
    if ob: S.collection.objects.link(ob)
ARM = bpy.data.objects["CharacterArmature"]; ARM.name = "Maya"
if ARM.animation_data:
    ARM.animation_data.action = None
    for t in list(ARM.animation_data.nla_tracks): ARM.animation_data.nla_tracks.remove(t)
for pb_ in ARM.pose.bones:
    pb_.rotation_quaternion = (1, 0, 0, 0); pb_.location = (0, 0, 0)
IKS = [c_ for pb_ in ARM.pose.bones for c_ in pb_.constraints if c_.type == "IK"]
print("IK constraints:", [(c_.id_data.name, c_.name) for c_ in IKS])
def ik(v):
    for c_ in IKS: c_.influence = v
skin = mat("Maya_Skin", hexc("C98F6E"), rough=0.5, coat=0.1, sss=0.25)
top = mat("Maya_Top_Pink", PINK, rough=0.5, coat=0.15)
legs = mat("Maya_Leggings_Charcoal", CHAR, rough=0.55, coat=0.1)
shoes = mat("Maya_Socks_White", WHITE, rough=0.6, coat=0.05)
hair = mat("Maya_Hair", hexc("2B1B14"), rough=0.35, coat=0.4)
eyes = mat("Maya_Eyes", hexc("1A1010"), rough=0.2, coat=0.6)
REMAP = {"Skin": skin, "White": top, "Orange": legs, "Grey": shoes, "Hair_Brown": hair, "Hair_Blond": hair, "Brown": eyes}
for ob in bpy.data.objects:
    if ob.type == "MESH" and ob.parent == ARM:
        for i, sl in enumerate(ob.material_slots):
            if sl.material and sl.material.name in REMAP: ob.material_slots[i].material = REMAP[sl.material.name]
        for p in ob.data.polygons: p.use_smooth = True

def bone_attach(obj, bone):
    obj.parent = ARM; obj.parent_type = "BONE"; obj.parent_bone = bone
    pb = ARM.pose.bones[bone]
    obj.matrix_parent_inverse = (ARM.matrix_world @ Matrix.Translation(pb.tail) @ pb.matrix.to_3x3().to_4x4()).inverted()

# high ponytail + pink hair tie (on the Head bone), oversized white headphones (on the Neck bone)
bpy.context.view_layer.update()
pt = sphere("Maya_Ponytail", 0.075, (0, 0.11, 1.80), hair, scale=(0.75, 0.9, 1.9)); pt.rotation_euler = (math.radians(-35), 0, 0)
tie = cyl("Maya_HairTie", 0.045, 0.03, (0, 0.085, 1.87), top, rot=(math.radians(-35), 0, 0), bev=0.008)
for o in (pt, tie): bone_attach(o, "Head")
hp_m = mat("Headphones_White", WHITE, rough=0.25, coat=0.7)
bpy.ops.mesh.primitive_torus_add(major_radius=0.105, minor_radius=0.016, location=(0, -0.03, 1.5), rotation=(math.radians(15), 0, 0))
band = bpy.context.object; band.name = "Maya_Headphones_Band"; band.data.materials.append(hp_m)
for p in band.data.polygons: p.use_smooth = True
cups = [cyl(f"Maya_Headphones_Cup{s}", 0.055, 0.04, (s * 0.1, -0.08, 1.47), hp_m, rot=(0, math.pi / 2, 0), bev=0.012) for s in (-1, 1)]
for o in [band] + cups: bone_attach(o, "Neck")

# ---------------------------------------------------------------- posing by world-space aiming
def upd(): bpy.context.view_layer.update()
def aim(bone, d):
    """Rotate pose bone so it points along world direction d (keeps roll as close as possible)."""
    pb = ARM.pose.bones[bone]; upd()
    cur = (ARM.matrix_world.to_3x3() @ (pb.tail - pb.head)).normalized()
    q = cur.rotation_difference(Vector(d).normalized())
    mw = ARM.matrix_world @ pb.matrix
    loc = mw.to_translation(); rot = (q.to_matrix() @ mw.to_3x3()).normalized()
    if bone.startswith("Foot."):
        shin = ARM.pose.bones["LowerLeg" + bone[4:]]; loc = ARM.matrix_world @ shin.tail
    newm = Matrix.Translation(loc) @ rot.to_4x4()
    pb.matrix = ARM.matrix_world.inverted() @ newm; upd()

def rest():
    for pb in ARM.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    upd()

POSE_BONES = [b.name for b in ARM.pose.bones]
def capture(name):
    act = bpy.data.actions.new(name)
    ARM.animation_data_create(); old = ARM.animation_data.action; ARM.animation_data.action = act
    for pb in ARM.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=1); pb.keyframe_insert("location", frame=1)
    ARM.animation_data.action = old; act.use_fake_user = True; return act

def pose(name, spec, obj_rot=(0, 0, 0)):
    """spec: {bone: world_dir}. Object rotation is applied while aiming so directions are true world dirs."""
    ik(0.0); rest(); ARM.rotation_euler = obj_rot; upd()
    order = ["Hips", "Abdomen", "Torso", "Chest", "Neck", "Head", "UpperArm.L", "LowerArm.L", "Wrist.L", "UpperArm.R",
             "LowerArm.R", "Wrist.R", "UpperLeg.L", "LowerLeg.L", "Foot.L", "UpperLeg.R", "LowerLeg.R", "Foot.R"]
    for b in order:
        if b in spec: aim(b, spec[b])
    for side in (".L", ".R"):          # every pose plants each foot at its own ankle
        if "Foot" + side not in spec:
            shin = ARM.pose.bones["LowerLeg" + side]; aim("Foot" + side, tuple(ARM.matrix_world.to_3x3() @ (shin.tail - shin.head)))
    a = capture(name); ARM.rotation_euler = (0, 0, 0); rest(); ik(1.0); return a

D = lambda x, y, z: (x, y, z)
P_SIT = pose("P_Sit", {"Chest": D(0, 0.25, 1), "Head": D(0, -0.1, 1),
    "UpperLeg.L": D(0.12, -1, -0.05), "LowerLeg.L": D(0.05, -0.15, -1), "Foot.L": D(0, -1, 0),
    "UpperLeg.R": D(-0.12, -1, -0.05), "LowerLeg.R": D(-0.05, -0.15, -1), "Foot.R": D(0, -1, 0),
    "UpperArm.L": D(0.35, -0.2, -1), "LowerArm.L": D(-0.4, -1, 0.05),
    "UpperArm.R": D(-0.3, -0.25, -1), "LowerArm.R": D(0.15, -0.35, 1), "Wrist.R": D(0.2, -0.3, 1)})
P_SHOCK = pose("P_Shock", {"Chest": D(0, -0.2, 1), "Head": D(0, -0.35, 1),
    "UpperLeg.L": D(0.15, -1, 0.05), "LowerLeg.L": D(0.25, -0.3, -1), "Foot.L": D(0, -1, 0.2),
    "UpperLeg.R": D(-0.15, -1, 0.05), "LowerLeg.R": D(-0.25, -0.3, -1), "Foot.R": D(0, -1, 0.2),
    "UpperArm.L": D(0.8, -0.2, 0.6), "LowerArm.L": D(0.3, -0.3, 1), "Wrist.L": D(0.3, -0.2, 1),
    "UpperArm.R": D(-0.8, -0.2, 0.6), "LowerArm.R": D(-0.3, -0.3, 1), "Wrist.R": D(-0.3, -0.2, 1)})
# leap toward +X (her right side, screen right in the side cameras); body faces +X during the action shots
P_LEAP = pose("P_Leap", {"Chest": D(0.45, 0, 1), "Head": D(0.3, 0, 1),
    "UpperLeg.L": D(0.9, 0, -0.3), "LowerLeg.L": D(1, 0, 0.1), "Foot.L": D(0.2, 0, -1),
    "UpperLeg.R": D(-0.6, 0, -0.8), "LowerLeg.R": D(-1, 0, 0.3), "Foot.R": D(-0.3, 0, -1),
    "UpperArm.L": D(0.6, 0.2, 0.8), "LowerArm.L": D(0.6, 0, 1), "UpperArm.R": D(-0.7, -0.2, 0.6), "LowerArm.R": D(-0.2, 0, 1)},
    obj_rot=(0, 0, math.radians(90)))
P_SLIDE = pose("P_Slide", {"Chest": D(-0.25, 0, 1), "Head": D(0.1, 0, 1),
    "UpperLeg.L": D(0.25, 0.35, -1), "LowerLeg.L": D(0.1, 0.2, -1), "Foot.L": D(1, 0.3, 0),
    "UpperLeg.R": D(-0.25, -0.35, -1), "LowerLeg.R": D(-0.1, -0.2, -1), "Foot.R": D(1, -0.3, 0),
    "UpperArm.L": D(0, 1, 0.25), "LowerArm.L": D(0.2, 1, 0.4), "UpperArm.R": D(0, -1, 0.25), "LowerArm.R": D(0.2, -1, 0.4)},
    obj_rot=(0, 0, math.radians(90)))
# superman dive: object pitched so the body is near horizontal, arms reaching to +X
P_DIVE = pose("P_Dive", {"Chest": D(1, 0, 0.15), "Head": D(1, 0, 0.35),
    "UpperArm.L": D(1, 0.25, 0.1), "LowerArm.L": D(1, 0.1, 0.05), "UpperArm.R": D(1, -0.25, 0.1), "LowerArm.R": D(1, -0.1, 0.05),
    "UpperLeg.L": D(-1, 0.08, 0.1), "LowerLeg.L": D(-1, 0.05, 0.3), "UpperLeg.R": D(-1, -0.08, 0.05), "LowerLeg.R": D(-1, -0.05, 0.2)},
    obj_rot=(0, math.radians(75), math.radians(90)))
# tap: right arm reaching down to the phone, index extended
P_TAP = pose("P_Tap", {"Chest": D(0.5, 0, 1), "Head": D(0.6, 0, 0.6), "UpperArm.R": D(0.55, -0.35, -0.6),
    "LowerArm.R": D(0.7, -0.1, -0.6), "Wrist.R": D(0.6, 0, -0.8), "Index1.R": D(0.6, 0, -0.8), "Index2.R": D(0.6, 0, -0.8),
    "UpperArm.L": D(-0.2, 0.3, -1), "LowerArm.L": D(0.2, 0.2, -1),
    "UpperLeg.L": D(0.1, 0.1, -1), "UpperLeg.R": D(-0.2, -0.1, -1)}, obj_rot=(0, 0, math.radians(90)))
# lying on her back, fists up in triumph (body axis along -X, so the overhead camera frames her diagonally)
P_LIE = pose("P_LieWin", {"Chest": D(-1, 0, 0), "Head": D(-1, 0, 0.12),
    "UpperArm.L": D(-0.7, -0.75, 0.1), "LowerArm.L": D(-0.6, -0.3, 0.75), "UpperArm.R": D(-0.7, 0.75, 0.1), "LowerArm.R": D(-0.6, 0.3, 0.75),
    "UpperLeg.L": D(1, -0.3, 0), "LowerLeg.L": D(1, -0.2, 0.05), "Foot.L": D(0.1, 0, 1),
    "UpperLeg.R": D(1, 0.25, 0.25), "LowerLeg.R": D(0.6, 0.2, -0.5), "Foot.R": D(0.2, 0, 1)},
    obj_rot=(0, math.radians(-90), 0))

# ---------------------------------------------------------------- NLA: action strips with 6-10 frame blends
ARM.animation_data_create(); ARM.animation_data.action = None
tracks = [ARM.animation_data.nla_tracks.new() for _ in range(2)]
def strip(track, act, start, end, blend=8, repeat=None, scale=None, act_start=None):
    t = tracks[track]; st = t.strips.new(act.name + f"_{start}", int(start), act)
    if act_start is not None: st.action_frame_start = act_start
    if repeat: st.repeat = repeat
    if scale: st.scale = scale
    if repeat is None: st.frame_end = end
    bl = blend if track == 1 else 0
    st.blend_in = min(bl, (end - start) / 2); st.blend_out = min(bl, (end - start) / 2)
    st.extrapolation = "NOTHING"; st.blend_type = "REPLACE"; return st
ACT = bpy.data.actions
# alternate tracks so neighbouring strips can overlap and cross-blend (no T-pose frames anywhere)
strip(0, P_SIT, -10, 104, blend=0)
strip(1, P_SHOCK, 96, 184, blend=8)
strip(0, P_LEAP, 176, 244, blend=8)
strip(1, ACT["Run"], 236, 304, blend=8, repeat=68 / 24)
strip(0, P_SLIDE, 296, 330, blend=8)
strip(1, P_DIVE, 322, 364, blend=8)
strip(0, P_TAP, 356, 454, blend=8)
strip(1, ACT["Death"], 446, 486, blend=8)
strip(0, P_LIE, 478, 610, blend=8)

# object root motion (keeps the in-place Run cycle from foot-sliding: travel = stride x cycles)
def okey(f, loc, rot=(0, 0, 0)):
    ARM.location = loc; ARM.rotation_euler = [math.radians(r) for r in rot]
    ARM.keyframe_insert("location", frame=f); ARM.keyframe_insert("rotation_euler", frame=f)
SEAT_OFF = SEAT_Z + 0.06 - 1.0   # hips at seat height
SH = (-0.55, SOFA_Y - 0.15, SEAT_OFF)
# S1 + S2 on the sofa (S2: jolts forward/up as she remembers)
okey(0, SH); okey(104, SH); okey(130, (-0.55, SOFA_Y - 0.28, SEAT_OFF + 0.14)); okey(179, (-0.55, SOFA_Y - 0.3, SEAT_OFF + 0.12))
# S3a leap over the coffee table, travelling +X, arc peaks over the table
okey(180, (-1.7, 1.75, 0.0), (0, 0, 90)); okey(209, (-0.3, 1.75, 0.8), (0, 0, 90)); okey(239, (1.1, 1.75, 0.0), (0, 0, 90))
# S3b sprint along the room (Run cycle 24f, 2.5 cycles; ~2.8 m per cycle = no foot slide)
okey(240, (-2.6, 0.2, 0.0), (0, 0, 90)); okey(299, (4.3, 0.2, 0.0), (0, 0, 90))
# S3c sock-slide then slow-motion dive toward the side table
okey(300, (0.4, 0.9, 0.0), (0, 0, 90)); okey(326, (2.2, 0.9, 0.0), (0, 0, 90))
okey(332, (2.35, 0.9, 0.4), (0, 75, 90)); okey(359, (3.5, 0.9, 0.85), (0, 75, 90))
# S4 standing at the side table, reaching down
okey(360, (4.12, 0.95, 0.0), (0, 0, 90)); okey(449, (4.15, 0.95, 0.0), (0, 0, 90))
# S5 collapse to the floor on her back, then stay down
okey(450, (2.4, 1.6, 0.0)); okey(480, (2.4, 1.6, 0.0)); okey(488, (2.4, 1.6, 0.12), (0, -90, 0)); okey(599, (2.4, 1.6, 0.12), (0, -90, 0))
CUTS = (180, 240, 300, 360, 450)
IKON = [(236, 300), (446, 482)]
for f in range(-10, 611, 1):
    pass
def ik_key(f, v):
    for c_ in IKS:
        c_.influence = v; c_.keyframe_insert("influence", frame=f)
ik_key(0, 0.0)
for a_, b_ in IKON:
    ik_key(a_ - 1, 0.0); ik_key(a_ + 6, 1.0); ik_key(b_ - 6, 1.0); ik_key(b_, 0.0)
for fc in ARM.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = "CONSTANT" if int(round(k.co[0])) + 1 in CUTS else "BEZIER"

# ---------------------------------------------------------------- props that move: popcorn
bowl_m = mat("Bowl", ORANGE, rough=0.3, coat=0.6); pop_m = mat("Popcorn", CREAM, rough=0.7, coat=0.0, sss=0.1)
def popcorn_bowl(name, loc):
    bpy.ops.object.empty_add(location=loc); root = bpy.context.object; root.name = name
    b = cyl(name + "_Bowl", 0.16, 0.1, loc, bowl_m, bev=0.02); b.parent = root; b.matrix_parent_inverse = root.matrix_world.inverted()
    for i in range(22):
        a = random.uniform(0, math.tau); r = random.uniform(0, 0.12)
        k = sphere(name + "_K", 0.025, loc + Vector((r * math.cos(a), r * math.sin(a), 0.05 + random.uniform(0, 0.04))), pop_m, scale=(1, 0.8, 0.9), seg=10)
        k.parent = root; k.matrix_parent_inverse = root.matrix_world.inverted()
    return root
lap = popcorn_bowl("PopcornLap", Vector((0, 0, 0)))
lap.parent = ARM; lap.parent_type = "BONE"; lap.parent_bone = "Hips"; upd()
pb = ARM.pose.bones["Hips"]; lap.matrix_parent_inverse = Matrix.Identity(4)
lap.location = (0, -0.05, 0.16); lap.rotation_euler = (math.radians(90), 0, 0)
key_vis(lap, [(0, 104)])
fly = popcorn_bowl("PopcornFly", Vector((-0.55, SOFA_Y - 0.55, 0.72)))
key_vis(fly, [(105, 184)])
fly.keyframe_insert("location", frame=105); fly.keyframe_insert("rotation_euler", frame=105)
fly.location = (-0.35, SOFA_Y - 0.95, 1.55); fly.rotation_euler = (math.radians(130), math.radians(30), 0); fly.keyframe_insert("location", frame=132); fly.keyframe_insert("rotation_euler", frame=132)
fly.location = (-0.1, SOFA_Y - 1.4, 0.05); fly.rotation_euler = (math.radians(180), math.radians(50), 0); fly.keyframe_insert("location", frame=160); fly.keyframe_insert("rotation_euler", frame=160)
# loose kernels bursting up
for i in range(28):
    k = sphere("Kernel", 0.025, (-0.55, SOFA_Y - 0.55, 0.75), pop_m, seg=10); key_vis(k, [(105, 184)])
    k.keyframe_insert("location", frame=106)
    k.location = (-0.55 + random.uniform(-0.6, 0.6), SOFA_Y - 0.55 + random.uniform(-0.7, 0.3), random.uniform(1.3, 2.1)); k.keyframe_insert("location", frame=128 + random.randint(0, 8))
    k.location = (k.location.x + random.uniform(-0.2, 0.2), k.location.y - 0.3, 0.02); k.keyframe_insert("location", frame=165 + random.randint(0, 10))

# confetti over the floor for S5 (brand colours)
conf_ms = [mat(f"Confetti{i}", c, rough=0.4, coat=0.3) for i, c in enumerate((ORANGE, PINK, WHITE, hexc("FFD36B")))]
for i in range(140):
    bpy.ops.mesh.primitive_plane_add(size=0.06, location=(2.4 + random.uniform(-1.4, 1.4), 1.6 + random.uniform(-1.0, 1.0), 3.6 + random.uniform(0, 1.5)))
    c = bpy.context.object; c.name = "Confetti"; c.scale = (1, 0.5, 1); c.data.materials.append(random.choice(conf_ms))
    key_vis(c, [(470, 599)])
    c.rotation_euler = [random.uniform(0, 6.28) for _ in range(3)]
    c.keyframe_insert("location", frame=470); c.keyframe_insert("rotation_euler", frame=470)
    c.location.z = random.uniform(0.02, 1.6); c.location.x += random.uniform(-0.3, 0.3)
    c.rotation_euler = [r + random.uniform(4, 12) for r in c.rotation_euler]
    c.keyframe_insert("location", frame=599); c.keyframe_insert("rotation_euler", frame=599)
    for fc in c.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            if kp.interpolation != "CONSTANT": kp.interpolation = "LINEAR"

# ---------------------------------------------------------------- lighting: key / fill / rim + practicals
def light(name, kind, loc, energy, color, size=1.0, target=None, spot=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color[:3]
    if kind == "AREA": ld.shape = "DISK"; ld.size = size
    if kind == "SPOT": ld.spot_size = math.radians(spot or 45); ld.spot_blend = 0.6
    try: ld.use_soft_falloff = True
    except Exception: pass
    o = bpy.data.objects.new(name, ld); S.collection.objects.link(o); o.location = loc
    if target is not None:
        c = o.constraints.new("TRACK_TO"); c.target = target; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    return o
def target(name, loc):
    t = bpy.data.objects.new(name, None); S.collection.objects.link(t); t.location = loc; return t
T_SOFA, T_ROOM = target("T_Sofa", (-0.4, SOFA_Y, 1.0)), target("T_Room", (1.6, 1.4, 0.6))
warm, cool, rimc = hexc("FFD2A6"), hexc("9EC3FF"), hexc("FF6FA8")
light("Key", "AREA", (-2.4, -0.6, 3.3), 650, warm, size=2.0, target=T_SOFA)
fill = light("Fill_TV", "AREA", (0.4, -2.2, 1.1), 160, cool, size=1.6, target=T_SOFA)   # TV glow from camera side, flickers
for f in range(0, 180, 6):
    fill.data.energy = 160 * random.uniform(0.7, 1.15); fill.data.keyframe_insert("energy", frame=f)
light("Rim", "SPOT", (1.8, 5.6, 3.0), 900, rimc, target=T_SOFA, spot=50)
light("Rim2", "SPOT", (5.6, 3.8, 3.0), 700, rimc, target=T_ROOM, spot=60)
light("Room_Key", "AREA", (2.6, -1.4, 3.6), 450, warm, size=2.5, target=T_ROOM)
light("Lamp_Pt", "POINT", (-2.3, 4.2, 1.6), 120, hexc("FFC27A"), size=0.2)
light("Phone_Glow", "POINT", (4.6, 0.9, 0.9), 0.0, ORANGE, size=0.05)
pg = bpy.data.lights["Phone_Glow"]; pg.energy = 2; pg.keyframe_insert("energy", frame=395); pg.energy = 40; pg.keyframe_insert("energy", frame=402)

# ---------------------------------------------------------------- cameras (35-50 mm, DoF, eased dolly / push-ins)
def camera(name, lens, keys, focus, fstop=2.8, track=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_fit = "AUTO"
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.focus_object = focus
    c = bpy.data.objects.new(name, cd); S.collection.objects.link(c)
    tgt = target(name + "_Aim", keys[0][2])
    con = c.constraints.new("TRACK_TO"); con.target = tgt; con.track_axis = "TRACK_NEGATIVE_Z"; con.up_axis = "UP_Y"
    for f, loc, aimp in keys:
        c.location = loc; c.keyframe_insert("location", frame=f); tgt.location = aimp; tgt.keyframe_insert("location", frame=f)
    if track is not None: con.target = track
    return c
head_target = bpy.data.objects.new("Maya_HeadFocus", None); S.collection.objects.link(head_target)
head_target.parent = ARM; head_target.parent_type = "BONE"; head_target.parent_bone = "Head"
chest_target = bpy.data.objects.new("Maya_ChestFocus", None); S.collection.objects.link(chest_target)
chest_target.parent = ARM; chest_target.parent_type = "BONE"; chest_target.parent_bone = "Chest"
phone_focus = target("PhoneFocus", PH)
CAMS = [
 (0,   camera("C1_Sofa", 40, [(0, (-0.25, 0.75, 1.2), (-0.55, SOFA_Y, 1.0)), (89, (-0.35, 1.35, 1.15), (-0.55, SOFA_Y, 1.0))], chest_target, 3.2)),
 (90,  camera("C2_Realise", 45, [(90, (-0.5, 1.75, 1.3), (-0.55, SOFA_Y, 1.25)), (118, (-0.52, 2.2, 1.32), (-0.55, SOFA_Y, 1.3)), (179, (-0.52, 2.3, 1.32), (-0.55, SOFA_Y, 1.3))], head_target, 2.4)),
 (180, camera("C3a_Leap", 35, [(180, (-0.9, -2.3, 0.95), (-0.9, 1.75, 0.9)), (239, (0.3, -2.1, 0.95), (0.3, 1.75, 0.9))], chest_target, 3.2, track=chest_target)),
 (240, camera("C3b_Sprint", 40, [(240, (-2.4, -2.7, 1.05), (-2.4, 0.2, 0.9)), (299, (4.0, -2.7, 1.05), (4.0, 0.2, 0.9))], chest_target, 3.2, track=chest_target)),
 (300, camera("C3c_Dive", 35, [(300, (5.4, -0.9, 0.55), (1.0, 0.9, 0.6)), (359, (5.3, -0.7, 0.7), (3.4, 0.9, 0.8))], chest_target, 2.4, track=chest_target)),
 (360, camera("C4_Tap", 50, [(360, (4.95, 0.35, 1.15), PH), (449, (4.85, 0.55, 1.0), PH)], phone_focus, 2.2)),
 (450, camera("C5a_Collapse", 35, [(450, (2.0, -1.5, 1.7), (2.2, 1.6, 0.8)), (524, (1.9, -0.9, 2.2), (1.7, 1.6, 0.3))], chest_target, 3.2, track=chest_target)),
 (525, camera("C5b_Confetti", 40, [(525, (1.45, 1.6, 3.3), (1.45, 1.6, 0.0)), (599, (1.45, 1.6, 2.8), (1.45, 1.6, 0.0))], chest_target, 4.0)),
]
top = bpy.data.objects["C5b_Confetti"]; top.constraints.clear(); top.rotation_euler = (0, 0, math.radians(90))
for f, c in CAMS:
    mk = S.timeline_markers.new(c.name, frame=f); mk.camera = c
S.camera = CAMS[0][1]

# ---------------------------------------------------------------- compositor: bloom
S.use_nodes = True; ct = S.node_tree; ct.nodes.clear()
rl = ct.nodes.new("CompositorNodeRLayers"); gl = ct.nodes.new("CompositorNodeGlare"); co = ct.nodes.new("CompositorNodeComposite")
try: gl.glare_type = "BLOOM"
except Exception: gl.glare_type = "FOG_GLOW"
try: gl.quality = "MEDIUM"
except Exception: pass
for attr, val in (("threshold", 0.9), ("mix", -0.6), ("size", 7)):
    try: setattr(gl, attr, val)
    except Exception:
        try: gl.inputs[attr.capitalize()].default_value = val
        except Exception: pass
ct.links.new(rl.outputs["Image"], gl.inputs["Image"]); ct.links.new(gl.outputs["Image"], co.inputs["Image"])

S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGB"
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("SAVED", OUT_BLEND)
