"""Build and render one shot.
  blender -b -P scripts/build.py -- S03 board            -> renders/board/S03.png (storyboard still, 50%)
  blender -b -P scripts/build.py -- S03 animatic         -> renders/animatic/S03/####.png (25%, 4 samples)
  blender -b -P scripts/build.py -- S03 final [a b]      -> renders/final/S03/####.png (100%, 48 samples), frames a..b
Existing frames are skipped, so an interrupted render resumes where it stopped. The .blend is saved to build/."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import common, shots

argv = sys.argv[sys.argv.index("--") + 1:]
shot, quality = argv[0], argv[1]
rng = (int(argv[2]), int(argv[3])) if len(argv) > 3 else None
s = common.reset()
n = getattr(shots, shot)(s)
common.setup_render(s, quality)
common.frame_range(s, 1, n)
root = common.ROOT
os.makedirs(os.path.join(root, "build"), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(root, "build", f"{shot}.blend"), check_existing=False)
t = time.time()
if quality == "board":
    out = os.path.join(root, "renders", "board", f"{shot}.png")
    s.frame_set(shots.SHOTS[shot][1])
    s.render.filepath = out
    bpy.ops.render.render(write_still=True)
else:
    d = os.path.join(root, "renders", quality, shot)
    os.makedirs(d, exist_ok=True)
    a, b = rng or (1, n)
    for f in range(a, b + 1):
        out = os.path.join(d, f"{f:04d}.png")
        if os.path.exists(out) and os.path.getsize(out) > 0:
            continue
        s.frame_set(f)
        s.render.filepath = out + ".tmp.png"
        bpy.ops.render.render(write_still=True)
        os.replace(out + ".tmp.png", out)
print(f"DONE {shot} {quality} {time.time() - t:.1f}s")
