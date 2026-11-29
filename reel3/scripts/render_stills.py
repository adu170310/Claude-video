"""Render one still per shot. Usage: blender -b reel3.blend -P scripts/render_stills.py -- OUTDIR PERCENT SAMPLES"""
import bpy, sys, os, time
argv = sys.argv[sys.argv.index("--") + 1:]
out, pct, spp = argv[0], int(argv[1]), int(argv[2])
S = bpy.context.scene; S.render.resolution_percentage = pct; S.eevee.taa_render_samples = spp
SHOTS = [("S1_sofa", 50), ("S2_realise", 150), ("S3a_leap", 209), ("S3b_sprint", 270), ("S3c_dive", 345),
         ("S4_tap", 420), ("S5a_collapse", 505), ("S5b_confetti", 575)]
os.makedirs(out, exist_ok=True)
marks = sorted(S.timeline_markers, key=lambda m: m.frame)
for name, f in SHOTS:
    S.frame_set(f); S.camera = [m for m in marks if m.frame <= f][-1].camera
    S.render.filepath = os.path.join(out, f"{name}_f{f:03d}.png"); t = time.time()
    bpy.ops.render.render(write_still=True); print("STILL", name, f, round(time.time() - t, 1), "s", flush=True)
