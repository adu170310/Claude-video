"""Shared Blender helpers for the Athlo "In this town" reel.

Look: EEVEE, AgX (Punchy), HDRI + key/fill/rim, ray-traced reflections/AO, bloom via compositor Glare.
Everything is built from code so every shot can be re-rendered:  blender -b -P scripts/build.py -- <shot> <quality>
"""
import math, os, random
import bpy, bmesh
from mathutils import Vector, Matrix, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets_dl")
CHARS = os.path.join(ASSETS, "quaternius_uacp", "glTF")
HDRI = os.path.join(ASSETS, "polyhaven")
FPS = 30


# ---------------------------------------------------------------- colour
def srgb(h):
    """'#RRGGBB' -> linear RGBA tuple."""
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, 1.0)


ORANGE, PINK, CHAR, OFF = "#FFAD01", "#FC0464", "#101013", "#F4F2EC"
SKINS = ["#A86F4C", "#8A5A3C", "#E0B08A", "#C68863", "#6E4630", "#F1C7A5"]


# ---------------------------------------------------------------- scene / render
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = FPS
    s.unit_settings.system = "METRIC"
    return s


QUALITY = {
    #          res scale, samples, motion blur, raytrace, shadows res
    "board":    (0.5, 16, False, True, 1.0),
    "animatic": (0.25, 4, False, False, 0.5),
    "final":    (1.0, 48, True, True, 1.0),
}


def setup_render(s, quality="board"):
    scale, samples, mb, rt, shres = QUALITY[quality]
    s.render.engine = "BLENDER_EEVEE"
    s.render.resolution_x, s.render.resolution_y = 1080, 1920
    s.render.resolution_percentage = int(scale * 100)
    e = s.eevee
    e.taa_render_samples = samples
    e.use_shadows = quality != "animatic"      # animatic is a timing check: skip shadows (3x faster on CPU)
    e.shadow_resolution_scale = shres
    e.use_raytracing = rt                    # screen-space reflections + AO-like GI
    e.ray_tracing_method = "SCREEN"
    e.use_fast_gi = True                     # horizon-scan ambient occlusion / GI
    e.fast_gi_distance = 2.0
    e.ray_tracing_options.resolution_scale = "2" if quality != "final" else "1"
    s.render.use_motion_blur = mb
    s.render.motion_blur_shutter = 0.5
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Punchy"
    s.view_settings.exposure = -0.35
    s.render.film_transparent = False
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.compression = 30
    compositor(s, quality)


def compositor(s, quality):
    ng = bpy.data.node_groups.new("Grade", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    n = ng.nodes
    rl = n.new("CompositorNodeRLayers")
    gl = n.new("CompositorNodeGlare")
    gl.inputs["Type"].default_value = "Bloom"
    gl.inputs["Threshold"].default_value = 0.85
    gl.inputs["Strength"].default_value = 0.55
    gl.inputs["Size"].default_value = 0.6
    out = n.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ng.links.new(gl.outputs["Image"], out.inputs[0])
    s.compositing_node_group = ng


def world_hdri(s, name, strength=1.0, rot=0.0, bg_strength=None):
    w = bpy.data.worlds.new("World")
    s.world = w
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value[2] = rot
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(HDRI, name + ".hdr"))
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return w


def area_light(name, loc, target, power, color="#FFFFFF", size=4.0):
    l = bpy.data.lights.new(name, "AREA")
    l.energy = power
    l.color = srgb(color)[:3]
    l.size = size
    l.use_shadow = True
    l.shadow_maximum_resolution = 0.02      # soft stylised shadows; far cheaper on EEVEE's virtual shadow maps
    o = bpy.data.objects.new(name, l)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    look_at(o, target)
    return o


def sun(name, rot, power, color="#FFFFFF", angle=3.0):
    l = bpy.data.lights.new(name, "SUN")
    l.energy = power
    l.color = srgb(color)[:3]
    l.angle = math.radians(angle)       # soft shadows
    l.shadow_maximum_resolution = 0.03
    o = bpy.data.objects.new(name, l)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


def three_point(target, key=("#FFE2B8", 900), fill=("#BFD6FF", 250), rim=("#FFB27A", 700), scale=1.0, yaw=0.0):
    """Key / fill / rim area lights around a subject point."""
    t = Vector(target)
    R = Matrix.Rotation(math.radians(yaw), 4, "Z")
    k = area_light("Key", t + R @ Vector((-3.5, -4.5, 4.0)) * scale, t, key[1] * scale ** 2, key[0], 3 * scale)
    f = area_light("Fill", t + R @ Vector((4.5, -3.0, 2.0)) * scale, t, fill[1] * scale ** 2, fill[0], 5 * scale)
    r = area_light("Rim", t + R @ Vector((1.0, 5.0, 3.5)) * scale, t, rim[1] * scale ** 2, rim[0], 2 * scale)
    f.data.use_shadow = False                # fill and rim only shape light; key + sun carry the shadows
    r.data.use_shadow = False
    for o in (k, f, r):
        if o.data.energy <= 0:
            bpy.data.objects.remove(o)
    return k, f, r


