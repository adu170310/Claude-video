#!/usr/bin/env python3
"""Assemble Reel 3 from a PNG frame sequence: captions, end card, original music + SFX, mixes, narration script.
Usage: python3 assemble.py FRAMES_DIR OUT_DIR NAME [--draft]
Outputs in OUT_DIR: NAME.mp4 (music + SFX, -14 LUFS), NAME_music_only.wav, NAME_sfx_only.wav, NAME_narration.txt/.srt"""
import os, sys, json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FR, OUT, NAME = sys.argv[1], sys.argv[2], sys.argv[3]; DRAFT = "--draft" in sys.argv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(os.path.dirname(ROOT), "assets", "athlo_logo.jpg")
W, H, FPS, N = 1080, 1920, 30, 600
DUR = N / FPS
os.makedirs(OUT, exist_ok=True)
BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf" if os.path.exists("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf") else "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
ORANGE, PINK, CHAR = (0xFF, 0xAD, 0x01), (0xFC, 0x04, 0x64), (0x10, 0x10, 0x13)

# ------------------------------------------------------------------ timing (seconds)
CAPS = [  # (start, end, text, size)
    (0.25, 2.95, "11:58pm.\nLast day of the challenge.", 92),
    (3.15, 5.95, "She hadn't logged\ntoday's session.", 96),
    (13.5, 15.0, "Logged.", 190),
]
END_CARD = 17.0                # end card fades in here and holds to 20.0
SAFE_TOP, SAFE_BOT = int(H * 0.10), int(H * 0.80)          # text stays out of top 10% / bottom 20%
MID_TOP, MID_BOT = H // 3, 2 * H // 3                     # captions live in the middle third

# ------------------------------------------------------------------ graphics
def text_block(text, size, font=BLACK, fill=(255, 255, 255), shadow=True, track=0, maxw=940):
    lines = text.split("\n")
    while True:
        f = ImageFont.truetype(font, size)
        if max(f.getlength(l) for l in lines) <= maxw or size <= 40: break
        size -= 2
    lh = int(size * 1.12)
    w = max(int(f.getlength(l)) for l in lines) + 80; h = lh * len(lines) + 60
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        d.text(((w - f.getlength(l)) / 2, 30 + i * lh), l, font=f, fill=fill + (255,))
    if shadow:
        a = img.split()[3].filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .75))
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sh.putalpha(a)
        base = Image.new("RGBA", img.size, (0, 0, 0, 0)); base.alpha_composite(sh, (0, 8)); base.alpha_composite(img)
        img = base
    return img

def gradient(w, h, c0=ORANGE, c1=PINK):
    g = np.linspace(0, 1, w)[None, :, None]
    return Image.fromarray(np.repeat((1 - g) * np.array(c0) + g * np.array(c1), h, 0).astype(np.uint8))

CAP_IMGS = [(s, e, text_block(t, sz)) for s, e, t, sz in CAPS]
for s, e, im in CAP_IMGS:  # check placement against the middle-third rule
    assert im.height < (MID_BOT - MID_TOP), "caption taller than the middle third"

