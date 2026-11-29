#!/usr/bin/env python3
"""Reel 4: Athlo 30x30 recap (Prompt 1 in "Athlo Reel Prompts for Claude Code"). 30 s, 1080x1920, 30 fps.

Sections: hook (0-1.5) · Dubai Run montage (1.5-8) · Suraj + Mohini (8-13) · stat cards (13-20)
· final leaderboard + "Winners announced soon." (20-25) · end card (25-30).
Brand per the prompt: orange #FFAD01 -> pink #FC0464, charcoal #101013, Inter Display Black.
Text stays out of the top 10 % and bottom 20 % of the frame.

Assets not supplied yet render as clearly labelled PLACEHOLDER slots, and stat values as "[X]",
until the real files/numbers are given (see ASSETS / STATS below). Footage is read from git-ignored work/.

Usage: reel4_recap.py [--still t1,t2,...]
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
import pillow_heif; pillow_heif.register_heif_opener()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WK = os.path.join(ROOT, "work"); FT = os.path.join(WK, "footage"); R4 = os.path.join(WK, "r4")
W, H, FPS, DUR = 1080, 1920, 30, 30.0
N = int(DUR * FPS)
ORANGE, PINK, CHAR = (0xFF, 0xAD, 0x01), (0xFC, 0x04, 0x64), (0x10, 0x10, 0x13)
SAFE_TOP, SAFE_BOT = int(H * 0.10), int(H * 0.80)       # text lives between these
BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"

# Fill these in when they arrive; None = placeholder slot / "[X]".
ASSETS = {"suraj": None, "mohini": None, "leaderboard": None}      # clip folders of 1080x1920 PNG frames
STATS = [("people joined", None), ("minutes logged", None), ("sessions", None)]

def load(name, max_side=2400):
    im = ImageOps.exif_transpose(Image.open(os.path.join(FT, name))).convert("RGB")
    if max(im.size) > max_side:
        r = max_side / max(im.size); im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    return im

# ---------------------------------------------------------------- grade: light and warm
def _lut():
    x = np.arange(256) / 255.0
    s = np.clip(x - 0.035 * np.sin(2 * np.pi * x), 0, 1)
    r, g, b = np.clip(s * 1.03 + 0.006, 0, 1), np.clip(s + 0.002, 0, 1), np.clip(s * 0.96 + 0.006, 0, 1)
    return [int(round(v * 255)) for v in np.concatenate([r, g, b])]
LUT = _lut()
def grade(im):
    a = np.asarray(im.point(LUT)).astype(np.float32); l = a.mean(axis=2, keepdims=True)
    return Image.fromarray(np.clip(l + (a - l) * 1.08, 0, 255).astype(np.uint8))

# ---------------------------------------------------------------- sources
def cover(src, cx, cy, s):
    hw, hh = W / (2 * s), H / (2 * s)
    cx = min(max(cx, hw), src.width - hw); cy = min(max(cy, hh), src.height - hh)
    return src.resize((W, H), Image.LANCZOS, box=(cx - hw, cy - hh, cx + hw, cy + hh))

def push(name, fx=0.5, fy=0.5, zoom=1.0, max_side=2400):
    src = load(name, max_side); s0 = max(W / src.width, H / src.height) * zoom
    return lambda u: cover(src, src.width * fx, src.height * fy, s0 * (1 + 0.06 * u))

def inset(name):
    src = load(name); s = max(W / src.width, H / src.height)
    bg = src.resize((math.ceil(src.width * s), math.ceil(src.height * s)), Image.BILINEAR)
    x0, y0 = (bg.width - W) // 2, (bg.height - H) // 2
    bg = Image.blend(Image.new("RGB", (W, H)), bg.crop((x0, y0, x0 + W, y0 + H)).filter(ImageFilter.GaussianBlur(45)), 0.55)
    def f(u):
        k = 0.94 + 0.06 * u
        im = src.resize((round(src.width * k), round(src.height * k)), Image.LANCZOS)
        out = bg.copy(); out.paste(im, ((W - im.width) // 2, (H - im.height) // 2)); return out
    return f

def clip(tag):
    d = os.path.join(R4, "clips", tag); fs = sorted(os.listdir(d))
    return lambda u: Image.open(os.path.join(d, fs[min(len(fs) - 1, int(u * len(fs)))])).convert("RGB")

def placeholder(title, sub):
    """Draft-only slot for an asset that hasn't been supplied. Never meant to ship."""
    im = Image.new("RGB", (W, H), (38, 38, 44)); d = ImageDraw.Draw(im)
    for y in range(-H, H, 80):
        d.line([(0, y), (W, y + W)], fill=(48, 48, 56), width=28)
    d.rectangle((60, 700, W - 60, 1140), outline=ORANGE, width=6)
    f1, f2 = ImageFont.truetype(BLACK, 64), ImageFont.truetype(BOLD, 40)
    d.text((W / 2, 800), "PLACEHOLDER", font=f1, fill=ORANGE, anchor="mm")
    d.text((W / 2, 900), title, font=f2, fill="white", anchor="mm")
    d.text((W / 2, 980), sub, font=f2, fill=(190, 190, 200), anchor="mm")
    return lambda u: im

