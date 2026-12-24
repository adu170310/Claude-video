#!/usr/bin/env python3
"""Athlo volley reel: composite titles, freeze, tracer, app and end card. Built on the kingfisher film's compositor.

  film.py --work DIR still 60,110,...   single output frames -> stills/
  film.py --work DIR render A B         output frames [A,B) -> seg_A.mkv (lossless-ish)
DIR holds pl/ (cleaned frames), mb/ (fine freeze matte), mi/ (fast mattes) and track.npz.
"""
import math, os, subprocess, sys
import cv2, numpy as np, skia
from timeline import *

W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__)); AS = os.path.join(HERE, "..", "assets")
CREAM, ORANGE, PINK = (255, 250, 244), (255, 150, 10), (255, 0, 98)     # sampled from the logo rings
INK = np.float32([.040, .066, .078])                                    # the app's own dark, deepened
LUM = np.float32([.2126, .7152, .0722])
WORK = "."

# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def out_expo(x): x = clamp(x); return 1 - 2 ** (-10 * x) if x < 1 else 1.0
def in_cubic(x): return clamp(x) ** 3
def io_cubic(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def out_cubic(x): return 1 - (1 - clamp(x)) ** 3
def mixc(u): return tuple(int(a + (b - a) * clamp(u)) for a, b in zip(ORANGE, PINK))

def tf(n): return skia.Typeface.MakeFromFile(os.path.join(AS, "fonts", n))
B7, M5 = tf("SG-700.ttf"), tf("SG-500.ttf")
def font(face, size):
    f = skia.Font(face, size); f.setEdging(skia.Font.Edging.kAntiAlias); f.setSubpixel(True); return f

def paint(c, a=1.0, stroke=0, blur=0):
    p = skia.Paint(AntiAlias=True, Color=skia.Color(*c, int(255 * clamp(a))))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p
def brand(p, x0, y0, x1, y1, a=1.0):
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x1, y1)],
                [skia.Color(*ORANGE), skia.Color(*PINK)])); p.setAlphaf(clamp(a)); return p

class Layer:
    """Transparent premultiplied RGBA canvas -> float rgb (premul) + alpha."""
    def __init__(s, w=W, h=H):
        s.a = np.zeros((h, w, 4), np.uint8)
        s.surf = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), s.a)
        s.c = s.surf.getCanvas()
    def get(s):
        s.surf.flushAndSubmit(); f = s.a.astype(np.float32) / 255
        return f[..., :3], f[..., 3:]
def over(bg, L):
    rgb, a = L if isinstance(L, tuple) else L.get(); return bg * (1 - a) + rgb

TR = None
def track():
    global TR
    if TR is None:
        from scipy.ndimage import gaussian_filter1d, median_filter
        z = np.load(f"{WORK}/track.npz"); b, s = z["ball"].copy(), z["shift"]
        for lo, hi in ((26, 71), (99, 114), (146, 191)):
            for k in range(3):
                v = b[lo:hi + 1, k]; ok = ~np.isnan(v); v = np.interp(np.arange(len(v)), np.nonzero(ok)[0], v[ok])
                b[lo:hi + 1, k] = gaussian_filter1d(median_filter(v, 5, mode="nearest"), .9 if k < 2 else 2.5, mode="nearest")
        TR = b, s
    return TR

def frame(i): return cv2.imread(f"{WORK}/pl/{i:04d}.png")[:, :, ::-1].astype(np.float32) / 255
def matte(i):
    p = f"{WORK}/mb/{i:04d}.png"; m = cv2.imread(p if os.path.exists(p) else f"{WORK}/mi/{i:04d}.png", 0)
    b = track()[0][i]
    if i <= A_END and not np.isnan(b[0]):                 # the fast matte loses the ball in the air: add it from the track
        c = np.zeros_like(m); cv2.circle(c, (int(b[0] * 8), int(b[1] * 8)), int((b[2] - 1) * 8), 255, -1, cv2.LINE_AA, 3)
        m = np.maximum(m, cv2.GaussianBlur(c, (0, 0), 1.2))
    return m.astype(np.float32) / 255

