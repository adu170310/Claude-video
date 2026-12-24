#!/usr/bin/env python3
"""prep.py WORK: take the logos off the banner and the lit rooftop sign, track the ball. src/ -> pl/ + track.npz"""
import os, sys
from multiprocessing import Pool
import cv2, numpy as np
W = sys.argv[1]; os.makedirs(f"{W}/pl", exist_ok=True)
CUTB, CUTC, LAST = 72, 145, 240
rd = lambda i: cv2.imread(f"{W}/src/{i:04d}.png")
def matte(i):
    for d in ("mb", "mi"):
        p = f"{W}/{d}/{i:04d}.png"
        if os.path.exists(p): return cv2.imread(p, 0)
    return np.zeros((1920, 1080), np.uint8)

def fill(im, mask, player, grain=2.0):
    """Inpaint at quarter scale from the surrounding banner (never from the player), then put sensor grain back."""
    ys, xs = np.nonzero(mask)
    if not len(ys): return im
    y0, y1, x0, x1 = max(0, ys.min() - 70), ys.max() + 70, max(0, xs.min() - 70), min(1080, xs.max() + 70)
    roi = im[y0:y1, x0:x1].astype(np.float32); m = mask[y0:y1, x0:x1] > 0; p = player[y0:y1, x0:x1] > 12
    ok = (~(m | p)).astype(np.float32); out = roi.copy(); acc = np.zeros_like(roi); w = np.zeros(ok.shape, np.float32)
    for s, g in ((5, 1.), (12, .05), (30, .002), (70, 1e-5)):        # nearest clean pixels dominate, distant ones only close gaps
        k = cv2.GaussianBlur(ok, (0, 0), s); acc += cv2.GaussianBlur(roi * ok[..., None], (0, 0), s) * g; w += k * g
    f = acc / np.maximum(w, 1e-9)[..., None]
    f += cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, f.shape), (0, 0), 1).astype(np.float32) * grain
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.5)[..., None] * (1 - player[y0:y1, x0:x1, None] / 255.)
    im = im.copy(); im[y0:y1, x0:x1] = np.clip(roi * (1 - a) + f * a, 0, 255).astype(np.uint8); return im

def swoosh_mask(im, pl):
    """Pale grey on the navy banner. The box covers the whole branded board."""
    m = np.zeros(im.shape[:2], np.uint8); y0, y1, x0, x1 = 1290, 1425, 560, 1080
    r = im[y0:y1, x0:x1].astype(int); lum = r.mean(2); base = np.median(lum[pl[y0:y1, x0:x1] < 10]) if (pl[y0:y1, x0:x1] < 10).any() else 45
    hit = (lum > base + 13) & (r[..., 2] - r[..., 0] < 14) & (pl[y0:y1, x0:x1] < 60)
    n, lab, st, _ = cv2.connectedComponentsWithStats(hit.astype(np.uint8))
    for k in range(1, n):
        if st[k, 4] > 40: m[y0:y1, x0:x1][lab == k] = 255
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23)))

def sliver(im, pl):
    """The hidden swoosh's hook peeks out beside the knee, where the matte calls it leg. Grey is board, warm is skin."""
    y0, y1, x0, x1 = 1350, 1425, 610, 760; r = im[y0:y1, x0:x1].astype(int); warm = r[..., 2] - r[..., 0]
    hit = ((r.mean(2) > 62) & (warm < 6)).astype(np.uint8); hit = cv2.dilate(hit, np.ones((9, 9), np.uint8)); hit[warm > 16] = 0
    m = np.zeros(im.shape[:2], np.uint8); m[y0:y1, x0:x1] = hit * 255; p = cv2.dilate(pl, np.ones((3, 3), np.uint8)); p[m > 0] = 0
    return m, p

def sign_mask(im, box, dil=41, thr=105, asp=0.):
    m = np.zeros(im.shape[:2], np.uint8); x0, y0, x1, y1 = box; g = im[y0:y1, x0:x1].min(2)
    n, lab, st, _ = cv2.connectedComponentsWithStats((g > thr).astype(np.uint8))
    for k in range(1, n):
        if st[k, 2] > 30 and st[k, 2] > asp * st[k, 3]: m[y0:y1, x0:x1][lab == k] = 255
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (dil, dil)))

