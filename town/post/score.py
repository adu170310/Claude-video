#!/usr/bin/env python3
"""Original storybook score + sound design for "In this town" (25 s). Everything is synthesised here.

Music (C major, 100 BPM):
  0-10   playful: marimba + pizzicato bass + shaker, light glock; 5-10 gets busier (the group chat), deflates at 9.6
  10-14  sad: A minor pad, sparse piano, wind
  14-19  magic: glowing arpeggio rises, shimmer, riser into 19
  19-25  joyful: full groove, marimba melody, strings, last chord rings out under the end card
Writes work/music.wav (music only) and work/sfx.wav (effects only), 48 kHz float stereo.
"""
import json, os
import numpy as np
from scipy import signal
from scipy.io import wavfile

R = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(R, "timeline.json")))
SR, DUR = 48000, T["frames"] / T["fps"]
N = int(SR * DUR)
rng = np.random.default_rng(25)
BPM = 100; BEAT = 60 / BPM
S = {k: v / T["fps"] for k, v in T["shots"].items()}
fr = lambda shot, f: S[shot] + (f - 1) / T["fps"]
music = np.zeros((2, N)); sfx = np.zeros((2, N))

def tt(d): return np.arange(int(d * SR)) / SR
def midi(m): return 440.0 * 2 ** ((m - 69) / 12)
def lp(x, fc, o=2): return signal.sosfilt(signal.butter(o, min(fc, SR / 2.2), "low", fs=SR, output="sos"), x)
def hp(x, fc, o=2): return signal.sosfilt(signal.butter(o, fc, "high", fs=SR, output="sos"), x)
def bp(x, lo, hi, o=2): return signal.sosfilt(signal.butter(o, [lo, hi], "band", fs=SR, output="sos"), x)
def put(bus, x, t0, g=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N or i + len(x if x.ndim == 1 else x[0]) <= 0: return
    if x.ndim == 1: x = np.vstack([x * np.sqrt(0.5 * (1 - pan)), x * np.sqrt(0.5 * (1 + pan))]) * 1.414
    if i < 0: x = x[:, -i:]; i = 0
    j = min(N, i + x.shape[1]); bus[:, i:j] += x[:, : j - i] * g
def reverb(x, secs=1.8, mix=0.25, seed=1):
    n = int(secs * SR); r = np.random.default_rng(seed)
    ir = r.standard_normal((2, n)) * np.exp(-np.arange(n) / SR * 6.9 / secs); ir[:, : int(0.015 * SR)] = 0
    ir = np.vstack([lp(ir[0], 5500), lp(ir[1], 5500)]) * 0.05
    if x.ndim == 1: x = np.vstack([x, x])
    wet = np.vstack([signal.fftconvolve(x[c], ir[c])[: x.shape[1]] for c in range(2)])
    return x * (1 - mix) + wet * mix

# ---------------------------------------------------------------- instruments
def marimba(m, g=1.0, d=0.9):
    t = tt(d); f = midi(m)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 7) + 0.35 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 30) + 0.12 * np.sin(2 * np.pi * f * 9.9 * t) * np.exp(-t * 60)
    return x * np.minimum(1, t / 0.002) * g
def glock(m, g=1.0):
    t = tt(1.6); f = midi(m)
    x = sum(a * np.sin(2 * np.pi * f * h * t) * np.exp(-t * dcy) for h, a, dcy in ((1, 1, 2.5), (2.76, 0.4, 6), (5.4, 0.2, 10)))
    return x * np.minimum(1, t / 0.001) * g
def pizz(m, g=1.0):
    t = tt(0.5); f = midi(m)
    x = sum(np.sin(2 * np.pi * f * h * t) / h * np.exp(-t * (8 + 4 * h)) for h in (1, 2, 3))
    return lp(x, 1800) * g
def piano(m, g=1.0, d=2.2):
    t = tt(d); f = midi(m) * (1 + rng.uniform(-0.0008, 0.0008))
    x = sum(np.sin(2 * np.pi * f * h * t * (1 + 0.0004 * h * h)) / h ** 1.3 * np.exp(-t * (1.2 + 0.9 * h)) for h in range(1, 7))
    return lp(x * np.minimum(1, t / 0.003), 3500) * g
