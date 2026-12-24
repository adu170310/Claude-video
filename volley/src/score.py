#!/usr/bin/env python3
"""Sound design for the volley reel, laid against the take's own sound. Usage: score.py WORKDIR SOURCE.mp4
No loop and no beat: every sound is tied to something on screen. Pads only hold the freeze and the end card."""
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

# --- the take's own sound, cut exactly like the picture
raw = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[2], "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
      stdout=subprocess.PIPE).stdout, np.float32).reshape(-1, 2).T.astype(float)
loc = np.zeros((2, N)); xf = int(.02 * SR)
def lay(s0, s1, o, g=1., tail=.02):
    """Source frames [s0, s1) laid at output frame o."""
    s = raw[:, int(T(s0 - 1) * SR):int((T(s1 - 1) + tail) * SR)].copy() * g; r = np.sin(np.linspace(0, np.pi / 2, xf)) ** 2; e = min(int(tail * SR), s.shape[1] // 2)
    s[:, :xf] *= r; s[:, -e:] *= np.cos(np.linspace(0, np.pi / 2, e)) ** 2; i = int(T(o) * SR); n = min(s.shape[1], N - i); loc[:, i:i + n] += s[:, :n]
lay(A_SRC, A_END + 1, 0, 1.6)
lay(B_SRC, FREEZE_SRC + 1, CUTB, 1.3, .5)                 # contact rings into the hold
lay(FREEZE_SRC + 1, B_END + 1, F1, .9)
lay(C_SRC, C_END, CUTC, 1.5, .1)

# --- night air under the pitch, gone while time is stopped
air = np.stack([filt(filt(rng.normal(0, 1, N), 900, "low"), 90, "high") for _ in (0, 1)]); t = np.arange(N) / SR
env = np.interp(t, [0, .3, T(F0) - .02, T(F0) + .06, T(F1) - .1, T(F1), T(PHONE), T(PHONE) + .8], [.5, 1, 1, .08, .08, 1, 1, .12])
loc += air / air.std() * .006 * env * (1 + .3 * np.sin(2 * np.pi * .31 * t))

def pad(ms, t0, d, g, a=.8, r=1.2, bright=1.):
    t = tt(d); x = np.zeros((2, len(t)))
    for m in ms:
        for det, p in ((-.06, -.7), (.05, .7), (0, 0)):
            f = hz(m + det); s = sum(np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6.28)) * bright ** (k - 1) / k ** 1.9 for k in range(1, 6))
            x += np.outer([np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)], s)
    e = np.minimum(1, t / a) * np.minimum(1, (d - t) / r); add(mus, t0, x * e ** 1.5 * (1 + .12 * np.sin(2 * np.pi * .23 * t)) / len(ms), g, rev=.5)
pad([38, 45, 52, 57], T(F0) - .02, T(F1 - F0) + .25, .13, a=.12, r=.3)                        # the hold: open and suspended
pad([43, 50, 57, 62, 66], T(PHONE) - .1, T(PHONE_OUT - PHONE) + .5, .07, a=.9, r=.5)
pad([38, 50, 57, 62, 66, 69], T(END), DUR - T(END) + .6, .13, a=.35, r=1.4, bright=1.15)       # home: D major
def pluck(m, t0, g, pan=0.):
    t = tt(1.6); f = hz(m)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 4) + .35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 16) + .2 * np.sin(4 * np.pi * f * t) * np.exp(-t * 7)) * np.minimum(1, t / .002)
    add(mus, t0, x, g, pan, .55)
for k, m in enumerate([74, 81, 86]): pluck(m, T(END + 20) + k * .11, .10, (k - 1) * .35)
pluck(78, T(END + 40), .07); pluck(81, T(TAP), .08); pluck(86, T(TAP) + .07, .07, .2)

def boom(t0, g, f0=95, f1=38, d=1.3):
    t = tt(d); f = f1 + (f0 - f1) * np.exp(-t * 22); add(fx, t0, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.2) * np.minimum(1, t / .003), g, rev=.12)
def thump(t0, g, f=170, lp=1800):                          # leather: low body and a short slap
    t = tt(.25); add(fx, t0, np.sin(2 * np.pi * (f * t + 1.2 * (1 - np.exp(-t * 60)))) * np.exp(-t * 26) + filt(rng.normal(0, 1, len(t)), lp, "low") * np.exp(-t * 70) * .8, g, rev=.2)
