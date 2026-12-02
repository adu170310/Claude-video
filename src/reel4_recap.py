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
W, H, FPS, DUR = 1080, 1920, 30, 35.0
N = int(DUR * FPS)
ORANGE, PINK, CHAR = (0xFF, 0xAD, 0x01), (0xFC, 0x04, 0x64), (0x10, 0x10, 0x13)
SAFE_TOP, SAFE_BOT = int(H * 0.10), int(H * 0.80)       # text lives between these
BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"

# Fill these in when they arrive; None = placeholder slot / "[X]".
ASSETS = {"suraj": "suraj2", "mohini": "mohini", "leaderboard": None}      # clip folders of 1080x1920 PNG frames
# Final 30x30 numbers (from the Athlo team). Minutes are "nearly 200,000": never shown as an exact total.
STATS = [  # (value, label, prefix line, round count-up to)
    (120, "people joined", None, 1),
    (1844, "activity entries logged", None, 1),
    (200000, "minutes of movement", "nearly", 1000),
]
# Final leaderboard, top five. Rank and name only (+ prize for the top three): no points, no formula.
BOARD = [(1, "Iyaad Arshad", "won a one-year Whoop"), (2, "Mohammad Kesuri", "won sneakers"),
         (3, "Abhijit", "won Gymshark gear"), (4, "Hussein Kesuri", None), (5, "Amir Varavala", None)]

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
    d = os.path.join(R4, "clips2", tag); fs = sorted(os.listdir(d))
    return lambda u: Image.open(os.path.join(d, fs[min(len(fs) - 1, int(u * len(fs)))])).convert("RGB")

