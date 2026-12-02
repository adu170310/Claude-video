#!/usr/bin/env python3
"""Audio for Reel 4 (30x30 recap) with the ElevenLabs voiceover, 35 s.

The VO (work/footage/Reel4_VO.mp3, 32.0 s) is split at its natural silences into 12 phrases, nothing
trimmed from the speech, and each phrase is placed on its picture cue (VO_AT in reel4_recap.py):
Suraj (9.3-11.8) gets a clean gap with his own voice; every stat card spans its spoken line; the #1
reveal lands on the name. VO is lightly cleaned (high-pass, gentle compression; filter latency removed).

_music:   original synthesised 120 BPM track ducked ~14 dB under the VO (deeper under Suraj), hits on each
          stat card and leaderboard reveal, riser into #1, warm resolve on the end card.
_nomusic: VO + original audio only (event crowd, Suraj, Mohini).
Both mastered to -14 LUFS, true peak under -1.5 dBTP, muxed with work/r4/picture.mp4 into out/."""
import json, math, os, subprocess
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R4 = os.path.join(ROOT, "work", "r4"); FT = os.path.join(ROOT, "work", "footage"); OUT = os.path.join(ROOT, "out")
SR, DUR, SPB = 48000, 35.0, 0.5
N = int(SR * DUR)
rng = np.random.default_rng(13)

# phrase: (start, end) in the VO file, cut in the silences between phrases; reel time to place it at
PHRASES = {  # key: (vo_start, vo_end, reel_time)
    "30days":   (0.00, 2.25, 0.0),    # "30 days, one city."
    "started":  (2.90, 6.24, 2.4),    # "It started at 5:42am on a packed metro,"
    "ended":    (6.93, 10.10, 6.0),   # "and ended with thousands of us on Sheikh Zayed Road."
    "national": (10.63, 12.41, 11.85),# "Even the national team showed up."
    "120":      (12.84, 15.30, 14.0), # "120 people joined,"
    "1844":     (15.72, 19.44, 16.5), # "1,844 activities logged,"
    "nearly":   (19.77, 23.21, 20.3), # "and nearly 200,000 minutes of movement."
    "top5":     (23.70, 25.07, 24.0), # "Here's your top 5."
    "first":    (25.59, 26.91, 26.5), # "And in first place,"
    "iyaad":    (27.39, 28.68, 28.0), # "Iyaad Arshad!"
    "thanks":   (29.00, 30.68, 30.2), # "Thank you for moving with us,"
    "link":     (30.98, 32.03, 32.8), # "Link in bio."
}

