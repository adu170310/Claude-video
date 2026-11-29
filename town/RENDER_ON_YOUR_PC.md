# Rendering the final on your PC (GTX 1650)

The final is 750 frames at 1080x1920, 48 EEVEE samples, with motion blur and ray-traced reflections. EEVEE needs a GPU, so it runs far faster on your PC than in the cloud container: about 3.6 min/frame there, and a few seconds per frame expected on a GTX 1650.

1. Install **Blender 5.2 LTS** from blender.org and **Python 3** (any recent version).
2. Get this repository's `town/` folder: clone the branch `claude/athlo-30x30-reel-ct2yj3`.
3. Double-click `town/scripts/render_final_windows.bat`. On macOS/Linux, run `python scripts/fetch_assets.py`, then `BLENDER=/path/to/blender ./scripts/render_all.sh final`.
   - It downloads the free CC0 assets (6 Quaternius characters and 3 Poly Haven HDRIs, about 25 MB), then renders every shot into `town/renders/final/S01..S11/####.png`.
   - If it stops, run it again. Finished frames are skipped.
   - VRAM: the scenes use about 1-2 GB, which fits in 4 GB. Close other GPU-heavy apps while it runs.
4. Zip `town/renders/final/` and send it back (or push it to a branch). I then assemble the final with captions, end card, the mastered mix, the music-only mix and the narration file.
   You can also assemble it yourself: `pip install numpy scipy pillow`, install ffmpeg, then run `python post/score.py` and `python post/assemble.py final`.