def pad(notes, d, g=1.0, cut=1600, att=0.5):
    t = tt(d); x = np.zeros(len(t))
    for m in notes:
        for det in (-0.07, 0, 0.07):
            ph = (midi(m) * 2 ** (det / 12) * t + rng.uniform()) % 1
            x += (2 * ph - 1)
    e = np.minimum(1, t / att) * np.minimum(1, (d - t) / 0.6)
    return lp(x, cut) * e * g / (len(notes) * 3)
def strings(notes, d, g=1.0):
    t = tt(d); x = np.zeros(len(t))
    for m in notes:
        vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t)
        x += signal.sawtooth(2 * np.pi * np.cumsum(midi(m) * vib) / SR)
    e = np.minimum(1, t / 0.25) * np.minimum(1, (d - t) / 0.4)
    return lp(x, 2600) * e * g / len(notes)
def kick(g=1.0):
    t = tt(0.35); f = 50 + 90 * np.exp(-t * 35)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * g
def snare(g=1.0):
    t = tt(0.22)
    return (bp(rng.standard_normal(len(t)), 1800, 8000) * np.exp(-t * 25) * 0.6 + np.sin(2 * np.pi * 200 * t) * np.exp(-t * 30) * 0.3) * g
def shaker(g=1.0):
    t = tt(0.09)
    return hp(rng.standard_normal(len(t)), 6000) * np.sin(np.pi * t / 0.09) ** 2 * g
def bass(m, d, g=1.0):
    t = tt(d); f = midi(m)
    return np.tanh(1.5 * (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t))) * np.minimum(1, t / 0.01) * np.exp(-t * 2.5) * g

# ---------------------------------------------------------------- SFX
def bubble_pop(g=1.0, pitch=1.0):
    t = tt(0.12); f = (600 + 900 * np.exp(-t * 60)) * pitch
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 40)
    return (x + hp(rng.standard_normal(len(t)), 3000) * np.exp(-t * 300) * 0.3) * g
def whoosh(d=0.4, g=1.0, up=True):
    t = tt(d); n = rng.standard_normal(len(t)); out = np.zeros(len(t)); blk = 512
    for i in range(0, len(t), blk):
        c = (400 * (12 ** (i / len(t)))) if up else (5000 * (12 ** (-i / len(t))))
        out[i:i + blk] = signal.sosfilt(signal.butter(2, [c * 0.6, min(c * 1.6, SR / 2.3)], "band", fs=SR, output="sos"), n[i:i + blk])
    return out * np.sin(np.pi * t / d) ** 2 * g
def chime(base=84, g=1.0):
    out = np.zeros(int(1.8 * SR))
    for k, m in enumerate((base, base + 4, base + 7, base + 12)):
        x = glock(m, 0.5); i = int(k * 0.06 * SR); out[i:i + len(x)] += x[: len(out) - i]
    return out * g
def swell(d=1.0, g=1.0):
    t = tt(d)
    x = sum(np.sin(2 * np.pi * midi(m) * t) for m in (72, 76, 79, 84)) * (t / d) ** 2
    return lp(x, 4000) * g * 0.25
def wind(d, g=1.0):
    n = rng.standard_normal(int(d * SR)); t = tt(d)
    return lp(n, 600) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.3 * t)) * np.minimum(1, np.minimum(t, d - t) / 0.5) * g
def rustle(d=0.6, g=1.0):
    t = tt(d); n = bp(rng.standard_normal(len(t)), 2000, 7000)
    return n * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 9 * t))) * np.sin(np.pi * t / d) * g
def birds(d, g=1.0):
    out = np.zeros(int(d * SR))
    for k in range(int(d * 2.2)):
        t0 = rng.uniform(0, d - 0.4); tw = tt(rng.uniform(0.08, 0.18)); f0 = rng.uniform(2600, 4200)
        x = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 0.25 * np.sin(2 * np.pi * rng.uniform(12, 25) * tw))) / SR) * np.sin(np.pi * tw / tw[-1]) ** 2
        i = int(t0 * SR); out[i:i + len(x)] += x * rng.uniform(0.3, 1)
    return out * g
def crickets(d, g=1.0):
    t = tt(d)
    x = np.sin(2 * np.pi * 4600 * t) * (np.sin(2 * np.pi * 28 * t) > 0.6) * (np.sin(2 * np.pi * 1.3 * t) > -0.2)
    return lp(x, 6000) * np.minimum(1, np.minimum(t, d - t) / 0.4) * g