def run(rg):
  cv2.setNumThreads(1); ball = np.full((LAST + 1, 3), np.nan); prev = None; sh = np.zeros((LAST + 1, 2))
  for i in range(*rg):
    im = rd(i); pl = matte(i) if i < CUTC else np.zeros((1920, 1080), np.uint8); a = im
    if CUTB <= i < CUTC: pl[:600, :470] = 0             # the lit sign is not part of the player
    if i == 26: ball[25] = (445, 90, 118)                # where the ball drops into frame
    if i < CUTB: a = fill(fill(a, swoosh_mask(im, pl), pl), sign_mask(im, (930, 530, 1080, 650)), pl); a = fill(a, *sliver(im, pl)) if 24 <= i <= 48 else a
    elif i < CUTC: a = fill(a, sign_mask(im, (190, 470, 460, 590)), pl)
    elif i < 205: a = fill(a, sign_mask(im, (0, 395, 480, 660), 51, 150, 1.8), pl, 1)
    cv2.imwrite(f"{W}/pl/{i:04d}.png", a, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); h = cv2.GaussianBlur(cv2.resize(g, (540, 960)), (0, 0), 1.5)
    if 26 <= i < CUTB or 99 <= i < 117 or i >= CUTC:
        lo, hi = (52, 68) if i < CUTB else (45, 75) if i < CUTC else (66, 112)
        c = cv2.HoughCircles(h, cv2.HOUGH_GRADIENT, 1.5, 40, param1=110, param2=22, minRadius=lo, maxRadius=hi)
        if c is not None:
            best, bs = None, -1e9
            for x, y, r in c[0][:40]:
                mk = np.zeros_like(h); cv2.circle(mk, (int(x), int(y)), int(r * .9), 255, -1); v = h[mk > 0]
                s = (-500 if i < CUTB and y > 640 else 0) + (v > 140).mean() * 100 + (v < 60).mean() * 60
                if i not in (99, CUTC) and not np.isnan(ball[i - 1, 0]): s -= np.hypot(x * 2 - ball[i - 1, 0], y * 2 - ball[i - 1, 1]) * .5
                if s > bs: best, bs = (x * 2, y * 2, r * 2), s
            ball[i] = best
    if prev is not None and (99 <= i < 117 or i > CUTC):               # camera pan, measured on everything but player and ball
        mk = ((pl < 10) * 255).astype(np.uint8)
        if not np.isnan(ball[i - 1, 0]): cv2.circle(mk, (int(ball[i - 1, 0]), int(ball[i - 1, 1])), 230, 0, -1)
        mk[1250:] = 0; p = cv2.goodFeaturesToTrack(prev, 300, .01, 14, mask=mk)
        q, ok, _ = cv2.calcOpticalFlowPyrLK(prev, g, p, None, winSize=(41, 41), maxLevel=5)
        d = (q - p)[ok.ravel() == 1].reshape(-1, 2); sh[i] = np.median(d, 0)
    prev = g
  return ball, sh
with Pool(4) as pool: R = pool.map(run, [(1, 72), (72, 145), (145, 193), (193, 241)])
ball = np.nanmax(np.stack([r[0] for r in R] + [np.full((LAST + 1, 3), -1.)]), 0); ball[ball[:, 2] < 0] = np.nan; sh = sum(r[1] for r in R)
np.savez(f"{W}/track.npz", ball=ball, shift=np.cumsum(sh, 0)); print(np.round(ball[[100, 108, 114, 145, 155, 165, 175, 185, 195, 207, 220]], 0).tolist(), np.cumsum(sh, 0)[-1])
cells = []
for i in [14, 28, 32, 36, 40, 48, 60, 80, 98, 104, 110, 114, 116, 146, 152, 160, 170, 180, 186, 190, 196]:
    q = cv2.imread(f"{W}/pl/{i:04d}.png")
    if not np.isnan(ball[i, 0]): cv2.circle(q, (int(ball[i, 0]), int(ball[i, 1])), int(ball[i, 2]), (255, 0, 255), 6)
    cells.append(cv2.resize(q, (300, 533)))
cv2.imwrite(f"{W}/prep.jpg", np.vstack([np.hstack(cells[k:k + 7]) for k in (0, 7, 14)]))
cv2.imwrite(f"{W}/logo.jpg", np.vstack([np.hstack([rd(i)[1220:1470, 300:], cv2.imread(f"{W}/pl/{i:04d}.png")[1220:1470, 300:]]) for i in (14, 28, 40, 52, 62, 70)]))
