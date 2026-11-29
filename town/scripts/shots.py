"""Shot definitions for "In this town" (25 s, 750 frames @30fps). Each shot builds its own scene from code.

Shot      frames  time       beat
S01        75   0.0- 2.5   aerial push-in over the storybook town at sunrise
S02        75   2.5- 5.0   street level: joggers, a kid with a ball (dolly)
S03        75   5.0- 7.5   Zaid on the promenade, chat bubbles start popping up
S04        75   7.5-10.0   bubbles pile up and overflow, Zaid slumps
S05        60  10.0-12.0   empty padel court at dusk, a leaf blows past
S06        60  12.0-14.0   Zaid alone on the bench, racket beside him (low push-in)
S07        60  14.0-16.0   over the shoulder: phone ignites orange-pink, a tick appears
S08        45  16.0-17.5   a glow ripple sweeps the court, players pop in
S09        45  17.5-19.0   runners rush past, swimmer and football behind
S10        75  19.0-21.5   golden hour: the whole town playing, Zaid celebrates
S11       105  21.5-25.0   crane up into the sky over the town (end-card plate)
"""
import math, random
import bpy
from mathutils import Vector, Matrix
from common import *

EYE = "#141418"
# AgX desaturates bright albedos; these feed in a touch deeper so they land on the brand colours on screen.
B_ORANGE, B_PINK = "#F28A00", "#E8004F"
ZAID = {"Skin": "#9C6444", "Shirt": B_ORANGE, "Pants": CHAR, "Belt": CHAR, "Hair": "#16100C", "Face": EYE}
TOWNS = [
    ("Casual2_Female", {"Skin": SKINS[2], "Shirt": B_PINK, "Pants": CHAR, "Belt": CHAR, "Hair": "#3A2414", "Face": EYE, "other": OFF}),
    ("Casual_Female", {"Skin": SKINS[1], "Shirt": OFF, "Pants": "#2E6FD8", "Belt": CHAR, "Hair": "#120C08", "Face": EYE, "other": B_PINK}),
    ("Casual2_Male", {"Skin": SKINS[4], "Shirt": CHAR, "Pants": "#7A7F88", "Belt": CHAR, "Hair": "#120C08", "Face": EYE, "other": OFF}),
    ("Casual3_Male", {"Skin": SKINS[5], "Shirt": "#3FA7D6", "Pants": CHAR, "Belt": CHAR, "Hair": "#5A3A1E", "Face": EYE, "other": OFF}),
    ("Casual3_Female", {"Skin": SKINS[3], "Shirt": B_PINK, "Pants": OFF, "Belt": CHAR, "Hair": "#1C120C", "Face": EYE, "other": CHAR}),
    ("Casual2_Male", {"Skin": SKINS[0], "Shirt": OFF, "Pants": B_PINK, "Belt": CHAR, "Hair": "#2A1A10", "Face": EYE, "other": CHAR}),
]

SHOTS = {  # name: (frames, still frame for the storyboard)
    "S01": (75, 50), "S02": (75, 40), "S03": (75, 55), "S04": (75, 60), "S05": (60, 35), "S06": (60, 45),
    "S07": (60, 45), "S08": (45, 30), "S09": (45, 20), "S10": (75, 50), "S11": (105, 60),
}


def zaid(loc=(0, 0, 0), rot=0, shoes=OFF):
    return character("Casual_Male", "Zaid", ZAID, loc=loc, rot_z=rot, shoes=shoes)


def townie(i, loc=(0, 0, 0), rot=0, name=None):
    model, pal = TOWNS[i % len(TOWNS)]
    return character(model, name or f"P{i}", pal, loc=loc, rot_z=rot, shoes=OFF, subdiv=1)


def hold_racket(arm, name="Racket"):
    r = racket(name)
    attach(r, arm, "Fist.R", offset=(0, -0.05, 0.0), rot=(0, 0, 90), scale=1.0 / arm.scale[0])
    return r


def hold_phone(arm, glow=0.0, frame=1, tilt=45):
    """Phone in the right fist, screen turned up towards his face (set at `frame`, then it follows the hand)."""
    p, scr, tick = phone("Phone", glow)
    attach(p, arm, "Fist.R", scale=1.0 / arm.scale[0] * 1.25)
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    fist = arm.matrix_world @ arm.pose.bones["Fist.R"].head
    Rm = Matrix.Rotation(math.radians(tilt), 3, "X") @ Matrix.Rotation(math.pi, 3, "Z")
    p.matrix_world = Matrix.LocRotScale(fist + Vector((0.03, -0.03, 0.06)), Rm.to_quaternion(), p.matrix_world.to_scale())
    return p, scr, tick