def scale_about(im, k, cx, cy, dx=0, dy=0):
    M = np.float32([[k, 0, cx - k * cx + dx], [0, k, cy - k * cy + dy]])
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

# ---------------------------------------------------------------- titles
def big_word(text, size, x, base_y, o, t_in, t_out, style, track_=-.03):
    """Large word, letter by letter; a closing full stop takes the logo's orange. Returns (rgb premul, alpha) or None."""
    if o < t_in or o > t_out + 12: return None
    L = Layer(); f = font(B7, size); gap = size * track_; cap = size * .70
    ws = [f.measureText(ch) for ch in text]
    if x is None: x = (W - sum(ws) - gap * (len(text) - 1)) / 2
    for k, ch in enumerate(text):
        SUB = 1 if style == "rise" else 14                 # sub-frame samples = real motion blur on fast entrances
        for s in range(SUB):
            oo = o + s / SUB * .5
            if style == "rise": e = out_expo((oo - t_in - 1.6 * k) / 20); dy, a = (1 - e) * cap * .8, out_cubic((oo - t_in - 1.6 * k) / 9)
            else: e = out_expo((oo - t_in - 1.5 * k) / 13); dy, a = -(1 - e) * 260, out_cubic((oo - t_in - 1.5 * k) / 4)
            q = in_cubic((oo - t_out - k * .6) / 7); dy -= q * 150; a *= 1 - q
            if a <= .004: continue
            L.c.save()
            if style == "rise": L.c.clipRect(skia.Rect.MakeLTRB(0, base_y - cap - 60, W, base_y + 14))
            p = paint(ORANGE if ch == "." else CREAM, a / SUB)
            if SUB > 1: p.setBlendMode(skia.BlendMode.kPlus)
            L.c.drawString(ch, x, base_y + dy, f, p); L.c.restore()
        x += ws[k] + gap
    return L.get()

def fit(text, width, face=B7, track_=-.03):
    return width / (font(face, 1000).measureText(text) / 1000 + track_ * (len(text) - 1))
def text_env(o, a, b, up=14, dn=8): return io_cubic((o - a) / up) * (1 - io_cubic((o - b) / dn))

