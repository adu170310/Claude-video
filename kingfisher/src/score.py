#!/usr/bin/env python3
"""Original score + sound design, laid against the retimed location sound. Usage: score.py WORKDIR
Pulse: 10 frames per beat (144 BPM), so freeze (9 beats), release (14) and the cut (17) all land on it."""
import subprocess, sys
import numpy as np
from scipy import signal
from timeline import *

WORK = sys.argv[1]; SR = 48000; DUR = NOUT / FPS; N = int(DUR * SR); rng = np.random.default_rng(5)
T = lambda f: f / FPS
mus, fx, send = np.zeros((2, N)), np.zeros((2, N)), np.zeros((2, N))
def tt(d): return np.arange(int(d * SR)) / SR
def add(buf, t0, x, g=1., pan=0., rev=0.):
    if x.ndim == 1: a = (pan + 1) * np.pi / 4; x = np.vstack([x * np.cos(a), x * np.sin(a)]) * 2 ** .5
    i = int(t0 * SR)
    if i < 0: x = x[:, -i:]; i = 0
    n = min(x.shape[1], N - i)
    if n > 0: buf[:, i:i + n] += x[:, :n] * g; send[:, i:i + n] += x[:, :n] * g * rev
def filt(x, f, kind, o=2): return signal.sosfilt(signal.butter(o, f, kind, fs=SR, output="sos"), x, axis=-1)
def hz(m): return 440 * 2 ** ((m - 69) / 12)

# --- location sound, cut exactly like the picture
raw = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f"{WORK}/../dl/bird.mp4" if len(sys.argv) < 3 else sys.argv[2], "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
      stdout=subprocess.PIPE).stdout, np.float32).reshape(-1, 2).T.astype(float)
loc = np.zeros((2, N)); xf = int(.03 * SR)
def lay(src0, src1, out0):
    s = raw[:, int(src0 * SR):int(src1 * SR)].copy(); r = np.sin(np.linspace(0, np.pi / 2, xf)) ** 2
    s[:, :xf] *= r; s[:, -xf:] *= r[::-1]; i = int(out0 * SR); n = min(s.shape[1], N - i); loc[:, i:i + n] += s[:, :n]
lay(0, T(FREEZE_SRC), 0)
lay(T(FREEZE_SRC) - .03, 12, T(F1) + T(1) - .03)
bed = filt(raw[:, int(.3 * SR):int(3.2 * SR)], 3000, "low")          # clean forest tone under the hold and the tail
for t0, g in ((T(F0) - .1, .5), (DUR - 2.9, 1.)):
    b = bed[:, :int((T(FREEZE_LEN) + .25 if g < 1 else 2.9) * SR)].copy(); e = int(.3 * SR); b[:, :e] *= np.linspace(0, 1, e); 
    if g < 1: b[:, -e:] *= np.linspace(1, 0, e)
    add(loc, t0, b, g)

# --- pads: open fifths, warmer after the landing
def pad(ms, t0, d, g, a=.8, r=1.2, bright=1.):
    t = tt(d); x = np.zeros((2, len(t)))
    for m in ms:
        for det, p in ((-.06, -.7), (.05, .7), (0, 0)):
            f = hz(m + det); s = sum(np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6.28)) * bright ** (k - 1) / k ** 1.9 for k in range(1, 6))
            x += np.outer([np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)], s)
    env = np.minimum(1, t / a) * np.minimum(1, (d - t) / r); x *= env ** 1.5 * (1 + .12 * np.sin(2 * np.pi * .23 * t))
    add(mus, t0, x / len(ms), g, rev=.5)
pad([45, 52, 59], 0, T(F0) + .3, .10, a=1.2, r=.3)                         # wait: A sus
pad([41, 48, 57, 64], T(F0), T(F1 - F0) + .5, .10, a=.05, r=.5)            # hold: Fmaj7
pad([45, 52, 60, 64, 71], T(CUT), T(100) + .2, .13, a=.1, r=.6, bright=1.2)
pad([43, 50, 59, 62], T(CUT + 60), T(TOUCH - CUT - 60), .10, a=.6, r=.15)
pad([48, 55, 64, 67, 74], T(TOUCH), DUR - T(TOUCH) + .8, .14, a=.08, r=1.2) # home: C add9

# --- plucks: a soft kalimba figure that climbs while it flies
def pluck(m, t0, g, pan=0.):
    t = tt(1.6); f = hz(m)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 4) + .35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 16) + .2 * np.sin(4 * np.pi * f * t) * np.exp(-t * 7)) * np.minimum(1, t / .002)
    add(mus, t0, x, g, pan, .55)