def look_at(o, target):
    d = Vector(target) - o.location
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


# ---------------------------------------------------------------- materials
_mats = {}


def mat(name, color, rough=0.42, spec=0.5, coat=0.12, sss=0.0, emit=None, emit_strength=0.0, metal=0.0, alpha=1.0):
    key = (name, color, rough, emit, emit_strength, alpha)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = srgb(color)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Specular IOR Level"].default_value = spec
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = 0.25
    p.inputs["Metallic"].default_value = metal
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
        p.inputs["Subsurface Scale"].default_value = 0.03
    if emit:
        p.inputs["Emission Color"].default_value = srgb(emit)
        p.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 1:
        p.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    _mats[key] = m
    return m


def gradient_emission(name, c1=ORANGE, c2=PINK, strength=4.0, axis="Y"):
    """Emissive orange->pink gradient (phone screen / glow)."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = srgb(c1)
    ramp.color_ramp.elements[1].color = srgb(c2)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs[axis], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def window_mat(name, wall, glass="#2A3A4A", lit="#FFD9A0", lit_strength=0.0, scale=(6, 10)):
    """Building facade: window grid from a brick texture on object coordinates."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value = 0.45
    p.inputs["Coat Weight"].default_value = 0.1
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.06
    br.inputs["Brick Width"].default_value = 1.0 / scale[0]
    br.inputs["Row Height"].default_value = 1.0 / scale[1]
    br.inputs["Color1"].default_value = srgb(glass)
    br.inputs["Color2"].default_value = srgb(glass)
    br.inputs["Mortar"].default_value = srgb(wall)
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], p.inputs["Base Color"])
    # glass is glossier than the wall
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    nt.links.new(br.outputs["Fac"], inv.inputs[1])
    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = 0.55; rmap.inputs["To Max"].default_value = 0.12
    nt.links.new(inv.outputs[0], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], p.inputs["Roughness"])
    if lit_strength:
        p.inputs["Emission Color"].default_value = srgb(lit)
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = lit_strength
        nt.links.new(inv.outputs[0], mul.inputs[0])
        nt.links.new(mul.outputs[0], p.inputs["Emission Strength"])
    return m


# ---------------------------------------------------------------- primitives (all bevelled)
def _link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def _finish(o, material, bevel, segs=3):
    if material:
        o.data.materials.append(material)
    if bevel:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = segs
        b.limit_method = "ANGLE"
        b.harden_normals = False
    for p in o.data.polygons:
        p.use_smooth = True
    if bevel:
        o.modifiers.new("Smooth", "WEIGHTED_NORMAL").keep_sharp = True
    return o


def box(name, size, loc, material=None, bevel=0.04, rot=(0, 0, 0), segs=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    o.scale = size
    o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]
    # apply scale so bevel width is in metres
    o.data.transform(Matrix.Diagonal((*size, 1)))
    o.scale = (1, 1, 1)
    return _finish(o, material, bevel, segs)


def cyl(name, r, h, loc, material=None, bevel=0.02, verts=32, rot=(0, 0, 0), r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=h)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]
    return _finish(o, material, bevel)


def sphere(name, r, loc, material=None, scale=(1, 1, 1), segs=32):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2, radius=r)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    o.location = loc
    o.scale = scale
    return _finish(o, material, 0)


def torus(name, R, r, loc, material=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=64, minor_segments=16, location=loc,
                                     rotation=[math.radians(a) for a in rot])
    o = bpy.context.active_object
    o.name = name
    return _finish(o, material, 0)


def plane(name, size, loc, material=None, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me))
    o.data.transform(Matrix.Diagonal((size[0], size[1], 1, 1)))
    o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]
    return _finish(o, material, 0)


# ---------------------------------------------------------------- keyframing with easing
def key(o, path, frame, value, interp="BEZIER", ease="AUTO"):
    setattr(o, path, value) if not isinstance(path, tuple) else None
    o.keyframe_insert(data_path=path, frame=frame)
    if o.animation_data and o.animation_data.action:
        for fc in _fcurves(o.animation_data.action):
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    if kp.co[0] == frame:
                        kp.interpolation = interp
                        kp.easing = ease
                        kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def _fcurves(action):
    """Blender 5 layered actions: collect fcurves from every channelbag."""
    out = []
    if hasattr(action, "fcurves") and not hasattr(action, "layers"):
        return list(action.fcurves)
    for layer in action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def anim(o, path, keys, interp="BEZIER"):
    """keys: [(frame, value), ...]; BEZIER with auto-clamped handles = eased in/out."""
    for f, v in keys:
        setattr(o, path, v)
        o.keyframe_insert(data_path=path, frame=f)
    for fc in _fcurves(o.animation_data.action):
        if fc.data_path == path:
            for kp in fc.keyframe_points:
                kp.interpolation = interp
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def pop(o, f0, dur=8, overshoot=1.15, final=None):
    """Scale-in pop with overshoot (springy)."""
    final = Vector(final or o.scale)
    anim(o, "scale", [(f0 - 1, final * 0.001), (f0, final * 0.001), (f0 + dur * 0.6, final * overshoot), (f0 + dur, final)])