def thwock(g=1.0):  # racket hitting a padel ball
    t = tt(0.15)
    return (np.sin(2 * np.pi * 850 * t) * np.exp(-t * 45) + bp(rng.standard_normal(len(t)), 1500, 5000) * np.exp(-t * 90) * 0.5) * g
def kickball(g=1.0):
    t = tt(0.2)
    return (np.sin(2 * np.pi * np.cumsum(180 * np.exp(-t * 8)) / SR) * np.exp(-t * 25) + lp(rng.standard_normal(len(t)), 2000) * np.exp(-t * 60) * 0.4) * g
def sad_trombone(g=1.0):
    out = np.zeros(int(1.4 * SR))
    for k, m in enumerate((55, 54, 53, 52)):
        d = 0.32 if k < 3 else 0.6; t = tt(d); f = midi(m) * (1 + 0.006 * np.sin(2 * np.pi * 5 * t) * (k == 3))
        x = lp(signal.sawtooth(2 * np.pi * np.cumsum(f) / SR), 1200) * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.05)
        i = int(k * 0.3 * SR); out[i:i + len(x)] += x[: len(out) - i]
    return out * g

# ---------------------------------------------------------------- music
C, G, Am, F, Em, Dm = [60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60], [52, 55, 59], [50, 53, 57]
prog = [C, G, Am, F]
def bar_chords(t0, t1, chords, busy=1.0, melody=None, drums=False, g=1.0):
    t, k = t0, 0
    while t < t1 - 1e-6:
        ch = chords[k % len(chords)]
        put(music, pizz(ch[0] - 12, 0.9 * g), t)
        put(music, pizz(ch[0] - 12, 0.6 * g), t + 2 * BEAT)
        steps = int(4 * 2 * busy)
        for s in range(steps):
            ts = t + s * (4 * BEAT / steps)
            if ts >= t1: break
            put(music, marimba(ch[s % 3] + 12 + (12 if s % 4 == 3 else 0), 0.32 * g), ts, pan=0.3 * np.sin(s))
            put(music, shaker(0.08 * g), ts + 0.5 * (4 * BEAT / steps))
        if drums:
            for b in range(4):
                put(music, kick(0.55 * g), t + b * BEAT)
                if b % 2: put(music, snare(0.28 * g), t + b * BEAT)
            put(music, bass(ch[0] - 24, 4 * BEAT, 0.35 * g), t)
        t += 4 * BEAT; k += 1

# 0-10 playful (busier from 5 s), deflates into the sad section
bar_chords(0.0, 5.0, prog, busy=0.5, g=0.9)
bar_chords(5.0, 9.6, [F, G, Em, Am], busy=1.0, g=1.0)
mel = [(0.2, 79), (0.8, 76), (1.4, 77), (2.0, 79), (2.6, 84), (3.6, 81), (4.2, 79)]
for t0, m in mel: put(music, glock(m, 0.25), t0, pan=-0.2)
put(music, reverb(pad(C + [72], 5.0, 0.35, 1400), 2.0, 0.3, 2), 0.0)
put(music, reverb(pad(F + [69], 4.6, 0.3, 1600), 2.0, 0.3, 3), 5.0)
# 10-14 sad
t_sad = S["S05"]
put(music, reverb(pad([45, 52, 57, 60, 64], 4.4, 0.55, 900, att=0.8), 3.0, 0.45, 4), t_sad - 0.2)
for t0, m in ((0.3, 69), (1.4, 67), (2.2, 64), (3.2, 60)):
    put(music, reverb(piano(m, 0.32), 2.5, 0.4, 5), t_sad + t0)
# 14-19 magic build
t_mag = S["S07"]
put(music, reverb(pad([53, 57, 60, 64, 67], 2.6, 0.45, 2200), 2.5, 0.4, 6), t_mag)
put(music, reverb(pad([55, 59, 62, 67, 71], 2.4, 0.5, 3000), 2.5, 0.4, 7), t_mag + 2.6)
arp = [65, 69, 72, 76, 79, 76, 72, 69] * 2 + [67, 71, 74, 79, 83, 79, 74, 71] * 2
for k, m in enumerate(arp):
    put(music, reverb(marimba(m + 12, 0.18 + 0.012 * k), 1.0, 0.35, 8), t_mag + 0.15 + k * BEAT / 3.2, pan=0.4 * np.sin(k))