def phone_pose(arm, frame=1, sit=False):
    aim_pose(arm, frame, PHONE_LOOK)


# ---------------------------------------------------------------- the town (shared layout)
def build_town(dusk=False, golden=False, detail=1.0, clear=0):
    """clear: keep palms/lamps out of |x| < clear in front of the court (court shots look across the promenade)."""
    rnd = random.Random(7)
    ground("#D8B488")
    box("Lawn", (40, 70, 0.04), (0, 14, 0.02), mat("Lawn", "#5FA862", rough=0.85, coat=0), 0.0)
    lit = 2.5 if dusk else 0.0
    # promenade + road in front of the court
    box("Road", (220, 9, 0.05), (0, -24, 0.025), mat("Asphalt", "#2B2B30", rough=0.8, coat=0), 0.0)
    for x in range(-100, 101, 6):
        box("Dash", (2.5, 0.18, 0.012), (x, -24, 0.055), mat("Dash", OFF, rough=0.6, coat=0), 0)
    box("Promenade", (220, 7, 0.12), (0, -16.5, 0.06), mat("Pave", "#EDE3D3", rough=0.7, coat=0), 0.03)
    box("Kerb", (220, 0.3, 0.2), (0, -19.9, 0.1), mat("Kerb", "#CFC6B6", rough=0.6), 0.04)
    for x in range(-60, 61, 9):
        if abs(x) < clear:
            continue
        palm(f"Palm{x}", (x + 1.5, -13.6, 0.12), h=5.5 + rnd.uniform(-0.6, 0.9), lean=rnd.uniform(-10, 10), seed=x)
        if abs(x + 4.5) >= clear:
            lamp(f"Lamp{x}", (x + 4.5, -13.2, 0.12), h=4.0, on=3.0 if dusk else 0.0)
    padel_court("Court", (0, 0, 0), lit=6.0 if dusk else 0.0)
    football_pitch("Pitch", (0, 32, 0))
    pool("Pool", (-16, -1, 0))
    # skyline (behind the court), generic storybook towers
    walls = ["#EFE6D8", "#E2C29E", "#F4F2EC", "#D7A98A", "#E9E1D6", "#C9D8E0"]
    glass = ["#30465C", "#2D5266", "#3A4D63"]
    xs = list(range(-90, 91, 11))
    for i, x in enumerate(xs):
        for row, y in enumerate((62, 80, 100)):
            if rnd.random() > 0.85 * detail:
                continue
            h = rnd.uniform(10, 26) + row * rnd.uniform(6, 18) + (28 if abs(x) < 25 and row > 0 else 0)
            w = rnd.uniform(6, 9)
            building(f"B{i}_{row}", (x + rnd.uniform(-2, 2), y + rnd.uniform(-3, 3), 0), w, rnd.uniform(6, 9), h,
                     rnd.choice(walls), rnd.choice(glass), lit=lit * rnd.uniform(0.4, 1.0), bevel=0.35)
    spire_tower("Spire", (6, 92, 0), h=120, base=11)
    # low villas left/right of the court
    for i, x in enumerate((-30, -44, 22, 36)):
        building(f"V{i}", (x, 20, 0), 7, 6, 5, rnd.choice(walls), "#3A4D63", lit=lit * 0.8, bevel=0.3, rows=2)


def town_light(kind):
    s = bpy.context.scene
    if kind == "sunrise":
        world_hdri(s, "kloppenheim_06_puresky", 0.6, rot=math.radians(200))
        sun("Sun", (66, 0, -35), 5.0, "#FFD7A8", angle=3)
    elif kind == "dusk":
        world_hdri(s, "belfast_sunset_puresky", 0.55, rot=math.radians(160))
        sun("Sun", (82, 0, -60), 1.4, "#FF9A62", angle=6)
    else:  # golden hour
        world_hdri(s, "citrus_orchard_road_puresky", 0.65, rot=math.radians(120))
        sun("Sun", (70, 0, 140), 6.0, "#FFC27A", angle=3)


