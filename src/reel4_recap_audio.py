#!/usr/bin/env python3
"""Audio for Reel 4, the 30x30 recap (34 s, 120 BPM; every picture cut sits on the eighth-note grid).

Original synthesised track (no copyrighted music): a hit on frame 1, full groove under the Dubai Run
montage with the clips' own crowd audio at ~30 %, the groove pulled right back under Suraj's voice
(8.0-10.5) and Mohini's draw and release (10.5-12.5, her own audio on top), a slam on each stat card
(12.5 / 15.0 / 17.5), a hit on each leaderboard reveal 5th -> 1st (20.5-25.0) with a riser into #1,
a warm resolve on the end card (28.0) and a small accent on "Link in bio" (30.0).
Exports _music and _nomusic (original audio only), -14 LUFS, true peak under -1.5 dBTP."""
import json, os, subprocess
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R4 = os.path.join(ROOT, "work", "r4"); OUT = os.path.join(ROOT, "out")
FT = os.path.join(ROOT, "work", "footage")
SR, DUR, SPB = 48000, 34.0, 0.5
N = int(SR * DUR)
rng = np.random.default_rng(9)

def rd(p):
    sr, a = wavfile.read(p); a = a.astype(np.float64) / (32768 if a.dtype == np.int16 else 1)
    return (np.stack([a, a]) if a.ndim == 1 else a.T)