def clip_inset(tag):
    """Clip narrower than 1080 (Mohini's reel is 576x1024): native size, never upscaled, on its own blurred fill."""
    d = os.path.join(R4, "clips2", tag); fs = sorted(os.listdir(d))
    def f(u):
        src = Image.open(os.path.join(d, fs[min(len(fs) - 1, int(u * len(fs)))])).convert("RGB")
        s = max(W / src.width, H / src.height)
        bg = src.resize((math.ceil(src.width * s), math.ceil(src.height * s)), Image.BILINEAR)
        x0, y0 = (bg.width - W) // 2, (bg.height - H) // 2
        bg = Image.blend(Image.new("RGB", (W, H)), bg.crop((x0, y0, x0 + W, y0 + H)).filter(ImageFilter.GaussianBlur(40)), 0.55)
        bg.paste(src, ((W - src.width) // 2, (H - src.height) // 2)); return bg
    return f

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
    f1, f2 = ImageFont.truetype(BLACK, 48), ImageFont.truetype(BOLD, 32)
    w = max(f1.getlength(name), f2.getlength(role)) + 90; h = 136
    im = Image.new("RGBA", (int(w), h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=26, fill=(16, 16, 19, 215))
    im.paste(grad(12, h - 40).convert("RGBA"), (26, 20))
    d.text((60, 16), name, font=f1, fill="white"); d.text((60, 80), role, font=f2, fill=(220, 220, 228))
    return im

LOGO = Image.open(os.path.join(FT, "Athlo_Logo.png")).convert("RGBA")

# ---------------------------------------------------------------- timeline
# ---------------------------------------------------------------- timeline, re-timed to the voiceover
# VO phrases (from Whisper word timings on work/footage/Reel4_VO.mp3) are placed at these reel times by
# reel4_recap_audio.py; every cut below starts on, or just ahead of, the phrase it belongs to.
VO_AT = {"30days": 0.0, "started": 2.4, "ended": 6.0, "national": 11.85, "120": 14.0, "1844": 16.5,
         "nearly": 20.3, "top5": 24.0, "first": 26.5, "iyaad": 28.0, "thanks": 30.2, "link": 32.8}
MONTAGE = [  # 1.5-9.3: shots follow the words ("5:42am", "packed metro", "Sheikh Zayed Road")
    (1.50, 2.40, push("IMG_6396.JPG", 0.67, 0.55), None),
    (2.40, 3.90, clip("metro2"), ("5:42am", 3.05)),              # pill lands on "five forty-two"
    (3.90, 4.60, push("IMG_2673.HEIC", 0.40, 0.42), None),
    (4.60, 5.70, clip("flood"), None),                            # "on a packed metro"
    (5.70, 6.30, clip("smoke2"), None),
    (6.30, 7.20, clip("run"), None),                              # "and ended with thousands of us"
    (7.20, 7.90, clip("para"), None),
    (7.90, 9.30, clip("szr2"), ("Sheikh Zayed Road", 8.15)),     # pill lands on "Sheikh Zayed Road"
]
SHOTS = [(0.0, 1.5, clip("hook"), None)] + MONTAGE + [
    (9.3, 11.8, clip(ASSETS["suraj"]), None),                     # Suraj speaks, no VO
    (11.8, 13.8, clip_inset(ASSETS["mohini"]), None),            # "Even the national team showed up."
    (13.8, 23.8, clip("stats4"), None),                           # three stat cards
    (23.8, 29.8, clip("board"), None),                            # leaderboard 5th -> 1st
    (29.8, 35.0, None, None),                                     # end card (drawn)
]
CUT_F = [round(s[0] * FPS) for s in SHOTS] + [N]

HOOK = text_img(["30 days.", "One city.", "Here's what", "happened."], 104, gradient_lines=(1,))
PILLS = {s[3][0]: pill(s[3][0]) for s in MONTAGE if s[3]}
LT_SURAJ = lower_third("Coach Suraj Gaikwad", "REPs UAE Level 4 Personal Trainer")
LT_MOHINI = lower_third("Mohini", "UAE national team archer")
END_TXT = text_img(["Thank you for", "moving with us"], 96, gradient_lines=(1,))
LINK = pill("Link in bio", size=54)

# ---------------------------------------------------------------- stat cards: one per card, quick count-up
STAT_T = [(13.8, 2.6), (16.4, 3.8), (20.2, 3.6)]           # each card spans its VO line
LABELS = [text_img([lab], 70) for _, lab, _, _ in STATS]
PREFIX = {i: text_img([pre], 64, font=BOLD) for i, (_, _, pre, _) in enumerate(STATS) if pre}
_num_cache = {}
def num_img(txt):
    if txt not in _num_cache: _num_cache[txt] = text_img([txt], 200, gradient_lines=(0,))
    return _num_cache[txt]
def stat_layer(fr, t):
    for i, (t0, d) in enumerate(STAT_T):
        u = t - t0
        if 0 <= u < d:
            value, _, _, step = STATS[i]
            v = value * ease(min(1.0, u / 0.9))                 # counts up in 0.9 s, then holds
            v = round(v / step) * step
            s, a = slam(u)
            if i in PREFIX: place(fr, PREFIX[i], 700, a=a)
            place(fr, num_img(f"{int(v):,}"), 830, a=a, s=s)
            place(fr, LABELS[i], 1000, a=ease((u - 0.1) / 0.2))

# ---------------------------------------------------------------- leaderboard: revealed 5th -> 1st
BOARD_T = {5: 24.3, 4: 24.9, 3: 25.5, 2: 26.3, 1: 28.0}         # 1st lands on the name
ROW_W, ROW_H, ROW_X, ROW_Y0, ROW_GAP = 880, 168, 70, 520, 190   # rows end at x=950, clear of IG's right rail
BOARD_TITLE = text_img(["Final leaderboard"], 76)
def board_row(rank, name, prize):
    top = rank <= 3
    im = Image.new("RGBA", (ROW_W, ROW_H), (0, 0, 0, 0))
    m = Image.new("L", (ROW_W, ROW_H), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, ROW_W - 1, ROW_H - 1), radius=34, fill=255)
    bg = grad(ROW_W, ROW_H).convert("RGBA") if top else Image.new("RGBA", (ROW_W, ROW_H), (16, 16, 19, 225))
    im.paste(bg, (0, 0), m)
    d = ImageDraw.Draw(im)
    fr_, fn, fp = ImageFont.truetype(BLACK, 92), ImageFont.truetype(BLACK, 58), ImageFont.truetype(BOLD, 38)
    d.text((44, ROW_H / 2), f"{rank}", font=fr_, fill="white" if top else (255, 173, 1), anchor="lm")
    if prize:
        d.text((150, 52), name, font=fn, fill="white", anchor="lm")
        d.text((150, 118), prize, font=fp, fill=(255, 255, 255, 235), anchor="lm")
    else:
        d.text((150, ROW_H / 2), name, font=fn, fill="white", anchor="lm")
    if not top:
        d.rounded_rectangle((0, 0, ROW_W - 1, ROW_H - 1), radius=34, outline=(255, 255, 255, 40), width=2)
    sh = Image.new("RGBA", (ROW_W + 40, ROW_H + 40), (0, 0, 0, 0))
    shm = Image.new("L", sh.size, 0); ImageDraw.Draw(shm).rounded_rectangle((20, 28, ROW_W + 19, ROW_H + 27), radius=34, fill=150)
    sh.paste((0, 0, 0, 255), (0, 0), shm.filter(ImageFilter.GaussianBlur(14))); sh.alpha_composite(im, (20, 20))
    return sh
ROWS = {r: board_row(r, n, p) for r, n, p in BOARD}
def board_layer(fr, t):
    fr.alpha_composite(Image.new("RGBA", (W, H), (16, 16, 19, 150)))
    place(fr, BOARD_TITLE, 380, a=ease((t - 23.8) / 0.3))
    for rank, t0 in BOARD_T.items():
        u = t - t0
        if u < 0: continue
        k = ease(u / 0.28)
        row = ROWS[rank]
        if rank == 1 and u < 0.4:                               # #1 lands bigger
            sc = 1 + 0.12 * (1 - ease(u / 0.4))
            row = row.resize((round(row.width * sc), round(row.height * sc)), Image.LANCZOS)
        if k < 1:
            row = row.copy(); row.putalpha(row.getchannel("A").point(lambda v: int(v * k)))
        y = ROW_Y0 + (rank - 1) * ROW_GAP + round((1 - k) * 60)
        x = ROW_X - 20 - (row.width - ROWS[rank].width) // 2 + round((1 - k) * -80)
        fr.alpha_composite(row, (x, y - (row.height - ROWS[rank].height) // 2))

def frame_at(i):
    t = i / FPS
    k = max(j for j in range(len(SHOTS)) if CUT_F[j] <= i)
    t0, t1, fn, cap = SHOTS[k]
    u = (i - CUT_F[k]) / max(1, CUT_F[k + 1] - CUT_F[k] - 1)
    if fn is None:                                            # end card on charcoal
        fr = Image.new("RGBA", (W, H), CHAR + (255,))
        e = t - 29.8
        lw = 600; logo = LOGO.resize((lw, round(LOGO.height * lw / LOGO.width)), Image.LANCZOS)
        place(fr, logo, 620, a=ease(e / 0.4), s=1 + 0.08 * (1 - ease(e / 0.5)))
        place(fr, END_TXT, 900, a=ease((e - 0.4) / 0.35))       # "Thank you for moving with us" (30.2 s)
        s, a = slam(e - 3.0) if e >= 3.0 else (1, 0)              # "Link in bio" on the VO (32.8 s)
        place(fr, LINK, 1140, a=a, s=s)
        return fr.convert("RGB")
    fr = grade(fn(u)).convert("RGBA")
    if k == 0:                                                # hook: fully drawn from frame 1 (thumbnail)
        fr.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 70)))
        place(fr, HOOK, 640)
    if cap and t >= cap[1]:
        s, a = slam(t - cap[1]); place(fr, PILLS[cap[0]], 330, a=a, s=s)
    if 9.3 <= t < 11.8: place(fr, LT_SURAJ, 1468, a=ease((t - 9.45) / 0.25))
    if 11.8 <= t < 13.8: place(fr, LT_MOHINI, 1468, a=ease((t - 11.9) / 0.2))
    if 13.8 <= t < 23.8:
        fr.alpha_composite(Image.new("RGBA", (W, H), (16, 16, 19, 120)))
        stat_layer(fr, t)
    if 23.8 <= t < 29.8:
        board_layer(fr, t)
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
