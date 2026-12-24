#!/usr/bin/env python3
"""Kingfisher: composite motion graphics into the tracked footage and grade it.

  film.py --work DIR prep               wingtip track + background motion -> track.npz
  film.py --work DIR still 60,110,...   single output frames -> stills/
  film.py --work DIR render A B         output frames [A,B) -> seg_A.mkv (lossless-ish)
DIR holds src/ (extracted frames), mb/ (fine mattes) and mi/ (fast mattes for every frame).
"""
import math, os, subprocess, sys
import cv2, numpy as np, skia
from timeline import *

W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "assets", "fonts")
CREAM, ORANGE = (255, 246, 228), (255, 128, 44)      # orange sampled from the breast, lifted
WORK = "."

# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def out_expo(x): x = clamp(x); return 1 - 2 ** (-10 * x) if x < 1 else 1.0
def in_cubic(x): return clamp(x) ** 3
def io_cubic(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def out_cubic(x): return 1 - (1 - clamp(x)) ** 3

def tf(name): return skia.Typeface.MakeFromFile(os.path.join(FONTS, name))
LG, B500, B600, BIT = tf("LG.ttf"), tf("BC-Medium.ttf"), tf("BC-SemiBold.ttf"), tf("BC-Italic.ttf")
def font(face, size):
    f = skia.Font(face, size); f.setEdging(skia.Font.Edging.kAntiAlias); f.setSubpixel(True); return f

def paint(c, a=1.0, stroke=0, blur=0):
    p = skia.Paint(AntiAlias=True, Color=skia.Color(*c, int(255 * clamp(a))))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p

class Layer:
    """Transparent premultiplied RGBA canvas -> float rgb (premul) + alpha."""
    def __init__(s):
        s.a = np.zeros((H, W, 4), np.uint8)
        s.surf = skia.Surface.MakeRasterDirect(
            skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), s.a)
        s.c = s.surf.getCanvas()
    def get(s):
        s.surf.flushAndSubmit(); f = s.a.astype(np.float32) / 255
        return f[..., :3], f[..., 3:]

_cache = {}
def frame(i):
    if i not in _cache:
        if len(_cache) > 6: _cache.pop(next(iter(_cache)))
        _cache[i] = cv2.imread(f"{WORK}/src/{i:04d}.png")[:, :, ::-1].astype(np.float32) / 255
    return _cache[i]