riser = np.sin(2 * np.pi * np.cumsum(220 * 4 ** (tt(1.6) / 1.6)) / SR) * (tt(1.6) / 1.6) ** 2 * 0.15
put(music, riser + lp(rng.standard_normal(len(riser)), 6000) * (tt(1.6) / 1.6) ** 3 * 0.08, S["S10"] - 1.6)
# 19-25 joyful, end chord rings under the end card
t_joy = S["S10"]
bar_chords(t_joy, T["endcard"] + 1.0, prog, busy=1.0, drums=True, g=1.0)
put(music, reverb(strings([60, 64, 67, 72], T["endcard"] + 1.0 - t_joy, 0.3), 2.0, 0.3, 9), t_joy)
mel2 = [(0.0, 76), (0.6, 79), (1.2, 84), (1.8, 83), (2.4, 81), (3.0, 79), (3.6, 81), (4.2, 84)]
for t0, m in mel2: put(music, glock(m, 0.3), t_joy + t0, pan=0.2)
t_end = T["endcard"] + 1.0
put(music, reverb(strings([48, 60, 64, 67, 72, 76], DUR - t_end + 0.2, 0.32), 3.0, 0.4, 10), t_end)
put(music, reverb(glock(84, 0.4) + 0, 2.5, 0.4, 11), t_end)
put(music, bass(36, DUR - t_end, 0.4), t_end)

# ---------------------------------------------------------------- SFX
put(sfx, birds(10.0, 0.05), 0.0, pan=0.3)
put(sfx, wind(25.0, 0.04), 0.0)
put(sfx, whoosh(0.5, 0.25), fr("S01", 1))
for k in range(5): put(sfx, kickball(0.25), fr("S02", 4 + k * 14), pan=0.3)
put(sfx, whoosh(0.3, 0.2), fr("S02", 16))
for i in range(9): put(sfx, bubble_pop(0.32, 1 + 0.07 * (i % 4)), fr("S03", 8 + 6 * i), pan=0.4 * ((-1) ** i))
for i in range(34): put(sfx, bubble_pop(0.22 + 0.004 * i, 0.9 + 0.3 * rng.random()), fr("S04", 2 + 1.6 * i), pan=rng.uniform(-0.6, 0.6))
for k in range(4): put(sfx, whoosh(0.35, 0.12, up=False), fr("S04", 42 + 5 * k), pan=rng.uniform(-0.5, 0.5))
put(sfx, sad_trombone(0.2), fr("S04", 30))
put(sfx, crickets(S["S07"] - S["S05"] + 0.5, 0.025), S["S05"], pan=-0.3)
put(sfx, rustle(1.2, 0.14), fr("S05", 10), pan=-0.4)
put(sfx, rustle(1.2, 0.12), fr("S06", 5), pan=0.4)
put(sfx, swell(0.8, 0.5), fr("S07", 10))
put(sfx, reverb(chime(84, 0.5), 2.0, 0.4, 12), fr("S07", 25))
put(sfx, reverb(whoosh(0.8, 0.35), 1.5, 0.3, 13), fr("S08", 1))
put(sfx, whoosh(0.6, 0.25), fr("S08", 7))
for f in (4, 9, 14): put(sfx, bubble_pop(0.3, 0.8), fr("S08", f))
for f in (8, 20, 32, 44): put(sfx, thwock(0.35), fr("S08", f), pan=rng.uniform(-0.4, 0.4))
for f, p in ((10, -0.6), (18, 0.6), (26, -0.2)): put(sfx, whoosh(0.4, 0.4), fr("S09", f), pan=p)
for f in (6, 18, 30, 44, 58): put(sfx, thwock(0.18), fr("S10", f), pan=rng.uniform(-0.5, 0.5))
put(sfx, kickball(0.2), fr("S10", 20), pan=0.4)
put(sfx, reverb(chime(91, 0.4), 2.5, 0.45, 14), T["endcard"] + 0.15)

os.makedirs(os.path.join(R, "work"), exist_ok=True)
for name, bus in (("music", music), ("sfx", sfx)):
    wavfile.write(os.path.join(R, "work", f"{name}.wav"), SR, bus.T.astype(np.float32))
print("peaks music %.2f sfx %.2f" % (np.abs(music).max(), np.abs(sfx).max()))