thump(T(TOUCH), .16, 140, 1200)
thump(T(KICK), .55, 120, 3200); boom(T(KICK), .5); boom(T(F0), .6, 80, 32, 2.2)
boom(T(GAME_IN + 2), .28, 70, 42, .8); boom(T(GAME_IN + 9), .34, 70, 40, 1.)
boom(T(F1), .5, 120, 40, 1.); thump(T(F1), .3, 120, 3000)
thump(T(NET), .20, 110, 900); boom(T(NET), .6, 100, 36, 1.8)
boom(T(END + 20), .3, 70, 37, 1.4)

def whoosh(tc, d, g, lo=250, hi=2600, peak=.6, p0=-.6, p1=.6):
    n = int(d * SR); x = rng.normal(0, 1, n); u = np.arange(n) / n; out = np.zeros(n); fr = 1024; w = np.hanning(fr)
    for i in range(0, n - fr, fr // 2):
        s = np.exp(-((u[i] - peak) / .22) ** 2); fc = lo * (hi / lo) ** s
        F = np.fft.rfft(x[i:i + fr] * w); q = np.fft.rfftfreq(fr, 1 / SR); out[i:i + fr] += np.fft.irfft(F * np.exp(-(np.log((q + 1) / fc) / .7) ** 2)) * s
    out /= np.abs(out).max(); p = (p0 + (p1 - p0) * u + 1) * np.pi / 4
    add(fx, tc - d * peak, np.vstack([out * np.cos(p), out * np.sin(p)]), g, rev=.25)
whoosh(T(WHO_IN + 7), .9, .12, 250, 1500, .5)
whoosh(T(KICK) - .02, .5, .22, 300, 2400, .85, .5, -.4)    # the leg swinging through
whoosh(T(F1), .7, .34, 300, 3200, .85)                     # time winds back up
whoosh(T(CUTC), .8, .46, 260, 3600, .55, -.8, .8)
whoosh(T(CUTC + 30), 1.6, .16, 200, 1100, .6, -.4, .6)     # ball through the air
whoosh(T(PHONE + 6), 1.0, .22, 220, 1800, .45, 0, 0)
whoosh(T(SWIPE + 9), .5, .09, 900, 4200, .5, .5, -.5)
whoosh(T(PHONE_OUT + 8), .6, .24, 300, 3000, .7, 0, 0)
whoosh(T(END + 12), 1.1, .10, 600, 4200, .5, -.7, .7)

# net: a soft ripple of cord, from the take's own hit outward
t = tt(.9); add(fx, T(NET), np.stack([filt(filt(rng.normal(0, 1, len(t)), 5200, "low"), 900, "high") for _ in (0, 1)]) * np.exp(-t * 5.5) * (.5 + .5 * np.sin(2 * np.pi * 17 * t) ** 2) * np.minimum(1, t / .006), .075, rev=.3)
# the outline drawing itself: a thin rising glass tone
n = tt(.85); f = 700 * (2.4 ** (n / .85)); add(fx, T(F0 + 1), np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * n / .85) ** 2, .022, 0, .8)
def tick(t0, g, f=2600): t = tt(.03); add(fx, t0, np.sin(2 * np.pi * f * t) * np.exp(-t * 190), g, rng.uniform(-.2, .2), .15)
tick(T(TAP), .12, 1500); tick(T(SWIPE), .04, 1900)

# --- space + mix
ir = rng.normal(0, 1, (2, int(2.6 * SR))) * np.exp(-np.arange(int(2.6 * SR)) / SR * 2.6); ir = filt(filt(ir, 5200, "low"), 220, "high"); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
wet = np.stack([signal.fftconvolve(send[c], ir[c])[:N] for c in (0, 1)])
mix = filt(loc, 60, "high") * 1.6 + mus * 1.35 + fx + wet * .5
e = int(.5 * SR); mix[:, -e:] *= np.cos(np.linspace(0, np.pi / 2, e)) ** 2; mix[:, :480] *= np.linspace(0, 1, 480)
rms = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
print("rms dB  take %.1f  pads %.1f  fx %.1f" % (rms(loc), rms(mus), rms(fx)))
mix = np.tanh(mix / np.abs(mix).max() * 2.2) / 2.2 * 2.0 * .95
mix *= .95 / np.abs(mix).max()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", f"{WORK}/mix.wav"], input=mix.T.astype(np.float32).tobytes(), check=True)