# ---------------------------------------------------------------- camera
def camera(lens=40, fstop=2.8, focus=None, sensor=36):
    c = bpy.data.cameras.new("Cam")
    c.lens = lens
    c.sensor_width = sensor
    c.dof.use_dof = True
    c.dof.aperture_fstop = fstop
    o = _link(bpy.data.objects.new("Cam", c))
    bpy.context.scene.camera = o
    if focus is not None:
        if isinstance(focus, bpy.types.Object):
            c.dof.focus_object = focus
        else:
            c.dof.focus_distance = focus
    return o


def cam_move(cam, keys, target=None, target_keys=None):
    """Eased dolly: keys [(frame, (x,y,z))]. Aims at an empty that can also move."""
    anim(cam, "location", keys)
    if target is not None or target_keys:
        t = bpy.data.objects.new("CamTarget", None)
        _link(t)
        if target_keys:
            anim(t, "location", target_keys)
        else:
            t.location = target
        c = cam.constraints.new("TRACK_TO")
        c.target = t
        c.track_axis = "TRACK_NEGATIVE_Z"
        c.up_axis = "UP_Y"
        return t


# ---------------------------------------------------------------- characters
def _islands(bm, faces):
    faces = set(faces)
    seen, out = set(), []
    for f in faces:
        if f in seen:
            continue
        stack, isl = [f], []
        seen.add(f)
        while stack:
            g = stack.pop()
            isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h in faces and h not in seen:
                        seen.add(h)
                        stack.append(h)
        out.append(isl)
    return out


def _face_shape_keys(mesh_obj, face_mat_index):
    """Blink + BrowsSad + BrowsUp shape keys from the face-detail islands (eyes / brows)."""
    me = mesh_obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    faces = [f for f in bm.faces if f.material_index == face_mat_index]
    isl = _islands(bm, faces)
    if len(isl) < 2:
        bm.free()
        return
    info = []
    for i in isl:
        vs = {v for f in i for v in f.verts}
        c = sum((v.co for v in vs), Vector()) / len(vs)
        info.append((c, [v.index for v in vs]))
    bm.free()
    up_axis = 2  # mesh is Z-up after glTF import (armature carries the rotation)
    zs = sorted(info, key=lambda t: t[0][up_axis], reverse=True)
    brows, eyes = (zs[:2], zs[2:4]) if len(zs) >= 4 else ([], zs[:2])
    mesh_obj.shape_key_add(name="Basis", from_mix=False)
    co = [v.co.copy() for v in me.vertices]
    blink = mesh_obj.shape_key_add(name="Blink", from_mix=False)
    for c, idx in eyes:
        for i in idx:
            p = co[i]
            blink.data[i].co = Vector((p.x, p.y, c[up_axis] + (p[up_axis] - c[up_axis]) * 0.12))
    if brows:
        sad = mesh_obj.shape_key_add(name="BrowsSad", from_mix=False)
        up = mesh_obj.shape_key_add(name="BrowsUp", from_mix=False)
        for c, idx in brows:
            side = 1 if c.x > 0 else -1
            for i in idx:
                p = co[i]
                inner = -(p.x - c.x) * side          # >0 towards the nose
                lift = 0.35 * max(inner, 0) + 0.0
                sad.data[i].co = Vector((p.x, p.y, p.z + lift * 0.8 - 0.01))
                up.data[i].co = Vector((p.x, p.y, p.z + 0.05))