def fast_matte(i):
    m = cv2.imread(f"{WORK}/mi/{i:04d}.png", 0)
    solid = (m > 100).astype(np.uint8)          # fill the holes it leaves in the head
    cs, _ = cv2.findContours(solid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    fill = np.zeros_like(m)
    for c in cs:
        if cv2.contourArea(c) > 3000: cv2.drawContours(fill, [c], -1, 255, -1)
    return np.maximum(m, cv2.GaussianBlur(cv2.erode(fill, np.ones((3, 3))), (3, 3), 0))

def matte(i):
    p = f"{WORK}/mb/{i:04d}.png"
    m = cv2.imread(p, 0) if os.path.exists(p) else fast_matte(i)
    return m.astype(np.float32) / 255

def sample(s):
    """Plate and matte at a fractional source frame (flow-interpolated when between frames)."""
    i, t = int(math.floor(s + 1e-6)), 0.0
    t = s - i
    if t < 1e-3: return frame(i), matte(i)
    a, b, ma, mb = frame(i), frame(i + 1), matte(i), matte(i + 1)
    g = lambda x: cv2.cvtColor((cv2.resize(x, (W // 2, H // 2), interpolation=cv2.INTER_AREA) * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    up = lambda f: cv2.resize(f, (W, H)) * 2
    fab, fba = up(dis.calc(g(a), g(b), None)), up(dis.calc(g(b), g(a), None))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    warp = lambda im, f, k: cv2.remap(im, xx - f[..., 0] * k, yy - f[..., 1] * k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return (warp(a, fab, t) * (1 - t) + warp(b, fba, 1 - t) * t,
            warp(ma, fab, t) * (1 - t) + warp(mb, fba, 1 - t) * t)

def scale_about(im, k, cx, cy, dx=0, dy=0):
    M = np.float32([[k, 0, cx - k * cx + dx], [0, k, cy - k * cy + dy]])
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

# ---------------------------------------------------------------- tracking
def prep():
    from scipy.ndimage import gaussian_filter1d, median_filter
    rng = range(CUT_SRC, 241); tips, shift = [], [(0.0, 0.0)]
    prev = None
    for i in rng:
        m = fast_matte(i) > 128
        n, lab, st, cen = cv2.connectedComponentsWithStats(m.astype(np.uint8))
        k = 1 + int(np.argmax(st[1:, 4])); ys, xs = np.nonzero(lab == k)
        bx = xs.max(); by = ys[xs == bx].mean()              # bill tip: rigid, always visible
        sx, sy = bx - 300, by + 25                            # shoulder sits a fixed step behind it
        r, th = np.hypot(xs - sx, ys - sy), np.degrees(np.arctan2(sy - ys, xs - sx))   # 90 = up
        wing = ((th > 25) & (th < 158)) | ((th < -22) & (th > -138))
        if wing.any() and r[wing].max() > 185:
            q = np.nonzero(wing)[0]; q = q[r[q] > r[q].max() - 8]; tips.append((xs[q].mean(), ys[q].mean()))
        else:
            tips.append((np.nan, np.nan))                     # wing edge-on: bridge it below
        g = cv2.cvtColor((frame(i) * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
        if prev is not None:
            pm = cv2.dilate(prev[1].astype(np.uint8), np.ones((41, 41))); mask = ((pm == 0) * 255).astype(np.uint8)
            mask[:300] = 0; mask[1500:] = 0
            p = cv2.goodFeaturesToTrack(prev[0], 400, .01, 12, mask=mask)
            q, ok, _ = cv2.calcOpticalFlowPyrLK(prev[0], g, p, None, winSize=(41, 41), maxLevel=5)
            d = (q - p)[ok.ravel() == 1].reshape(-1, 2); shift.append(tuple(np.median(d, 0)))
        prev = (g, m)
    t = np.array(tips); ok = ~np.isnan(t[:, 0]); ii = np.arange(len(t))
    from scipy.interpolate import PchipInterpolator
    t = np.stack([PchipInterpolator(ii[ok], t[ok, k])(ii) for k in (0, 1)], 1); t[~ok] = t[~ok].clip(0, W)
    t = np.stack([gaussian_filter1d(t[:, k], .8) for k in (0, 1)], 1)
    s = np.array(shift); s[0] = s[1]
    s = np.stack([gaussian_filter1d(median_filter(s[:, k], 7), 2) for k in (0, 1)], 1)
    np.savez(f"{WORK}/track.npz", tips=t, shift=np.cumsum(s, 0)); print("bg px/frame", s[::10].round(1).tolist())
    cells = []
    for j in range(0, len(t), 3):                             # contact sheet to check the lock by eye
        im = (frame(CUT_SRC + j) * 255).astype(np.uint8).copy(); cv2.circle(im, tuple(int(v) for v in t[j]), 22, (255, 0, 200) if ok[j] else (0, 255, 255), 7)
        cells.append(cv2.resize(im[450:1500], (205, 200)))
    while len(cells) % 10: cells.append(cells[-1] * 0)
    cv2.imwrite(f"{WORK}/tips.jpg", np.vstack([np.hstack(cells[j:j + 10]) for j in range(0, len(cells), 10)])[:, :, ::-1])

# ---------------------------------------------------------------- graphics
def fit(text, width, gap=0):
    """Point size that makes the word exactly this wide."""
    return (width - gap * (len(text) - 1)) / font(LG, 1000).measureText(text) * 1000

def big_word(text, width, o, t_in, t_out, style, base_y, gap=0):
    """Huge condensed word, letter by letter. Returns (rgb premul, alpha) or None."""
    if o < t_in or o > t_out + 10: return None
    size = fit(text, width, gap); L = Layer(); f = font(LG, size)
    ws = [f.measureText(ch) for ch in text]; total = sum(ws) + gap * (len(text) - 1)
    x = (W - total) / 2; cap = size * .72
    for k, ch in enumerate(text):
        SUB = 14 if style == "fly" else 1
        for s in range(SUB):      # sub-frame samples = real motion blur on fast entrances
            oo = o + s / SUB * .5
            if style == "rise":   # slow and patient
                e = out_expo((oo - t_in - 3 * k) / 26); dx, dy, a = 0, (1 - e) * cap * .55, out_cubic((oo - t_in - 3 * k) / 14)
            elif style == "fly":  # races in along the flight line
                e = out_expo((oo - t_in - 2 * k) / 20); dx, dy, a = (1 - e) * 900, 0, out_cubic((oo - t_in - 2 * k) / 5)
            else:                 # drops with weight
                e = out_expo((oo - t_in - 1.5 * k) / 13); dx, dy, a = 0, -(1 - e) * 260, out_cubic((oo - t_in - 1.5 * k) / 4)
            q = in_cubic((oo - t_out - k * .7) / 7)
            if style == "fly": dx -= q * 700
            else: dy -= q * 160
            a *= 1 - q
            if a <= .004: continue
            L.c.save()
            if style == "rise": L.c.clipRect(skia.Rect.MakeLTRB(0, base_y - cap - 40, W, base_y + 12))
            sk = -.22 * (1 - e) if style == "fly" else 0
            L.c.translate(x + dx, base_y + dy); L.c.skew(sk, 0)
            p = paint(CREAM, a / SUB)
            if SUB > 1: p.setBlendMode(skia.BlendMode.kPlus)     # samples add up to exactly one exposure
            L.c.drawString(ch, 0, 0, f, p); L.c.restore()
        x += ws[k] + gap
    return L.get()

def text_env(o, a, b, up=14, dn=8):
    return io_cubic((o - a) / up) * (1 - io_cubic((o - b) / dn))

def contour_path(m):
    cs, _ = cv2.findContours((cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (43, 43))), (0, 0), 5) > .5).astype(np.uint8),
                             cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float32)
    k = 9; pad = np.vstack([c[-k:], c, c[:k]])
    c = np.stack([np.convolve(pad[:, j], np.ones(2 * k + 1) / (2 * k + 1), "valid") for j in (0, 1)], 1)
    return c

def stat(L, o, t0, t1, x, y, value, unit, label, leader=None, count_from=0, dec=0, size=170):
    a_in, a_out = out_expo((o - t0) / 14), 1 - in_cubic((o - t1) / 6)
    if a_in <= 0 or a_out <= 0: return
    if leader:
        (x0, y0), (x1, y1) = leader; e = out_cubic((o - t0 + 5) / 9)
        L.c.drawLine(x0, y0, x0 + (x1 - x0) * e, y0 + (y1 - y0) * e, paint(CREAM, .95 * a_out, 3))
        L.c.drawCircle(x0, y0, 8 * out_expo((o - t0 + 6) / 8), paint(ORANGE, a_out))
    n = count_from + (value - count_from) * out_cubic((o - t0) / 13)
    s = f"{n:.{dec}f}"; f1, f2, f3 = font(LG, size), font(LG, size * .5), font(B600, 38)
    dy = (1 - a_in) * 46; k = .92 + .08 * a_in
    L.c.save(); L.c.translate(x, y + dy); L.c.scale(k, k)
    w = f1.measureText(f"{value:.{dec}f}")
    for blur, al in ((14, .35), (0, 1)):
        col = (10, 16, 14) if blur else CREAM
        L.c.drawString(s, 0, 0, f1, paint(col, a_in * a_out * al, blur=blur))
        L.c.drawString(unit, w + 14, 0, f2, paint(col, a_in * a_out * al, blur=blur))
    L.c.restore()
    b = out_expo((o - t0 - 4) / 14)
    for blur, al in ((9, .5), (0, 1)):
        L.c.drawString(label, x + 2, y + 52 + (1 - b) * 24, f3, paint((10, 16, 14) if blur else CREAM, b * a_out * al, blur=blur))

def ribbon(L, o, tr):
    """The wingtip's path, left hanging in the forest air behind the bird."""
    s = src_of(o)
    if not CUT_SRC + 4 <= s <= 262: return
    fade = clamp((s - CUT_SRC - 4) / 8) * (1 - io_cubic((s - 206) / 18))
    if fade <= 0: return
    n = min(int(s) - CUT_SRC, len(tr["tips"]) - 1); lo = max(0, n - 60)
    end = min(n, 199 - CUT_SRC)                       # the pen lifts when it starts to brake
    idx = np.arange(lo, end + 1); sh = tr["shift"]
    if len(idx) < 4: return
    pts = tr["tips"][idx] + (sh[n] - sh[idx])
    from scipy.interpolate import splprep, splev
    tck, _ = splprep(pts.T, s=0, k=3); m = len(idx) * 10
    p = np.array(splev(np.linspace(0, 1, m), tck)).T
    for blur, w, al, col in ((18, 30, .55, ORANGE), (0, 9, 1, ORANGE), (0, 3, .9, (255, 232, 200))):
        for j in range(m - 1):
            u = j / m                                   # 0 = oldest
            if p[j, 0] < -60 and p[j + 1, 0] < -60: continue
            if blur and j % 3: continue
            q = min(m - 1, j + (3 if blur else 1))
            pt = paint(col, al * fade * u ** 1.5, max(.6, w * (.25 + .75 * u)), blur)
            if not blur: pt.setStrokeCap(skia.Paint.kButt_Cap if u < 1 else skia.Paint.kRound_Cap)
            L.c.drawLine(*map(float, p[j]), *map(float, p[q]), pt)
    fade *= 1 - clamp((n - end) / 5); x, y = p[-1]; L.c.drawCircle(float(x), float(y), 9, paint((255, 232, 200), fade)); L.c.drawCircle(float(x), float(y), 20, paint(ORANGE, .5 * fade, blur=9))

RNG = np.random.default_rng(7)
DUST = [dict(x=RNG.uniform(0, W), y=RNG.uniform(0, H), z=RNG.uniform(.35, 1) ** 2, ph=RNG.uniform(0, 6.28), v=RNG.uniform(.4, 1)) for _ in range(70)]
def dust(o, sx):
    """Out-of-focus pollen between lens and bird; drifts with the camera pan."""
    im = np.zeros((H // 2, W // 2), np.float32)
    for d in DUST:
        z = d["z"]; x = (d["x"] + sx * (.5 + z) + 14 * math.sin(o / 30 * d["v"] + d["ph"]) + o * .5) % (W + 160) - 80
        y = (d["y"] - o * 1.1 * d["v"] + 10 * math.cos(o / 26 + d["ph"])) % (H + 160) - 80
        r = 1.6 + z * 11; a = (.55 if z < .3 else .17) * (.6 + .4 * math.sin(o / 11 * d["v"] + d["ph"]))
        cv2.circle(im, (int(x * 8), int(y * 8)), int(r * 8), max(0, a), -1, cv2.LINE_AA, 4)
    return cv2.resize(cv2.GaussianBlur(im, (0, 0), 1.5), (W, H))[..., None]

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = 1 - .42 * np.clip((((xx - W / 2) / (W * .78)) ** 2 + ((yy - H * .5) / (H * .66)) ** 2), 0, 1)[..., None] ** 1.5
GR = np.random.default_rng(11).normal(0, 1, (8, H // 1, W)).astype(np.float32)
GR = np.stack([cv2.GaussianBlur(g, (0, 0), .7) for g in GR])

def grade(im, bloom=.22):
    im = np.clip(im, 0, 1); lum = (im @ np.float32([.2126, .7152, .0722]))[..., None]
    s = im + .42 * (im * im * (3 - 2 * im) - im)                            # soft S-curve
    s = s + np.float32([-.012, .004, .014]) * (1 - lum) ** 2 + np.float32([.030, .010, -.026]) * lum ** 1.2
    l2 = (s @ np.float32([.2126, .7152, .0722]))[..., None]; s = l2 + (s - l2) * 1.08
    hi = cv2.resize(np.clip(im - .68, 0, 1), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    gl = cv2.resize(cv2.GaussianBlur(hi, (0, 0), 14), (W, H)) * np.float32([1.15, 1, .78])
    return 1 - (1 - np.clip(s, 0, 1)) * (1 - np.clip(gl * bloom * 4, 0, .5))

def comp(o):
    s = src_of(o); plate, m = sample(s); m3 = m[..., None]
    tr = np.load(f"{WORK}/track.npz") if s >= CUT_SRC else None
    # --- freeze: background falls away, bird steps forward, pivoting on its feet
    fz = 0.0
    if F0 < o < F1:
        fz = io_cubic((o - F0) / 9) * (1 - io_cubic((o - F1 + 7) / 7))
    bird = plate
    if fz > 0:
        k = 1 + .045 * fz + .0006 * (o - F0) * fz; px, py = 450, 1275
        bird = scale_about(plate, k, px, py); m = np.clip(scale_about(m, k, px, py), 0, 1); m3 = m[..., None]
        bgp = scale_about(plate, 1 + .012 * fz, px, py)
        soft = cv2.GaussianBlur(cv2.resize(bgp, (W // 4, H // 4)), (0, 0), 1 + 3 * fz); soft = cv2.resize(soft, (W, H), interpolation=cv2.INTER_CUBIC)
        bg = bgp * (1 - fz) + soft * fz
        g = (bg @ np.float32([.2126, .7152, .0722]))[..., None]
        bg = bg * (1 - fz) + (g * .55 + bg * .45) * np.float32([.42, .50, .50]) * fz
        bird = bird * (1 + .08 * fz)
    else:
        bg = plate
    # --- the frame breathes darker behind each word so the type reads against bright bokeh
    env = max(text_env(o, WAIT_IN, WAIT_OUT) * .8, text_env(o, FLY_IN - 2, FLY_OUT) * .55,
              text_env(o, LAND_IN - 1, LAND_OUT, 6) * 1.0, text_env(o, NAME_IN - 6, 9999, 16) * 1.0)
    if env > 0:
        g = np.exp(-((yy - 640) / 480) ** 2)[..., None]
        bg = bg * (1 - env * (.12 + .33 * g))
    behind = None
    for w in (big_word("WAIT", 930, o, WAIT_IN, WAIT_OUT, "rise", 900),
              big_word("FLY", 900, o, FLY_IN, FLY_OUT, "fly", 1075, 6),
              big_word("LAND", 930, o, LAND_IN, LAND_OUT, "drop", 860),
              name(o)):
        if w is not None: behind = w if behind is None else (behind[0] + w[0] * (1 - behind[1]), np.maximum(behind[1], w[1]))
    if behind is not None:
        rgb, a = behind
        # contact: letters pick up a little of the scene's own light
        amb = cv2.resize(cv2.GaussianBlur(cv2.resize(plate, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 9), (W, H))
        rgb = rgb * (.86 + .28 * amb)
        sh = cv2.GaussianBlur(cv2.resize(a[..., 0], (W // 4, H // 4)), (0, 0), 7); bg = bg * (1 - .28 * cv2.resize(sh, (W, H))[..., None])
        bg = bg * (1 - a) + np.clip(rgb, 0, 1)
    if tr is not None or TOUCH - 1 <= o < TOUCH + 30:
        L = Layer()
        if tr is not None: ribbon(L, o, tr)
        for k in range(3):                                # touchdown ripples through the branch
            e = (o - TOUCH - 4 * k) / 24
            if 0 < e < 1:
                r = 60 + 330 * out_cubic(e); fx = 700 - 8 * (o - TOUCH)      # feet, riding the last of the pan
                L.c.drawOval(skia.Rect.MakeLTRB(fx - r, 1300 - r * .34, fx + r, 1300 + r * .34),
                    paint(ORANGE if k == 0 else CREAM, (1 - e) ** 1.4 * .95, 5 * (1 - e) + 1))
        rgb, a = L.get(); bg = bg * (1 - a) + rgb
    im = bg * (1 - m3) + bird * m3 if (behind is not None or fz > 0 or tr is not None or o >= TOUCH) else plate
    # --- camera: slow push on the perch, settle on the landing
    if s < CUT_SRC: k = 1 + .05 * io_cubic(min(o, F0) / F0 * .5) * 1.0
    else: k = 1 + .035 * io_cubic((o - TOUCH) / (NOUT - TOUCH))
    if k > 1: im = scale_about(im, k, 540, 1150)
    # --- whip into the tracking shot
    d = o - CUT + .5
    if abs(d) < 4:
        n = int(150 * (1 - abs(d) / 4) ** 1.5) | 1
        if n > 2: im = cv2.blur(im, (n, 1))
    im = grade(im, .22)
    sx = 0 if tr is None else float(tr["shift"][min(int(s) - CUT_SRC, len(tr["shift"]) - 1), 0]) * .8
    im = 1 - (1 - im) * (1 - dust(o, sx) * np.float32([1, .9, .68]))
    # --- foreground graphics (never softened by grade or grain-free)
    im = im * (VIG if fz == 0 else VIG)
    L = Layer(); used = False
    if fz > 0:
        used = True; mf = m.copy(); mf[1262:] = 0          # outline the bird, not the branch
        c = contour_path(mf); n = len(c); e = io_cubic((o - F0 - 2) / 18); al = 1 - in_cubic((o - F1 + 8) / 7)
        st = int(np.argmax(c[:, 1])); c = np.roll(c, -st, 0); q = max(2, int(n * e))
        c = c[:q]; path = skia.Path(); pen = False                      # open at the feet, where bird meets branch
        for x, y in c[::3]:
            if (y > 1125 and x > 330) or x > W - 4: pen = False; continue
            (path.lineTo if pen else path.moveTo)(float(x), float(y)); pen = True
        L.c.drawPath(path, paint(ORANGE, .55 * al, 12, 8)); L.c.drawPath(path, paint(CREAM, al, 4))
        stat(L, o, F0 + 9, F1 - 8, 838, 505, 25, "CM", "wingspan", ((800, 300), (850, 366)))
        stat(L, o, F0 + 13, F1 - 7, 705, 1235, 40, "G", "body weight", ((560, 1000), (690, 1135)))
    if SPEED_IN <= o <= SPEED_OUT + 8:
        used = True; stat(L, o, SPEED_IN, SPEED_OUT, 90, 1420, 40, "KM/H", "top speed", size=230)
    if used:
        rgb, a = L.get(); im = im * (1 - a) + rgb
    lum = (im @ np.float32([.2126, .7152, .0722]))[..., None]
    im = im + GR[(o * 5) % 8][..., None] * .021 * (1 - .6 * lum)
    if o < 8: im = im * io_cubic((o + 3) / 10)
    return (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)

def name(o):
    """End title, behind the bird's crest."""
    if o < NAME_IN: return None
    L = Layer(); t = "KINGFISHER"; f = font(LG, fit(t, 900, 4))
    ws = [f.measureText(c) for c in t]; g = 4; x = (W - sum(ws) - g * 9) / 2; base = 690
    for k, ch in enumerate(t):
        e = out_expo((o - NAME_IN - 1.4 * k) / 20); a = out_cubic((o - NAME_IN - 1.4 * k) / 8)
        L.c.save(); L.c.clipRect(skia.Rect.MakeLTRB(0, base - 300, W, base + 8))
        L.c.drawString(ch, x, base + (1 - e) * 170, f, paint(CREAM, a)); L.c.restore(); x += ws[k] + g
    f2 = font(BIT, 50); s = "Alcedo atthis"; e = out_expo((o - NAME_IN - 18) / 18)
    L.c.drawString(s, (W - f2.measureText(s)) / 2, 400 + (1 - e) * 26, f2, paint(CREAM, e))
    return L.get()

def main():
    global WORK
    a = sys.argv[1:]
    if a[0] == "--work": WORK = a[1]; a = a[2:]
    cv2.setNumThreads(1)
    if a[0] == "prep": return prep()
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