def end_card():
    """Charcoal card with brand glow, logo on a white pill, two lines of copy. All text inside the safe zone."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); bg = np.ones((H, W, 3), np.float32) * np.array(CHAR, np.float32)
    for cx, cy, col, r in ((200, 700, ORANGE, 650), (900, 1250, PINK, 700)):
        m = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)))[..., None] * .32; bg = bg * (1 - m) + np.array(col) * m
    card = Image.fromarray(bg.astype(np.uint8)).convert("RGBA")
    lg = Image.open(LOGO).convert("RGB").crop((80, 560, 1560, 1000)); lw = 620
    lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
    pill = Image.new("RGBA", (lg.width + 120, lg.height + 70), (0, 0, 0, 0))
    ImageDraw.Draw(pill).rounded_rectangle((0, 0, pill.width - 1, pill.height - 1), radius=pill.height // 2, fill=(255, 255, 255, 255))
    pill.paste(lg, (60, 35)); card.alpha_composite(pill, ((W - pill.width) // 2, 640))
    l1 = text_block("Every session counts.\nLog it on Athlo.", 84, shadow=False)
    card.alpha_composite(l1, ((W - l1.width) // 2, 900))
    f = ImageFont.truetype(BOLD, 52); t = "Follow @athlo.uae"; tw = int(f.getlength(t))
    bar = Image.new("RGBA", (tw + 90, 96), (0, 0, 0, 0)); m = Image.new("L", bar.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, bar.width - 1, bar.height - 1), radius=48, fill=255)
    bar.paste(gradient(*bar.size), (0, 0), m); ImageDraw.Draw(bar).text((45, 17), t, font=f, fill="white")
    card.alpha_composite(bar, ((W - bar.width) // 2, 1150))
    assert 1150 + 96 < SAFE_BOT and 640 > SAFE_TOP
    return card
CARD = end_card()

# ------------------------------------------------------------------ picture
def render_video(silent):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    for f in range(N):
        im = Image.open(os.path.join(FR, f"f{f:04d}.png")).convert("RGB")
        if im.size != (W, H): im = im.resize((W, H), Image.BICUBIC)
        im = im.convert("RGBA"); t = f / FPS
        for s, e, cap in CAP_IMGS:
            if s <= t < e:
                k = min(1, (t - s) / 0.12, (e - t) / 0.12)                     # quick fade in/out
                pop = 1.0 + (0.18 * max(0, 1 - (t - s) / 0.18) if cap.height > 300 else 0)   # "Logged." slams in
                c = cap if pop == 1.0 else cap.resize((int(cap.width * pop), int(cap.height * pop)), Image.LANCZOS)
                c = c.copy(); c.putalpha(c.split()[3].point(lambda v: int(v * k)))
                y = (MID_TOP + MID_BOT) // 2 - c.height // 2 + (150 if cap.height < 300 else 0)
                im.alpha_composite(c, ((W - c.width) // 2, y))
        if t >= END_CARD:
            a = min(1, (t - END_CARD) / 0.35); cd = CARD.copy(); cd.putalpha(int(255 * a)); im.alpha_composite(cd)
        enc.stdin.write(im.convert("RGB").tobytes())
    enc.stdin.close(); assert enc.wait() == 0

# ------------------------------------------------------------------ original music + SFX (numpy synthesis)
SR = 48000; T = np.arange(int(DUR * SR)) / SR; RNG = np.random.default_rng(3)
def env(t0, a=0.005, d=0.3):
    tt = T - t0; return np.where(tt < 0, 0, np.minimum(1, np.maximum(tt, 0) / a) * np.exp(-np.maximum(tt, 0) / d))
def tone(f, t0, d, kind="sine", a=0.005):
    tt = np.maximum(T - t0, 0); ph = 2 * np.pi * f * tt
    w = {"sine": np.sin(ph), "saw": 2 * ((f * tt) % 1) - 1, "sq": np.sign(np.sin(ph))}[kind]
    return w * env(t0, a, d)
NOISE = RNG.standard_normal(len(T))
BPM = 120; BEAT = 60 / BPM
def note(n): return 440 * 2 ** ((n - 69) / 12)

music = np.zeros_like(T); sfx = np.zeros_like(T)
# A (0-6 s): tense drone + plucked ostinato, D minor
drone = sum(tone(note(n), 0, 6.5, "saw", a=1.2) for n in (38, 45, 50)) * 0.06
music += drone * (T < 6.2)
for i in range(12):
    t0 = i * BEAT; n = (62, 65, 69, 65)[i % 4]; music += 0.10 * tone(note(n), t0, 0.18, "sq", a=0.002)
# 3.0 s "braam" on the realisation
music += 0.32 * sum(tone(note(n), 3.0, 1.6, "saw", a=0.02) for n in (26, 38, 45, 50))
music += 0.6 * tone(45, 3.0, 0.6) + 0.25 * NOISE * env(3.0, 0.001, 0.08)
# B (6-12 s): action - kick on beats, toms on 8ths, saw ostinato on 16ths, riser into the dive
for i in range(int(6 / (BEAT / 2))):
    t0 = 6 + i * BEAT / 2
    if t0 >= 11.0: break
    if i % 2 == 0: music += 0.75 * np.sin(2 * np.pi * (48 * np.maximum(T - t0, 0) + 90 * 0.03 * (1 - np.exp(-np.maximum(T - t0, 0) / 0.03)))) * env(t0, 0.001, 0.2)
    music += 0.22 * tone(110 if i % 4 else 82, t0, 0.15) + 0.06 * NOISE * env(t0, 0.001, 0.03)
for i in range(int(5 / (BEAT / 4))):
    t0 = 6 + i * BEAT / 4
    if t0 >= 11.0: break
    n = (50, 53, 57, 62, 57, 53)[i % 6] + (5 if 8 <= t0 < 10 else 0); music += 0.07 * tone(note(n), t0, 0.1, "saw", a=0.002)
rise = np.clip((T - 9.0) / 2.0, 0, 1) * (T < 11.05)
music += 0.25 * NOISE * rise ** 2 + 0.12 * np.sin(2 * np.pi * (300 + 900 * rise) * T) * rise
# slow-mo (11.05-13.5): everything drops, deep heartbeat + fast clock ticks, tension pad
music += 0.12 * sum(tone(note(n), 11.05, 3.0, "saw", a=0.4) for n in (38, 50, 53)) * (T < 13.45)
for t0 in np.arange(11.2, 13.45, 0.5): music += 0.5 * tone(55, t0, 0.18) + 0.35 * tone(52, t0 + 0.18, 0.2)
# 13.5 s BIG HIT on "Logged." + triumphant major (D major) section to the end
music += 0.9 * np.sin(2 * np.pi * (40 * np.maximum(T - 13.5, 0) + 120 * 0.05 * (1 - np.exp(-np.maximum(T - 13.5, 0) / 0.05)))) * env(13.5, 0.001, 0.6)
music += 0.35 * NOISE * env(13.5, 0.001, 0.35)
for k, (t0, chord) in enumerate(((13.5, (50, 54, 57, 62)), (15.0, (47, 50, 54, 59)), (16.0, (43, 47, 50, 55)), (17.0, (45, 49, 52, 57)), (18.0, (50, 54, 57, 62, 66)))):
    d = 1.6 if t0 < 18 else 3.0
    music += 0.09 * sum(tone(note(n), t0, d, "saw", a=0.03) + tone(note(n + 12), t0, d, "sine", a=0.03) for n in chord)
for i in range(int((DUR - 13.5) / (BEAT / 2))):
    t0 = 13.5 + i * BEAT / 2
    if i % 2 == 0: music += 0.45 * np.sin(2 * np.pi * (50 * np.maximum(T - t0, 0))) * env(t0, 0.001, 0.15)
    music += 0.05 * NOISE * env(t0, 0.001, 0.025)
music *= np.where(T > DUR - 1.2, np.clip((DUR - T) / 1.2, 0, 1), 1)

# SFX: clock ticks (0-6 s every second, 12-13.5 s faster), whooshes on action beats, thud, confetti pop + sparkles
def click(t0, f=3200, g=0.35):
    return g * (tone(f, t0, 0.012) + 0.6 * NOISE * env(t0, 0.0005, 0.006))
for t0 in np.arange(0.0, 6.0, 1.0): sfx += click(t0, 3200 if int(t0) % 2 == 0 else 2600)
for t0 in np.arange(12.0, 13.45, 0.25): sfx += click(t0, 3400, 0.3)
def whoosh(t0, d=0.45, g=0.45):
    tt = np.clip((T - t0) / d, 0, 1); shape = np.sin(np.pi * tt) ** 2 * ((T >= t0) & (T <= t0 + d))
    band = NOISE * shape; return g * (band - np.roll(band, 3)) * 2.2
for t0 in (5.95, 6.9, 7.95, 9.95, 10.9): sfx += whoosh(t0)
sfx += 0.55 * tone(60, 16.2, 0.25) + 0.2 * NOISE * env(16.2, 0.001, 0.05)       # body hits the floor
sfx += 0.4 * NOISE * env(15.65, 0.001, 0.06)                                     # confetti pop
for i in range(16): sfx += 0.06 * tone(RNG.uniform(2500, 6000), 15.7 + i * 0.09, 0.25)
sfx += 0.25 * tone(1046.5, 13.5, 0.6) + 0.18 * tone(1568, 13.52, 0.6)            # "ding" on the tick

def reverb(x, mix=0.25):
    ir_t = np.arange(int(1.2 * SR)) / SR; ir = RNG.standard_normal(len(ir_t)) * np.exp(-ir_t / 0.35); ir[0] = 0
    wet = np.fft.irfft(np.fft.rfft(x, len(x) + len(ir)) * np.fft.rfft(ir, len(x) + len(ir)))[:len(x)]
    wet /= (np.abs(wet).max() + 1e-9); dry = x / (np.abs(x).max() + 1e-9)
    return (1 - mix) * dry + mix * wet
def wav(path, x):
    x = np.tanh(x * 0.9); st = np.stack([x, np.roll(x, 240)], 1)                  # tiny width
    raw = (np.clip(st, -1, 1) * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", path], input=raw, check=True)
music = reverb(music, 0.22); sfx = sfx / (np.abs(sfx).max() + 1e-9)

def loudnorm(inp, out, I=-14, TP=-1.5):
    txt = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", inp, "-af", f"loudnorm=I={I}:TP={TP}:LRA=11:print_format=json",
                          "-f", "null", "-"], stderr=subprocess.PIPE, text=True).stderr
    m = json.loads(txt[txt.rfind("{"):txt.rfind("}") + 1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", inp, "-af",
                    f"loudnorm=I={I}:TP={TP}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
                    f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true", "-ar", "48000", out], check=True)

tmp = os.path.join(OUT, "_tmp"); os.makedirs(tmp, exist_ok=True)
wav(f"{tmp}/music.wav", music * 0.8); wav(f"{tmp}/sfx.wav", sfx * 0.7); wav(f"{tmp}/mix.wav", music * 0.75 + sfx * 0.45)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/mix.wav", "-af", "acompressor=threshold=-22dB:ratio=3:attack=8:release=150:makeup=5,alimiter=limit=0.6:level=false,"
                "loudnorm=I=-14.7:TP=-2.3:LRA=11,aresample=48000",
                f"{tmp}/mix_n.wav"], check=True);   # dynamic mode: hits -14 LUFS under the ceiling loudnorm(f"{tmp}/music.wav", os.path.join(OUT, f"{NAME}_music_only.wav"))
loudnorm(f"{tmp}/sfx.wav", os.path.join(OUT, f"{NAME}_sfx_only.wav"), I=-18)

# narration / caption script for an ElevenLabs voiceover
lines = [(0.25, 2.95, "11:58pm. Last day of the challenge."), (3.15, 5.95, "She hadn't logged today's session."),
         (13.5, 15.0, "Logged."), (17.2, 19.8, "Every session counts. Log it on Athlo. Follow @athlo.uae")]
def ts(t): return f"{int(t // 3600):02d}:{int(t // 60) % 60:02d}:{int(t) % 60:02d},{int(round((t % 1) * 1000)):03d}"
open(os.path.join(OUT, f"{NAME}_narration.srt"), "w").write("".join(f"{i}\n{ts(s)} --> {ts(e)}\n{t}\n\n" for i, (s, e, t) in enumerate(lines, 1)))
open(os.path.join(OUT, f"{NAME}_narration.txt"), "w").write(
    "The 11:59pm log - voiceover script (20.0 s). Read in a deadpan movie-trailer voice; the music leaves room at each line.\n\n" +
    "".join(f"[{s:05.2f}s - {e:05.2f}s]  {t}\n" for s, e, t in lines))

silent = f"{tmp}/picture.mp4"; render_video(silent)
final = os.path.join(OUT, f"{NAME}.mp4")
br = "3M" if DRAFT else "9M"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", f"{tmp}/mix_n.wav", "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-b:v", br, "-maxrate", "12M", "-bufsize", "18M",
                "-g", "15", "-bf", "2", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", f"{DUR}", "-movflags", "+faststart", final], check=True)
print("WROTE", final, os.path.getsize(final) // 1024, "KB")