# ---------------------------------------------------------------- type
def grad(w, h):
    t = np.linspace(0, 1, w)[None, :, None]
    return Image.fromarray(((np.array(ORANGE) * (1 - t) + np.array(PINK) * t) * np.ones((h, 1, 1))).astype(np.uint8))

def text_img(lines, size, font=BLACK, gradient_lines=(), lead=1.08, shadow=True):
    """Centered block; lines listed in gradient_lines get the brand gradient fill."""
    f = ImageFont.truetype(font, size); lh = int(size * lead)
    w = max(math.ceil(f.getlength(l)) for l in lines) + 80; h = lh * len(lines) + 80
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for i, l in enumerate(lines):
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).text((w / 2, 40 + i * lh + lh / 2), l, font=f, fill=255, anchor="mm")
        fill = grad(w, h).convert("RGBA") if i in gradient_lines else Image.new("RGBA", (w, h), (255, 255, 255, 255))
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0)); layer.paste(fill, (0, 0), m)
        out.alpha_composite(layer)
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sh.putalpha(out.getchannel("A").filter(ImageFilter.GaussianBlur(10)).point(lambda v: min(255, int(v * 0.85))))
        base = Image.new("RGBA", (w, h), (0, 0, 0, 0)); base.alpha_composite(sh, (0, 4)); base.alpha_composite(out)
        out = base
    return out

def place(fr, img, cy, a=1.0, s=1.0, cx=W // 2):
    if a <= 0: return
    if img.width * s > W - 40: s = (W - 40) / img.width
    if s != 1.0: img = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)
    if a < 1: img = img.copy(); img.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
    x, y = round(cx - img.width / 2), round(cy - img.height / 2)
    y = min(max(y, SAFE_TOP), SAFE_BOT - img.height)        # never into the top 10 % / bottom 20 %
    fr.alpha_composite(img, (x, y))

def ease(x): x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 3
def slam(u):                                                # 1.35 -> 1.0 in ~0.15 s with fade
    return 1.0 + 0.35 * (1 - ease(u / 0.15)), min(1.0, u / 0.08)

def pill(text, size=46):
    f = ImageFont.truetype(BLACK, size); w, h = math.ceil(f.getlength(text)) + 60, int(size * 1.7)
    p = grad(w, h).convert("RGBA"); m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=255); p.putalpha(m)
    ImageDraw.Draw(p).text((w / 2, h / 2), text, font=f, fill="white", anchor="mm"); return p