def dec(p, af=None):
    cmd = ["ffmpeg", "-v", "error", "-i", p]
    if af: cmd += ["-af", af]
    raw = subprocess.run(cmd + ["-vn", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).T.astype(np.float64)
def rd(p):
    sr, a = wavfile.read(p); a = a.astype(np.float64) / (32768 if a.dtype == np.int16 else 1)
    return (np.stack([a, a]) if a.ndim == 1 else a.T)
def add(buf, x, t, g=1.0):
    i = int(round(t * SR)); n = min(x.shape[1], N - i)
    if n > 0: buf[:, i:i + n] += g * x[:, :n]
def e(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def lp(x, fc): return sosfilt(butter(2, fc, "lp", fs=SR, output="sos"), x, axis=-1)
def hp(x, fc): return sosfilt(butter(2, fc, "hp", fs=SR, output="sos"), x, axis=-1)
def norm(a): return a / (np.sqrt(np.mean(a ** 2)) + 1e-9)
def fades(a, fi=0.01, fo=0.03):
    a = a.copy(); i, o = int(fi * SR), int(fo * SR)
    a[:, :i] *= np.linspace(0, 1, i); a[:, -o:] *= np.linspace(1, 0, o); return a

# ---------------------------------------------------------------- VO: clean, de-latency, split, place
VO_SRC = os.path.join(FT, "Reel4_VO.mp3")
raw = dec(VO_SRC)
clean = dec(VO_SRC, "highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=6:release=90:makeup=2,alimiter=limit=0.95:level=false")
lag = max(range(0, int(0.1 * SR)), key=lambda L: float(np.dot(raw[0, :SR * 6], clean[0, L:L + SR * 6])))
clean = np.concatenate([clean[:, lag:], np.zeros((2, lag))], axis=1)
vo = np.zeros((2, N))
for k, (s0, s1, at) in PHRASES.items():
    seg = clean[:, int(s0 * SR):int(s1 * SR)]
    add(vo, fades(seg), at)

# ---------------------------------------------------------------- original audio
CLIPS = [("hook", 0.0, 1.5), ("metro2", 2.4, 3.9), ("flood", 4.6, 5.7), ("smoke2", 5.7, 6.3), ("run", 6.3, 7.2),
         ("para", 7.2, 7.9), ("szr2", 7.9, 9.3)]
bed = norm(np.concatenate([dec(os.path.join(FT, f"IMG_{t}.MOV")) for t in ("2679", "2675", "2680", "2678")], axis=1))
bed = np.pad(bed, ((0, 0), (0, max(0, N - bed.shape[1]))))[:, :N]
clips = np.zeros((2, N)); gate = np.ones(N)
for tag, t0, t1 in CLIPS:
    a = norm(rd(os.path.join(R4, "clips2", f"{tag}.wav"))); n = min(a.shape[1], int((t1 - t0) * SR))
    add(clips, fades(a[:, :n]), t0, 0.8); gate[int(t0 * SR):int(t0 * SR) + n] = 0.4
crowd = bed * 0.4 * gate + clips
env = np.zeros(N)
def seg_env(a, b, g, f=0.15):
    i0, i1, fi = int(a * SR), int(b * SR), int(f * SR)
    env[i0:i1] = np.maximum(env[i0:i1], g)
    env[i0:i0 + fi] = np.minimum(env[i0:i0 + fi], np.linspace(0, g, fi)); env[i1 - fi:i1] = np.minimum(env[i1 - fi:i1], np.linspace(g, 0, fi))
seg_env(0.0, 9.3, 1.0); seg_env(13.8, 23.8, 0.45); seg_env(23.8, 29.8, 0.3)
env[:int(0.15 * SR)] = 1.0
crowd *= env * 0.55                                   # sits under the VO
sj = norm(rd(os.path.join(R4, "clips2", "suraj2.wav"))); add(crowd, fades(sj, 0.04, 0.04), 9.3, 1.0)
mh = norm(rd(os.path.join(R4, "clips2", "mohini.wav"))); add(crowd, fades(mh, 0.04, 0.04), 11.8, 0.35)

# ---------------------------------------------------------------- music
def kick(big=False):
    n = int(0.5 * SR); t = np.arange(n) / SR; f = 45 + (130 if big else 85) * np.exp(-t / 0.035)
    return np.stack([np.sin(2 * np.pi * np.cumsum(f) / SR) * e(n, 0.001, 0.32 if big else 0.16)] * 2)
def clap():
    n = int(0.25 * SR); x = hp(rng.standard_normal(n), 900) * e(n, 0.001, 0.06) * 0.55; return np.stack([x, np.roll(x, 200)])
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
    return np.stack([lp(np.sign(np.sin(2 * np.pi * f * t)) * 0.5 + np.sin(2 * np.pi * f * t), 300) * e(n, 0.005, dur) * 0.5] * 2)
def impact():
    n = int(1.2 * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * np.cumsum(40 + 60 * np.exp(-t / 0.08)) / SR) * e(n, 0.001, 0.5) + hp(rng.standard_normal(n), 2500) * e(n, 0.001, 0.35) * 0.4
    return np.stack([x, np.roll(x, 240)])
def riser(dur):
    n = int(dur * SR); t = np.arange(n) / SR; x = rng.standard_normal(n); out = np.zeros(n); hop = 2400
    for i in range(0, n, hop):
        fc = 300 * (25 ** (i / n)); out[i:i + hop] = sosfilt(butter(2, [fc * 0.7, min(fc * 1.4, 22000)], "bp", fs=SR, output="sos"), x[i:i + hop])
    return np.stack([out * (t / dur) ** 2 * 0.6] * 2)
PROG = [([261.63, 329.63, 392.0, 493.88], 65.41), ([220.0, 261.63, 329.63, 392.0], 55.0),
        ([174.61, 220.0, 261.63, 349.23], 43.65), ([196.0, 246.94, 293.66, 392.0], 49.0)]
music = np.zeros((2, N))
def groove(t0, t1, level=1.0, full=True):
    b = int(math.ceil(t0 / SPB - 1e-6)); t = b * SPB
    while t < t1 - 1e-6:
        add(music, kick(), t, 0.9 * level)
        if b % 2 == 1: add(music, clap(), t, 0.75 * level)
        add(music, hat(), t + SPB / 2, level)
        if full and b % 4 == 2: add(music, hat(True), t + SPB / 2, 0.5 * level)
        if b % 4 == 0:
            ch, root = PROG[(b // 4) % 4]; d = min(4 * SPB, t1 - t)
            add(music, chord(ch, d, 4200 if full else 1800, 0.36 * level), t); add(music, bass(root, d), t, 0.9 * level)
        b += 1; t = b * SPB
add(music, impact(), 0.0, 1.0)
groove(0.0, 9.3, 1.0)
groove(9.3, 13.8, 0.4, full=False)                     # Suraj, Mohini
add(music, impact(), 11.8 + (30.45 - 28.9), 0.4)       # weight on Mohini's release
groove(13.8, 23.8, 1.0)
for t in (13.8, 16.4, 20.2): add(music, impact(), t, 0.85)           # stat cards
groove(23.8, 28.0, 0.7, full=False)
for t in (24.3, 24.9, 25.5, 26.3): add(music, impact(), t, 0.5)       # 5th..2nd
add(music, riser(1.2), 26.8, 0.7); add(music, impact(), 28.0, 1.1)    # into #1, on the name
groove(28.0, 29.8, 1.0)
add(music, chord([261.63, 329.63, 392.0, 523.25], DUR - 29.8, 2500, 0.45, saw=False), 29.8)
add(music, bass(65.41, DUR - 29.8), 29.8, 0.8); add(music, impact(), 29.8, 0.6)
add(music, chord([523.25, 659.25, 783.99], 1.5, 5000, 0.18, saw=False), 32.8)   # "Link in bio"
fo = int(2.0 * SR); music[:, -fo:] *= np.linspace(1, 0, fo)

# duck: -14 dB under the VO (30 ms attack, 500 ms release), -18 dB under Suraj
venv = np.convolve(np.abs(vo).max(axis=0), np.ones(int(0.02 * SR)) / int(0.02 * SR), "same")
active = venv > 10 ** (-42 / 20)
g = np.empty(N); cur = 1.0; att, rel = math.exp(-1 / (0.03 * SR)), math.exp(-1 / (0.5 * SR))
for i in range(N):
    tgt = 10 ** (-14 / 20) if active[i] else 1.0
    cur = tgt + (cur - tgt) * (att if tgt < cur else rel); g[i] = cur
g[int(9.3 * SR):int(11.8 * SR)] = np.minimum(g[int(9.3 * SR):int(11.8 * SR)], 10 ** (-18 / 20) / 0.4)
music *= g

def loud(p):
    q = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       stderr=subprocess.PIPE, text=True).stderr
    return json.loads(q[q.rfind("{"):q.rfind("}") + 1])
def master(x, name):
    pre = os.path.join(R4, name + "_vo_pre.wav")
    wavfile.write(pre, SR, (x / max(1e-9, np.abs(x).max()) * 0.5).T.astype(np.float32))
    gain = -14.0 - float(loud(pre)["input_i"])
    mp4 = os.path.join(OUT, f"Reel4_30x30-recap_VO_{name}.mp4")
    for _ in range(5):
        af = f"volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.74:attack=2:release=60:level=false,aresample=48000"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", os.path.join(R4, "picture.mp4"), "-i", pre,
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                        "-movflags", "+faststart", "-t", str(DUR), mp4], check=True)
        q = loud(mp4); err = -14.0 - float(q["input_i"])
        if abs(err) < 0.2 and float(q["input_tp"]) < -1.5: break
        gain += err
    print(f"{os.path.basename(mp4)}: {q['input_i']} LUFS, {q['input_tp']} dBTP, {os.path.getsize(mp4) / 1e6:.1f} MB")

print(f"VO filter latency removed: {lag / SR * 1000:.1f} ms")
master(vo * 1.0 + music * 0.5 + crowd * 0.35, "music")
master(vo * 1.0 + crowd * 0.5, "nomusic")
