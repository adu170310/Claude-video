"""Mix + master: full mix (music + SFX) to -14 LUFS with true peak under -1.5 dBTP (limited at -2.3 on a 4x
oversampled signal), and a clean music-only stem at the same music gain (headroom left for a voiceover)."""
import json, math, os, subprocess
import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d

TARGET, CEIL, MUSIC_GAIN, SFX_GAIN = -14.0, -2.3, 0.75, 1.0

def measure(path):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       stderr=subprocess.PIPE, text=True)
    t = p.stderr; return json.loads(t[t.rfind("{"):t.rfind("}") + 1])

def limit(x, sr, ceil_db, look=0.003, release=0.08):
    up = signal.resample_poly(x, 4, 1, axis=1)
    env = np.abs(up).max(axis=0).reshape(-1, 4).max(axis=1)[: x.shape[1]]
    g = np.minimum(1.0, 10 ** (ceil_db / 20) / np.maximum(env, 1e-9))
    la = int(look * sr); g = minimum_filter1d(g, size=2 * la + 1)
    r = math.exp(-1 / (release * sr)); out = np.empty_like(g); cur = 1.0
    for i, v in enumerate(g):
        cur = v if v < cur else v + (cur - v) * r; out[i] = cur
    return x * np.convolve(out, np.ones(la) / la, mode="same")[None, :]

def master(work):
    sr, mu = wavfile.read(os.path.join(work, "music.wav")); _, fx = wavfile.read(os.path.join(work, "sfx.wav"))
    mu, fx = mu.T.astype(np.float64), fx.T.astype(np.float64)
    pre = mu * MUSIC_GAIN + fx * SFX_GAIN
    tmp = os.path.join(work, "premix.wav"); wavfile.write(tmp, sr, (pre / max(1e-9, np.abs(pre).max()) * 0.8).T.astype(np.float32))
    scale = 0.8 / max(1e-9, np.abs(pre).max())
    gain = 10 ** ((TARGET - float(measure(tmp)["input_i"])) / 20) * scale
    out = os.path.join(work, "mix_master.wav")
    for _ in range(6):
        y = limit(pre * gain, sr, CEIL); wavfile.write(out, sr, y.T.astype(np.float32))
        m = measure(out); print(f"mix  I {m['input_i']} LUFS  TP {m['input_tp']} dBTP")
        err = TARGET - float(m["input_i"])
        if abs(err) < 0.1 and float(m["input_tp"]) <= -2.0: break
        gain *= 10 ** (err / 20)
    mo = limit(mu * MUSIC_GAIN * gain, sr, CEIL)
    mpath = os.path.join(work, "music_only.wav"); wavfile.write(mpath, sr, mo.T.astype(np.float32))
    m = measure(mpath); print(f"music-only  I {m['input_i']} LUFS  TP {m['input_tp']} dBTP")
    return out, mpath