def dec(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vn", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).T.astype(np.float64)
def e(n, a, d):
    t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def add(buf, x, t, g=1.0):
    i = int(round(t * SR)); n = min(x.shape[1], N - i)
    if n > 0: buf[:, i:i + n] += g * x[:, :n]
def lp(x, fc): return sosfilt(butter(2, fc, "lp", fs=SR, output="sos"), x, axis=-1)
def hp(x, fc): return sosfilt(butter(2, fc, "hp", fs=SR, output="sos"), x, axis=-1)
def norm(a): return a / (np.sqrt(np.mean(a ** 2)) + 1e-9)

# ---------------------------------------------------------------- original audio
CLIPS = [("hook", 0.0, 1.5), ("metro", 1.5, 2.25), ("tunnel", 2.75, 3.5), ("szr", 3.5, 4.25), ("smoke", 5.5, 6.0),
         ("run", 6.0, 6.75), ("para", 6.75, 7.25)]
bed = norm(np.concatenate([dec(os.path.join(FT, f"IMG_{t}.MOV")) for t in ("2679", "2675", "2680", "2678")], axis=1))
bed = np.pad(bed, ((0, 0), (0, max(0, N - bed.shape[1]))))[:, :N]
clips = np.zeros((2, N)); gate = np.ones(N)
for tag, t0, t1 in CLIPS:
    a = norm(rd(os.path.join(R4, "clips2", f"{tag}.wav"))); n = min(a.shape[1], int((t1 - t0) * SR)); f = int(0.01 * SR)
    a = a[:, :n].copy(); a[:, :f] *= np.linspace(0, 1, f); a[:, -f:] *= np.linspace(1, 0, f)
    add(clips, a, t0, 0.8); gate[int(t0 * SR):int(t0 * SR) + n] = 0.4
crowd = bed * 0.4 * gate + clips
# crowd lives under the Dubai Run part (0-8 s) and the stat cards' footage, fading out before the end card
env = np.zeros(N)
def seg(a, b, g, fade=0.15):
    i0, i1, f = int(a * SR), int(b * SR), int(fade * SR)
    env[i0:i1] = np.maximum(env[i0:i1], g)
    env[i0:i0 + f] = np.minimum(env[i0:i0 + f], np.linspace(0, g, f)); env[i1 - f:i1] = np.minimum(env[i1 - f:i1], np.linspace(g, 0, f))
seg(0.0, 8.0, 1.0); seg(12.5, 20.0, 0.5); seg(20.0, 28.0, 0.3)
env[:int(0.15 * SR)] = 1.0                       # frame 1 has sound immediately
crowd *= env
# Suraj's own voice on his shot (8.0-10.5), full level, short fades
sj = rd(os.path.join(R4, "clips2", "suraj2.wav")); sj = sj / (np.sqrt(np.mean(sj ** 2)) + 1e-9)
f = int(0.04 * SR); sj[:, :f] *= np.linspace(0, 1, f); sj[:, -f:] *= np.linspace(1, 0, f)
voice = np.zeros((2, N)); add(voice, sj, 8.0, 1.0)
# Mohini's own audio on her shot (10.5-12.5): the bow release lands at 10.5 + (30.45 - 28.9) = 12.05 s
mh = rd(os.path.join(R4, "clips2", "mohini.wav")); mh = mh / (np.sqrt(np.mean(mh ** 2)) + 1e-9)
mh[:, :f] *= np.linspace(0, 1, f); mh[:, -f:] *= np.linspace(1, 0, f)
add(voice, mh, 10.5, 0.8)
crowd = crowd + voice

# ---------------------------------------------------------------- music
def kick(big=False):
    n = int(0.5 * SR); t = np.arange(n) / SR
    f = 45 + (130 if big else 85) * np.exp(-t / 0.035)
    return np.stack([np.sin(2 * np.pi * np.cumsum(f) / SR) * e(n, 0.001, 0.32 if big else 0.16)] * 2)
def clap():
    n = int(0.25 * SR); x = hp(rng.standard_normal(n), 900) * e(n, 0.001, 0.06) * 0.55
    return np.stack([x, np.roll(x, 200)])
def hat(o=False):
    n = int((0.2 if o else 0.06) * SR); x = hp(rng.standard_normal(n), 7000) * e(n, 0.0005, 0.06 if o else 0.012) * 0.28
    return np.stack([x * 0.8, x])
def chord(fr, dur, cutoff, amp, saw=True):
    n = int(dur * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for f in fr:
        for det in (-0.004, 0.004):
            x += (2 * ((f * (1 + det) * t) % 1) - 1) * 0.6 if saw else np.sin(2 * np.pi * f * (1 + det) * t)
    x = lp(x / (2 * len(fr)) * np.minimum(1, t / 0.01) * np.minimum(1, (dur - t) / 0.08), cutoff) * amp
    return np.stack([x, np.roll(x, int(0.012 * SR))])
def bass(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = lp(np.sign(np.sin(2 * np.pi * f * t)) * 0.5 + np.sin(2 * np.pi * f * t), 300) * e(n, 0.005, dur) * 0.5
    return np.stack([x, x])
def impact():
    n = int(1.2 * SR); t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(40 + 60 * np.exp(-t / 0.08)) / SR) * e(n, 0.001, 0.5)
    noise = hp(rng.standard_normal(n), 2500) * e(n, 0.001, 0.35) * 0.4
    x = boom + noise; return np.stack([x, np.roll(x, 240)])
def riser(dur):
    n = int(dur * SR); t = np.arange(n) / SR; x = rng.standard_normal(n); out = np.zeros(n); hop = 2400
    for i in range(0, n, hop):
        fc = 300 * (25 ** (i / n)); out[i:i + hop] = sosfilt(butter(2, [fc * 0.7, min(fc * 1.4, 22000)], "bp", fs=SR, output="sos"), x[i:i + hop])
    out *= (t / dur) ** 2 * 0.6; return np.stack([out, out])

PROG = [([261.63, 329.63, 392.0, 493.88], 65.41), ([220.0, 261.63, 329.63, 392.0], 55.0),
        ([174.61, 220.0, 261.63, 349.23], 43.65), ([196.0, 246.94, 293.66, 392.0], 49.0)]   # C Am F G
music = np.zeros((2, N))
def groove(t0, t1, level=1.0, full=True):
    b = 0; t = t0
    while t < t1 - 1e-6:
        add(music, kick(), t, 0.9 * level)
        if b % 2 == 1: add(music, clap(), t, 0.75 * level)
        add(music, hat(), t + SPB / 2, level)
        if full and b % 4 == 2: add(music, hat(True), t + SPB / 2, 0.5 * level)
        if b % 4 == 0:
            ch, root = PROG[(int(round(t / SPB)) // 4) % 4]; d = min(4 * SPB, t1 - t)
            add(music, chord(ch, d, 4200 if full else 1800, 0.36 * level), t); add(music, bass(root, d), t, 0.9 * level)
        b += 1; t = t0 + b * SPB
add(music, impact(), 0.0, 1.0)                                       # frame-1 hit
groove(0.0, 8.0, 1.0)
groove(8.0, 10.5, 0.25, full=False)                                  # under Suraj's voice
groove(10.5, 12.5, 0.3, full=False)                                  # under Mohini's draw
add(music, impact(), 12.05, 0.5)                                     # weight on her release
groove(12.5, 20.0, 1.0)
for t in (12.5, 15.0, 17.5): add(music, impact(), t, 0.9)            # stat slams
groove(20.0, 25.0, 0.7, full=False)
for t in (20.5, 21.5, 22.5, 23.75): add(music, impact(), t, 0.55 if t < 22.5 else 0.75)   # 5th..2nd
add(music, riser(1.25), 23.75, 0.7); add(music, impact(), 25.0, 1.1)  # into #1
groove(25.0, 28.0, 1.0)
# end card: warm resolve, no drums; small lift on "Link in bio"; fades by 34 s
add(music, chord([261.63, 329.63, 392.0, 523.25], 6.0, 2500, 0.45, saw=False), 28.0)
add(music, bass(65.41, 6.0), 28.0, 0.8); add(music, impact(), 28.0, 0.6)
add(music, chord([523.25, 659.25, 783.99], 1.5, 5000, 0.18, saw=False), 30.0)
fo = int(2.0 * SR); music[:, -fo:] *= np.linspace(1, 0, fo)

def loud(p):
    q = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       stderr=subprocess.PIPE, text=True).stderr
    return json.loads(q[q.rfind("{"):q.rfind("}") + 1])
def master(x, name):
    pre = os.path.join(R4, name + "_pre.wav")
    wavfile.write(pre, SR, (x / max(1e-9, np.abs(x).max()) * 0.5).T.astype(np.float32))
    gain = -14.0 - float(loud(pre)["input_i"])
    mp4 = os.path.join(OUT, f"Reel4_30x30-recap_{name}.mp4")
    for _ in range(5):
        af = f"volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.74:attack=2:release=60:level=false,aresample=48000"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", os.path.join(R4, "picture.mp4"), "-i", pre,
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                        "-movflags", "+faststart", "-t", str(DUR), mp4], check=True)
        q = loud(mp4); err = -14.0 - float(q["input_i"])
        if abs(err) < 0.2 and float(q["input_tp"]) < -1.5: break
        gain += err
    print(f"{os.path.basename(mp4)}: {q['input_i']} LUFS, {q['input_tp']} dBTP, {os.path.getsize(mp4) / 1e6:.1f} MB")

master(music + 0.3 * crowd, "music")
master(crowd, "nomusic")
