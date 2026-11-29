"""Resumable PNG frame-sequence render (EEVEE). Skips frames that already exist, so a stopped job just reruns.
Usage: blender -b reel3.blend -P scripts/render_frames.py -- OUTDIR PERCENT SAMPLES START END [MOTIONBLUR 0/1]
Run it several times in parallel on disjoint START..END chunks if you have the VRAM/cores."""
import bpy, sys, os, time
argv = sys.argv[sys.argv.index("--") + 1:]
out, pct, spp, start, end = argv[0], int(argv[1]), int(argv[2]), int(argv[3]), int(argv[4])
mblur = (argv[5] != "0") if len(argv) > 5 else True
S = bpy.context.scene
S.render.resolution_percentage = pct; S.eevee.taa_render_samples = spp; S.render.use_motion_blur = mblur
os.makedirs(out, exist_ok=True)
marks = sorted(S.timeline_markers, key=lambda m: m.frame)
t0 = time.time(); done = 0
for f in range(start, end + 1):
    path = os.path.join(out, f"f{f:04d}.png")
    if os.path.exists(path) and os.path.getsize(path) > 0: continue
    S.frame_set(f); S.camera = [m for m in marks if m.frame <= f][-1].camera
    S.render.filepath = path + ".tmp.png"
    bpy.ops.render.render(write_still=True)
    os.replace(path + ".tmp.png", path)          # only complete frames count as done
    done += 1
    print(f"FRAME {f} {(time.time() - t0) / done:.1f}s/frame", flush=True)
print("CHUNK_DONE", start, end, flush=True)
