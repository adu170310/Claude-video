#!/usr/bin/env python3
"""Assemble "In this town": shot frames -> captions + end card -> mastered audio -> MP4.

  python3 post/assemble.py animatic   -> out/in_this_town_ANIMATIC.mp4 (540x960, shot labels burned in)
  python3 post/assemble.py final      -> out/athlo_in_this_town_1080x1920.mp4 + music-only mix + narration file
Captions sit in the middle third (never in the top 10% or bottom 20%). The real Athlo logo appears on the end card only.
"""
import json, math, os, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

R = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(R)
T = json.load(open(os.path.join(R, "timeline.json")))
Q = sys.argv[1] if len(sys.argv) > 1 else "animatic"
FPS, NF = T["fps"], T["frames"]
W, H = (1080, 1920) if Q == "final" else (540, 960)
k = W / 1080
BOLD = os.path.join(R, "fonts", "InterDisplay-Bold.otf"); BLACK = os.path.join(R, "fonts", "InterDisplay-Black.otf")
ORANGE, PINK, CHAR, OFF = (255, 173, 1), (252, 4, 100), (16, 16, 19), (244, 242, 236)
WK = os.path.join(R, "work", Q); os.makedirs(WK, exist_ok=True)
OUT = os.path.join(ROOT, "out"); os.makedirs(OUT, exist_ok=True)

def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3