def lower_third(name, role):
    f1, f2 = ImageFont.truetype(BLACK, 58), ImageFont.truetype(BOLD, 38)
    w = max(f1.getlength(name), f2.getlength(role)) + 90; h = 170
    im = Image.new("RGBA", (int(w), h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=26, fill=(16, 16, 19, 215))
    im.paste(grad(12, h - 40).convert("RGBA"), (26, 20))
    d.text((60, 22), name, font=f1, fill="white"); d.text((60, 102), role, font=f2, fill=(220, 220, 228))
    return im

LOGO = Image.open(os.path.join(FT, "Athlo_Logo.png")).convert("RGBA")

# ---------------------------------------------------------------- timeline
MONTAGE = [  # 1.5-8.0, shots 0.5-0.75 s, every cut on the 120 BPM eighth-note grid
    (1.50, 2.25, clip("metro"), "5:42am"),
    (2.25, 2.75, push("IMG_2673.HEIC", 0.40, 0.42), None),
    (2.75, 3.50, clip("tunnel"), None),
    (3.50, 4.25, clip("szr"), "Sheikh Zayed Road"),
    (4.25, 5.00, push("IMG_6396.JPG", 0.67, 0.55), None),
    (5.00, 5.50, inset("2b7b453a-c09c-48d3-887a-4082d7fd27ea.jpg"), None),
    (5.50, 6.00, push("5ad9f8c7-ee3f-4e22-8d4a-e0813f4b1bef.jpg", 0.5, 0.45), None),
    (6.00, 6.75, clip("run"), None),
    (6.75, 7.25, push("IMG_2681.HEIC", 0.39, 0.53, zoom=1.7, max_side=6000), None),
    (7.25, 8.00, push("IMG_2698.HEIC", 0.45, 0.50), None),
]
SHOTS = [(0.0, 1.5, clip("hook"), None)] + MONTAGE + [
    (8.0, 10.5, clip(ASSETS["suraj"]) if ASSETS["suraj"] else placeholder("Coach Suraj Gaikwad", "his best line from the invite video"), None),
    (10.5, 13.0, clip(ASSETS["mohini"]) if ASSETS["mohini"] else placeholder("Mohini, UAE national team archer", "the arrow release"), None),
    (13.0, 20.0, clip("stats"), None),
    (20.0, 23.0, clip(ASSETS["leaderboard"]) if ASSETS["leaderboard"] else placeholder("Final leaderboard", "screen recording, names blurred"), None),
    (23.0, 25.0, push("IMG_2690.HEIC", 0.5, 0.5), None),
    (25.0, 30.0, None, None),                                # end card (drawn)
]
CUT_F = [round(s[0] * FPS) for s in SHOTS] + [N]

HOOK = text_img(["30 days.", "One city.", "Here's what", "happened."], 104, gradient_lines=(1,))
PILLS = {s[3]: pill(s[3]) for s in MONTAGE if s[3]}
LT_SURAJ = lower_third("Coach Suraj Gaikwad", "Athlo 30x30")
LT_MOHINI = lower_third("Mohini", "UAE national team archer")
WINNERS = text_img(["Winners", "announced", "soon."], 104, gradient_lines=(1, 2))
END = [text_img(["Thank you, Dubai."], 104), text_img(["This was just the start."], 58, font=BOLD),
       text_img(["Follow for what's next."], 50, font=BOLD, gradient_lines=(0,))]

STAT_T = [(13.0, 2.5), (15.5, 2.5), (18.0, 2.0)]        # on the beat grid
def fmt(v): return f"{int(round(v)):,}"
def stat_card(i, t):
    label, value = STATS[i]
    t0, d = STAT_T[i]; u = t - t0
    if not (0 <= u < d): return None
    if value is None: num = "[X]"
    else: num = fmt(value * ease(min(1, u / 1.2)))          # count up over 1.2 s
    return text_img([num], 190, gradient_lines=(0,)), text_img([label], 76), u

def frame_at(i):
    t = i / FPS
    k = max(j for j in range(len(SHOTS)) if CUT_F[j] <= i)
    t0, t1, fn, cap = SHOTS[k]
    u = (i - CUT_F[k]) / max(1, CUT_F[k + 1] - CUT_F[k] - 1)
    if fn is None:                                            # end card on charcoal
        fr = Image.new("RGBA", (W, H), CHAR + (255,))
        e = t - 25.0
        lw = 620; logo = LOGO.resize((lw, round(LOGO.height * lw / LOGO.width)), Image.LANCZOS)
        place(fr, logo, 560, a=ease(e / 0.4), s=1 + 0.08 * (1 - ease(e / 0.5)))
        place(fr, END[0], 860, a=ease((e - 0.4) / 0.35))
        place(fr, END[1], 1010, a=ease((e - 1.0) / 0.35))
        place(fr, END[2], 1120, a=ease((e - 1.6) / 0.35))
        return fr.convert("RGB")
    fr = grade(fn(u)).convert("RGBA")
    if k == 0:                                                # hook: fully drawn from frame 1 (thumbnail)
        dim = Image.new("RGBA", (W, H), (0, 0, 0, 70)); fr.alpha_composite(dim)
        place(fr, HOOK, 640)
    if cap:
        s, a = slam(t - t0); place(fr, PILLS[cap], 330, a=a, s=s)
    if 8.0 <= t < 10.5: place(fr, LT_SURAJ, 1380, a=ease((t - 8.15) / 0.25))
    if 10.5 <= t < 13.0: place(fr, LT_MOHINI, 1380, a=ease((t - 10.65) / 0.25))
    if 13.0 <= t < 20.0:
        fr.alpha_composite(Image.new("RGBA", (W, H), (16, 16, 19, 120)))
        sc = stat_card(0 if t < 15.5 else 1 if t < 18.0 else 2, t)
        if sc:
            num, lab, uu = sc; s, a = slam(uu)
            place(fr, num, 820, a=a, s=s); place(fr, lab, 990, a=ease((uu - 0.1) / 0.2))
    if 23.0 <= t < 25.0:
        fr.alpha_composite(Image.new("RGBA", (W, H), (16, 16, 19, 110)))
        s, a = slam(t - 23.0); place(fr, WINNERS, 800, a=a, s=s)
    return fr.convert("RGB")

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--still":
        os.makedirs(os.path.join(R4, "stills"), exist_ok=True)
        for ts in sys.argv[2].split(","):
            frame_at(round(float(ts) * FPS)).save(os.path.join(R4, "stills", f"t{float(ts):05.2f}.jpg"), quality=88)
        sys.exit()
    out = os.path.join(R4, "picture.mp4")
    p = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "7M", "-bufsize", "14M",
                          "-profile:v", "high", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                          "-colorspace", "bt709", "-g", "15", out], stdin=subprocess.PIPE)
    for i in range(N):
        p.stdin.write(frame_at(i).tobytes())
    p.stdin.close(); p.wait(); print("wrote", out, N, "frames")