B = T(10)
for i, m in enumerate([69, None, 76, None, 71, None, 76, 72]):
    if m: pluck(m, (i + 1) * B, .10, .3 * (-1) ** i)
arp = [69, 76, 72, 81, 76, 83, 79, 84, 81, 76, 83, 88]
for i in range(24):
    t0 = T(CUT) + i * B / 2
    if t0 < T(TOUCH) - .35: pluck(arp[i % 12] + (0 if i < 12 else -2 if arp[i % 12] % 12 in (9,) else 0), t0, .085 + .03 * (i % 2 == 0), .5 * np.sin(i * 1.7))
for k, m in enumerate([72, 79, 84, 88, 91]): pluck(m, T(NAME_IN) + k * .085, .10, (k - 2) * .25)

# --- low pulse under the flight, like a heartbeat
def boom(t0, g, f0=95, f1=38, d=1.3):
    t = tt(d); f = f1 + (f0 - f1) * np.exp(-t * 22); add(fx, t0, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.2) * np.minimum(1, t / .003), g, rev=.12)
for i in range(12):
    if CUT + i * 10 < TOUCH - 8: boom(T(CUT + i * 10), .20 if i % 2 == 0 else .11, 70, 44, .45)
boom(T(F0), .55); boom(T(CUT), .48); boom(T(TOUCH), .62, 110, 36, 1.8); boom(T(NAME_IN), .2, 70, 44, 1.)

# --- air: whooshes, riser, shimmer
def whoosh(tc, d, g, lo=250, hi=2600, peak=.6, p0=-.6, p1=.6):
    n = int(d * SR); x = rng.normal(0, 1, n); u = np.arange(n) / n; out = np.zeros(n); fr = 1024; w = np.hanning(fr)
    for i in range(0, n - fr, fr // 2):
        c = u[i]; s = np.exp(-((c - peak) / .22) ** 2); fc = lo * (hi / lo) ** s
        F = np.fft.rfft(x[i:i + fr] * w); q = np.fft.rfftfreq(fr, 1 / SR); out[i:i + fr] += np.fft.irfft(F * np.exp(-(np.log((q + 1) / fc) / .7) ** 2)) * s
    out /= np.abs(out).max(); p = (p0 + (p1 - p0) * u + 1) * np.pi / 4
    add(fx, tc - d * peak, np.vstack([out * np.cos(p), out * np.sin(p)]), g, rev=.25)
whoosh(T(WAIT_IN + 6), 1.2, .10, 200, 1100)
whoosh(T(F0), .5, .20, 400, 3000, .85)
whoosh(T(F1), .6, .26, 300, 2600, .75)
whoosh(T(CUT), .8, .42, 260, 3600, .6, -.8, .8)
whoosh(T(FLY_IN + 3), .5, .16, 500, 4200, .5, .8, -.3)
whoosh(T(FLY_OUT + 6), .5, .13, 400, 3200, .5, .3, -.9)
whoosh(T(TOUCH), .9, .20, 300, 2200, .9, .4, 0)
whoosh(T(NAME_IN + 4), .9, .12, 500, 3800, .5)
def tick(t0, g, f=2600): t = tt(.03); add(fx, t0, np.sin(2 * np.pi * f * t) * np.exp(-t * 190), g, rng.uniform(-.3, .3), .15)
for s0, n in ((F0 + 9, 9), (F0 + 13, 9), (SPEED_IN, 10)):
    for i in range(n): tick(T(s0) + .5 * (i / n) ** 1.7, .045 * (1 - .4 * i / n), 2300 + 90 * i)
t = tt(1.5); add(fx, T(TOUCH) + .01, sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, d in ((420, 34), (910, 50), (1540, 70))) * np.minimum(1, t / .001), .10, .15, .1)  # claws on wood

# --- space + mix
ir = rng.normal(0, 1, (2, int(2.6 * SR))) * np.exp(-np.arange(int(2.6 * SR)) / SR * 2.6); ir = filt(filt(ir, 5200, "low"), 220, "high"); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
wet = np.stack([signal.fftconvolve(send[c], ir[c])[:N] for c in (0, 1)])
loc = filt(loc, 70, "high") * 2.8
mix = loc + mus * 1.25 + fx + wet * .5
e = int(.25 * SR); mix[:, -e:] *= np.cos(np.linspace(0, np.pi / 2, e)) ** 2; mix[:, :480] *= np.linspace(0, 1, 480)
rms = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
print("rms dB  location %.1f  music %.1f  fx %.1f" % (rms(loc), rms(mus), rms(fx)))
mix = np.tanh(mix / np.abs(mix).max() * 1.6) / 1.6 * .95
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", f"{WORK}/mix.wav"], input=mix.T.astype(np.float32).tobytes(), check=True)