def character(model, name, palette, height=1.75, loc=(0, 0, 0), rot_z=0.0, shoes=None, subdiv=1):
    """Import a Quaternius glTF character, restyle it and return (armature, mesh, actions{name: action})."""
    before_actions = set(bpy.data.actions)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CHARS, model + ".gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    meshes = [o for o in new if o.type == "MESH"]
    body = max(meshes, key=lambda o: len(o.data.vertices))
    for o in meshes:
        if o is not body:
            bpy.data.objects.remove(o)
    arm.name, body.name = name, name + "_body"
    acts = {}
    for a in bpy.data.actions:
        if a not in before_actions:
            base = a.name.split(".")[0].split("|")[-1]
            a.name = f"{name}_{base}"
            a.use_fake_user = True
            acts[base] = a
    if arm.animation_data:
        arm.animation_data.action = None
        for t in list(arm.animation_data.nla_tracks):   # importer adds one track per clip
            arm.animation_data.nla_tracks.remove(t)
    # restyle materials
    for i, slot in enumerate(body.material_slots):
        base = slot.material.name.split(".")[0]
        col = palette.get(base)
        if base == "Skin":
            m = mat(f"{name}_Skin", palette.get("Skin", "#A86F4C"), rough=0.5, spec=0.35, coat=0.0, sss=0.25)
        elif base == "Face":
            m = mat(f"{name}_Eyes", palette.get("Face", "#17171C"), rough=0.15, coat=0.6)
            face_idx = i
        elif col:
            m = mat(f"{name}_{base}", col, rough=palette.get("rough", 0.45))
        else:
            m = mat(f"{name}_{base}", palette.get("other", "#2A2A30"), rough=0.45)
        slot.material = m
    # white trainers: verts near the ground in rest pose get their own material
    if shoes:
        sm = mat(f"{name}_Shoes", shoes, rough=0.35, coat=0.3)
        body.data.materials.append(sm)
        si = len(body.data.materials) - 1
        zs = [v.co.z for v in body.data.vertices]
        z0, z1 = min(zs), max(zs)
        cut = z0 + (z1 - z0) * 0.085
        skin_idx = next(i for i, s in enumerate(body.material_slots) if s.material.name.endswith("_Skin"))
        for p in body.data.polygons:
            if p.material_index == skin_idx and all(body.data.vertices[v].co.z < cut for v in p.vertices):
                p.material_index = si
    # glTF ships every face split apart: weld it so smoothing/subdivision work
    bm = bmesh.new(); bm.from_mesh(body.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(body.data); bm.free()
    # drop the imported custom normals (they keep it faceted), smooth + one subdivision for rounder forms
    with bpy.context.temp_override(object=body, active_object=body, selected_objects=[body]):
        try:
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
        except Exception as e:
            print("normals", e)
    for p in body.data.polygons:
        p.use_smooth = True
    if subdiv:
        sd = body.modifiers.new("Subd", "SUBSURF")
        sd.levels = 0
        sd.render_levels = subdiv
        # keep the armature first in the stack
        with bpy.context.temp_override(object=body):
            bpy.ops.object.modifier_move_to_index(modifier="Subd", index=len(body.modifiers) - 1)
    try:
        _face_shape_keys(body, face_idx)
    except Exception as e:
        print("shape keys skipped", e)
    # normalise height
    bpy.context.view_layer.update()
    bb = [body.matrix_world @ Vector(c) for c in body.bound_box]
    h = max(v.z for v in bb) - min(v.z for v in bb)
    f = height / h
    arm.scale = arm.scale * f
    bpy.context.view_layer.update()
    arm.location = loc
    arm.rotation_euler[2] = math.radians(rot_z)
    return arm, body, acts


def blink(body, frames):
    """Quick blinks at the given frames."""
    kb = body.data.shape_keys and body.data.shape_keys.key_blocks.get("Blink")
    if not kb:
        return
    for f in frames:
        for ff, v in ((f - 1, 0), (f + 1, 1), (f + 3, 1), (f + 5, 0)):
            kb.value = v
            kb.keyframe_insert("value", frame=ff)


def shape(body, keyname, keys):
    kb = body.data.shape_keys and body.data.shape_keys.key_blocks.get(keyname)
    if not kb:
        return
    for f, v in keys:
        kb.value = v
        kb.keyframe_insert("value", frame=f)


def play(arm, acts, clips, blend=8):
    """Sequence actions with NLA strips and crossfades.
    clips: [(action_name, start_frame, end_frame, speed=1.0, offset=0)] ; strips alternate tracks, the upper track
    blends in and out so there is never a T-pose frame."""
    ad = arm.animation_data_create()   # keep any active action (root motion / pose layer) on top of the NLA
    tracks = [ad.nla_tracks.new(), ad.nla_tracks.new()]
    tracks[0].name, tracks[1].name = "A", "B"
    n = len(clips)
    for i, c in enumerate(clips):
        name, s, e = c[0], c[1], c[2]
        speed = c[3] if len(c) > 3 else 1.0
        off = c[4] if len(c) > 4 else 0
        a = acts[name]
        a0, a1 = a.frame_range
        s_eff = s - (blend if i > 0 else 0)
        e_eff = e + (blend if i < n - 1 else 0)
        tr = tracks[i % 2]
        st = tr.strips.new(f"{name}_{i}", int(s_eff), a)
        if speed < 0.01:                       # freeze one pose (offset = frame in the action)
            st.action_frame_start = a0 + off
            st.action_frame_end = a0 + off + 0.1
            st.scale = 1.0
            st.repeat = max(1.0, (e_eff - s_eff) / 0.1)
        else:
            st.action_frame_start = a0 + off
            st.action_frame_end = a1
            st.scale = 1.0 / speed
            st.repeat = max(0.01, (e_eff - s_eff) / max(1e-3, (a1 - a0 - off) / speed))
        st.frame_end = e_eff
        st.extrapolation = "HOLD" if i == 0 else ("HOLD_FORWARD" if i == n - 1 else "NOTHING")
        if i % 2 == 1:
            st.blend_in = blend
            if i < n - 1:
                st.blend_out = blend
        st.use_auto_blend = False
    return tracks


def hold_pose(arm, acts, name, frame_in_action, start, end):
    """Freeze one frame of an action (e.g. sitting) for a range."""
    a = acts[name]
    ad = arm.animation_data_create()
    tr = ad.nla_tracks.new()
    st = tr.strips.new(f"hold_{name}", int(start), a)
    st.action_frame_start = frame_in_action
    st.action_frame_end = frame_in_action + 0.01
    st.frame_end = end
    st.extrapolation = "HOLD_FORWARD"
    return tr


def attach(obj, arm, bone, offset=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Parent a prop to a bone (head of the bone + offset in bone space)."""
    obj.parent = arm
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    obj.location = offset
    obj.rotation_euler = [math.radians(a) for a in rot]
    obj.scale = (scale, scale, scale)
    return obj


def walk_path(arm, keys):
    """Move a character along points at constant speed (in-place cycles): keys [(frame, (x,y,z))].
    Linear on purpose: steady ground speed is what stops feet sliding."""
    for f, p in keys:
        arm.location = p
        arm.keyframe_insert("location", frame=f)
    for fc in _fcurves(arm.animation_data.action):
        if fc.data_path == "location":
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    # face direction of travel
    (f0, p0), (f1, p1) = keys[0], keys[-1]
    d = Vector(p1) - Vector(p0)
    arm.rotation_euler[2] = math.atan2(d.x, -d.y)   # rigs walk towards local -Y


def measure_speed(arm, acts, name):
    """Ground speed (m/s) of an in-place locomotion cycle: how fast the planted foot moves backwards."""
    s = bpy.context.scene
    ad = arm.animation_data_create()
    old = ad.action
    a = acts[name]
    ad.action = a
    try:
        ad.action_slot = a.slots[0]
    except Exception:
        pass
    a0, a1 = [int(x) for x in a.frame_range]
    pb = arm.pose.bones.get("Foot.L")
    pts = []
    for f in range(a0, a1 + 1):
        s.frame_set(f)
        w = arm.matrix_world @ pb.head
        pts.append((f, w.copy()))
    ad.action = old
    zmin = min(p.z for _, p in pts)
    lim = zmin + 0.25 * (max(p.z for _, p in pts) - zmin)
    best, run = [], []
    for f, p in pts + pts:                      # two cycles so a stance phase can wrap
        if p.z < lim:
            run.append(p)
        else:
            if len(run) > len(best): best = run
            run = []
    if len(run) > len(best): best = run
    if len(best) < 2:
        return 1.1
    return (best[-1] - best[0]).length / (len(best) - 1) * FPS


# ---------------------------------------------------------------- environment kit
def ground(color="#E9D6B4", size=400, z=0):
    g = plane("Ground", (size, size), (0, 0, z), mat("Sand", color, rough=0.9, spec=0.2, coat=0))
    return g


def palm(name, loc, h=6.0, lean=8, seed=0):
    rnd = random.Random(seed)
    trunk_m = mat("PalmTrunk", "#8A6A48", rough=0.85, coat=0)
    leaf_m = mat("PalmLeaf", "#3E8E4E", rough=0.55, coat=0.15)
    segs = 7
    x, y, z = loc
    parts = []
    lx = math.sin(math.radians(lean))
    for i in range(segs):
        r = 0.22 - i * 0.012
        zz = z + (i + 0.5) * h / segs
        parts.append(cyl(f"{name}_t{i}", r, h / segs * 1.02, (x + lx * (zz - z) * (zz - z) / h * 0.5, y, zz), trunk_m,
                         bevel=0.04, verts=12, r2=r * 0.85))
    top = Vector((x + lx * h * 0.5, y, z + h))
    for k in range(8):
        a = k / 8 * math.tau + rnd.uniform(-0.2, 0.2)
        fr = sphere(f"{name}_f{k}", 1.0, top, leaf_m, scale=(1.6, 0.32, 0.06), segs=16)
        fr.rotation_euler = (0, math.radians(28 + rnd.uniform(-8, 8)), a)
        fr.location = top + Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, -0.35))
        fr.rotation_euler = (math.radians(rnd.uniform(-6, 6)), math.radians(25), a)
        parts.append(fr)
    sphere(f"{name}_c", 0.35, top, trunk_m)
    return parts


def building(name, loc, w, d, h, wall="#EADBC4", glass="#30465C", lit=0.0, bevel=0.25, rows=None):
    m = window_mat(name + "_m", wall, glass, lit_strength=lit, scale=(max(2, int(w / 1.6)), rows or max(2, int(h / 1.4))))
    return box(name, (w, d, h), (loc[0], loc[1], loc[2] + h / 2), m, bevel=bevel)


def spire_tower(name, loc, h=60, base=7, wall="#E8E4DC", glass="#34506A"):
    """Generic stepped spire (storybook skyline hero) — not a replica of any real building."""
    parts = []
    tiers = 6
    z = loc[2]
    for i in range(tiers):
        f = 1 - i / tiers
        th = h * 0.13 * (1.15 - i * 0.05)
        w = base * f
        parts.append(building(f"{name}_{i}", (loc[0], loc[1], z), w, w, th, wall, glass, bevel=min(0.4, w * 0.08)))
        z += th
    parts.append(cyl(f"{name}_needle", 0.35, h - (z - loc[2]), (loc[0], loc[1], z + (h - (z - loc[2])) / 2),
                     mat("Needle", wall, rough=0.3, metal=0.3), r2=0.05, verts=16))
    return parts


def lamp(name, loc, h=4.0, on=0.0):
    pole = cyl(name + "_p", 0.07, h, (loc[0], loc[1], loc[2] + h / 2), mat("LampPole", CHAR, rough=0.4), verts=12)
    head = sphere(name + "_h", 0.22, (loc[0], loc[1], loc[2] + h + 0.1),
                  mat("LampGlobe" + ("On" if on else ""), "#FFF4DD", rough=0.2, emit="#FFD9A0", emit_strength=on))
    return pole, head


def bench(name, loc, rot=0, seat=0.30):
    wood = mat("BenchWood", "#C98B52", rough=0.6)
    metal = mat("BenchMetal", CHAR, rough=0.35, metal=0.4)
    R = Matrix.Rotation(math.radians(rot), 4, "Z")
    o = Vector(loc)
    parts = [box(name + "_seat", (1.8, 0.5, 0.08), o + R @ Vector((0, 0, seat)), wood, 0.025, rot=(0, 0, rot)),
             box(name + "_back", (1.8, 0.06, 0.42), o + R @ Vector((0, 0.27, seat + 0.36)), wood, 0.025, rot=(-8, 0, rot))]
    for sx in (-0.75, 0.75):
        parts.append(box(name + f"_leg{sx}", (0.08, 0.5, seat - 0.02), o + R @ Vector((sx, 0, (seat - 0.02) / 2)), metal, 0.02, rot=(0, 0, rot)))
    return parts


def padel_court(name="Court", loc=(0, 0, 0), floor="#2E6FD8", lines="#F4F2EC", lit=0.0):
    """10 x 20 m padel court: blue turf, white lines, glass back walls, mesh sides, net."""
    x, y, z = loc
    parts = [box(name + "_floor", (10, 20, 0.06), (x, y, z + 0.03), mat("CourtTurf", floor, rough=0.8, coat=0), 0.02)]
    lm = mat("CourtLines", lines, rough=0.6, coat=0)
    for (sx, sy, px, py) in [(10, 0.06, 0, -10 + 0.03), (10, 0.06, 0, 10 - 0.03), (0.06, 20, -5 + 0.03, 0), (0.06, 20, 5 - 0.03, 0),
                             (10, 0.06, 0, -6.95), (10, 0.06, 0, 6.95), (0.06, 13.9, 0, 0)]:
        parts.append(box(name + "_l", (sx, sy, 0.012), (x + px, y + py, z + 0.066), lm, 0))
    glass = mat("Glass", "#CFE6F2", rough=0.05, spec=0.8, coat=0.3, alpha=0.18)
    frame = mat("Frame", CHAR, rough=0.35, metal=0.5)
    for sy in (-1, 1):
        parts.append(box(name + "_gb", (10, 0.04, 3.0), (x, y + sy * 10, z + 1.5), glass, 0.01))
        for gx in (-5, -2.5, 0, 2.5, 5):
            parts.append(box(name + "_post", (0.08, 0.08, 3.0), (x + gx, y + sy * 10, z + 1.5), frame, 0.015))
        parts.append(box(name + "_top", (10.1, 0.08, 0.08), (x, y + sy * 10, z + 3.0), frame, 0.015))
        for sx in (-1, 1):
            parts.append(box(name + "_gs", (0.04, 4, 3.0), (x + sx * 5, y + sy * 8, z + 1.5), glass, 0.01))
    fence = mat("Fence", CHAR, rough=0.4, metal=0.4, alpha=0.35)
    for sx in (-1, 1):
        parts.append(box(name + "_mesh", (0.03, 12, 2.0), (x + sx * 5, y, z + 1.0), fence, 0.0))
        for gy in range(-6, 7, 3):
            parts.append(box(name + "_mp", (0.07, 0.07, 3.0), (x + sx * 5, y + gy, z + 1.5), frame, 0.015))
    net = mat("Net", "#1A1A1E", rough=0.7, alpha=0.55)
    parts.append(box(name + "_net", (10, 0.02, 0.88), (x, y, z + 0.44 + 0.06), net, 0))
    parts.append(box(name + "_band", (10, 0.05, 0.06), (x, y, z + 0.92), mat("NetBand", OFF, rough=0.5), 0.01))
    if lit:
        for sx in (-1, 1):
            for sy in (-1, 1):
                lamp(name + "_fl", (x + sx * 5.3, y + sy * 9.5, z), h=5.5, on=lit)
    return parts


def football_pitch(name, loc, w=18, l=30):
    x, y, z = loc
    parts = [box(name + "_grass", (w, l, 0.05), (x, y, z + 0.025), mat("Grass", "#4FA35A", rough=0.85, coat=0), 0.02)]
    lm = mat("PitchLines", OFF, rough=0.6, coat=0)
    for (sx, sy, px, py) in [(w - 1, 0.08, 0, -l / 2 + 0.5), (w - 1, 0.08, 0, l / 2 - 0.5), (0.08, l - 1, -w / 2 + 0.5, 0),
                             (0.08, l - 1, w / 2 - 0.5, 0), (w - 1, 0.08, 0, 0)]:
        parts.append(box(name + "_l", (sx, sy, 0.01), (x + px, y + py, z + 0.055), lm, 0))
    parts.append(torus(name + "_circle", 3.0, 0.05, (x, y, z + 0.055), lm))
    for sy in (-1, 1):
        gm = mat("Goal", OFF, rough=0.3, coat=0.4)
        gy = y + sy * (l / 2 - 0.5)
        for gx in (-2, 2):
            parts.append(cyl(name + "_gp", 0.06, 2.0, (x + gx, gy, z + 1.0), gm, verts=12))
        parts.append(cyl(name + "_gb", 0.06, 4.1, (x, gy, z + 2.0), gm, verts=12, rot=(0, 90, 0)))
    return parts


def pool(name, loc, w=10, l=16):
    x, y, z = loc
    edge = mat("PoolEdge", OFF, rough=0.5)
    water = mat("Water", "#2FB6D8", rough=0.04, spec=0.9, coat=0.5, alpha=0.82)
    parts = [box(name + "_edge", (w + 1.6, l + 1.6, 0.3), (x, y, z + 0.15), edge, 0.06),
             box(name + "_basin", (w, l, 0.2), (x, y, z + 0.21), mat("PoolTile", "#7FD3E6", rough=0.3), 0.0),
             box(name + "_water", (w, l, 0.02), (x, y, z + 0.29), water, 0.0)]
    for i in range(1, 4):
        parts.append(box(name + "_lane", (0.08, l - 0.5, 0.03), (x - w / 2 + i * w / 4, y, z + 0.31), mat("Lane", PINK if i % 2 else ORANGE, rough=0.4), 0.01))
    return parts


def racket(name, color=CHAR, face=ORANGE):
    """Padel racket from primitives: solid perforated head + short handle."""
    head = cyl(name + "_head", 0.13, 0.03, (0, 0, 0), mat("RacketFace", face, rough=0.35, coat=0.4), bevel=0.012, verts=40, rot=(90, 0, 0))
    head.scale = (1.0, 1.0, 1.15)
    rim = torus(name + "_rim", 0.13, 0.016, (0, 0, 0), mat("RacketRim", color, rough=0.3, metal=0.2), rot=(90, 0, 0))
    rim.scale = (1.0, 1.15, 1.0)
    handle = cyl(name + "_handle", 0.018, 0.17, (0, 0, -0.22), mat("Grip", color, rough=0.6), verts=12)
    holes = []
    hm = mat("RacketHole", "#2A1B0A", rough=0.8)
    for i in range(-2, 3):
        for j in range(-2, 3):
            if i * i + j * j <= 5:
                holes.append(cyl(name + "_hole", 0.009, 0.034, (i * 0.04, 0, j * 0.045 + 0.01), hm, bevel=0, verts=8, rot=(90, 0, 0)))
    root = bpy.data.objects.new(name, None)
    _link(root)
    for o in [head, rim, handle] + holes:
        o.parent = root
    return root


def phone(name, glow=0.0):
    body = box(name + "_body", (0.075, 0.009, 0.155), (0, 0, 0), mat("PhoneBody", CHAR, rough=0.25, coat=0.5, metal=0.3), 0.008, segs=4)
    scr_m = gradient_emission(name + "_screen", strength=glow, axis="Z")
    scr = box(name + "_scr", (0.067, 0.001, 0.145), (0, -0.0047, 0), scr_m, 0.004)
    tick_m = mat("Tick", OFF, emit=OFF, emit_strength=glow * 0.6, rough=0.3)
    ring = torus(name + "_ring", 0.018, 0.0025, (0, -0.0055, 0.01), tick_m, rot=(90, 0, 0))
    t1 = box(name + "_t1", (0.010, 0.002, 0.003), (-0.004, -0.0055, 0.006), tick_m, 0.001, rot=(0, 45, 0))
    t2 = box(name + "_t2", (0.018, 0.002, 0.003), (0.004, -0.0055, 0.010), tick_m, 0.001, rot=(0, -50, 0))
    root = bpy.data.objects.new(name, None)
    _link(root)
    for o in (body, scr, ring, t1, t2):
        o.parent = root
    root["screen_mat"] = scr_m.name
    root["tick_mat"] = tick_m.name
    return root, scr_m, tick_m


def chat_bubble(name, loc, w=0.9, h=0.45, color="#FFFFFF", side=1, dots=True):
    m = mat("Bubble" + color, color, rough=0.25, coat=0.5)
    b = box(name, (w, 0.14, h), loc, m, bevel=min(w, h) * 0.45, segs=6)
    tail = cyl(name + "_tail", 0.09, 0.14, (loc[0] + side * w * 0.35, loc[1], loc[2] - h * 0.5), m, bevel=0, verts=3, rot=(90, 0, 0))
    tail.parent = b
    tail.location = (side * w * 0.35, 0, -h * 0.5)
    dm = mat("BubbleDot", "#9A9AA3", rough=0.4)
    if dots:
        for i in (-1, 0, 1):
            d = sphere(name + f"_d{i}", h * 0.11, (0, 0, 0), dm, segs=12)
            d.parent = b
            d.location = (i * h * 0.3, -0.075, 0)
    return b


def leaf(name):
    return sphere(name, 0.08, (0, 0, 0), mat("Leaf", "#C9A14A", rough=0.6), scale=(1.0, 0.45, 0.06), segs=12)


def ripple(name, loc, color=PINK, strength=6.0):
    m = mat("Ripple" + color, color, emit=color, emit_strength=strength, rough=0.3)
    return torus(name, 1.0, 0.03, loc, m)


def ball(name, r, loc, color="#D7F23A"):
    return sphere(name, r, loc, mat("Ball" + color, color, rough=0.5, coat=0.1), segs=24)


def frame_range(s, start, end):
    s.frame_start, s.frame_end = start, end


ARM_R = ("Shoulder.R", "UpperArm.R", "LowerArm.R", "Fist.R")
ARM_L = ("Shoulder.L", "UpperArm.L", "LowerArm.L", "Fist.L")


def partial_action(acts, name, bones, new_name):
    """Copy of an action that only drives the given bones (so it can layer over another action in the NLA)."""
    a = acts[name].copy()
    a.name = new_name
    for layer in a.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in list(cb.fcurves):
                    if not any(f'"{b}"' in fc.data_path for b in bones):
                        cb.fcurves.remove(fc)
    acts[new_name] = a
    return a


def layer_pose(arm, acts, name, frame_in_action, start, end):
    """Freeze a (partial) action on a new top NLA track."""
    return hold_pose(arm, acts, name, frame_in_action, start, end)


# ---------------------------------------------------------------- hand posing (layered over the NLA clips)
def aim_pose(arm, frame, aims, act_name=None):
    """Point bones along armature-space directions at `frame` and key their rotations into the active action,
    which sits on top of the NLA (only these bones are overridden). aims: [(bone, (x,y,z)), ...] parent first."""
    s = bpy.context.scene
    ad = arm.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(act_name or f"{arm.name}_Pose")
        ad.action_blend_type = "REPLACE"
    s.frame_set(frame)
    for bone, d in aims:
        pb = arm.pose.bones[bone]
        M = pb.matrix.copy()
        cur = M.to_3x3().col[1].normalized()
        q = cur.rotation_difference(Vector(d).normalized())
        R = q.to_matrix() @ M.to_3x3()
        pb.matrix = Matrix.Translation(M.to_translation()) @ R.to_4x4()
        bpy.context.view_layer.update()
    for bone, _ in aims:
        arm.pose.bones[bone].keyframe_insert("rotation_quaternion", frame=frame, group=bone)


def pose_influence(arm, keys):
    """Blend the hand-pose layer in/out: keys [(frame, 0..1)] (eased)."""
    ad = arm.animation_data
    for f, v in keys:
        ad.action_influence = v
        ad.keyframe_insert("action_influence", frame=f)


def set_world(obj, frame, loc, rot_deg):
    """Place a bone-parented prop at a world transform at `frame`; it then follows the bone."""
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    obj.matrix_world = Matrix.LocRotScale(Vector(loc), Euler([math.radians(a) for a in rot_deg]).to_quaternion(), obj.matrix_world.to_scale())


PHONE_LOOK = [("UpperArm.R", (-0.30, -0.30, -0.90)), ("LowerArm.R", (0.55, -0.80, 0.45)), ("Fist.R", (0.55, -0.80, 0.45)),
              ("Neck", (0, -0.15, 1)), ("Head", (0, -0.45, 0.9))]
SLUMP = [("Torso", (0, -0.30, 0.95)), ("Neck", (0, -0.4, 0.9)), ("Head", (0, -0.75, 0.66)),
         ("UpperArm.R", (-0.18, -0.05, -1)), ("LowerArm.R", (-0.05, -0.25, -1)), ("Fist.R", (-0.05, -0.25, -1)),
         ("UpperArm.L", (0.18, -0.05, -1)), ("LowerArm.L", (0.05, -0.25, -1)), ("Fist.L", (0.05, -0.25, -1))]
HEAD_DOWN = [("Neck", (0, -0.3, 0.95)), ("Head", (0, -0.65, 0.76))]


def key_current(arm, frame, bones):
    """Key bones at their current (NLA-evaluated) pose so a later aim_pose blends from there."""
    s = bpy.context.scene
    ad = arm.animation_data
    keep = ad.action
    ad.action = None
    s.frame_set(frame)
    mats = {b: arm.pose.bones[b].matrix.copy() for b in bones}
    ad.action = keep
    for b in bones:
        arm.pose.bones[b].matrix = mats[b]
        bpy.context.view_layer.update()
        arm.pose.bones[b].keyframe_insert("rotation_quaternion", frame=frame, group=b)