def runner(i, start, end, f0, f1, name=None, run=True):
    arm, body, acts = townie(i, start, name=name)
    clip = "Run" if run else "Walk"
    speed = measure_speed(arm, acts, clip)
    d = (Vector(end) - Vector(start)).length
    frames = d / max(speed, 0.1) * FPS
    walk_path(arm, [(f0, start), (f0 + frames, end)])
    play(arm, acts, [(clip, f0 - 30, f1 + 30)])
    blink(body, [f0 + 10 + 37 * k for k in range(4)])
    return arm


# ---------------------------------------------------------------- shots
def S01(s):
    """Aerial push-in at sunrise; tiny joggers on the promenade."""
    town_light("sunrise")
    build_town()
    for k, (x0, x1, y) in enumerate([(-30, 4, -16.0), (-36, -4, -17.4), (22, -10, -15.6)]):
        runner(k, (x0, y, 0.12), (x1, y, 0.12), 1, 75)
    cam = camera(lens=50, fstop=4.0)
    t = cam_move(cam, [(1, (-30, -110, 55)), (75, (-18, -82, 36))],
                 target_keys=[(1, (6, 20, 18)), (75, (4, 10, 10))])
    cam.data.dof.focus_object = t
    cam.data.dof.aperture_fstop = 1.4     # tilt-shift miniature feel
    three_point((0, -10, 2), key=("#FFE2B8", 0), fill=("#BFD6FF", 0), rim=("#FFB27A", 0))
    return 75


def S02(s):
    """Street level dolly: a jogger runs through frame, a kid dribbles a ball, someone jumps."""
    town_light("sunrise")
    build_town(detail=0.8)
    runner(0, (-9, -16.2, 0.12), (6, -16.2, 0.12), 1, 75, name="Jogger")
    # kid with a ball (walks while the ball rolls ahead)
    arm, body, acts = townie(3, (2, -14.6, 0.12), name="Kid")
    sp = measure_speed(arm, acts, "Walk")
    walk_path(arm, [(1, (4.5, -14.6, 0.12)), (1 + 4.0 / sp * FPS, (0.5, -14.6, 0.12))])
    play(arm, acts, [("Walk", -20, 100)])
    b = ball("Football", 0.11, (0, -14.6, 0.23), OFF)
    anim(b, "location", [(1, (3.9, -14.7, 0.23)), (75, (-0.4, -14.7, 0.23))], interp="LINEAR")
    anim(b, "rotation_euler", [(1, (0, 0, 0)), (75, (0, -math.radians(2200), 0))], interp="LINEAR")
    a2, b2, ac2 = townie(1, (-3.5, -13.4, 0.12), rot=-20, name="Jumper")
    play(a2, ac2, [("Idle", -10, 20), ("Jump", 20, 52), ("Victory", 52, 100)])
    cam = camera(lens=40, fstop=2.4)
    t = cam_move(cam, [(1, (-4.5, -22.5, 1.25)), (75, (1.5, -22.0, 1.35))],
                 target_keys=[(1, (-3.0, -15.5, 1.0)), (75, (1.5, -15.5, 1.0))])
    cam.data.dof.focus_object = t
    three_point((0, -16, 1), scale=1.6)
    return 75


def _zaid_phone_scene(s, glow=0.0):
    town_light("sunrise")
    build_town(detail=0.7)
    arm, body, acts = zaid((0, -16.5, 0.12), rot=0)
    play(arm, acts, [("Idle", -20, 200, 0.6)])
    phone_pose(arm, 1)
    p = hold_phone(arm, glow, frame=1)
    return arm, body, acts, p


def _bubbles(n, f0, gap, seed, spread=1.0, z0=1.0):
    rnd = random.Random(seed)
    cols = ["#FFFFFF", "#FFFFFF", "#F4F2EC", "#DCF5D8", "#FFE3EC", "#FFE9C2"]
    out = []
    for i in range(n):
        side = rnd.choice((-1, 1))
        x = side * rnd.uniform(0.4, 1.2) * spread
        z = z0 + rnd.uniform(0.0, 1.6) * spread
        w = rnd.uniform(0.42, 0.7)
        b = chat_bubble(f"Bub{seed}_{i}", (x, -17.2 - rnd.uniform(0, 0.8), z), w=w, h=w * 0.5, color=rnd.choice(cols),
                        side=-side, dots=rnd.random() < 0.6)
        b.rotation_euler = (0, math.radians(rnd.uniform(-8, 8)), 0)
        pop(b, f0 + i * gap, dur=7, overshoot=1.2)
        out.append(b)
    return out


