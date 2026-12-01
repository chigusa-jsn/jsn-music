"""小さなシンセ＆シーケンサー（numpy）。曲のスクリプトから使う。"""
import numpy as np, subprocess, os
from scipy.signal import fftconvolve, butter, sosfilt

SR = 44100

def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)

def env(n, a, d, s, r, sr=SR):
    """ADSR（秒）。n はノートの長さ（サンプル）、r はそのあとに足す"""
    a, d, r = int(a * sr), int(d * sr), int(r * sr)
    total = n + r
    e = np.full(total, s, dtype=float)
    a = max(1, min(a, n)); e[:a] = np.linspace(0, 1, a)
    dd = max(1, min(d, n - a)) if n - a > 0 else 1
    if n - a > 0: e[a:a + dd] = np.linspace(1, s, dd)
    e[n:] = s * np.exp(-np.linspace(0, 6, r)) if r > 0 else e[n:]
    return e

class Track:
    def __init__(self, seconds):
        self.L = np.zeros(int(seconds * SR) + SR * 6)
        self.R = np.zeros_like(self.L)
    def add(self, sig, t, pan=0.0, gain=1.0):
        i = int(t * SR); j = min(len(self.L), i + len(sig))
        sig = sig[:j - i] * gain
        self.L[i:j] += sig * np.sqrt((1 - pan) / 2)
        self.R[i:j] += sig * np.sqrt((1 + pan) / 2)

def lowpass(x, f, order=2):
    return sosfilt(butter(order, f / (SR / 2), output="sos"), x)
def highpass(x, f, order=2):
    return sosfilt(butter(order, f / (SR / 2), btype="high", output="sos"), x)
def bandpass(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo / (SR / 2), hi / (SR / 2)], btype="band", output="sos"), x)

# ---------------- 楽器 ----------------
def pluck(m, dur, bright=0.5, seed=0):
    """カープラス・ストロング（ギター・ハープっぽい）"""
    f = mtof(m); N = int(SR / f); n = int(SR * (dur + 1.2))
    rng = np.random.default_rng(seed)
    buf = rng.uniform(-1, 1, N)
    buf = lowpass(np.concatenate([buf] * 3), 1500 + bright * 6000)[N:2 * N]
    out = np.zeros(n + N + 1); out[:N] = buf
    damp = 0.4985 + 0.0013 * bright
    for k in range(N, n, N):
        prev = out[k - N:k + 1]
        seg = damp * (prev[:-1] + prev[1:])
        e = min(n, k + N); out[k:e] = seg[:e - k]
    out = out[:n]
    rel = int(SR * dur)
    out[rel:] *= np.exp(-np.linspace(0, 5, n - rel))
    return out * 0.6

def flute(m, dur, vib=0.006, breath=0.05, seed=0):
    f = mtof(m); n = int(SR * dur); r = 0.12
    tt = np.arange(n + int(r * SR)) / SR
    vibr = 1 + vib * np.sin(2 * np.pi * 5.2 * tt) * np.clip((tt - 0.25) / 0.3, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * vibr) / SR
    x = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)
    rng = np.random.default_rng(seed)
    x += breath * bandpass(rng.standard_normal(len(tt)), f * 0.8, min(f * 4, 15000))
    return x * env(n, 0.04, 0.15, 0.8, r) * 0.45

def bell(m, dur):
    """FM のベル（キラキラ）"""
    f = mtof(m); n = int(SR * (dur + 1.5)); tt = np.arange(n) / SR
    idx = 2.2 * np.exp(-tt * 3)
    x = np.sin(2 * np.pi * f * tt + idx * np.sin(2 * np.pi * f * 3.5 * tt))
    return x * np.exp(-tt * 2.2) * 0.25

def pad(notes, dur, bright=1800, seed=0):
    n = int(SR * dur); r = 1.2
    tt = np.arange(n + int(r * SR)) / SR
    x = np.zeros_like(tt); rng = np.random.default_rng(seed)
    for m in notes:
        for det in (-0.07, 0.0, 0.07):
            f = mtof(m + det)
            ph = rng.uniform(0, 2 * np.pi)
            # やわらかいノコギリ（倍音を数本だけ）
            for h in range(1, 7):
                x += np.sin(2 * np.pi * f * h * tt + ph * h) / h ** 1.3
    x = lowpass(x, bright, 2)
    return x * env(n, 0.6, 0.5, 0.85, r) * 0.035

def bass(m, dur):
    f = mtof(m); n = int(SR * dur); r = 0.08
    tt = np.arange(n + int(r * SR)) / SR
    x = np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(4 * np.pi * f * tt) + 0.1 * np.sin(6 * np.pi * f * tt)
    return x * env(n, 0.01, 0.25, 0.7, r) * 0.38

def kick(level=1.0):
    n = int(SR * 0.35); tt = np.arange(n) / SR
    f = 50 + 70 * np.exp(-tt * 35)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9) * 0.6 * level

def shaker(level=1.0, seed=0):
    n = int(SR * 0.09); rng = np.random.default_rng(seed)
    x = highpass(rng.standard_normal(n), 6000)
    e = np.minimum(np.linspace(0, 1, n) * 8, 1) * np.exp(-np.linspace(0, 6, n))
    return x * e * 0.07 * level

def snap(level=1.0, seed=0):
    n = int(SR * 0.18); rng = np.random.default_rng(seed); tt = np.arange(n) / SR
    x = bandpass(rng.standard_normal(n), 1200, 6000) * np.exp(-tt * 28)
    x += 0.4 * np.sin(2 * np.pi * 220 * tt) * np.exp(-tt * 30)
    return x * 0.18 * level

# ---------------- 仕上げ ----------------
def reverb(L, R, wet=0.25, decay=2.2, seed=0):
    rng = np.random.default_rng(seed); n = int(SR * decay)
    tt = np.arange(n) / SR
    irs = []
    for s in range(2):
        ir = rng.standard_normal(n) * np.exp(-tt * 6.9 / decay)
        ir = lowpass(ir, 6000); ir[: int(0.012 * SR)] = 0
        irs.append(ir / np.sqrt(np.sum(ir ** 2)))
    wl = fftconvolve(L, irs[0])[: len(L)]; wr = fftconvolve(R, irs[1])[: len(R)]
    return L * (1 - wet) + wl * wet * 1.4, R * (1 - wet) + wr * wet * 1.4

def save(L, R, path, seconds=None):
    if seconds: L, R = L[: int(seconds * SR)], R[: int(seconds * SR)]
    x = np.stack([L, R], 1)
    x = np.tanh(x / (np.max(np.abs(x)) * 0.95) * 1.1) / np.tanh(1.1) * 0.89
    # 最後を少しフェード
    fl = int(SR * 2); x[-fl:] *= np.linspace(1, 0, fl)[:, None]
    wav = path + ".wav"
    from scipy.io import wavfile
    wavfile.write(wav, SR, (x * 32767).astype(np.int16))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", "loudnorm=I=-18:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "5", path], check=True)
    os.remove(wav)