def contours(m):
    """Outline a steady step outside the cut-out, longest first."""
    g = cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (27, 27))), (0, 0), 4)
    cs, _ = cv2.findContours((g > .5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float32); k = 7; pad = np.vstack([c[-k:], c, c[:k]])
    return np.stack([np.convolve(pad[:, j], np.ones(2 * k + 1) / (2 * k + 1), "valid") for j in (0, 1)], 1)

# ---------------------------------------------------------------- tracer behind the ball
def ribbon(L, o):
    s = src_of(o); b, sh = track()
    if C_SRC <= s <= 191 and o >= CUTC: lo, n, fade = C_SRC, s, 1 - io_cubic((s - 181) / 10)
    else: return
    idx = np.arange(max(lo, n - 34), n + 1)
    if len(idx) < 4 or fade <= 0: return
    pts = b[idx, :2] + (sh[n] - sh[idx])
    if lo == C_SRC: pts = np.vstack([pts[0] + (pts[0] - pts[3]) * np.array([[2.2], [1.1]]), pts])     # it came from off-screen
    from scipy.interpolate import splprep, splev
    tck, _ = splprep(pts.T, s=len(pts) * 6, k=3); m = len(pts) * 10
    p = np.array(splev(np.linspace(0, 1, m), tck)).T
    for blur, w, al in ((26, 70, .4), (0, 26, .95), (0, 7, .9)):
        for j in range(m - 1):
            u = j / m
            if blur and j % 3: continue
            q = min(m - 1, j + (3 if blur else 1))
            pt = paint((255, 236, 214) if w == 5 else mixc(1 - u), al * fade * u ** 1.15, max(.6, w * (.2 + .8 * u)), blur)
            if not blur: pt.setStrokeCap(skia.Paint.kButt_Cap)
            L.c.drawLine(*map(float, p[j]), *map(float, p[q]), pt)

# ---------------------------------------------------------------- light and grade
RNG = np.random.default_rng(7)
DUST = [dict(x=RNG.uniform(0, W), y=RNG.uniform(0, H), z=RNG.uniform(.35, 1) ** 2, ph=RNG.uniform(0, 6.28), v=RNG.uniform(.4, 1)) for _ in range(46)]
def dust(o, sx):
    im = np.zeros((H // 2, W // 2), np.float32)
    for d in DUST:
        z = d["z"]; x = (d["x"] + sx * (.5 + z) + 14 * math.sin(o / 30 * d["v"] + d["ph"]) + o * .5) % (W + 160) - 80
        y = (d["y"] - o * 1.1 * d["v"] + 10 * math.cos(o / 26 + d["ph"])) % (H + 160) - 80
        r = 1.2 + z * 8; a = (.4 if z < .3 else .09) * (.6 + .4 * math.sin(o / 11 * d["v"] + d["ph"]))
        cv2.circle(im, (int(x * 8), int(y * 8)), int(r * 8), max(0, a), -1, cv2.LINE_AA, 4)
    return cv2.resize(cv2.GaussianBlur(im, (0, 0), 1.5), (W, H))[..., None]

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = 1 - .30 * np.clip((((xx - W / 2) / (W * .78)) ** 2 + ((yy - H * .5) / (H * .66)) ** 2), 0, 1)[..., None] ** 1.5
GR = np.stack([cv2.GaussianBlur(g, (0, 0), .7) for g in np.random.default_rng(11).normal(0, 1, (8, H, W)).astype(np.float32)])

def grade(im, bloom=.2):
    im = np.clip(im, 0, 1); lum = (im @ LUM)[..., None]
    s = im + .20 * (im * im * (3 - 2 * im) - im) + .035 * im * (1 - im) * 4 * .5     # gentle S, midtones lifted for phones
    s = s + np.float32([-.008, .002, .014]) * (1 - lum) ** 2 + np.float32([.026, .008, -.018]) * lum ** 1.2
    l2 = (s @ LUM)[..., None]; s = l2 + (s - l2) * 1.12
    hi = cv2.resize(np.clip(im - .72, 0, 1), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    gl = cv2.resize(cv2.GaussianBlur(hi, (0, 0), 14), (W, H)) * np.float32([1.1, 1, .9])
    return 1 - (1 - np.clip(s, 0, 1)) * (1 - np.clip(gl * bloom * 4, 0, .5))

def stage(o):
    """Dark set for phone and end card: app ink, brand light from two sides, the hero's ring lines."""
    d = 14 * math.sin(o / 40)
    g1 = np.exp(-(((xx + 40 - d) / 520) ** 2 + ((yy - 520) / 640) ** 2))[..., None]
    g2 = np.exp(-(((xx - 1120 + d) / 520) ** 2 + ((yy - 1420) / 640) ** 2))[..., None]
    return INK + g1 * np.float32([.27, .062, .012]) + g2 * np.float32([.30, .0, .135])

# ---------------------------------------------------------------- phone
PW, PH = 560, 1214                                        # screen, 430 x 932 pt
SC = PW / 430
def rr(x, y, w, h, r): return skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)
_shots = {}
def shot(k):
    if k not in _shots: _shots[k] = skia.Image.open(f"{AS}/app/{k:03d}.png")
    return _shots[k]
def phone_layer(o):
    """The whole phone. Status bar and browser bar are drawn; everything between them is the captured page."""
    L = Layer(); c = L.c; x, y = (W - PW) / 2, 400
    c.drawRRect(rr(x - 26, y + 6, PW + 52, PH + 40, 96), paint((0, 0, 0), .55, blur=42))
    c.drawRRect(rr(x - 19, y - 19, PW + 38, PH + 38, 92), brand(paint(CREAM), x, y, x + PW, y + PH, .0) if 0 else paint((92, 98, 104)))
    c.drawRRect(rr(x - 16, y - 16, PW + 32, PH + 32, 90), paint((30, 33, 36))); c.drawRRect(rr(x - 13, y - 13, PW + 26, PH + 26, 87), paint((6, 7, 8)))
    c.save(); c.clipRRect(rr(x, y, PW, PH, 74), True); c.drawRect(skia.Rect.MakeXYWH(x, y, PW, PH), paint((247, 245, 240)))
    c.translate(x, y); c.scale(SC, SC)                     # points from here on
    k = int(round(20 * clamp((o - SWIPE) / 20))); im = shot(k)      # captured with its own ease
    CUT_PT = 733
    c.drawImageRect(im, skia.Rect.MakeWH(1290, CUT_PT * 3), skia.Rect.MakeXYWH(0, 59, 430, CUT_PT), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))
    ink = (29, 47, 54)
    c.drawString("9:41", 52, 38, font(B7, 17), paint(ink)); c.drawRRect(rr(153, 11, 124, 36, 18), paint((4, 4, 5)))
    for i in range(4): c.drawRRect(rr(326 + i * 5, 34 - 3 * i, 3.4, 4 + 3 * i, 1), paint(ink))
    c.drawRRect(rr(354, 25, 25, 13, 4), paint(ink, .5, 1.2)); c.drawRRect(rr(356, 27, 21, 9, 2.4), paint(ink))
    by = 59 + CUT_PT                                       # browser bar
    c.drawRect(skia.Rect.MakeXYWH(0, by, 430, 200), paint((240, 238, 232))); c.drawRect(skia.Rect.MakeXYWH(0, by, 430, .8), paint(ink, .14))
    c.drawRRect(rr(66, by + 20, 298, 50, 25), paint((255, 255, 255)))
    f = font(M5, 18); s = "app.athlo.site"; w = f.measureText(s); tx = 215 - w / 2 + 9
    c.drawString(s, tx, by + 51, f, paint(ink))
    c.drawRRect(rr(tx - 19, by + 42, 11, 9, 2), paint(ink)); c.drawArc(skia.Rect.MakeXYWH(tx - 17, by + 36, 7, 11), 180, 180, False, paint(ink, 1, 1.7))
    p = skia.Path(); p.moveTo(39, by + 37); p.lineTo(30, by + 45); p.lineTo(39, by + 53); c.drawPath(p, paint(ink, .55, 2.4))
    for i in range(3): c.drawCircle(388 + 7 * i, by + 45, 2, paint(ink, .8))
    c.drawRRect(rr(145, 919, 140, 5, 2.5), paint(ink))
    # touch: a finger-sized dot that drags the picker, then taps Football
    fx, fy = 146.7 + 55.5, 59 + 647.9 + 20
    drag = clamp((o - SWIPE) / 20); e = 4 * drag ** 3 if drag < .5 else 1 - (-2 * drag + 2) ** 3 / 2
    a = out_cubic((o - SWIPE + 8) / 7) * (1 - in_cubic((o - TAP - 4) / 6)); tap = math.exp(-((o - TAP) / 2.6) ** 2)
    if a > 0:
        r = 19 - 5 * tap; px = fx + 215 * (1 - e) - 30 * (1 - e)
        c.drawCircle(px, fy, r, paint(ink, .22 * a)); c.drawCircle(px, fy, r, paint((255, 255, 255), .75 * a, 2))
    e = (o - TAP) / 14
    if 0 < e < 1: c.drawRRect(rr(146.7 - 8 * e, 706.9 - 8 * e, 111 + 16 * e, 40 + 16 * e, 20 + 8 * e), brand(paint(ORANGE, 1, 3 * (1 - e) + .8), 146, 706, 258, 746, (1 - e)))
    if o >= TAP: c.drawRRect(rr(146.7, 706.9, 111, 40, 20), brand(paint(ORANGE, 1, 2.6), 146, 706, 258, 746, out_cubic((o - TAP) / 6)))
    c.restore()
    return L.get()

def put_phone(im, o):
    rgb, a = phone_layer(o); p = out_expo((o - PHONE) / 30); q = in_cubic((o - PHONE_OUT) / 11)
    dy = (1 - p) * 1650 - q * 1900; tilt = (1 - p) * .55 + q * .25
    if p < 1 or q > 0:
        cx, cy = 540, 1010; f = 2600; P = []
        for X, Y in ((0, 0), (W, 0), (W, H), (0, H)):
            u, v = X - cx, Y - cy; z = v * math.sin(tilt); k = f / (f - z); P.append((cx + u * k, cy + v * math.cos(tilt) * k + dy))
        M = cv2.getPerspectiveTransform(np.float32([(0, 0), (W, 0), (W, H), (0, H)]), np.float32(P))
        st = cv2.warpPerspective(np.dstack([rgb, a]), M, (W, H), flags=cv2.INTER_AREA)
        v = abs(1650 * (out_expo((o + .5 - PHONE) / 30) - out_expo((o - PHONE) / 30))) + 1900 * abs(in_cubic((o + .5 - PHONE_OUT) / 11) - q)
        n = int(min(v, 160)) | 1
        if n > 3: st = cv2.blur(st, (1, n))
        rgb, a = st[..., :3], st[..., 3:]
    return im * (1 - a) + rgb

def line(L, text, size, y, o, t0, t1=1e9, face=B7, col=CREAM, hot=None, track_=-.02):
    """One centred line, rising out of its own baseline word by word; one word may carry the brand gradient."""
    f = font(face, size); words = text.split(" "); sp = f.measureText(" "); tw = lambda w: f.measureText(w) + track_ * size * (len(w) - 1)
    x = (W - sum(map(tw, words)) - sp * (len(words) - 1)) / 2
    for k, w in enumerate(words):
        e = out_expo((o - t0 - 2.2 * k) / 20); q = in_cubic((o - t1) / 7); a = out_cubic((o - t0 - 2.2 * k) / 8) * (1 - q)
        if a > 0:
            L.c.save(); L.c.clipRect(skia.Rect.MakeLTRB(0, y - size, W, y + size * .30)); xx_ = x
            for ch in w:
                p = paint(ORANGE if ch == "." and w[-1] == "." and face is B7 else col, a)
                if w == hot: brand(p, x, y, x + tw(w), y - size * .4, a)
                L.c.drawString(ch, xx_, y + (1 - e) * size * .9 - q * 40, f, p); xx_ += f.measureText(ch) + track_ * size
            L.c.restore()
        x += tw(w) + sp

# ---------------------------------------------------------------- end card
_logo = None
def logo(o):
    """The real logo: each ring sweeps shut, then the wordmark slides out from behind them."""
    global _logo
    if _logo is None:
        im = cv2.imread(f"{AS}/logo_full.png", -1).astype(np.float32) / 255; im = im[..., [2, 1, 0, 3]]
        h, w = im.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        d1, d2 = np.hypot(x - 204, y - 198), np.hypot(x - 434, y - 198)
        in1, in2 = d1 < 196, d2 < 196; pink = (in2 & ~in1) | (in1 & in2 & (im[..., 2] > .27)); pink &= x < 640; org = in1 & ~pink & (x < 640)
        a1 = (np.degrees(np.arctan2(y - 198, x - 204)) + 50) % 360; a2 = (np.degrees(np.arctan2(y - 198, x - 434)) + 230) % 360
        _logo = im, np.where(org, 360 - a1, a2), org | pink, x
    im, ang, ring, x = _logo; e = io_cubic((o - END) / 24) * 372
    k = np.where(ring, np.clip((e - ang) / 8, 0, 1), 0); w = out_expo((o - END - 15) / 24)
    word = im[..., 3] * (x > 640); M = np.float32([[1, 0, -(1 - w) * 260], [0, 1, 0]])
    word_rgba = cv2.warpAffine(np.dstack([im[..., :3] * word[..., None], word]), M, (im.shape[1], im.shape[0]))
    word_rgba *= (np.clip((x - 640) / 40, 0, 1) * clamp((o - END - 15) / 9))[..., None]
    st = np.dstack([im[..., :3], np.ones_like(k)]) * (im[..., 3] * k)[..., None] + word_rgba
    tw = 700; th = int(im.shape[0] * tw / im.shape[1]); st = cv2.resize(st, (tw, th), interpolation=cv2.INTER_AREA)
    full = np.zeros((H, W, 4), np.float32); full[560:560 + th, (W - tw) // 2:(W - tw) // 2 + tw] = st
    return full[..., :3], full[..., 3:]

def finish(im, o):
    im = im + GR[(o * 5) % 8][..., None] * .014 * (1 - .6 * (im @ LUM)[..., None])
    return (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)

def comp(o):
    s = src_of(o); dark = io_cubic((o - PHONE + 4) / 20)
    if dark >= 1:
        im = stage(o)
        if o < PHONE_OUT + 12:
            L = Layer(); line(L, "Pick your sport.", 84, 300, o, PHONE + 16, PHONE_OUT - 3); im = put_phone(over(im, L), o)
        if o >= END:
            im = over(im, logo(o)); L = Layer()
            line(L, "Find your game", 118, 1000, o, END + 20, hot="game"); line(L, "on Athlo.", 118, 1136, o, END + 27)
            line(L, "app.athlo.site", 62, 1310, o, END + 40, face=M5, track_=0); im = over(im, L)
        return finish(im * (1 - .25 * (1 - VIG)), o)
    plate = frame(s); m = matte(s) if s < C_SRC else np.zeros((H, W), np.float32); bg, man = plate, plate
    # --- freeze: background falls away, player steps forward, pivoting on the standing foot
    fz = io_cubic((o - F0) / 8) * (1 - in_cubic((o - F1 + 6) / 6)) if F0 < o < F1 else 0.
    if fz > 0:
        k = 1 + .035 * fz + .0005 * (o - F0) * fz; px, py = 620, 1800
        man = scale_about(plate, k, px, py) * (1 + .12 * fz); m = np.clip(scale_about(m, k, px, py), 0, 1)
        bgp = scale_about(plate, 1 + .012 * fz, px, py)
        soft = cv2.resize(cv2.GaussianBlur(cv2.resize(bgp, (W // 4, H // 4)), (0, 0), 1 + 4 * fz), (W, H), interpolation=cv2.INTER_CUBIC)
        bg = bgp * (1 - fz) + soft * fz; g = (bg @ LUM)[..., None]
        bg = bg * (1 - fz) + (g * .5 + bg * .5) * np.float32([.42, .46, .52]) * fz
    m3 = m[..., None]; behind = None
    if o < CUTB:
        env = text_env(o, WHO_IN - 3, WHO_OUT, 8)
        if env > 0:                                       # the floodlight dims behind the words
            g = np.exp(-((yy - 440) / 230) ** 2)[..., None]; bg = bg * (1 - env * (.10 + .58 * g))
        behind = big_word("WHO'S IN?", fit("WHO'S IN?", 920), None, 520, o, WHO_IN, WHO_OUT, "rise")
    elif F0 <= o <= F1 + 4:
        z = fit("GAME", 930); w1 = big_word("GAME", z, 66, 530, o, GAME_IN, GAME_OUT, "drop"); w2 = big_word("ON", z, 66, 530 + z * .80, o, GAME_IN + 7, GAME_OUT + 1, "rise")
        for w in (w1, w2):
            if w is not None: behind = w if behind is None else (behind[0] + w[0], np.maximum(behind[1], w[1]))
    if behind is not None:
        rgb, a = behind; amb = cv2.resize(cv2.GaussianBlur(cv2.resize(plate, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 9), (W, H))
        rgb = rgb * (.95 + .12 * amb); sh = cv2.GaussianBlur(cv2.resize(a[..., 0], (W // 4, H // 4)), (0, 0), 7)
        bg = bg * (1 - .3 * cv2.resize(sh, (W, H))[..., None]); bg = bg * (1 - a) + np.clip(rgb, 0, 1)
    im = bg * (1 - m3) + man * m3 if behind is not None or fz > 0 else plate
    # --- tracer: hangs in the air behind the ball
    if C_SRC <= s <= 191:
        L = Layer(); ribbon(L, o); b = track()[0][s]; rgb, a = L.get()
        hole = np.zeros((H, W), np.uint8); cv2.circle(hole, (int(b[0] * 8), int(b[1] * 8)), int((b[2] - 2) * 8), 255, -1, cv2.LINE_AA, 3)
        keep = 1 - cv2.GaussianBlur(hole, (0, 0), 1.5).astype(np.float32)[..., None] / 255
        im = im * (1 - a * keep) + rgb * keep
    # --- camera: slow push in, a kick on contact, a kick on the net
    k, cx, cy = 1.0, 540, 1000
    if o < CUTB: k = 1 + .04 * o / CUTB
    if F1 <= o < CUTC: k = 1 + .045 * math.exp(-(o - F1) / 3.5); cx, cy = 600, 1100
    if NET <= o: k = 1 + .028 * math.exp(-(o - NET) / 4) * math.cos((o - NET) * 1.3); cx, cy = 930, 720
    if dark > 0: k *= 1 + .05 * dark
    if abs(k - 1) > 1e-4: im = scale_about(im, max(k, 1.0), cx, cy)
    d = o - CUTC + .5                                      # whip into the flight
    if abs(d) < 4:
        n = int(170 * (1 - abs(d) / 4) ** 1.5) | 1
        if n > 2: im = cv2.blur(im, (n, 1))
    im = grade(im); sx = 0 if s < C_SRC else float(track()[1][s, 0]) * .8
    im = 1 - (1 - im) * (1 - dust(o, sx) * np.float32([.9, .95, 1])); im = im * VIG
    L = Layer(); used = False
    if fz > 0:                                            # glowing outline draws round player and ball
        used = True; c = contours(m); n = len(c); e = io_cubic((o - F0 - 1) / 20); al = 1 - in_cubic((o - F1 + 7) / 6)
        c = np.roll(c, -int(np.argmax(c[:, 1])), 0)[:max(3, int(n * e))]; path = skia.Path(); path.moveTo(*map(float, c[0]))
        for x, y in c[1::3]: path.lineTo(float(x), float(y))
        pulse = 1 + .25 * math.sin((o - F0) / 5)
        for w, bl, a in ((34, 26, .42 * pulse), (14, 8, .75)): L.c.drawPath(path, brand(paint(ORANGE, 1, w, bl), 180, 1500, 1000, 500, al * a))
        L.c.drawPath(path, brand(paint(ORANGE, 1, 7), 180, 1500, 1000, 500, al)); L.c.drawPath(path, paint((255, 246, 238), .85 * al, 2.2))
    for k_, col in ((0, ORANGE), (1, PINK)):              # two rings leave the net together: the logo's gesture
        e = (o - NET - 3 * k_) / 22
        if 0 < e < 1:
            used = True; r = 110 + 420 * out_cubic(e); bx, by = 947 - 5 * (o - NET), 712 + 4 * (o - NET); a = (1 - e) ** 1.5
            L.c.drawCircle(bx, by, r, paint(col, .45 * a, 16 * (1 - e) + 2, 9)); L.c.drawCircle(bx, by, r, paint(col, a, 7 * (1 - e) + 1.2))
    if used: im = over(im, L)
    if dark > 0:                                          # the goal melts into the stage as the phone rises
        sm = cv2.resize(im, (W // 4, H // 4), interpolation=cv2.INTER_AREA); im = im * (1 - min(1, dark * 2)) + cv2.resize(cv2.GaussianBlur(sm, (0, 0), .3 + 9 * dark), (W, H), interpolation=cv2.INTER_CUBIC) * min(1, dark * 2)
        im = im * (1 - dark) + stage(o) * dark
        if o >= PHONE: im = put_phone(im, o)
    return finish(im, o)

def main():
    global WORK
    a = sys.argv[1:]
    if a[0] == "--work": WORK = a[1]; a = a[2:]
    cv2.setNumThreads(1)
    if a[0] == "still":
        os.makedirs(f"{WORK}/stills", exist_ok=True)
        for o in map(int, a[1].split(",")): cv2.imwrite(f"{WORK}/stills/{o:04d}.jpg", comp(o)[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])
        return
    A, B = int(a[1]), int(a[2])
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "8", "-pix_fmt", "yuv444p", f"{WORK}/seg_{A:04d}.mkv"], stdin=subprocess.PIPE)
    for o in range(A, min(B, NOUT)): p.stdin.write(comp(o).tobytes())
    p.stdin.close(); sys.exit(p.wait())

if __name__ == "__main__":
    main()