def S03(s):
    """Zaid on the promenade, phone out; chat bubbles start popping up around him."""
    arm, body, acts, p = _zaid_phone_scene(s)
    blink(body, [12, 52])
    _bubbles(9, 8, 6, seed=3)
    cam = camera(lens=45, fstop=2.2)
    t = cam_move(cam, [(1, (0.6, -22.0, 1.55)), (75, (0.4, -21.0, 1.5))], target=(0, -16.6, 1.35))
    cam.data.dof.focus_object = t
    three_point((0, -16.5, 1.2))
    return 75


def S04(s):
    """Bubbles pile up and overflow; Zaid slumps."""
    arm, body, acts, p = _zaid_phone_scene(s)
    # phone pose -> slump (arms drop, head and shoulders sag)
    aim_pose(arm, 26, PHONE_LOOK)
    key_current(arm, 26, ["Torso", "UpperArm.L", "LowerArm.L", "Fist.L"])
    aim_pose(arm, 38, SLUMP)
    shape(body, "BrowsSad", [(20, 0), (32, 1)])
    blink(body, [10, 44])
    old = _bubbles(9, -60, 0, seed=3)
    for b in old:  # already on screen from S03
        b.animation_data_clear()
    new = _bubbles(34, 2, 1.6, seed=4, spread=1.25, z0=0.35)
    rnd = random.Random(9)
    # a few overflow and tumble off
    for b in rnd.sample(new + old, 10):
        f = rnd.randint(40, 60)
        l0 = b.location.copy()
        anim(b, "location", [(f, l0), (f + 18, l0 + Vector((rnd.uniform(-1.5, 1.5), 0, -2.2)))])
        anim(b, "rotation_euler", [(f, b.rotation_euler.copy()), (f + 18, (0, rnd.uniform(-2, 2), 0))])
    cam = camera(lens=45, fstop=2.2)
    t = cam_move(cam, [(1, (0.4, -21.0, 1.5)), (75, (0.2, -19.8, 1.35))], target=(0, -16.6, 1.25))
    cam.data.dof.focus_object = t
    three_point((0, -16.5, 1.2))
    return 75


def _court_dusk():
    town_light("dusk")
    build_town(dusk=True, detail=0.8, clear=16)


def S05(s):
    """Wide: empty padel court at dusk, Zaid alone; a leaf blows across."""
    _court_dusk()
    arm, body, acts = zaid((1.2, -6.0, 0.06), rot=15)
    play(arm, acts, [("Idle", -20, 100, 0.7)])
    hold_racket(arm)
    shape(body, "BrowsSad", [(1, 1)])
    lf = leaf("Leaf")
    anim(lf, "location", [(1, (-6, -9, 1.2)), (30, (-1, -8, 0.6)), (60, (5, -7.4, 0.25))])
    anim(lf, "rotation_euler", [(1, (0, 0, 0)), (60, (math.radians(540), math.radians(200), math.radians(90)))])
    cam = camera(lens=35, fstop=4.0)
    t = cam_move(cam, [(1, (-2.0, -21.5, 3.2)), (60, (-1.2, -19.5, 2.8))], target=(0.8, -4.0, 1.0))
    cam.data.dof.focus_object = arm
    three_point((1.2, -6, 1), key=("#FFC9A0", 400), fill=("#8FA8FF", 220), rim=("#FF8A5C", 900), scale=1.2)
    return 60


def S06(s):
    """Low push-in: Zaid sits on the bench, racket leaning beside him."""
    _court_dusk()
    bench("Bench", (2.0, -8.6, 0.06), rot=0)
    arm, body, acts = zaid((2.0, -8.86, 0.10), rot=0)
    hold_pose(arm, acts, "SitDown", 28, -20, 200)
    aim_pose(arm, 1, HEAD_DOWN)
    r = racket("Racket")
    r.location = (3.05, -8.75, 0.42)
    r.rotation_euler = (math.radians(-12), math.radians(-18), 0)
    shape(body, "BrowsSad", [(1, 1)])
    blink(body, [18, 50])
    lf = leaf("Leaf")
    anim(lf, "location", [(1, (6, -10.5, 0.9)), (60, (-1, -9.8, 0.3))])
    anim(lf, "rotation_euler", [(1, (0, 0, 0)), (60, (math.radians(-400), math.radians(120), 0))])
    cam = camera(lens=50, fstop=2.0)
    t = cam_move(cam, [(1, (2.3, -13.0, 0.55)), (60, (2.2, -11.9, 0.62))], target=(2.0, -8.6, 0.95))
    cam.data.dof.focus_object = t
    three_point((2.0, -8.6, 0.9), key=("#FFC9A0", 380), fill=("#8FA8FF", 200), rim=("#FF8A5C", 800))
    return 60