def text_layer(lines, font, size, fill, max_w, shadow=True, line_gap=1.12, grad=False):
    f = ImageFont.truetype(font, int(size * k))
    # balanced wrap: fewest lines that fit, then the break that evens out line widths (no orphan words)
    out = []
    for para in lines:
        words = para.split()
        if f.getlength(para) <= max_w * k:
            out.append(para); continue
        best = None
        for i in range(1, len(words)):
            a, b2 = " ".join(words[:i]), " ".join(words[i:])
            wmax = max(f.getlength(a), f.getlength(b2))
            if wmax <= max_w * k and (best is None or wmax < best[0]):
                best = (wmax, a, b2)
        out.extend(best[1:] if best else [para])
    lh = int(size * k * line_gap); pad = int(40 * k)
    img = Image.new("RGBA", (int(max_w * k) + 2 * pad, lh * len(out) + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(out):
        x = (img.width - f.getlength(ln)) / 2
        d.text((x, pad + i * lh), ln, font=f, fill=fill)
    if grad:  # orange -> pink gradient fill
        g = np.linspace(0, 1, img.width)[None, :, None]
        col = (np.array(ORANGE)[None, None] * (1 - g) + np.array(PINK)[None, None] * g)
        a = np.array(img)[..., 3:4]
        img = Image.fromarray(np.concatenate([np.broadcast_to(col, (img.height, img.width, 3)), a], 2).astype(np.uint8))
    if shadow:
        a = img.split()[3]
        sh = Image.new("RGBA", img.size, (16, 16, 19, 0)); sh.putalpha(a.point(lambda v: int(v * 0.55)))
        sh = sh.filter(ImageFilter.GaussianBlur(10 * k))
        base = Image.new("RGBA", img.size, (0, 0, 0, 0)); base.alpha_composite(sh, (0, int(4 * k))); base.alpha_composite(img)
        img = base
    return img

def place(canvas, layer, cx, cy, alpha=1.0, dy=0.0, scale=1.0):
    if alpha <= 0: return
    L = layer
    if scale != 1.0: L = L.resize((max(1, int(L.width * scale)), max(1, int(L.height * scale))), Image.LANCZOS)
    if alpha < 1:
        a = L.split()[3].point(lambda v: int(v * alpha)); L = L.copy(); L.putalpha(a)
    canvas.alpha_composite(L, (int(cx - L.width / 2), int(cy - L.height / 2 + dy)))

# ---------------------------------------------------------------- layers
caps = [(a, b, text_layer([t], BOLD, 64, (255, 255, 255, 255), 900)) for a, b, t in T["lines"]]
CAP_Y = 1160 * k                                     # middle third (640-1280)
logo = Image.open(os.path.join(R, "athlo_logo.png")).convert("RGBA")
logo = logo.resize((int(620 * k), int(620 * k * logo.height / logo.width)), Image.LANCZOS)
tag = text_layer(["Athlo.", "Your sports life,", "in one place."], BLACK, 80, OFF + (255,), 960)
follow_txt = text_layer(["Follow @athlo.uae"], BOLD, 56, OFF + (255,), 700, shadow=False)
pill = Image.new("RGBA", (int(follow_txt.width * 0.95), int(118 * k)), (0, 0, 0, 0))
g = np.linspace(0, 1, pill.width)[None, :, None]
pc = (np.array(ORANGE)[None, None] * (1 - g) + np.array(PINK)[None, None] * g)
pm = Image.new("L", pill.size, 0); ImageDraw.Draw(pm).rounded_rectangle([0, 0, pill.width - 1, pill.height - 1], radius=pill.height // 2, fill=255)
pill = Image.fromarray(np.concatenate([np.broadcast_to(pc, (pill.height, pill.width, 3)), np.array(pm)[..., None]], 2).astype(np.uint8))
pill.alpha_composite(follow_txt, (int((pill.width - follow_txt.width) / 2), int((pill.height - follow_txt.height) / 2)))
E0 = T["endcard"]

def shot_of(fi):
    items = sorted(T["shots"].items(), key=lambda kv: kv[1])
    cur = items[0]
    for kv in items:
        if fi >= kv[1]: cur = kv
    return cur[0], fi - cur[1] + 1

lab_font = ImageFont.truetype(BOLD, int(22 * k * 2))
frames_dir = os.path.join(WK, "frames"); os.makedirs(frames_dir, exist_ok=True)
for fi in range(NF):
    shot, lf = shot_of(fi)
    src = os.path.join(ROOT, "renders", Q, shot, f"{lf:04d}.png")
    if not os.path.exists(src):
        sys.exit(f"missing frame {src}")
    im = Image.open(src).convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")
    t = fi / FPS
    for a, b, L in caps:
        al = min(ease_out((t - a) / 0.25), 1 - ease_out((t - (b - 0.25)) / 0.25)) if a - 0.01 <= t <= b else 0
        place(im, L, W / 2, CAP_Y, al, dy=(1 - ease_out((t - a) / 0.35)) * 24 * k)
    if t >= E0:
        # charcoal wash rises over the sky plate, then logo / tagline / follow pill land in sequence
        wash = ease_out((t - E0) / 0.6) * 0.72
        ov = np.zeros((H, W, 4), np.uint8); ov[..., :3] = CHAR
        yy = np.linspace(0, 1, H)[:, None]
        ov[..., 3] = (255 * wash * np.clip(0.55 + 0.6 * (1 - np.abs(yy - 0.45) * 1.4), 0, 1)).astype(np.uint8)
        im.alpha_composite(Image.fromarray(ov))
        for d0, L, cy in ((0.25, logo, 660 * k), (0.55, tag, 930 * k), (0.9, pill, 1200 * k)):
            p = ease_out((t - E0 - d0) / 0.45)
            place(im, L, W / 2, cy, p, dy=(1 - p) * 40 * k, scale=0.94 + 0.06 * p)
    if Q != "final":
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([12, 12, 230, 60], radius=10, fill=(16, 16, 19, 190))
        d.text((24, 18), f"{shot}  {t:05.2f}s", font=lab_font.font_variant(size=26), fill=(244, 242, 236, 255))
    im.convert("RGB").save(os.path.join(frames_dir, f"{fi:04d}.png"), compress_level=1)

# ---------------------------------------------------------------- audio master
sys.path.insert(0, R)
from master import master
mix, music_only = master(os.path.join(R, "work"))
# ---------------------------------------------------------------- encode
name = "athlo_in_this_town_1080x1920.mp4" if Q == "final" else "in_this_town_ANIMATIC.mp4"
crf = "19" if Q == "final" else "24"
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(frames_dir, "%04d.png"),
                "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-crf", crf,
                "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                "-colorspace", "bt709", "-g", "30", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart",
                "-shortest", os.path.join(OUT, name)], check=True)
if Q == "final":
    shutil.copy(music_only, os.path.join(OUT, "athlo_in_this_town_MUSIC_ONLY.wav"))
    shutil.copy(os.path.join(R, "narration.txt"), os.path.join(OUT, "athlo_in_this_town_NARRATION.txt"))
print("wrote", os.path.join(OUT, name))