def S07(s):
    """Over the shoulder: the phone ignites orange-pink and a tick appears; glow lights his face."""
    _court_dusk()
    bench("Bench", (2.0, -8.6, 0.06), rot=0)
    arm, body, acts = zaid((2.0, -8.86, 0.10), rot=0)
    hold_pose(arm, acts, "SitDown", 28, -20, 200)
    # sitting, right arm raised holding the phone (arm-only layer over the sit pose)
    phone_pose(arm, 1)
    p, scr, tick = hold_phone(arm, 0.0, frame=1, tilt=55)
    em = scr.node_tree.nodes.get("Emission")
    for f, v in ((1, 0.0), (10, 0.0), (22, 9.0), (60, 7.0)):
        em.inputs["Strength"].default_value = v
        em.inputs["Strength"].keyframe_insert("default_value", frame=f)
    tp = tick.node_tree.nodes.get("Principled BSDF")
    for f, v in ((1, 0.0), (24, 0.0), (30, 12.0), (60, 8.0)):
        tp.inputs["Emission Strength"].default_value = v
        tp.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    gl = bpy.data.lights.new("PhoneGlow", "POINT")
    gl.color = srgb("#FF5A6A")[:3]
    glo = bpy.data.objects.new("PhoneGlow", gl)
    s.collection.objects.link(glo)
    glo.location = p.matrix_world.to_translation() + Vector((0, 0.05, 0.12))
    for f, v in ((1, 0.0), (10, 0.0), (24, 60.0), (60, 45.0)):
        gl.energy = v
        gl.keyframe_insert("energy", frame=f)
    shape(body, "BrowsSad", [(1, 1), (18, 1), (26, 0)])
    shape(body, "BrowsUp", [(18, 0), (26, 1)])
    blink(body, [8, 34])
    r = racket("Racket")
    r.location = (3.05, -8.75, 0.42)
    r.rotation_euler = (math.radians(-12), math.radians(-18), 0)
    cam = camera(lens=50, fstop=2.0)
    t = cam_move(cam, [(1, (1.15, -11.7, 0.95)), (60, (1.35, -11.0, 1.0))], target=(2.0, -8.85, 1.05))
    cam.data.dof.focus_object = t
    three_point((2.0, -8.6, 0.9), key=("#FFC9A0", 250), fill=("#8FA8FF", 150), rim=("#FF8A5C", 700))
    return 60


def S08(s):
    """A ripple of orange-pink light sweeps the court; players pop in, floodlights come on."""
    _court_dusk()
    arm, body, acts = zaid((1.2, -6.0, 0.06), rot=15)
    play(arm, acts, [("Idle", -20, 12, 0.6), ("Victory", 12, 100)])
    phone_pose(arm, 1)
    p, scr, tick = hold_phone(arm, glow=8.0, frame=1)
    pose_influence(arm, [(8, 1.0), (16, 0.0)])
    shape(body, "BrowsUp", [(1, 1)])
    for k, (c, st) in enumerate(((PINK, 1), (ORANGE, 7))):
        rp = ripple(f"Ripple{k}", (1.2, -6.0, 0.12), c, 8.0)
        anim(rp, "scale", [(st, (0.2, 0.2, 0.2)), (st + 26, (14, 14, 3))])
        m = rp.data.materials[0].node_tree.nodes.get("Principled BSDF")
        for f, v in ((st, 10.0), (st + 20, 4.0), (st + 30, 0.0)):
            m.inputs["Emission Strength"].default_value = v
            m.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    spots = [(-2.5, 5.0, 180), (2.5, 6.0, 170), (-2.0, -4.0, 0)]
    for k, (x, y, r) in enumerate(spots):
        a, b, ac = townie(k, (x, y, 0.06), rot=r)
        hold_racket(a, f"R{k}")
        play(a, ac, [("SwordSlash", 4 + k * 4, 100, 1.0)])
        pop(a, 4 + k * 5, dur=8, overshoot=1.12)
    bl = ball("PadelBall", 0.05, (0, 0, 1))
    anim(bl, "location", [(8, (-2.2, 4.6, 1.3)), (20, (0.5, 0, 1.6)), (32, (2.3, 5.5, 1.1)), (45, (-1.0, 2.0, 1.5))])
    cam = camera(lens=35, fstop=4.0)
    t = cam_move(cam, [(1, (-3.2, -17.5, 4.6)), (45, (-2.6, -15.5, 4.0))], target=(0.3, 0.0, 0.6))
    cam.data.dof.focus_object = t
    three_point((0, -2, 1), key=("#FFC9A0", 400), fill=("#8FA8FF", 220), rim=("#FF8A5C", 900), scale=2.0)
    return 45


def S09(s):
    """Runners rush past the lens; a swimmer and a football game behind."""
    town_light("golden")
    build_town(detail=0.7)
    runner(1, (-3.6, -18.4, 0.12), (8, -18.4, 0.12), 1, 45, name="R1")
    runner(4, (-6.0, -16.6, 0.12), (6, -16.6, 0.12), 1, 45, name="R2")
    runner(2, (3.2, -15.2, 0.12), (-8, -15.2, 0.12), 1, 45, name="R3")
    j, jb, jac = townie(0, (2.5, -14.0, 0.12), rot=-15, name="Jumper")
    play(j, jac, [("Jump", -5, 30), ("Victory", 30, 80)])
    cam = camera(lens=28, fstop=2.0)
    t = cam_move(cam, [(1, (-1.0, -22.6, 0.55)), (45, (0.6, -22.2, 0.6))], target_keys=[(1, (-1.0, -16, 1.3)), (45, (1.2, -16, 1.3))])
    cam.data.dof.focus_object = t
    three_point((0, -16, 1), scale=1.6, key=("#FFD3A0", 900))
    return 45


def _town_playing(n_extra=1.0):
    town_light("golden")
    build_town(detail=1.0, clear=22)
    arm, body, acts = zaid((0.8, -5.0, 0.06), rot=10)
    hold_racket(arm)
    play(arm, acts, [("SwordSlash", -20, 24), ("Victory", 24, 200)])
    shape(body, "BrowsUp", [(1, 1)])
    for k, (x, y, r) in enumerate([(-2.5, 5.0, 180), (2.5, 6.0, 170), (-2.0, -5.5, 0)]):
        a, b, ac = townie(k, (x, y, 0.06), rot=r)
        hold_racket(a, f"R{k}")
        play(a, ac, [("SwordSlash", -10 - k * 7, 300)])
    # football
    for k in range(4):
        x, y = (k - 1.5) * 3.5, 32 + (k % 2) * 6 - 3
        runner(k + 2, (x + 6, y, 0.06), (x - 6, y + 2, 0.06), -5 - k * 6, 120, name=f"F{k}")
    ball("Football", 0.11, (0, 32, 0.17), OFF)
    # swimmers
    for k in range(2):
        a, b, ac = townie(k + 3, (-16, -1, 0.12), name=f"S{k}")
        a.rotation_euler = (math.radians(90), 0, math.radians(180))
        anim(a, "location", [(1, (-18 + k * 4, -7, 0.22)), (110, (-18 + k * 4, 5, 0.22))], interp="LINEAR")
        play(a, ac, [("Run", -10, 200, 0.6)])
    # joggers on the promenade
    for k in range(3):
        runner(k, (-30 + k * 6, -16.2 - (k % 2), 0.12), (20 + k * 6, -16.2 - (k % 2), 0.12), -30 - k * 9, 120, name=f"J{k}")


def S10(s):
    """Golden hour: the whole town playing; Zaid celebrates on the court."""
    _town_playing()
    cam = camera(lens=40, fstop=3.2)
    t = cam_move(cam, [(1, (-4, -34, 16)), (75, (-2, -29, 12))], target_keys=[(1, (0, 8, 0)), (75, (0.5, 2, 0.5))])
    cam.data.dof.focus_object = t
    three_point((0, -4, 1), key=("#FFD3A0", 600), rim=("#FFB070", 1100), scale=2.2, yaw=60)
    return 75


def S11(s):
    """Crane up into the sky over the playing town: the plate for the end card."""
    _town_playing()
    cam = camera(lens=35, fstop=2.8)
    t = cam_move(cam, [(1, (-2, -29, 12)), (105, (0, -62, 46))], target_keys=[(1, (0.5, 2, 0.5)), (105, (4, 60, 34))])
    cam.data.dof.focus_object = t
    three_point((0, -4, 1), key=("#FFD3A0", 600), rim=("#FFB070", 1100), scale=2.2, yaw=60)
    return 105
